from decimal import Decimal as D
import pytest
from advanced_leave import settlement,advance_request,attendance

def test_favorable():
    assert settlement('KR01',20,23,19)['unused']==4
    assert settlement('KR01',25,23,19)['unused']==6

def test_anniversary():
    assert settlement('KR02',25,23,24)['excess']==1

def test_advance():
    assert advance_request(8,2,7)==dict(regular=2,advance=3,unmet=3,outstanding=10)

def test_attendance_threshold():
    assert attendance(100,70,10,0,15)['days']==15
    assert attendance(100,79,0,0,15)['days'] is None
    assert attendance(100,79,0,0,15,5)['days']==5

def test_excluded():
    assert attendance(100,80,0,20,15)['days'] is None
    assert attendance(100,0,0,100,15)['rate'] is None

def test_invalid_advanced():
    with pytest.raises(ValueError): attendance(100,90,20,0,15)
    with pytest.raises(ValueError): settlement('KR01',20,20,1,2)
    with pytest.raises(ValueError): advance_request(-1,0,0)
    with pytest.raises(ValueError): attendance(100,1,0,0,15,13)
