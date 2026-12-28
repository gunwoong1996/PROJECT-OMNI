"""Private skill branches and achievement records. Derived progress never modifies XP."""
import json
import unicodedata
from urllib.parse import urlsplit
from uuid import uuid4
from . import life

KEY="life_expansion_v1"
MAX_BYTES=2*1024*1024
SKILL_CATEGORIES=("전체",)+life.CATEGORIES
ACHIEVEMENT_CATEGORIES=("운동","자격증","개발·프로젝트","학업","직무","창작","봉사","기타")

def text(value,n,required=False):
    return life.clean_text(value,n,required)
def norm(value):
    return unicodedata.normalize("NFKC",value).casefold().strip()
def valid_id(value):
    return isinstance(value,str) and len(value)==32 and all(c in "0123456789abcdef" for c in value)
def url(value):
    value=text(value,700)
    if not value:return ""
    if any(ord(c)<33 or ord(c)==127 for c in value):raise ValueError("증빙 링크는 공백 없는 http/https 주소를 입력해 주세요.")
    try:
        p=urlsplit(value)
        if p.scheme not in ("https","http") or not p.hostname or p.username is not None or p.password is not None:raise ValueError()
        _=p.port
    except ValueError:raise ValueError("증빙 링크는 http/https 주소만 입력할 수 있습니다.") from None
    return value

def validate_skill(r):
    if not isinstance(r,dict) or set(r)!={"id","name","category","keyword","goal_minutes","note"} or not valid_id(r["id"]):raise ValueError("스킬 형식 오류")
    text(r["name"],80,True);text(r["keyword"],100,True);text(r["note"],500)
    if r["category"] not in SKILL_CATEGORIES:raise ValueError("활동 분야를 선택해 주세요.")
    if type(r["goal_minutes"]) is not int or not 1<=r["goal_minutes"]<=600000:raise ValueError("목표 시간은 1~600,000분으로 입력해 주세요.")
def validate_honor(r):
    if not isinstance(r,dict) or set(r)!={"id","day","title","category","body","evidence"} or not valid_id(r["id"]):raise ValueError("업적 형식 오류")
    life.day_string(r["day"]);text(r["title"],100,True);text(r["body"],1500);url(r["evidence"])
    if r["category"] not in ACHIEVEMENT_CATEGORIES:raise ValueError("업적 분야를 선택해 주세요.")
def decode(raw):
    if not raw:return {"skills":[],"honors":[]}
    if len(raw.encode("utf-8"))>MAX_BYTES:raise ValueError("성장 기록 저장 용량을 초과했습니다.")
    state=json.loads(raw)
    if not isinstance(state,dict) or set(state)!={"skills","honors"}:raise ValueError("성장 기록 형식 오류")
    for key,validate in (("skills",validate_skill),("honors",validate_honor)):
        rows=state[key]
        if not isinstance(rows,list):raise ValueError("성장 기록 목록 오류")
        ids=set()
        for r in rows:
            validate(r)
            if r["id"] in ids:raise ValueError("중복 기록 ID")
            ids.add(r["id"])
    return state
def load(store):
    return decode(store.get(KEY))
def save(store,state):
    raw=json.dumps(state,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    decode(raw);store.set(KEY,raw)
def put(store,key,record,ident=None):
    state=load(store);rows=state[key]
    if ident:
        i=next((i for i,r in enumerate(rows) if r["id"]==ident),None)
        if i is None:raise ValueError("기록을 찾을 수 없습니다.")
        rows[i]=record
    else:rows.append(record)
    save(store,state);return record

def put_skill(store,name,category,keyword,goal_minutes,note="",ident=None):
    try:goal=int(str(goal_minutes).strip())
    except ValueError:raise ValueError("목표 시간은 분 단위 정수로 입력해 주세요.") from None
    r={"id":ident or uuid4().hex,"name":text(name,80,True),"category":category,"keyword":text(keyword,100,True),"goal_minutes":goal,"note":text(note,500)}
    validate_skill(r);return put(store,"skills",r,ident)
def put_honor(store,day,title,category,body,evidence,today,ident=None):
    life.day_string(day);life.day_string(today)
    if day>today:raise ValueError("미래 날짜에는 달성 업적을 등록할 수 없습니다.")
    r={"id":ident or uuid4().hex,"day":day,"title":text(title,100,True),"category":category,"body":text(body,1500),"evidence":url(evidence)}
    validate_honor(r);return put(store,"honors",r,ident)
def delete(store,key,ident):
    state=load(store)
    if key not in ("skills","honors"):raise ValueError("기록 종류 오류")
    rows=[r for r in state[key] if r["id"]!=ident]
    if len(rows)==len(state[key]):return False
    state[key]=rows;save(store,state);return True
def progress(skill,activities):
    keyword=norm(skill["keyword"])
    rows=[r for r in activities if (skill["category"]=="전체" or r["category"]==skill["category"]) and keyword in norm(r["title"])]
    minutes=sum(r["minutes"] for r in rows)
    # Each skill is independent. Overlapping search terms may refer to the same activity.
    return {"minutes":minutes,"count":len(rows),"days":len({r["day"] for r in rows}),"rows":sorted(rows,key=lambda r:r["day"],reverse=True),
            "percent":min(100,minutes*100/skill["goal_minutes"]),"level":1+minutes//600}
def milestone_rows(store,today):
    s=life.summary(store,today);k,g,n,_,_=store.stats()
    specs=[("첫 발견",k,1,"지식"),("지식 탐구자",k,10,"지식"),("백 개의 별",k,100,"지식"),
           ("꾸준한 발걸음",s["days"],7,"활동일"),("한 달의 발자취",s["days"],30,"활동일"),
           ("첫 생각",n,1,"생각 기록"),("생각 수집가",n,30,"생각 기록"),("수집의 시작",g,1,"소장품"),
           ("길 위의 탐험가",s["km"],100,"자기 기록 km"),("천 킬로미터",s["km"],1000,"자기 기록 km")]
    return [{"title":title,"value":value,"target":target,"unit":unit,"achieved":value>=target} for title,value,target,unit in specs]
