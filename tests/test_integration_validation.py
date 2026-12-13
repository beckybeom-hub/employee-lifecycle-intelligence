from database import initialize,connect
from lifecycle import migrate
from integration_validation import validate
from leave_ledger import lots,scenario,CUTOFF
from decimal import Decimal

def test_validation_preserves_data(tmp_path):
    p=tmp_path/'integration.db'; initialize(p); migrate(p)
    with connect(p) as c:
        before=list(c.iterdump()); report=validate(c)
        assert [r['Status'] for r in report]==['PASS','PASS','PASS','REVIEW','REVIEW']
        assert before==list(c.iterdump())

def test_all_seed_ledger_reconciliation(tmp_path):
    p=tmp_path/'integration.db'; initialize(p)
    with connect(p) as c:
        for r in c.execute('SELECT * FROM source_balance'):
            rows=lots(c,r['employee_id'],CUTOFF)
            assert sum((x['remaining'] for x in rows),Decimal(0))==Decimal(r['quantity'])
            modeled,unmet=scenario(rows,CUTOFF)
            assert unmet==0
            assert sum(x['allocated'] for x in modeled)==0

def test_detect_mismatch(tmp_path):
    p=tmp_path/'integration.db'; initialize(p)
    with connect(p) as c:
        c.execute("UPDATE source_balance SET quantity='999' WHERE employee_id=(SELECT min(employee_id) FROM source_balance)")
        assert validate(c)[2]['Status']=='FAIL'
