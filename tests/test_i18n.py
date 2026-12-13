from i18n import t, display, set_language, localized_format
from contextvars import copy_context
from advanced_leave import settlement
import pandas as pd


def test_language_switch_and_original_options():
    options=['Overview','Onboarding','Annual Leave']
    set_language('KR')
    assert [t(v) for v in options]==['종합 현황','입사 관리','연차 발생 계산']
    assert options==['Overview','Onboarding','Annual Leave']
    assert localized_format(lambda v:v)('Permanent')=='정규직'
    set_language('EN')
    assert [t(v) for v in options]==options


def test_result_translation_does_not_modify_calculation():
    set_language('KR')
    result=settlement('KR01',15,16,10)
    translated=display(result)
    assert translated['미사용']==6 and result['unused']==6
    df=pd.DataFrame([{'name':'Active','status':'Active','annual_salary':123}])
    view=display(df)
    assert view.iloc[0].tolist()==['Active','재직 중',123]
    assert df.iloc[0].tolist()==['Active','Active',123]
    set_language('EN')


def test_language_context_isolation():
    set_language('EN')
    other=copy_context()
    other.run(set_language,'KR')
    assert other.run(t,'Overview')=='종합 현황'
    assert t('Overview')=='Overview'


def test_dynamic_messages():
    set_language('KR')
    assert t('400 employees')=='400명'
    assert t('400/400 matched')=='400/400 일치'
    assert t('Completed service month 3')=='완료 근속 월: 3'
    assert t('unmapped text')=='unmapped text'
    set_language('EN')
