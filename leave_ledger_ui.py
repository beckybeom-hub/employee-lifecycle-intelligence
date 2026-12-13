import streamlit as st
from datetime import date
from decimal import Decimal
from leave_ledger import lots,scenario,compensation,CUTOFF

def render_ledger(c,df):
    st.header('Leave Ledger & Compensation')
    st.warning('Historical coverage is partial. Read-only scenario; not an approved balance, carryover, payout or termination settlement. No database writes.')
    eid=st.selectbox('Employee',df.employee_id.unique(),key='ledger_employee')
    as_of=st.date_input('Scenario date',date(2027,1,1),min_value=CUTOFF,key='ledger_date')
    try:
        all_lots=lots(c,eid,as_of)
        records=sorted({r['record_id'] for r in all_lots})
        if not records: st.info('No recorded entitlement lots.'); return
        rid=st.selectbox('Employment record',records,key='ledger_record')
        rows=[r for r in all_lots if r['record_id']==rid]
        eligible=[r['lot'] for r in rows if r['remaining']>0 and r['expiration']==CUTOFF.isoformat()]
        selected=st.multiselect('Hypothetical carryover lots (eligibility not verified)',eligible,key='ledger_carry')
        requested=st.number_input('Hypothetical usage days',min_value=0.0,step=0.125,key='ledger_use')
        result,unmet=scenario(rows,as_of,requested,selected)
        total=sum((r['available'] for r in result),Decimal(0)); after=sum((r['after_usage'] for r in result),Decimal(0))
        for col,label,value in zip(st.columns(3),['Scenario available','After usage','Unallocated request'],[total,after,unmet]): col.metric(label,str(value))
        st.dataframe(result,hide_index=True)
        st.subheader('Compensation estimate')
        st.caption('Enter independently verified eligible days and ordinary hourly wage. No salary-to-wage conversion or automatic legal eligibility.')
        days=st.number_input('Eligible days (manual scenario)',min_value=0.0,step=0.125)
        rate=st.number_input('Ordinary hourly wage (KRW)',min_value=0,step=1000)
        hours=st.number_input('Contractual hours per day',min_value=0.25,max_value=24.0,value=8.0,step=0.25)
        st.metric('Hypothetical compensation (KRW)',f'{compensation(days,rate,hours):,}')
    except (ValueError,ArithmeticError) as e: st.error(str(e))
