"""Offline approximate apparent sunrise/sunset at the fixed Seoul reference.

Uses fractional-year solar declination/equation-of-time approximation, with
standard apparent horizon (-0.833 degrees). No location lookup or API.
"""
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from math import acos, cos, sin, radians, degrees, pi
from calendar import isleap

KST = timezone(timedelta(hours=9), "KST")
LATITUDE, LONGITUDE = 37.5665, 126.9780

@lru_cache(maxsize=64)
def times(day):
    """Return minute-rounded approximate local sunrise and sunset."""
    gamma=2*pi/(366 if isleap(day.year) else 365)*(day.timetuple().tm_yday-1)
    eq=229.18*(.000075+.001868*cos(gamma)-.032077*sin(gamma)-.014615*cos(2*gamma)-.040849*sin(2*gamma))
    dec=.006918-.399912*cos(gamma)+.070257*sin(gamma)-.006758*cos(2*gamma)+.000907*sin(2*gamma)-.002697*cos(3*gamma)+.00148*sin(3*gamma)
    lat=radians(LATITUDE)
    angle=degrees(acos((cos(radians(90.833))-sin(lat)*sin(dec))/(cos(lat)*cos(dec))))
    noon=720-4*LONGITUDE-eq+9*60
    midnight=datetime.combine(day,datetime.min.time(),KST)
    return midnight+timedelta(minutes=round(noon-angle*4)),midnight+timedelta(minutes=round(noon+angle*4))

def phase(stamp):
    if stamp.tzinfo is None:raise ValueError("시간대가 포함된 날짜 필요")
    t=stamp.astimezone(KST);rise,setting=times(t.date())
    if t<rise or t>=setting:return "밤"
    if t<rise+timedelta(hours=2):return "아침"
    if t>=setting-timedelta(hours=1):return "저녁"
    return "낮"

def illumination(stamp):
    """Continuous ambient daylight over a twilight interval around rise/set."""
    if stamp.tzinfo is None:raise ValueError("시간대가 포함된 날짜 필요")
    t=stamp.astimezone(KST);rise,setting=times(t.date())
    def smooth(x):
        x=max(0.,min(1.,x))
        return x*x*(3-2*x)
    return smooth((t-rise).total_seconds()/3600+.5)*smooth((setting-t).total_seconds()/3600+.5)
