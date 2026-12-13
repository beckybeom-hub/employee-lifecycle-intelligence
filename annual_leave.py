from datetime import date, timedelta
from calendar import monthrange
from decimal import Decimal, ROUND_CEILING

GO_LIVE=date(2027,1,1)

def shift(d, months):
    y,m=divmod(d.year*12+d.month-1+months,12)
    return date(y,m+1,min(d.day,monthrange(y,m+1)[1]))

def annual(years):
    return Decimal(min(25,15+max(0,(years-1)//2)))

def schedule(csd, end, basis, attendance=None, monthly=None, start=GO_LIVE):
    """Scenario only. Attendance keyed by assessment end; monthly keyed by grant date."""
    if basis not in ('FISCAL','ANNIVERSARY') or end<start: raise ValueError('Invalid basis or horizon')
    attendance=attendance or {}; monthly=monthly or {}; rows=[]
    def add(d,kind,qty,reason,status):
        if start<=d<=end: rows.append(dict(date=d.isoformat(),kind=kind,days=qty,reason=reason,status=status))
    for n in range(1,12):
        d=shift(csd,n); ok=monthly.get(d)
        add(d,'M01',Decimal(int(ok)) if ok is not None else None,'Completed service month '+str(n),'Scenario' if ok is not None else 'Review required')
    if basis=='ANNIVERSARY':
        for n in range(1,end.year-csd.year+2):
            d=shift(csd,12*n); rate=attendance.get(d)
            add(d,'A01',annual(n) if rate is not None and rate>=Decimal('.80') else None,f'{n} completed years; base 15 plus seniority, cap 25','Scenario' if rate is not None and rate>=Decimal('.80') else 'Review required')
    else:
        for y in range(csd.year+1,end.year+1):
            d=date(y,1,1); prev=date(y-1,1,1); rate=attendance.get(d)
            years=y-csd.year-1
            if csd>prev:
                raw=Decimal(15)*(d-csd).days/Decimal((d-prev).days)
                qty=(raw*2).to_integral_value(rounding=ROUND_CEILING)/2
                reason=f'15 × {(d-csd).days}/{(d-prev).days}; provisional ceiling to 0.5'
            else:
                qty=annual(max(1,years)); reason=f'Fiscal opening; {years} calendar years since hire year'
            add(d,'F02',qty if rate is not None and rate>=Decimal('.80') else None,reason,'Scenario' if rate is not None and rate>=Decimal('.80') else 'Review required')
    return sorted(rows,key=lambda r:(r['date'],r['kind']))

def mark_history(c,record_id,rows):
    existing={(r[0],r[1]) for r in c.execute('SELECT accrual_date,kind FROM entitlement WHERE record_id=?',(record_id,))}
    dates={d for d,k in existing}
    return [dict(r,status='Historical duplicate — excluded',days=None) if (r['date'],r['kind']) in existing else dict(r,status='Historical overlap — review',days=None) if r['date'] in dates else r for r in rows]
