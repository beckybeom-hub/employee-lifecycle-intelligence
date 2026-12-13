"""Build 05: manually verified inputs, read-only estimates; no legal clearance."""
from decimal import Decimal as D
from leave_ledger import quantity, compensation

def settlement(entity, fiscal, anniversary, used, advance_used=0):
    if entity not in ('KR01','KR02'): raise ValueError('Unknown entity')
    f,a,u,adv=map(quantity,(fiscal,anniversary,used,advance_used))
    if adv>u: raise ValueError('Advance usage must be included in total usage')
    selected=max(f,a) if entity=='KR01' else a
    return dict(selected=selected, favorable_adjustment=selected-f if entity=='KR01' else D(0), unused=max(D(0),selected-u), excess=max(D(0),u-selected), advance_used=adv)

def advance_request(request, available, outstanding, limit=10):
    r,a,o,l=map(quantity,(request,available,outstanding,limit))
    regular=min(r,a); room=max(D(0),l-o); advance=min(r-regular,room)
    return dict(regular=regular,advance=advance,unmet=r-regular-advance,outstanding=o+advance)

def attendance(scheduled, worked, deemed, excluded, base, monthly_eligible=None):
    s,w,d,e,b=map(quantity,(scheduled,worked,deemed,excluded,base))
    if w+d+e>s: raise ValueError('Attendance categories overlap or exceed scheduled days')
    denominator=s-e
    if not denominator: return dict(rate=None,days=None,status='Review: zero assessment denominator')
    rate=(w+d)/denominator
    if e: return dict(rate=rate,days=None,status='Review: excluded-period entitlement adjustment not established')
    if rate>=D('.80'): return dict(rate=rate,days=b,status='Scenario')
    if monthly_eligible is None: return dict(rate=rate,days=None,status='Review: verified full-attendance months required')
    m=quantity(monthly_eligible)
    if m>12 or m!=m.to_integral_value(): raise ValueError('Eligible months must be an integer from 0 to 12')
    return dict(rate=rate,days=m,status='Scenario: manually verified monthly entitlement')
