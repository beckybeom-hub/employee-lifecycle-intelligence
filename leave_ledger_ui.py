from i18n import t, display, set_language, localized_format
import streamlit as st
from datetime import date
from decimal import Decimal
from leave_ledger import lots, scenario, compensation, CUTOFF

def render_ledger(c, df):
    st.header(t('Leave Ledger & Compensation'))
    st.warning(t('Historical coverage is partial. Read-only scenario; not an approved balance, carryover, payout or termination settlement. No database writes.'))
    eid = st.selectbox(t('Employee'), df.employee_id.unique(), key='ledger_employee', format_func=t)
    as_of = st.date_input(t('Scenario date'), date(2027, 1, 1), min_value=CUTOFF, key='ledger_date')
    try:
        all_lots = lots(c, eid, as_of)
        records = sorted({r['record_id'] for r in all_lots})
        if not records:
            st.info(t('No recorded entitlement lots.'))
            return
        rid = st.selectbox(t('Employment record'), records, key='ledger_record', format_func=t)
        rows = [r for r in all_lots if r['record_id'] == rid]
        eligible = [r['lot'] for r in rows if r['remaining'] > 0 and r['expiration'] == CUTOFF.isoformat()]
        selected = st.multiselect(t('Hypothetical carryover lots (eligibility not verified)'), eligible, key='ledger_carry', format_func=t)
        requested = st.number_input(t('Hypothetical usage days'), min_value=0.0, step=0.125, key='ledger_use')
        result, unmet = scenario(rows, as_of, requested, selected)
        total = sum((r['available'] for r in result), Decimal(0))
        after = sum((r['after_usage'] for r in result), Decimal(0))
        for col, label, value in zip(st.columns(3), ['Scenario available', 'After usage', 'Unallocated request'], [total, after, unmet]):
            col.metric(t(label), str(value))
        st.dataframe(display(result), hide_index=True)
        st.subheader(t('Compensation estimate'))
        st.caption(t('Enter independently verified eligible days and ordinary hourly wage. No salary-to-wage conversion or automatic legal eligibility.'))
        days = st.number_input(t('Eligible days (manual scenario)'), min_value=0.0, step=0.125, key='b08_leave_ledger_ui_26_13')
        rate = st.number_input(t('Ordinary hourly wage (KRW)'), min_value=0, step=1000, key='b08_leave_ledger_ui_27_13')
        hours = st.number_input(t('Contractual hours per day'), min_value=0.25, max_value=24.0, value=8.0, step=0.25, key='b08_leave_ledger_ui_28_14')
        st.metric(t('Hypothetical compensation (KRW)'), f'{compensation(days, rate, hours):,}')
    except (ValueError, ArithmeticError) as e:
        st.error(t(str(e)))
