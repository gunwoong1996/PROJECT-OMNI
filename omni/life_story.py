"""Private timeline, personal philosophy revision history, and goal journal."""
import json
from uuid import uuid4
from . import life, life_expansion

KEY="life_story_v1"
MAX_BYTES=2*1024*1024
EVENT_CATEGORIES=("학업","직업","성장","여행","관계","생활","성취","기타")
PHILOSOPHY_CATEGORIES=("가치관","관계","일","성장","행복","인생관","기타")
GOAL_CATEGORIES=("건강","학습","직업","창작","관계","여행","생활","기타")
HORIZONS=("단기","중기","장기","버킷리스트")
KINDS=("events","philosophies","goals")

def text(v,n,required=False):return life.clean_text(v,n,required)
def day(v):return life.day_string(v)
def category(v,allowed):
    if v not in allowed:raise ValueError("분야를 선택해 주세요.")
    return v

def validate(kind,r):
    fields={"events":{"id","day","category","title","body"},
            "philosophies":{"id","day","category","title","body","history"},
            "goals":{"id","created","due","completed","category","horizon","title","body","progress"}}[kind]
    if not isinstance(r,dict) or set(r)!=fields or not life_expansion.valid_id(r["id"]):raise ValueError("인생 기록 형식 오류")
    text(r["title"],100,True);text(r["body"],2000,kind=="philosophies")
    if kind=="events":
        day(r["day"]);category(r["category"],EVENT_CATEGORIES)
    elif kind=="philosophies":
        day(r["day"]);category(r["category"],PHILOSOPHY_CATEGORIES)
        if not isinstance(r["history"],list):raise ValueError("철학 수정 기록 형식 오류")
        for old in r["history"]:
            if not isinstance(old,dict) or set(old)!={"day","category","title","body"}:raise ValueError("철학 수정 기록 형식 오류")
            day(old["day"]);category(old["category"],PHILOSOPHY_CATEGORIES);text(old["title"],100,True);text(old["body"],2000,True)
    else:
        day(r["created"]);category(r["category"],GOAL_CATEGORIES);category(r["horizon"],HORIZONS)
        if r["due"]:day(r["due"])
        elif r["due"]!="":raise ValueError("목표 날짜 오류")
        if type(r["progress"]) is not int or not 0<=r["progress"]<=100:raise ValueError("진행률은 0~100 정수로 입력해 주세요.")
        if r["progress"]==100:
            day(r["completed"])
            if r["completed"]<r["created"]:raise ValueError("완료 날짜 오류")
        elif r["completed"]!="":raise ValueError("완료 상태 오류")
def decode(raw):
    if not raw:return {k:[] for k in KINDS}
    if len(raw.encode("utf-8"))>MAX_BYTES:raise ValueError("인생 기록 용량을 초과했습니다.")
    d=json.loads(raw)
    if not isinstance(d,dict) or set(d)!=set(KINDS):raise ValueError("인생 기록 형식 오류")
    for kind in KINDS:
        if not isinstance(d[kind],list):raise ValueError("기록 목록 형식 오류")
        ids=set()
        for r in d[kind]:
            validate(kind,r)
            if r["id"] in ids:raise ValueError("중복 기록 ID")
            ids.add(r["id"])
    return d
def load(store):return decode(store.get(KEY))
def save(store,d):
    raw=json.dumps(d,ensure_ascii=False,separators=(",",":"),allow_nan=False);decode(raw);store.set(KEY,raw)
def get_old(d,kind,ident):
    if not ident:return None
    row=next((r for r in d[kind] if r["id"]==ident),None)
    if row is None:raise ValueError("기록을 찾을 수 없습니다.")
    return row
def put(store,d,kind,row,ident):
    validate(kind,row)
    if ident:
        i=next(i for i,r in enumerate(d[kind]) if r["id"]==ident);d[kind][i]=row
    else:d[kind].append(row)
    save(store,d);return row
def put_event(store,day_value,category_value,title,body,today,ident=None):
    day(day_value);day(today)
    if day_value>today:raise ValueError("미래의 사건은 목표에서 기록해 주세요.")
    d=load(store);get_old(d,"events",ident)
    return put(store,d,"events",{"id":ident or uuid4().hex,"day":day_value,"category":category_value,"title":text(title,100,True),"body":text(body,2000)},ident)
def put_philosophy(store,category_value,title,body,today,ident=None):
    day(today);d=load(store);old=get_old(d,"philosophies",ident)
    content={"category":category_value,"title":text(title,100,True),"body":text(body,2000,True)}
    if old and all(old[k]==v for k,v in content.items()):return old
    history=list(old["history"]) if old else []
    if old:history.append({k:old[k] for k in ("day","category","title","body")})
    return put(store,d,"philosophies",{"id":ident or uuid4().hex,"day":today,**content,"history":history},ident)
def put_goal(store,category_value,horizon,title,body,due,progress,today,ident=None):
    day(today);due=due.strip()
    if due:day(due)
    try:progress=int(str(progress).strip())
    except ValueError:raise ValueError("진행률은 0~100 정수로 입력해 주세요.") from None
    d=load(store);old=get_old(d,"goals",ident)
    completed=(old["completed"] if old and old["completed"] else today) if progress==100 else ""
    return put(store,d,"goals",{"id":ident or uuid4().hex,"created":old["created"] if old else today,"due":due,"completed":completed,
                 "category":category_value,"horizon":horizon,"title":text(title,100,True),"body":text(body,2000),"progress":progress},ident)
def delete(store,kind,ident):
    if kind not in KINDS:raise ValueError("기록 종류 오류")
    d=load(store);new=[r for r in d[kind] if r["id"]!=ident]
    if len(new)==len(d[kind]):return False
    d[kind]=new;save(store,d);return True
def timeline(store):
    d=load(store)
    rows=[dict(r,source="event",key="event:"+r["id"]) for r in d["events"]]
    rows.extend({"id":r["id"],"key":"honor:"+r["id"],"day":r["day"],"title":r["title"],"category":"업적 · "+r["category"],"body":r["body"],"source":"honor"} for r in life_expansion.load(store)["honors"])
    rows.extend({"id":r["id"],"key":"goal:"+r["id"],"day":r["completed"],"title":r["title"],"category":"목표 달성 · "+r["category"],"body":r["body"],"source":"goal"} for r in d["goals"] if r["completed"])
    return sorted(rows,key=lambda r:(r["day"],r["key"]),reverse=True)
