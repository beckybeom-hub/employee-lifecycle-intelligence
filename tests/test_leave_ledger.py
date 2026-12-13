from datetime import date
from decimal import Decimal as D
from database import initialize,connect,balance
from leave_ledger import lots,scenario,compensation,CUTOFF
import pytest

def test_history(tmp_path):
    p=tmp_path/'test.db'; initialize(p)
    with connect(p) as c:
        before=list(c.iterdump()); rows=lots(c,'EMP-0001',CUTOFF)
        assert sum(r['remaining'] for r in rows)==balance(c,'EMP-0001')['remaining']
        scenario(rows,date(2027,1,1),1,[r['lot'] for r in rows if r['remaining']>0]); assert list(c.iterdump())==before

def lot(id,expiry,qty):
    return dict(lot=id,expiration=expiry,accrual_date='2026-01-01',remaining=D(qty))

def test_fefo():
    r,u=scenario([lot('b','2027-02-01','2'),lot('a','2027-01-01','1.125')],date(2027,1,1),'2'); assert [x['allocated'] for x in r]==[D('1.125'),D('.875')]; assert u==0

def test_expiry():
    r,u=scenario([lot('a','2026-12-31','2')],date(2027,1,1),3); assert r[0]['available']==0 and u==3

def test_carry():
    r,u=scenario([lot('a','2026-12-31','2')],date(2027,12,31),1,['a']); assert r[0]['after_usage']==1
    r,u=scenario([lot('a','2026-12-31','2')],date(2028,1,1),1,['a']); assert u==1

def test_invalid():
    with pytest.raises(ValueError): scenario([],CUTOFF,-1)
    with pytest.raises(ValueError): scenario([],CUTOFF,0,['missing'])
    with pytest.raises(ValueError): compensation(1,10000,0)

def test_compensation():
    assert compensation('2.125',20000,8)==340000
