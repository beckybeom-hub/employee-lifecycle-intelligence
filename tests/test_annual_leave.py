from annual_leave import *
from database import initialize,connect

def test_monthly():
    csd=date(2027,1,31); end=date(2028,1,31)
    rows=schedule(csd,end,'ANNIVERSARY', {end:Decimal(1)}, {shift(csd,n):True for n in range(1,12)})
    assert len(rows)==12 and sum(r['days'] for r in rows)==26
    assert rows[0]['date']=='2027-02-28'

def test_seniority():
    assert annual(3)==16 and annual(30)==25

def test_unknown():
    assert all(r['days'] is None for r in schedule(date(2026,6,1),date(2027,12,31),'FISCAL'))

def test_prorate():
    d=date(2027,1,1)
    assert schedule(date(2026,7,1),d,'FISCAL',{d:Decimal(1)})[0]['days']==Decimal(8)

def test_history(tmp_path):
    p=tmp_path/'db'; initialize(p)
    with connect(p) as c:
        before=list(map(tuple,c.execute('SELECT * FROM entitlement')))
        r=c.execute('SELECT * FROM entitlement LIMIT 1').fetchone()
        assert mark_history(c,r['record_id'],[dict(date=r['accrual_date'],kind=r['kind'],days=1)])[0]['days'] is None
        assert before==list(map(tuple,c.execute('SELECT * FROM entitlement')))
