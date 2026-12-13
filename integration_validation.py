"""Build 06: read-only reconciliation and explicit readiness gates."""
from decimal import Decimal
from database import balance

def validate(c):
    checks=[]
    def add(name, ok, detail):
        checks.append({'Check':name,'Status':'PASS' if ok else 'FAIL','Detail':str(detail)})
    integrity=c.execute('PRAGMA integrity_check').fetchall()
    add('SQLite integrity',len(integrity)==1 and integrity[0][0]=='ok', '; '.join(r[0] for r in integrity))
    fk=c.execute('PRAGMA foreign_key_check').fetchall()
    add('Foreign keys',not fk,f'{len(fk)} violations')
    rows=list(c.execute('SELECT * FROM source_balance'))
    mismatches=[r['employee_id'] for r in rows if balance(c,r['employee_id'])['remaining']!=Decimal(r['quantity'])]
    add('Historical closing balance',bool(rows) and not mismatches,f'{len(rows)-len(mismatches)}/{len(rows)} matched')
    coverage=sum(r['coverage']=='PARTIAL' for r in rows)
    checks.append({'Check':'Historical coverage','Status':'REVIEW','Detail':f'{coverage}/{len(rows)} flagged PARTIAL; source coverage is not certified'})
    checks.append({'Check':'Production readiness','Status':'REVIEW','Detail':'Specification traceability, legal exceptions, posting and settlement integration remain open'})
    return checks
