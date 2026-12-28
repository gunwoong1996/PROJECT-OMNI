"""Read-only life clock and date-indexed activity; no extra claims or rewards."""
import calendar
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from . import life, life_story, daily_event, companion, discoveries

MILESTONES=(1,7,30,50,100,200,365,500,730,1000,1460,1825)
REAL=("learn","notes","review","activity","achievement")
VIRTUAL=("event","companion","discovery")
LABELS={"learn":"지식 학습","notes":"생각 기록","review":"복습","activity":"현실 활동",
        "achievement":"연대기·업적·목표","event":"오늘의 사건","companion":"동행 교감","discovery":"마을 발견"}

def parse(value):
    try:
        d=date.fromisoformat(value)
        return d if d.isoformat()==value else None
    except (ValueError,TypeError):return None

@dataclass(frozen=True)
class LifeClock:
    start:date|None
    today:date
    @property
    def day(self):return (self.today-self.start).days+1 if self.start and self.start<=self.today else None
    @property
    def label(self):return f"제2의 인생 {self.day:,}일차" if self.day is not None else "제2의 인생 · 시작일 미확인"
    def at(self,when):
        return (when-self.start).days+1 if self.start and self.start<=when else None
    @property
    def next_milestone(self):
        if self.day is None:return None
        target=next((n for n in MILESTONES if n>self.day),None)
        return target if target else (self.day//365+1)*365
    @property
    def reached(self):return tuple(n for n in MILESTONES if self.day is not None and n<=self.day)

def clock(store,today):
    stamp=parse(today)
    if stamp is None:raise ValueError("오늘 날짜 형식 오류")
    start=parse(store.get("start_day"))
    # Old or incomplete snapshots can lack the setting. Use the earliest valid
    # calendar entry for display only; never silently rewrite account history.
    if start is None:
        start=next((d for row in store.rows("SELECT day FROM days ORDER BY day") if (d:=parse(row[0])) is not None),None)
    return LifeClock(start,stamp)

def index(store,today):
    """Group dated facts only. Gift/mission claim times were not stored."""
    upper=parse(today)
    if upper is None:raise ValueError("오늘 날짜 형식 오류")
    rows=defaultdict(lambda:defaultdict(int))
    def add(day,kind,n=1):
        d=parse(day)
        if d and d<=upper:rows[d][kind]+=n
    queries=(
        ("learn","SELECT ld.learned_day,COUNT(*) FROM learned_dates ld JOIN knowledge k ON k.id=ld.knowledge_id WHERE k.learned=1 AND k.deleted=0 GROUP BY ld.learned_day"),
        ("notes","SELECT substr(created,1,10),COUNT(*) FROM notes WHERE deleted=0 GROUP BY substr(created,1,10)"),
        ("review","SELECT answered_day,COUNT(*) FROM review_letters WHERE answered_day IS NOT NULL GROUP BY answered_day"),
    )
    for key,sql in queries:
        for day,n in store.rows(sql):add(day,key,n)
    for row in life.load(store)["activities"]:add(row["day"],"activity");add(row["day"],"minutes",row["minutes"])
    for row in life_story.timeline(store):add(row["day"],"achievement")
    for day,entry in daily_event.load(store).items():
        if entry["claimed"]:add(day,"event")
    for day in companion.load(store)["days"]:add(day,"companion")
    for day in discoveries.load(store)["days"]:add(day,"discovery")
    return {d:dict(v) for d,v in rows.items()}

def totals(record):
    return sum(record.get(k,0) for k in REAL),sum(record.get(k,0) for k in VIRTUAL)

def month_days(month):
    first=month.replace(day=1)
    # Calendar uses Monday first, 42 stable tiles, no overflow at year boundaries.
    cells=tuple(day for week in calendar.Calendar(0).monthdayscalendar(first.year,first.month) for day in week)
    return cells+(0,)*(42-len(cells))

def shift_month(month,delta):
    n=(month.year-1)*12+month.month-1+delta
    if not 0<=n<9999*12:return month.replace(day=1)
    y,m=divmod(n,12)
    return date(y+1,m+1,1)
