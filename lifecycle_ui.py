import streamlit as st
import pandas as pd
from datetime import date,timedelta
from database import DB,connect
from lifecycle import new_hire,create_case,approve,apply_due,complete_task

def run(fn,*args):
    try:
        result=fn(*args); st.session_state['lc_message']=f'Success · {result or "Saved"}'; st.rerun()
    except Exception as e: st.error(str(e))

def render(page, db_path=DB):
    if 'lc_message' in st.session_state: st.success(st.session_state.pop('lc_message'))
    st.caption('Build 02 · Role simulation · Internal checklist targets only; statutory deadlines and final leave settlement require review.')
    role=st.sidebar.selectbox('Simulated role',['HRBP','HR Ops','TA','Payroll','Hiring Manager','IT','GA','Employee'])
    today=st.sidebar.date_input('Simulation as-of date',date(2027,1,1))
    if st.sidebar.button('Process approved due events'): run(apply_due,db_path,str(today))
    with connect(db_path) as c:
        people=pd.read_sql_query('SELECT h.record_id,e.employee_id,e.name,e.status,h.entity FROM employment h JOIN employee e USING(employee_id) ORDER BY e.employee_id',c)
        cases=pd.read_sql_query('SELECT x.*,e.name,e.employee_id FROM lc_case x JOIN employment h USING(record_id) JOIN employee e USING(employee_id) ORDER BY x.created_at DESC',c)
    if page=='Onboarding':
        st.subheader('Register new hire'); st.caption('HRIS record created · approval required before activation')
        with st.form('hire'):
            a,b=st.columns(2)
            eid=a.text_input('Employee ID'); name=b.text_input('Employee name'); entity=a.selectbox('Legal entity',['KR01','KR02']); etype=b.selectbox('Employment type',['Permanent','Fixed-term']); hire=a.date_input('Hire date',today); contract=b.date_input('Contract end (fixed-term only)',today+timedelta(days=365)); dept=a.text_input('Department'); title=b.text_input('Job title'); salary=a.number_input('Annual base salary (KRW)',min_value=1,value=60000000,step=1000000); plan=b.selectbox('Pension plan',['DC','DB']); submit=st.form_submit_button('Create onboarding case',disabled=role not in ('TA','HRBP'))
        if submit: run(new_hire,db_path,eid,name,entity,etype,str(hire),str(contract),dept,title,int(salary),plan)
    elif page in ('Offboarding','Employee Changes','Leave & Return'):
        st.subheader(page); eligible=people[people.status.isin(['Active','On Leave'])]
        if eligible.empty: st.info('No eligible employees'); return
        rid=st.selectbox('Employee',eligible.record_id,format_func=lambda r: ' · '.join(eligible.loc[eligible.record_id==r,['employee_id','name','entity','status']].iloc[0]))
        kind=page
        if page=='Leave & Return': kind=st.radio('Action',['Leave & Return','Return'],horizontal=True)
        if page=='Employee Changes': field=st.selectbox('Change field',['title','department','annual_salary','contract_end','employment_type'])
        with st.form('case'):
            eff=st.date_input('Effective date' if page!='Offboarding' else 'Last employment date',today); payload={}
            if page=='Offboarding':
                reason=st.selectbox('Reason',['VOL','CEX','MUT','INV','RET','RED']); payload={'reason':reason,'last_employment_date':str(eff)}; eff+=timedelta(days=1); st.caption('Separation is effective the next day. Legal conditions must be verified externally.')
            elif page=='Employee Changes':
                if field=='annual_salary': value=st.number_input('New annual salary',min_value=1,value=65000000,step=1000000)
                elif field=='contract_end': value=str(st.date_input('New contract end',today+timedelta(days=365)))
                elif field=='employment_type': value='Permanent'; st.write('Fixed-term → Permanent')
                else: value=st.text_input('New value')
                payload={'field':field,'value':value}
            elif kind=='Leave & Return': payload={'leave_type':st.selectbox('Leave type',['SCK','MAT','PAR','FAM','PER','OIL','OTH']),'planned_end':str(st.date_input('Planned end',today+timedelta(days=30)))}
            submit=st.form_submit_button('Create case',disabled=role!='HRBP')
        if submit: run(create_case,db_path,rid,kind,str(eff),payload)
    else:
        st.subheader('Task Management'); st.write('Open cases and role-based checklist')
    if page!='Task Management': cases=cases[cases.kind.isin([page,'Return'] if page=='Leave & Return' else [page])]
    if cases.empty: st.info('No cases yet'); return
    st.dataframe(cases[['case_id','employee_id','name','kind','effective_date','status','approval','applied_at']],hide_index=True,use_container_width=True)
    cid=st.selectbox('Case details',cases.case_id,format_func=lambda v:v+' · '+cases.loc[cases.case_id==v,'name'].iloc[0]); row=cases[cases.case_id==cid].iloc[0]
    st.json(__import__('json').loads(row.payload))
    if row.approval=='Pending' and row.status=='Open' and st.button('Approve case (conditions externally verified)',disabled=role!='HRBP'): run(approve,db_path,cid,role)
    with connect(db_path) as c:
        tasks=pd.read_sql_query('SELECT * FROM lc_task WHERE case_id=? ORDER BY due_date,code',c,params=(cid,)); log=pd.read_sql_query('SELECT action,actor,detail,created_at FROM lc_audit WHERE case_id=? ORDER BY audit_id',c,params=(cid,))
    st.progress(float((tasks.status=='Completed').mean())); st.dataframe(tasks[['code','title','owner','due_date','status']],hide_index=True,use_container_width=True)
    own=tasks[(tasks.owner==role)&(tasks.status=='Pending')]
    if not own.empty:
        tid=st.selectbox('My pending task',own.task_id,format_func=lambda t:own.loc[own.task_id==t,'title'].iloc[0]);
        if st.button('Confirm task completed',disabled=row.status!='Open'): run(complete_task,db_path,tid,role)
    with st.expander('Audit history'): st.dataframe(log,hide_index=True)
