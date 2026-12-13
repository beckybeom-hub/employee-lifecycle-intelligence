from demo_session import DemoSession
from database import connect
from lifecycle import new_hire
from pathlib import Path

def test_session_isolation():
    a, b = DemoSession(), DemoSession()
    try:
        assert a.path != b.path
        new_hire(a.path,'DEMO-TEST','Fictional Test','KR01','Permanent','2027-01-01','2027-12-31','HR','Analyst',60000000,'DC')
        with connect(a.path) as c:
            assert c.execute('SELECT count(*) FROM employee').fetchone()[0] == 401
        with connect(b.path) as c:
            assert c.execute('SELECT count(*) FROM employee').fetchone()[0] == 400
            assert c.execute('SELECT count(*) FROM lc_case').fetchone()[0] == 0
    finally:
        a.close(); b.close()
    assert not a.path.exists() and not b.path.exists()

def test_fresh_session_after_reset():
    a = DemoSession()
    try:
        with connect(a.path) as c:
            c.execute("UPDATE employee SET name='Edited' WHERE employee_id='EMP-0001'")
    finally:
        a.close()
    b = DemoSession()
    try:
        with connect(b.path) as c:
            assert c.execute("SELECT name FROM employee WHERE employee_id='EMP-0001'").fetchone()[0] != 'Edited'
    finally:
        b.close()
