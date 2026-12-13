from i18n import t, display, set_language, localized_format
from datetime import date
from decimal import Decimal
import streamlit as st
from annual_leave import schedule, mark_history, GO_LIVE

def render_accrual(c, eid):
    st.subheader(t('Accrual scenario & forecast'))
    st.warning(t('Provisional simulation only. No entitlement posting, balance adjustment or legal clearance. Attendance and leave classifications require manual verification.'))
    records = list(c.execute('SELECT * FROM employment WHERE employee_id=?', (eid,)))
    rid = st.selectbox(t('Employment record'), [r['record_id'] for r in records], format_func=t, key='b08_annual_leave_ui_10_8')
    r = next((x for x in records if x['record_id'] == rid))
    if not r['csd']:
        st.error(t('Continuous service date missing'))
        return
    csd = date.fromisoformat(r['csd'])
    end = st.date_input(t('Forecast through'), date(2027, 12, 31), min_value=GO_LIVE, max_value=date(2040, 12, 31), key='b08_annual_leave_ui_13_42')
    st.dataframe(display([dict(x) for x in c.execute('SELECT * FROM leave_history WHERE record_id=?', (rid,))]))
    assume = st.checkbox(t('Scenario assumption: all assessment periods meet 80% and all first-year months fully attended'), key='b08_annual_leave_ui_15_11')
    if r['contract_end']:
        st.warning(t('Contract end exists; forecast is not an employment eligibility determination.'))
    status = c.execute('SELECT status FROM employee WHERE employee_id=?', (eid,)).fetchone()[0]
    if status == 'Terminated':
        st.warning(t('Terminated employee: settlement is not calculated.'))
        return
    for basis in ['FISCAL', 'ANNIVERSARY']:
        st.markdown('**' + t(basis) + ' · ' + t('Entity policy' if (basis == 'FISCAL') == (r['entity'] == 'KR01') else 'Comparison') + '**')
        draft = schedule(csd, end, basis)
        dates = [date.fromisoformat(x['date']) for x in draft]
        rows = mark_history(c, rid, schedule(csd, end, basis, {d: Decimal(1) for d in dates} if assume else {}, {d: True for d in dates} if assume else {}))
        st.dataframe(display([dict(x, days=str(x['days']) if x['days'] is not None else 'N/A') for x in rows]), hide_index=True)
