import streamlit as st
from advanced_leave import settlement,advance_request,attendance
from leave_ledger import compensation

def render_advanced(c,df):
    st.header('Advanced Leave Calculation')
    st.warning('Manual-input scenarios only. Historical coverage is partial. No payroll approval, deduction, entitlement posting or database writes.')
    eid=st.selectbox('Employee',df.employee_id.unique(),key='adv_employee')
    records=list(c.execute('SELECT * FROM employment WHERE employee_id=?',(eid,)))
    rid=st.selectbox('Employment record',[r['record_id'] for r in records],key='adv_record')
    record=next(r for r in records if r['record_id']==rid)
    st.caption(f"{record['entity']} · CSD {record['csd']}")
    st.dataframe([dict(r) for r in c.execute('SELECT * FROM leave_history WHERE record_id=?',(rid,))],hide_index=True)
    mode=st.radio('Scenario',['Termination settlement','Advance leave','Attendance & leave impact'])
    def n(label,default=0.0): return st.number_input(label,min_value=0.0,value=default,step=0.125)
    try:
        if mode=='Termination settlement':
            st.caption('Enter verified cumulative entitlements and usage for the same service period, including prior settlements or payments in usage where applicable. Not derived automatically from partial records.')
            f=n('Fiscal cumulative entitlement'); a=n('Anniversary cumulative entitlement'); u=n('Total accounted days (including advance usage)'); adv=n('Advance usage included above')
            rate=n('Verified ordinary hourly wage (KRW)'); hours=n('Contractual daily hours',8.0)
            if st.checkbox('I verified comparable periods and inputs'):
                result=settlement(record['entity'],f,a,u,adv); st.json({k:str(v) for k,v in result.items()}); st.metric('Potential compensation (KRW)',str(compensation(result['unused'],rate,hours))); st.info('Excess days are a review flag, not an automatic wage deduction.')
        elif mode=='Advance leave':
            r=n('Requested days'); a=n('Verified available days'); o=n('Outstanding advance days'); st.json({k:str(v) for k,v in advance_request(r,a,o).items()}); st.caption('Configured provisional limit: 10 days; no approval or posting.')
        else:
            st.caption('Enter mutually exclusive verified scheduled-day counts. Classify deemed attendance and excluded days manually.')
            s=n('Scheduled days'); w=n('Worked days'); d=n('Deemed attendance days'); e=n('Excluded days'); b=n('Verified annual entitlement before attendance adjustment',15.0)
            m=st.number_input('Verified eligible months',min_value=0,max_value=12,step=1) if st.checkbox('Eligible months verified') else None
            st.json({k:str(v) if v is not None else 'N/A' for k,v in attendance(s,w,d,e,b,m).items()})
    except (ValueError,ArithmeticError) as exc: st.error(str(exc))
