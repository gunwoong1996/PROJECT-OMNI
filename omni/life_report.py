"""Read-only calendar reports; never invent dates for undated legacy rewards."""
from dataclasses import dataclass
from datetime import date, timedelta
import calendar
from . import footprints, life

MODES=("month","year")
METRICS={"days":"기록일","learn":"학습한 지식","minutes":"활동 시간"}
@dataclass(frozen=True)
class Summary:
    days:int
    learn:int
    notes:int
    review:int
    activity:int
    minutes:int
    distance:float
    achievements:int
    streak:int
    virtual_days:int
    categories:tuple

@dataclass(frozen=True)
class Bucket:
    label:str
    start:date
    end:date
    days:int
    learn:int
    minutes:int
    future:bool=False

@dataclass(frozen=True)
class Report:
    start:date
    end:date
    full_end:date
    mode:str
    current:Summary
    previous:Summary|None
    previous_start:date|None
    previous_end:date|None
    buckets:tuple
    earliest:date

    @property
    def title(self):
        return f"{self.start.year}년 {self.start.month}월" if self.mode=="month" else f"{self.start.year}년"

def anchor(when,mode):
    if mode not in MODES:raise ValueError("결산 기간 오류")
    return when.replace(day=1,month=when.month if mode=="month" else 1)

def shift(when,mode,delta):
    first=anchor(when,mode)
    if mode=="month":return footprints.shift_month(first,delta)
    year=first.year+delta
    return first.replace(year=year) if 1<=year<=9999 else first

def period_end(first,mode):
    if mode=="year":return first.replace(month=12,day=31)
    return first.replace(day=calendar.monthrange(first.year,first.month)[1])

def time_text(minutes):
    h,m=divmod(minutes,60)
    return f"{h:,}시간 {m}분" if h and m else f"{h:,}시간" if h else f"{m:,}분"

def _summary(index,activities,start,end):
    days=[d for d,r in index.items() if start<=d<=end and footprints.totals(r)[0]]
    days.sort()
    longest=streak=0;last=None
    for day in days:
        streak=streak+1 if last and (day-last).days==1 else 1
        longest=max(longest,streak);last=day
    rows=[r for r in activities if start<=r[0]<=end]
    counts={c:[0,0] for c in life.CATEGORIES}
    for _,r in rows:
        counts[r["category"]][0]+=1;counts[r["category"]][1]+=r["minutes"]
    records=[r for d,r in index.items() if start<=d<=end]
    def total(k):return sum(r.get(k,0) for r in records)
    return Summary(len(days),total("learn"),total("notes"),total("review"),len(rows),sum(r["minutes"] for _,r in rows),
        round(sum(r["km"] for _,r in rows),2),total("achievement"),longest,
        sum(bool(footprints.totals(r)[1]) for r in records),
        tuple((c,*counts[c]) for c in life.CATEGORIES))

class Ledger:
    """One read-only snapshot, reusable across period and metric switches."""
    def __init__(self,store,today):
        self.today=date.fromisoformat(today)
        self.index=footprints.index(store,today)
        self.activities=tuple((date.fromisoformat(r["day"]),r) for r in life.load(store)["activities"] if r["day"]<=today)
        start=footprints.clock(store,today).start
        self.earliest=min([self.today]+list(self.index)+([start] if start and start<=self.today else []))

    def report(self,mode,when):
        first=anchor(when,mode)
        first=max(anchor(self.earliest,mode),min(first,anchor(self.today,mode)))
        full=period_end(first,mode);end=min(full,self.today)
        current=_summary(self.index,self.activities,first,end)
        past=shift(first,mode,-1);previous=prev_start=prev_end=None
        if past<first:
            prev_start=past
            # A live period is compared with the same number of elapsed calendar days,
            # clipped to the previous period. Completed periods compare in full.
            prev_end=period_end(past,mode)
            if end<full:prev_end=min(prev_end,past+timedelta(days=(end-first).days))
            if prev_end>=self.earliest:previous=_summary(self.index,self.activities,prev_start,prev_end)
        buckets=[]
        if mode=="year":
            ranges=[(f"{m}월",first.replace(month=m),period_end(first.replace(month=m),"month")) for m in range(1,13)]
        else:
            ranges=[(f"{d}–{min(d+6,full.day)}",first.replace(day=d),first.replace(day=min(d+6,full.day))) for d in range(1,full.day+1,7)]
        for label,a,b in ranges:
            future=a>end
            # Plot only the observed part of the current bucket; future bars remain blank.
            values=_summary(self.index,self.activities,a,min(b,end))
            buckets.append(Bucket(label,a,b,values.days,values.learn,values.minutes,future))
        return Report(first,end,full,mode,current,previous,prev_start,prev_end,tuple(buckets),self.earliest)

def exhibit(report):
    s=report.current
    return (f"{report.start.isoformat()} ~ {report.end.isoformat()} · 현재 남아 있는 기록 기준\n"
            f"기록일 {s.days:,}일 · 최장 연속 기록 {s.streak:,}일\n"
            f"학습한 지식 {s.learn:,}개 · 생각 기록 {s.notes:,}개 · 복습 {s.review:,}회\n"
            f"직접 기록한 활동 {s.activity:,}회 · {time_text(s.minutes)} · 운동 거리 {s.distance:,.2f}km\n"
            f"연대기·업적·완료 목표 {s.achievements:,}개 · 자기 기록 및 게임 기록")
