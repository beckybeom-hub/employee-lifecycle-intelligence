from pathlib import Path
import sqlite3, json
from decimal import Decimal
from collections import defaultdict
ROOT=Path(__file__).resolve().parent
DB=ROOT/'data'/'employee_lifecycle.db'
SEED=ROOT/'data'/'seed.json'
def connect(path=DB):
    c=sqlite3.connect(path); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c

def initialize(path=DB):
    with connect(path) as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS employee(employee_id TEXT PRIMARY KEY,name TEXT NOT NULL,status TEXT NOT NULL,department TEXT,title TEXT,manager_id TEXT);
        CREATE TABLE IF NOT EXISTS employment(record_id TEXT PRIMARY KEY,employee_id TEXT NOT NULL REFERENCES employee(employee_id),entity TEXT NOT NULL CHECK(entity IN ('KR01','KR02')),employment_type TEXT NOT NULL,hire_date TEXT,csd TEXT,contract_end TEXT,pension_plan TEXT,annual_salary INTEGER);
        CREATE TABLE IF NOT EXISTS entitlement(entitlement_id TEXT PRIMARY KEY,record_id TEXT NOT NULL REFERENCES employment(record_id),kind TEXT,accrual_date TEXT,expiration TEXT,quantity TEXT);
        CREATE TABLE IF NOT EXISTS usage(usage_id TEXT PRIMARY KEY,entitlement_id TEXT NOT NULL REFERENCES entitlement(entitlement_id),effective_date TEXT,quantity TEXT);
        CREATE TABLE IF NOT EXISTS source_balance(employee_id TEXT PRIMARY KEY REFERENCES employee(employee_id),quantity TEXT,coverage TEXT);
        CREATE TABLE IF NOT EXISTS leave_history(leave_id TEXT PRIMARY KEY,record_id TEXT REFERENCES employment(record_id),leave_type TEXT,start_date TEXT,planned_end TEXT,status TEXT);
        CREATE TABLE IF NOT EXISTS seed_import(seed_id TEXT PRIMARY KEY);
        ''')
        c.execute('BEGIN IMMEDIATE')
        if c.execute("SELECT 1 FROM seed_import WHERE seed_id='starter-0.1'").fetchone(): return
        data=json.loads(SEED.read_text())
        def rows(n):
            values=data[n]; return [dict(zip(values[0],row)) for row in values[1:]]
        salaries={r['employment_record_id']:r['effective_value'] for r in rows('03_Effective_History')}
        c.executemany('INSERT INTO employee VALUES(?,?,?,?,?,?)',[(r['employee_id'],r['employee_name'],r['employee_status'],r['department'],r['job_title'],r['manager_employee_id']) for r in rows('01_Employee_Master')])
        c.executemany('INSERT INTO employment VALUES(?,?,?,?,?,?,?,?,?)',[(r['employment_record_id'],r['employee_id'],r['legal_entity_id'],r['employment_type'],r['entity_hire_date'],r['continuous_service_date'],r['contract_end_date'],r['pension_plan'],salaries[r['employment_record_id']]) for r in rows('02_Employment_History')])
        c.executemany('INSERT INTO entitlement VALUES(?,?,?,?,?,?)',[(r['entitlement_id'],r['employment_record_id'],r['entitlement_type'],r['original_accrual_date'],r['current_expiration_date'],r['gross_entitlement_days']) for r in rows('06_Entitlement')])
        c.executemany('INSERT INTO usage VALUES(?,?,?,?)',[(r['source_usage_id'],r['entitlement_id'],r['usage_date'],r['usage_days']) for r in rows('07_Usage')])
        c.executemany('INSERT INTO source_balance VALUES(?,?,?)',[(r['employee_id'],r['source_available_balance_days'],r['history_coverage_status']) for r in rows('14_Opening_Balance')])
        c.executemany('INSERT INTO leave_history VALUES(?,?,?,?,?,?)',[(r['leave_record_id'],r['employment_record_id'],r['leave_type'],r['leave_start_date'],r['planned_end_date'],r['leave_status']) for r in rows('04_Leave_History')])
        assert c.execute('SELECT count(*) FROM employee').fetchone()[0]==400
        for r in c.execute('SELECT employee_id,quantity FROM source_balance'):
            assert balance(c,r['employee_id'])['remaining']==Decimal(r['quantity'])
        c.execute("INSERT INTO seed_import VALUES('starter-0.1')")

def balance(c,eid):
    grants=list(c.execute('SELECT g.* FROM entitlement g JOIN employment h ON h.record_id=g.record_id WHERE h.employee_id=?',(eid,)))
    uses=list(c.execute('SELECT u.* FROM usage u JOIN entitlement g ON g.entitlement_id=u.entitlement_id JOIN employment h ON h.record_id=g.record_id WHERE h.employee_id=?',(eid,)))
    gross=sum((Decimal(r['quantity']) for r in grants),Decimal(0)); used=sum((Decimal(r['quantity']) for r in uses),Decimal(0))
    return {'gross':gross,'used':used,'remaining':gross-used,'grants':grants,'uses':uses}
if __name__=='__main__':
    initialize(); print('Ready: 400 fictional employees; 2026-12-31 closing balances reconciled.')
