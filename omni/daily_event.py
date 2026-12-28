"""One deterministic narrative event per Korean calendar date.

Rewards are fictional, collectible story souvenirs and non-spendable starlight
shards; never modify the player's established EXP or real-world records.
"""
import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import sys
from PIL import Image
from . import life

KEY="daily_events_v1"
ASSET=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent.parent))/"assets"/"event_atlas.webp"
RARITIES={"common":("일상","#80bfa6",1),"rare":("희귀","#8ab8ec",2),"legendary":("전설","#e9c582",4)}

@dataclass(frozen=True)
class Choice:
    label:str
    metric:str
    amount:int
    target:str
    unit:str

@dataclass(frozen=True)
class Event:
    key:str
    title:str
    rarity:str
    story:str
    souvenir:str
    choices:tuple
    cell:tuple

EVENTS=(
    Event("letter","서재에 놓인 편지","common","창가에 이름 없는 편지가 놓여 있습니다. 작은 발견 하나 또는 오늘의 생각 한 줄을 답장으로 남겨 달라고 합니다.","봉인된 편지",(
        Choice("지식 1개 학습","learn",1,"learn","개"),Choice("생각 기록 1개","note",1,"notes","개")),(0,0)),
    Event("visitor","도서관의 작은 손님","common","대도서관의 파란 새가 책 사이에 반짝이는 깃털을 남겼습니다. 새로운 것을 배우거나 책을 읽으면 다시 찾아온다고 합니다.","푸른 깃털",(
        Choice("공부·독서 15분 기록","study",15,"activity","분"),Choice("지식 1개 학습","learn",1,"learn","개")),(1,0)),
    Event("trail","숲길의 발자국","common","마을 숲길에 작은 발자국이 이어집니다. 오늘 움직인 흔적이나 생활의 작은 실천을 기록해 그 길을 따라가 보세요.","숲길의 나뭇잎",(
        Choice("운동 기록 1개","exercise",1,"activity","개"),Choice("생활·기타 활동 15분","life",15,"activity","분")),(2,0)),
    Event("hourglass","멈춘 모래시계","rare","천문대의 모래가 멈췄습니다. 오늘 집중해서 보낸 시간을 기록하면 모래가 다시 흐르기 시작할 것 같습니다.","시간의 모래알",(
        Choice("업무·창작 30분 기록","work",30,"activity","분"),Choice("공부·독서 30분 기록","study",30,"activity","분")),(0,1)),
    Event("meteor","별똥별의 조각","rare","밤하늘에서 작은 별빛이 떨어졌습니다. 두 번의 발견 또는 오늘을 위해 보낸 시간을 빛에 담아 보세요.","유성의 파편",(
        Choice("지식 2개 학습","learn",2,"learn","개"),Choice("활동 총 30분 기록","minutes",30,"activity","분")),(1,1)),
    Event("compass","잊힌 천문 나침반","legendary","오래된 지도 위 나침반이 희미하게 빛납니다. 스스로 정한 일을 꾸준히 해낸 흔적을 모으면 새로운 방향을 가리킵니다.","천문 나침반",(
        Choice("활동 총 60분 기록","minutes",60,"activity","분"),Choice("지식 3개 학습","learn",3,"learn","개")),(2,1)),
)
BY_KEY={e.key:e for e in EVENTS}

def for_day(day):
    # Stable across processes/accounts/devices. No reroll by reopening the app.
    life.day_string(day)
    h=hashlib.sha256(("OMNI-daily-event-v1:"+day).encode()).digest()
    roll=int.from_bytes(h[:4],"big")%100
    tier="common" if roll<60 else "rare" if roll<90 else "legendary"
    options=[e for e in EVENTS if e.rarity==tier]
    return options[int.from_bytes(h[4:8],"big")%len(options)]

def decode(raw):
    if not raw:return {}
    data=json.loads(raw)
    if not isinstance(data,dict):raise ValueError("사건 기록 형식 오류")
    for day,r in data.items():
        e=for_day(day)
        if not isinstance(r,dict) or set(r)!={"event","choice","claimed"} or r["event"]!=e.key or type(r["choice"]) is not int or not 0<=r["choice"]<len(e.choices) or type(r["claimed"]) is not bool:
            raise ValueError("사건 기록 형식 오류")
    return data

def load(store):return decode(store.get(KEY))

def save(store,data):
    raw=json.dumps(data,ensure_ascii=False,sort_keys=True,separators=(",",":"))
    decode(raw);store.set(KEY,raw)

def progress(store,day,choice):
    if choice.metric=="learn":
        return store.rows("""SELECT COUNT(*) FROM learned_dates ld JOIN knowledge k ON k.id=ld.knowledge_id
            WHERE ld.learned_day=? AND k.learned=1 AND k.deleted=0""",(day,))[0][0]
    if choice.metric=="note":
        return store.rows("SELECT COUNT(*) FROM notes WHERE substr(created,1,10)=? AND deleted=0",(day,))[0][0]
    rows=[r for r in life.load(store)["activities"] if r["day"]==day]
    if choice.metric=="exercise":return sum(r["category"]=="운동" for r in rows)
    categories={"study":("공부","독서"),"work":("업무","창작"),"life":("생활","기타"),"minutes":life.CATEGORIES}
    return sum(r["minutes"] for r in rows if r["category"] in categories[choice.metric])

def state(store,day):
    e=for_day(day);r=load(store).get(day)
    if not r:return e,None,0,"새로운 사건"
    p=progress(store,day,e.choices[r["choice"]])
    return e,r,p,"보상 수령 완료" if r["claimed"] else "보상 수령 가능" if p>=e.choices[r["choice"]].amount else "진행 중"

def choose(store,day,choice,today):
    if day!=today:raise ValueError("오늘의 사건만 참여할 수 있습니다.")
    e=for_day(day)
    if type(choice) is not int or not 0<=choice<len(e.choices):raise ValueError("선택지 오류")
    data=load(store)
    if data.get(day,{}).get("claimed"):return False
    data[day]={"event":e.key,"choice":choice,"claimed":False}
    save(store,data);return True

def claim(store,day,today):
    if day!=today:raise ValueError("오늘의 사건만 보상을 수령할 수 있습니다.")
    e=for_day(day);data=load(store);r=data.get(day)
    if not r or r["claimed"]:return False
    choice=e.choices[r["choice"]]
    if progress(store,day,choice)<choice.amount:return False
    r["claimed"]=True;save(store,data);return True

def collection(data):
    counts={e.key:0 for e in EVENTS};shards=0
    for r in data.values():
        if r["claimed"]:
            e=BY_KEY[r["event"]];counts[e.key]+=1;shards+=RARITIES[e.rarity][2]
    return counts,shards

@lru_cache(maxsize=6)
def illustration(key):
    e=BY_KEY[key]
    with Image.open(ASSET) as im:
        w,h=im.size;x,y=e.cell
        return im.crop((round(x*w/3)+2,round(y*h/2)+2,round((x+1)*w/3)-2,round((y+1)*h/2)-2)).convert("RGB")
