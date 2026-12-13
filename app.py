from i18n import t, display, set_language, localized_format
import streamlit as st
import pandas as pd
from database import initialize, connect, balance, ROOT
st.set_page_config(page_title='Employee Lifecycle Hub', page_icon='👥', layout='wide')
from demo_session import DemoSession
if 'demo_workspace' not in st.session_state:
    st.session_state.demo_workspace = DemoSession()
set_language(st.sidebar.radio('Language / 언어', ['EN','KR'], format_func=lambda x: 'English' if x=='EN' else '한국어', key='demo_language', horizontal=True))
workspace = st.session_state.demo_workspace
db_path = workspace.path
from lifecycle import migrate
from lifecycle_ui import render
st.title(t('Employee Lifecycle Hub'))
st.caption(t('Project D  |  Public Demo · Build 08  |  Fictional data  |  Closing date: 31 Dec 2026'))
st.warning(t('Fictional data only. Do not enter real personal or company information. Changes are temporary and isolated to this browser session. Prototype, not a legal or payroll system.'))
st.sidebar.header(t('Workspace'))
def reset_demo():
    language = st.session_state.get('demo_language', 'EN')
    st.session_state.clear()
    st.session_state.demo_language = language
st.sidebar.button(t('Reset demo data'), key='b08_app_16_3', on_click=reset_demo)
page = st.sidebar.radio(t('Navigation'), ['Overview', 'Integration & Validation', 'Employee Directory', 'Annual Leave', 'Leave Ledger & Compensation', 'Advanced Leave Calculation', 'Data & Validation', 'Onboarding', 'Offboarding', 'Employee Changes', 'Leave & Return', 'Task Management'], format_func=t, key='b08_app_19_5')
st.sidebar.info(t('Lifecycle workspace · historical leave remains read-only'))
if page in ('Onboarding', 'Offboarding', 'Employee Changes', 'Leave & Return', 'Task Management'):
    render(page, db_path)
    st.stop()
with connect(db_path) as c:
    df = pd.read_sql_query('SELECT e.employee_id,e.name,h.entity,h.employment_type,e.status,e.department,e.title,h.hire_date,h.csd,h.contract_end,h.pension_plan,h.annual_salary FROM employee e JOIN employment h ON e.employee_id=h.employee_id ORDER BY e.employee_id', c)
    if page == 'Overview':
        cols = st.columns(4)
        for col, label, value in zip(cols, ['Employees', 'KR01 · Fiscal', 'KR02 · Anniversary', 'On Leave'], [len(df), sum(df.entity == 'KR01'), sum(df.entity == 'KR02'), sum(df.status == 'On Leave')]):
            col.metric(t(label), int(value))
        st.subheader(t('Workforce by entity'))
        st.bar_chart(display(df.groupby(['entity', 'employment_type']).size().unstack(fill_value=0)))
        st.subheader(t('Department breakdown'))
        st.dataframe(display(df.groupby(['entity', 'department']).size().rename('Headcount').reset_index()), hide_index=True, use_container_width=True)
    elif page == 'Integration & Validation':
        from integration_validation import validate
        st.subheader(t('Integration & Validation'))
        report = validate(c)
        st.dataframe(display(report), hide_index=True, use_container_width=True)
        st.warning(t('Prototype only. No automatic statutory entitlement or payroll posting. Review gates remain open.'))
    elif page == 'Employee Directory':
        entity = st.selectbox(t('Legal entity'), ['All', 'KR01', 'KR02'], format_func=t, key='b08_app_38_15')
        query = st.text_input(t('Search employee ID or name'), key='b08_app_38_73')
        selected = df if entity == 'All' else df[df.entity == entity]
        selected = selected[selected.employee_id.str.contains(query, case=False, regex=False) | selected.name.str.contains(query, case=False, regex=False)]
        st.write(t(f'{len(selected)} employees'))
        st.dataframe(display(selected), hide_index=True, use_container_width=True)
        if len(selected):
            eid = st.selectbox(t('Employee profile'), selected.employee_id, format_func=localized_format(lambda x: x + ' · ' + df.loc[df.employee_id == x, 'name'].iloc[0]), key='b08_app_41_16')
            st.json(display(df.loc[df.employee_id == eid].iloc[0].to_dict()))
            st.dataframe(display(pd.read_sql_query('SELECT l.* FROM leave_history l JOIN employment h ON h.record_id=l.record_id WHERE h.employee_id=?', c, params=(eid,))), hide_index=True)
    elif page == 'Advanced Leave Calculation':
        from advanced_leave_ui import render_advanced
        render_advanced(c, df)
    elif page == 'Leave Ledger & Compensation':
        from leave_ledger_ui import render_ledger
        render_ledger(c, df)
    elif page == 'Annual Leave':
        eid = st.selectbox(t('Employee'), df.employee_id, format_func=localized_format(lambda x: x + ' · ' + df.loc[df.employee_id == x, 'name'].iloc[0]), key='b08_app_49_12')
        row = df[df.employee_id == eid].iloc[0]
        st.caption(t(f'{row.entity} · CSD {row.csd}'))
        result = balance(c, eid)
        for col, label, key in zip(st.columns(3), ['2026 gross days', 'Net usage days', 'Closing balance days'], ['gross', 'used', 'remaining']):
            col.metric(t(label), str(result[key]))
        st.warning(t('Partial historical coverage. Closing balance only — not a 2027 available balance or final settlement. Go-live accrual, expiry and carryover are not implemented.'))
        st.subheader(t('Entitlement history'))
        st.dataframe(display([dict(r) for r in result['grants']]), hide_index=True, use_container_width=True)
        st.subheader(t('Usage history'))
        st.dataframe(display([dict(r) for r in result['uses']]), hide_index=True, use_container_width=True)
        from annual_leave_ui import render_accrual
        render_accrual(c, eid)
    else:
        st.subheader(t('Seed reconciliation'))
        errors = []
        for r in c.execute('SELECT * FROM source_balance'):
            from decimal import Decimal
            diff = balance(c, r['employee_id'])['remaining'] - Decimal(r['quantity'])
            if diff:
                errors.append({'employee_id': r['employee_id'], 'difference': str(diff)})
        st.metric(t('Balance mismatches'), len(errors))
        st.write(t('Historical coverage: PARTIAL for all employees. No legal clearance implied.'))
        if errors:
            st.dataframe(display(errors))
        st.download_button(t('Download fictional seed JSON'), (ROOT / 'data' / 'seed.json').read_bytes(), 'seed.json', 'application/json', key='b08_app_64_8')
        st.caption(t('This build loads the bundled JSON seed, not arbitrary Excel uploads.'))
