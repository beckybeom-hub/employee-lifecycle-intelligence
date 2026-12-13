from database import initialize,connect,balance
from decimal import Decimal

def test_seed(tmp_path):
    db=tmp_path/'test.db'; initialize(db); initialize(db)
    with connect(db) as c:
        assert c.execute('SELECT count(*) FROM employee').fetchone()[0]==400
        assert [tuple(r) for r in c.execute('SELECT entity,employment_type,count(*) FROM employment GROUP BY entity,employment_type')]==[('KR01','Fixed-term',30),('KR01','Permanent',170),('KR02','Fixed-term',20),('KR02','Permanent',180)]
        assert c.execute('SELECT count(*) FROM entitlement').fetchone()[0]==800
        assert c.execute('SELECT count(*) FROM usage').fetchone()[0]==739
        assert not c.execute('PRAGMA foreign_key_check').fetchall()
        for row in c.execute('SELECT * FROM source_balance'):
            assert balance(c,row['employee_id'])['remaining']==Decimal(row['quantity'])
