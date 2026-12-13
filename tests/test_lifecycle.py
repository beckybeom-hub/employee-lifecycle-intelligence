from database import initialize,connect,balance
from lifecycle import migrate,new_hire,approve,apply_due,create_case,complete_task
import pytest

def test_lifecycle(tmp_path):
    p=tmp_path/'test.db'; initialize(p); migrate(p); migrate(p)
    with connect(p) as c: before=[tuple(r) for r in c.execute('SELECT * FROM entitlement')]
    cid=new_hire(p,'DEMO-401','Demo Employee','KR01','Permanent','2027-01-01',None,'HR','Analyst',60000000,'DC')
    assert apply_due(p,'2027-01-01')==[]
    approve(p,cid,'HRBP'); assert apply_due(p,'2027-01-01')==[cid]; assert apply_due(p,'2027-01-01')==[]
    with connect(p) as c:
        rid=c.execute("SELECT record_id FROM employment WHERE employee_id='DEMO-401'").fetchone()[0]
        assert c.execute("SELECT status FROM employee WHERE employee_id='DEMO-401'").fetchone()[0]=='Active'
        t=c.execute("SELECT task_id FROM lc_task WHERE case_id=? AND code='ON-028'",(cid,)).fetchone()[0]
    with pytest.raises(ValueError): complete_task(p,t,'HR Ops')
    change=create_case(p,rid,'Employee Changes','2027-02-01',{'field':'annual_salary','value':65000000}); approve(p,change,'HRBP'); apply_due(p,'2027-02-01')
    lv=create_case(p,rid,'Leave & Return','2027-03-01',{'leave_type':'SCK','planned_end':'2027-03-31'}); approve(p,lv,'HRBP'); apply_due(p,'2027-03-01')
    rt=create_case(p,rid,'Return','2027-04-01',{}); approve(p,rt,'HRBP'); apply_due(p,'2027-04-01')
    off=create_case(p,rid,'Offboarding','2027-05-01',{'last_employment_date':'2027-04-30','reason':'VOL'}); approve(p,off,'HRBP'); apply_due(p,'2027-05-01')
    with connect(p) as c:
        assert c.execute("SELECT status FROM employee WHERE employee_id='DEMO-401'").fetchone()[0]=='Terminated'
        assert c.execute('SELECT annual_salary FROM employment WHERE record_id=?',(rid,)).fetchone()[0]==65000000
        assert [tuple(r) for r in c.execute('SELECT * FROM entitlement')]==before
        assert c.execute('SELECT count(*) FROM employee').fetchone()[0]==401
        assert not c.execute('PRAGMA foreign_key_check').fetchall()
    initialize(p)
