from i18n import t, display, set_language, localized_format
import streamlit as st
import pandas as pd
from datetime import date, timedelta
from database import DB, connect
from lifecycle import new_hire, create_case, approve, apply_due, complete_task

def run(fn, *args):
    try:
        result = fn(*args)
        st.session_state['lc_message'] = f"Success · {result or 'Saved'}"
        st.rerun()
    except Exception as e:
        st.error(t(str(e)))

def render(page, db_path=DB):
    if 'lc_message' in st.session_state:
        st.success(t(st.session_state.pop('lc_message')))
    st.caption(t('Build 02 · Role simulation · Internal checklist targets only; statutory deadlines and final leave settlement require review.'))
    role = st.sidebar.selectbox(t('Simulated role'), ['HRBP', 'HR Ops', 'TA', 'Payroll', 'Hiring Manager', 'IT', 'GA', 'Employee'], format_func=t, key='b08_lifecycle_ui_15_9')
    today = st.sidebar.date_input(t('Simulation as-of date'), date(2027, 1, 1), key='b08_lifecycle_ui_16_10')
    if st.sidebar.button(t('Process approved due events'), key='b08_lifecycle_ui_17_7'):
        run(apply_due, db_path, str(today))
    with connect(db_path) as c:
        people = pd.read_sql_query('SELECT h.record_id,e.employee_id,e.name,e.status,h.entity FROM employment h JOIN employee e USING(employee_id) ORDER BY e.employee_id', c)
        cases = pd.read_sql_query('SELECT x.*,e.name,e.employee_id FROM lc_case x JOIN employment h USING(record_id) JOIN employee e USING(employee_id) ORDER BY x.created_at DESC', c)
    if page == 'Onboarding':
        st.subheader(t('Register new hire'))
        st.caption(t('HRIS record created · approval required before activation'))
        with st.form('hire'):
            a, b = st.columns(2)
            eid = a.text_input(t('Employee ID'), key='b08_lifecycle_ui_25_16')
            name = b.text_input(t('Employee name'), key='b08_lifecycle_ui_25_50')
            entity = a.selectbox(t('Legal entity'), ['KR01', 'KR02'], format_func=t, key='b08_lifecycle_ui_25_88')
            etype = b.selectbox(t('Employment type'), ['Permanent', 'Fixed-term'], format_func=t, key='b08_lifecycle_ui_25_139')
            hire = a.date_input(t('Hire date'), today, key='b08_lifecycle_ui_25_203')
            contract = b.date_input(t('Contract end (fixed-term only)'), today + timedelta(days=365), key='b08_lifecycle_ui_25_245')
            dept = a.text_input(t('Department'), key='b08_lifecycle_ui_25_324')
            title = b.text_input(t('Job title'), key='b08_lifecycle_ui_25_358')
            salary = a.number_input(t('Annual base salary (KRW)'), min_value=1, value=60000000, step=1000000, key='b08_lifecycle_ui_25_392')
            plan = b.selectbox(t('Pension plan'), ['DC', 'DB'], format_func=t, key='b08_lifecycle_ui_25_481')
            submit = st.form_submit_button(t('Create onboarding case'), disabled=role not in ('TA', 'HRBP'))
        if submit:
            run(new_hire, db_path, eid, name, entity, etype, str(hire), str(contract), dept, title, int(salary), plan)
    elif page in ('Offboarding', 'Employee Changes', 'Leave & Return'):
        st.subheader(t(page))
        eligible = people[people.status.isin(['Active', 'On Leave'])]
        if eligible.empty:
            st.info(t('No eligible employees'))
            return
        rid = st.selectbox(t('Employee'), eligible.record_id, format_func=localized_format(lambda r: ' · '.join([str(v) if i<3 else t(v) for i,v in enumerate(eligible.loc[eligible.record_id == r, ['employee_id', 'name', 'entity', 'status']].iloc[0])])), key='b08_lifecycle_ui_30_12')
        kind = page
        if page == 'Leave & Return':
            kind = st.radio(t('Action'), ['Leave & Return', 'Return'], horizontal=True, format_func=t, key='b08_lifecycle_ui_32_40')
        if page == 'Employee Changes':
            field = st.selectbox(t('Change field'), ['title', 'department', 'annual_salary', 'contract_end', 'employment_type'], format_func=t, key='b08_lifecycle_ui_33_43')
        with st.form('case'):
            eff = st.date_input(t('Effective date' if page != 'Offboarding' else 'Last employment date'), today, key='b08_lifecycle_ui_35_16')
            payload = {}
            if page == 'Offboarding':
                reason = st.selectbox(t('Reason'), ['VOL', 'CEX', 'MUT', 'INV', 'RET', 'RED'], format_func=t, key='b08_lifecycle_ui_37_23')
                payload = {'reason': reason, 'last_employment_date': str(eff)}
                eff += timedelta(days=1)
                st.caption(t('Separation is effective the next day. Legal conditions must be verified externally.'))
            elif page == 'Employee Changes':
                if field == 'annual_salary':
                    value = st.number_input(t('New annual salary'), min_value=1, value=65000000, step=1000000, key='b08_lifecycle_ui_39_49')
                elif field == 'contract_end':
                    value = str(st.date_input(t('New contract end'), today + timedelta(days=365), key='b08_lifecycle_ui_40_54'))
                elif field == 'employment_type':
                    value = 'Permanent'
                    st.write(t('Fixed-term → Permanent'))
                else:
                    value = st.text_input(t('New value'), key='b08_lifecycle_ui_42_28')
                payload = {'field': field, 'value': value}
            elif kind == 'Leave & Return':
                payload = {'leave_type': st.selectbox(t('Leave type'), ['SCK', 'MAT', 'PAR', 'FAM', 'PER', 'OIL', 'OTH'], format_func=t, key='b08_lifecycle_ui_44_63'), 'planned_end': str(st.date_input(t('Planned end'), today + timedelta(days=30), key='b08_lifecycle_ui_44_152'))}
            submit = st.form_submit_button(t('Create case'), disabled=role != 'HRBP')
        if submit:
            run(create_case, db_path, rid, kind, str(eff), payload)
    else:
        st.subheader(t('Task Management'))
        st.write(t('Open cases and role-based checklist'))
    if page != 'Task Management':
        cases = cases[cases.kind.isin([page, 'Return'] if page == 'Leave & Return' else [page])]
    if cases.empty:
        st.info(t('No cases yet'))
        return
    st.dataframe(display(cases[['case_id', 'employee_id', 'name', 'kind', 'effective_date', 'status', 'approval', 'applied_at']]), hide_index=True, use_container_width=True)
    cid = st.selectbox(t('Case details'), cases.case_id, format_func=localized_format(lambda v: v + ' · ' + cases.loc[cases.case_id == v, 'name'].iloc[0]), key='b08_lifecycle_ui_52_8')
    row = cases[cases.case_id == cid].iloc[0]
    st.json(display(__import__('json').loads(row.payload)))
    if row.approval == 'Pending' and row.status == 'Open' and st.button(t('Approve case (conditions externally verified)'), disabled=role != 'HRBP', key='b08_lifecycle_ui_54_58'):
        run(approve, db_path, cid, role)
    with connect(db_path) as c:
        tasks = pd.read_sql_query('SELECT * FROM lc_task WHERE case_id=? ORDER BY due_date,code', c, params=(cid,))
        log = pd.read_sql_query('SELECT action,actor,detail,created_at FROM lc_audit WHERE case_id=? ORDER BY audit_id', c, params=(cid,))
    st.progress(float((tasks.status == 'Completed').mean()))
    st.dataframe(display(tasks[['code', 'title', 'owner', 'due_date', 'status']]), hide_index=True, use_container_width=True)
    own = tasks[(tasks.owner == role) & (tasks.status == 'Pending')]
    if not own.empty:
        tid = st.selectbox(t('My pending task'), own.task_id, format_func=localized_format(lambda t: own.loc[own.task_id == t, 'title'].iloc[0]), key='b08_lifecycle_ui_60_12')
        if st.button(t('Confirm task completed'), disabled=row.status != 'Open', key='b08_lifecycle_ui_61_11'):
            run(complete_task, db_path, tid, role)
    with st.expander(t('Audit history')):
        st.dataframe(display(log), hide_index=True)
