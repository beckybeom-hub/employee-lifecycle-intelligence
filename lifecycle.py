from datetime import date, timedelta
from uuid import uuid4
import json
from database import connect, DB

# Internal checklist targets in calendar days; statutory deadlines are not inferred.
TEMPLATES={
'Onboarding': [('ON-008','Register payroll','Payroll',-3),('ON-009','IT equipment','IT',-3),('ON-010','Workplace access','GA',-1),('ON-011','Schedule first day','Hiring Manager',-1),('ON-012','Day-one instructions','TA',-1),('ON-013','Confirm arrival','TA',0),('ON-014','Activate employment','System',0),('ON-015','IT access','IT',0),('ON-016','Deliver equipment','HR Ops',0),('ON-017','HR orientation','HR Ops',0),('ON-018','Team introduction','Hiring Manager',0),('ON-019','Verify leave policy','HR Ops',0),('ON-020','Insurance registration (review deadline)','Payroll',7),('ON-031','Plan pension enrollment','Payroll',7),('ON-024','Training','Employee',30),('ON-025','First payroll','Payroll',30),('ON-026','Check-in','Hiring Manager',30),('ON-027','Final review','HRBP',30),('ON-028','Close case','HR Ops',30)],
'Offboarding':[('OFF-001','Confirm termination','HRBP',-7),('OFF-002','Collect documents','HRBP',-7),('OFF-007','Preliminary leave review','Payroll',-7),('OFF-008','Planned leave review','HRBP',-5),('OFF-009','Final payroll items and deadlines','Payroll',-5),('OFF-010','Retirement eligibility','Payroll',-5),('OFF-011','Retirement documents','HR Ops',-5),('OFF-012','Handover plan','Hiring Manager',-5),('OFF-013','IT deactivation preparation','IT',-5),('OFF-014','Exit interview','HRBP',0),('OFF-015','Handover','Hiring Manager',0),('OFF-016','Asset clearance','HRBP',0),('OFF-017','Deactivate access','IT',0),('OFF-018','Final attendance','HRBP',0),('OFF-019','Final leave calculation (engine pending)','Payroll',0),('OFF-041','Approve leave settlement','HRBP',0),('OFF-020','Apply separation','System',1),('OFF-021','Final payroll','Payroll',7),('OFF-022','Retirement benefits','Payroll',7),('OFF-023','Verify actual payment','Payroll',7),('OFF-024','Insurance loss (review deadline)','Payroll',7),('OFF-026','Tax certificate','Payroll',7),('OFF-028','Final review','HRBP',14),('OFF-029','Close case','HR Ops',14)],
'Employee Changes':[('EC-001','Confirm change','HRBP',-3),('EC-002','Review documents','HRBP',-3),('EC-003','Confirm approval','HRBP',-1),('EC-005','Downstream impact review','Payroll',0),('EC-008','Apply effective record','System',0),('EC-009','Validate change','HR Ops',1),('EC-010','Final review','HRBP',2),('EC-011','Close case','HR Ops',2)],
'Leave & Return':[('LV-001','Confirm leave request','HRBP',-3),('LV-002','Eligibility review','HRBP',-3),('LV-003','Collect documents','HRBP',-3),('LV-004','Verify documents','HRBP',-2),('LV-005','Confirm conditions','HRBP',-1),('LV-010','Payroll review','Payroll',-1),('LV-011','Insurance review','Payroll',-1),('LV-012','Annual leave impact review','Payroll',-1),('LV-013','Pension review','Payroll',-1),('LV-016','Activate leave','System',0),('LV-019','Confirm attendance treatment','Payroll',1),('LV-022','Confirm return reminder','HRBP',1),('LV-023','Final review','HRBP',2),('LV-024','Close leave-start case','HR Ops',2)],
'Return':[('RTW-001','Confirm return intention','HRBP',-7),('RTW-003','Confirm return date','HRBP',-1),('RTW-007','Payroll review','Payroll',-1),('RTW-008','Insurance review','Payroll',-1),('RTW-009','Leave reconciliation','Payroll',0),('RTW-010','Pension review','Payroll',0),('RTW-012','Confirm actual return','Hiring Manager',0),('RTW-013','Activate employment','System',0),('RTW-014','First payroll','Payroll',25),('RTW-015','Final review','HRBP',25),('RTW-016','Close case','HR Ops',25)]}
SYSTEM={'Onboarding':'ON-014','Offboarding':'OFF-020','Employee Changes':'EC-008','Leave & Return':'LV-016','Return':'RTW-013'}
FINAL={'Onboarding':('ON-027','ON-028'),'Offboarding':('OFF-028','OFF-029'),'Employee Changes':('EC-010','EC-011'),'Leave & Return':('LV-023','LV-024'),'Return':('RTW-015','RTW-016')}
BLOCKED={'OFF-019','OFF-041','OFF-021','OFF-023','RTW-009','LV-019'}
def uid(prefix): return prefix+'-'+uuid4().hex[:12]
def day(v): return date.fromisoformat(str(v))
def migrate(path=DB):
    with connect(path) as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS lc_case(case_id TEXT PRIMARY KEY, record_id TEXT NOT NULL REFERENCES employment(record_id), kind TEXT NOT NULL, effective_date TEXT NOT NULL, payload TEXT NOT NULL, status TEXT NOT NULL, approval TEXT NOT NULL, applied_at TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS lc_task(task_id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES lc_case(case_id), code TEXT NOT NULL, title TEXT NOT NULL, owner TEXT NOT NULL, due_date TEXT NOT NULL, status TEXT NOT NULL, completed_at TEXT, UNIQUE(case_id,code));
        CREATE TABLE IF NOT EXISTS lc_audit(audit_id INTEGER PRIMARY KEY, case_id TEXT, action TEXT NOT NULL, actor TEXT NOT NULL, detail TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS lc_employment_end(record_id TEXT PRIMARY KEY REFERENCES employment(record_id), last_employment_date TEXT NOT NULL, separation_date TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS lc_leave_end(leave_id TEXT PRIMARY KEY REFERENCES leave_history(leave_id), actual_end TEXT NOT NULL, reason TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS lc_history(history_id INTEGER PRIMARY KEY, case_id TEXT NOT NULL, record_id TEXT NOT NULL, field TEXT NOT NULL, old_value TEXT, new_value TEXT, effective_date TEXT NOT NULL, UNIQUE(case_id,field));''')
def audit(c,cid,action,actor,detail=''): c.execute('INSERT INTO lc_audit(case_id,action,actor,detail) VALUES(?,?,?,?)',(cid,action,actor,detail))
def make_case(c,rid,kind,effective,payload):
    day(effective); cid=uid('CASE'); anchor=day(payload.get('last_employment_date',effective))
    c.execute('INSERT INTO lc_case(case_id,record_id,kind,effective_date,payload,status,approval) VALUES(?,?,?,?,?,?,?)',(cid,rid,kind,effective,json.dumps(payload),'Open','Pending'))
    for code,title,owner,offset in TEMPLATES[kind]:
        c.execute('INSERT INTO lc_task(task_id,case_id,code,title,owner,due_date,status) VALUES(?,?,?,?,?,?,?)',(uid('TASK'),cid,code,title,owner,str(anchor+timedelta(days=offset)),'Blocked' if code in BLOCKED else 'Pending'))
    audit(c,cid,'Created','HRBP'); return cid

def new_hire(path, eid,name,entity,etype,hire,contract,dept,title,salary,plan):
    eid=eid.strip(); name=name.strip(); day(hire)
    if not eid or not name or not dept.strip() or not title.strip() or salary<=0: raise ValueError('Required employee fields missing')
    if entity not in ('KR01','KR02') or etype not in ('Permanent','Fixed-term') or plan not in ('DB','DC') or entity=='KR02' and plan!='DC': raise ValueError('Invalid employment settings')
    if etype=='Fixed-term' and (not contract or day(contract)<day(hire)): raise ValueError('Valid contract end required')
    with connect(path) as c:
        c.execute('BEGIN IMMEDIATE'); rid=uid('ER')
        c.execute('INSERT INTO employee VALUES(?,?,?,?,?,?)',(eid,name,'Pre-hire',dept,title,None))
        c.execute('INSERT INTO employment VALUES(?,?,?,?,?,?,?,?,?)',(rid,eid,entity,etype,hire,hire,contract if etype=='Fixed-term' else None,plan,salary))
        return make_case(c,rid,'Onboarding',hire,{})

def create_case(path,rid,kind,effective,payload):
    if kind not in ('Offboarding','Employee Changes','Leave & Return','Return'): raise ValueError('Unsupported case')
    day(effective)
    with connect(path) as c:
        c.execute('BEGIN IMMEDIATE')
        r=c.execute('SELECT h.*,e.status FROM employment h JOIN employee e ON e.employee_id=h.employee_id WHERE record_id=?',(rid,)).fetchone()
        if not r or r['status'] in ('Pre-hire','Terminated') or day(effective)<day(r['hire_date']): raise ValueError('Invalid employment context')
        if c.execute("SELECT 1 FROM lc_case WHERE record_id=? AND status='Open' AND applied_at IS NULL",(rid,)).fetchone(): raise ValueError('Resolve the existing unapplied case first')
        if kind=='Offboarding' and day(effective)!=day(payload['last_employment_date'])+timedelta(days=1): raise ValueError('Separation must follow last employment day')
        if kind=='Leave & Return' and (r['status']!='Active' or day(payload['planned_end'])<day(effective) or payload['leave_type'] not in ('MAT','PAR','SCK','FAM','PER','OIL','OTH')): raise ValueError('Invalid leave dates or status')
        if kind=='Return' and r['status']!='On Leave': raise ValueError('Employee is not on leave')
        if kind=='Employee Changes':
            field=payload['field']; val=payload['value']
            if field not in ('title','department','annual_salary','contract_end','employment_type'): raise ValueError('Unsupported change')
            if field=='annual_salary' and int(val)<=0: raise ValueError('Positive salary required')
            if field=='contract_end' and (r['employment_type']!='Fixed-term' or day(val)<day(r['contract_end'])): raise ValueError('Extension must preserve existing contract')
            if field=='employment_type' and (r['employment_type']!='Fixed-term' or val!='Permanent'): raise ValueError('Only fixed-term to permanent supported')
            if not str(val).strip(): raise ValueError('Value required')
        return make_case(c,rid,kind,effective,payload)

def approve(path,cid,role):
    if role!='HRBP': raise ValueError('HRBP role required (simulation)')
    with connect(path) as c:
        if c.execute("UPDATE lc_case SET approval='Approved' WHERE case_id=? AND status='Open' AND approval='Pending'",(cid,)).rowcount: audit(c,cid,'Approved',role)

def apply_due(path,today):
    day(today); applied=[]
    with connect(path) as c:
        c.execute('BEGIN IMMEDIATE')
        for x in list(c.execute("SELECT * FROM lc_case WHERE approval='Approved' AND status='Open' AND applied_at IS NULL AND effective_date<=? ORDER BY effective_date,case_id",(today,))):
            cid=x['case_id']; rid=x['record_id']; p=json.loads(x['payload']); kind=x['kind']; eff=x['effective_date']
            r=c.execute('SELECT h.*,e.status,e.title,e.department FROM employment h JOIN employee e ON e.employee_id=h.employee_id WHERE record_id=?',(rid,)).fetchone(); eid=r['employee_id']
            # No automatic retroactive master changes or conflict resolution in this build.
            if (kind=='Employee Changes' and eff<today) or (kind=='Onboarding' and r['status']!='Pre-hire') or (kind=='Leave & Return' and r['status']!='Active') or (kind=='Return' and r['status']!='On Leave') or (kind in ('Offboarding','Employee Changes') and r['status'] not in ('Active','On Leave')):
                c.execute("UPDATE lc_case SET status='Review Required' WHERE case_id=?",(cid,)); audit(c,cid,'Review required','System'); continue
            if kind=='Employee Changes':
                f=p['field']; v=p['value']; table='employee' if f in ('title','department') else 'employment'; key='employee_id' if table=='employee' else 'record_id'; ident=eid if table=='employee' else rid
                c.execute(f'UPDATE {table} SET {f}=? WHERE {key}=?',(v,ident)); c.execute('INSERT INTO lc_history(case_id,record_id,field,old_value,new_value,effective_date) VALUES(?,?,?,?,?,?)',(cid,rid,f,str(r[f]),str(v),eff))
                if f=='employment_type': c.execute('UPDATE employment SET contract_end=NULL WHERE record_id=?',(rid,))
            else:
                status={'Onboarding':'Active','Offboarding':'Terminated','Leave & Return':'On Leave','Return':'Active'}[kind]
                if kind=='Leave & Return': c.execute('INSERT INTO leave_history VALUES(?,?,?,?,?,?)',(uid('LV'),rid,p['leave_type'],eff,p['planned_end'],'In Progress'))
                if kind in ('Return','Offboarding') and r['status']=='On Leave':
                    leaves=list(c.execute("SELECT * FROM leave_history WHERE record_id=? AND status IN ('In Progress','On Leave','Active')",(rid,)))
                    if len(leaves)!=1:
                        c.execute("UPDATE lc_case SET status='Review Required' WHERE case_id=?",(cid,)); audit(c,cid,'Leave linkage review','System'); continue
                    end=p['last_employment_date'] if kind=='Offboarding' else str(day(eff)-timedelta(days=1))
                    if end<leaves[0]['start_date']: raise ValueError('Invalid actual leave end')
                    c.execute('INSERT INTO lc_leave_end VALUES(?,?,?)',(leaves[0]['leave_id'],end,kind)); c.execute("UPDATE leave_history SET status='Completed' WHERE leave_id=?",(leaves[0]['leave_id'],))
                if kind=='Offboarding': c.execute('INSERT INTO lc_employment_end VALUES(?,?,?)',(rid,p['last_employment_date'],eff))
                c.execute('UPDATE employee SET status=? WHERE employee_id=?',(status,eid))
            c.execute("UPDATE lc_case SET applied_at=CURRENT_TIMESTAMP WHERE case_id=?",(cid,)); c.execute("UPDATE lc_task SET status='Completed',completed_at=CURRENT_TIMESTAMP WHERE case_id=? AND code=?",(cid,SYSTEM[kind])); audit(c,cid,'Applied','System',eff); applied.append(cid)
    return applied

def complete_task(path,tid,role):
    with connect(path) as c:
        c.execute('BEGIN IMMEDIATE'); t=c.execute('SELECT t.*,x.kind,x.applied_at,x.approval,x.status AS case_status FROM lc_task t JOIN lc_case x USING(case_id) WHERE task_id=?',(tid,)).fetchone()
        if not t or t['owner']!=role or role=='System' or t['status']!='Pending' or t['case_status']!='Open': raise ValueError('Task unavailable to this role')
        final,close=FINAL[t['kind']]
        if t['code'] in (final,close):
            if not t['applied_at'] or t['approval']!='Approved': raise ValueError('Effective event and approval required')
            excluded=(final,close) if t['code']==final else (close,close)
            if c.execute("SELECT 1 FROM lc_task WHERE case_id=? AND code NOT IN (?,?) AND status!='Completed'",(t['case_id'],*excluded)).fetchone(): raise ValueError('Mandatory tasks outstanding')
        c.execute("UPDATE lc_task SET status='Completed',completed_at=CURRENT_TIMESTAMP WHERE task_id=?",(tid,)); audit(c,t['case_id'],'Task completed',role,t['code'])
        if t['code']==close: c.execute("UPDATE lc_case SET status='Completed' WHERE case_id=?",(t['case_id'],))
