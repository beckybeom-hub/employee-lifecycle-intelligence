"""Build 04: read-only lot ledger and hypothetical compensation, not payroll approval."""
from datetime import date,timedelta
from decimal import Decimal, ROUND_HALF_UP
from annual_leave import shift, GO_LIVE
D=Decimal
CUTOFF=GO_LIVE-timedelta(days=1)

def quantity(value):
    v=D(str(value))
    if not v.is_finite() or v<0: raise ValueError('Quantity must be finite and nonnegative')
    return v

def lots(c,eid,as_of):
    if as_of<CUTOFF: raise ValueError('Dates before source cutoff are unsupported')
    result=[]
    for r in c.execute('SELECT g.* FROM entitlement g JOIN employment h USING(record_id) WHERE h.employee_id=? ORDER BY g.expiration,g.accrual_date,g.entitlement_id',(eid,)):
        if not r['accrual_date'] or not r['expiration']: raise ValueError('Missing lot dates')
        if date.fromisoformat(r['accrual_date'])>as_of: continue
        used=sum((D(u[0]) for u in c.execute('SELECT quantity FROM usage WHERE entitlement_id=? AND effective_date<=?',(r['entitlement_id'],as_of.isoformat()))),D(0))
        gross=quantity(r['quantity']); remaining=gross-used
        if remaining<0: raise ValueError('Usage exceeds lot entitlement')
        result.append(dict(lot=r['entitlement_id'],record_id=r['record_id'],kind=r['kind'],accrual_date=r['accrual_date'],expiration=r['expiration'],gross=gross,used=used,remaining=remaining,status='Expired / review' if date.fromisoformat(r['expiration'])<as_of else 'Unexpired / review'))
    return result

def scenario(rows,as_of,requested=0,carry_ids=()):
    """Explicit hypothetical one-generation carryover; no automatic eligibility."""
    requested=quantity(requested); selected=set(carry_ids); known={r['lot'] for r in rows}
    if not selected<=known: raise ValueError('Unknown carryover lot')
    out=[]
    for original in rows:
        r=dict(original); expiry=date.fromisoformat(r['expiration']); r['carryover']=False
        if r['lot'] in selected:
            if r['remaining']<=0 or expiry!=CUTOFF: raise ValueError('Only positive cutoff lots may be modeled for carryover')
            expiry=shift(expiry,12); r['carryover']=True
        r['scenario_expiration']=expiry.isoformat(); r['available']=r['remaining'] if expiry>=as_of else D(0); r['allocated']=D(0); out.append(r)
    out.sort(key=lambda r:(r['scenario_expiration'],r['accrual_date'],r['lot']))
    unmet=requested
    for r in out:
        r['allocated']=min(unmet,r['available']); unmet-=r['allocated']; r['after_usage']=r['available']-r['allocated']
    return out,unmet

def compensation(days,hourly_rate,hours_per_day):
    days,rate,hours=map(quantity,(days,hourly_rate,hours_per_day))
    if not 0<hours<=24: raise ValueError('Daily hours must be between 0 and 24')
    return (days*rate*hours).quantize(D('1'),rounding=ROUND_HALF_UP)
