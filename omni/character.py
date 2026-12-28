"""Deterministic, read-only character growth calculated from the player's records.

Ability points are not currency, verified competence, or the existing OMNI EXP.
No data migration, reward ledger, new cloud field, or extra AI request.
"""
from dataclasses import dataclass
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import sys
from PIL import Image
from . import life,life_story

STEP=30
RANKS=((0,"견습 탐험가"),(120,"별빛 여행자"),(450,"성운 탐구자"),(1200,"은하의 기록자"))
ASSET=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent.parent))/"assets"/"character_atlas.webp"

@dataclass(frozen=True)
class Spec:
    key:str
    title:str
    icon:str
    color:str
    rule:str
    target:str

SPECS=(
    Spec("vitality","체력","activity","#69C8A9","운동 시간 10분 또는 1km당 1P (하루 중 큰 값)","activity"),
    Spec("intellect","지성","library","#79AFFF","공부·독서 15분 1P · 지식 3P · 복습 1P","learn"),
    Spec("craft","기술","skills","#D8ABF4","업무·창작 30분당 1P","activity"),
    Spec("insight","통찰","philosophy","#F3B27A","생각 기록 2P · 철학 기록 4P","notes"),
    Spec("action","실행","journey","#F2D277","생활·기타 30분 1P · 미션 4P · 아이디어 구현 6P · 달성 목표 8P","growth"),
    Spec("consistency","성실","timeline","#83D4ED","활동 기록이 있는 날짜마다 3P (하루 한 번)","activity"),
)
BY_KEY={s.key:s for s in SPECS}
@dataclass(frozen=True)
class Ability:
    key:str
    points:int
    @property
    def level(self):return 1+self.points//STEP
    @property
    def progress(self):return self.points%STEP

@dataclass(frozen=True)
class State:
    abilities:tuple
    total:int
    rank:int
    @property
    def title(self):return RANKS[self.rank][1]
    @property
    def next_rank(self):return RANKS[self.rank+1] if self.rank+1<len(RANKS) else None
    @property
    def rank_percent(self):
        if not self.next_rank:return 100
        start=RANKS[self.rank][0]
        return 100*(self.total-start)/(self.next_rank[0]-start)

def calculate(store,today):
    life.day_string(today);summary=life.summary(store,today);story=life_story.load(store)
    exercise=defaultdict(lambda:[0,0]);totals=defaultdict(int)
    for r in summary["rows"]:
        totals[r["category"]]+=r["minutes"]
        if r["category"]=="운동":
            exercise[r["day"]][0]+=r["minutes"]
            # Distances are stored to two decimal places. Work entirely in
            # centi-km, convert minutes to the same equivalent units.
            exercise[r["day"]][1]+=round(r["km"]*100)
    # Sum daily maxima, then floor once: no bonus for splitting one session.
    vitality=sum(max(minutes*10,centikm) for minutes,centikm in exercise.values())//100
    k=store.rows("""SELECT COUNT(*) FROM knowledge k LEFT JOIN learned_dates ld ON k.id=ld.knowledge_id
        WHERE k.learned=1 AND k.deleted=0 AND COALESCE(ld.learned_day,k.day)<=?""",(today,))[0][0]
    reviews=store.rows("""SELECT COUNT(*) FROM review_letters r JOIN knowledge k ON r.knowledge_id=k.id
        WHERE r.result IS NOT NULL AND r.answered_day<=? AND k.deleted=0""",(today,))[0][0]
    notes=store.rows("SELECT COUNT(*) FROM notes WHERE deleted=0 AND substr(created,1,10)<=?",(today,))[0][0]
    growth={r["kind"]:r["n"] for r in store.rows("""SELECT kind,COUNT(*) AS n FROM growth WHERE day<=?
        AND ((kind='mission' AND progress=1) OR (kind='idea' AND progress=2)) GROUP BY kind""",(today,))}
    goals=sum(bool(r["completed"] and r["completed"]<=today) for r in story["goals"])
    philosophies=sum(r["day"]<=today for r in story["philosophies"])
    scores=(vitality,(totals["공부"]+totals["독서"])//15+3*k+reviews,
        (totals["업무"]+totals["창작"])//30,2*notes+4*philosophies,
        (totals["생활"]+totals["기타"])//30+4*growth.get("mission",0)+6*growth.get("idea",0)+8*goals,
        3*summary["days"])
    total=sum(scores)
    rank=max(i for i,(threshold,_) in enumerate(RANKS) if total>=threshold)
    return State(tuple(Ability(spec.key,p) for spec,p in zip(SPECS,scores)),total,rank)

def gains(before,after):
    if before is None:return ()
    prior={a.key:a.points for a in before.abilities}
    return tuple((BY_KEY[a.key].title,a.points-prior[a.key]) for a in after.abilities if a.points>prior[a.key])

@lru_cache(maxsize=8)
def portrait(rank,gender="male"):
    if not 0<=rank<len(RANKS):raise ValueError("캐릭터 단계 오류")
    if gender not in ("male","female"):raise ValueError("캐릭터 선택 오류")
    source=ASSET if gender=="male" else ASSET.with_name("character_female_atlas.webp")
    with Image.open(source) as im:
        w,h=im.size;x,y=rank%2,rank//2
        return im.crop((x*w//2+2,y*h//2+2,(x+1)*w//2-2,(y+1)*h//2-2)).convert("RGB")
