"""Private life profile and self-reported activity journal, stored per OMNI account."""
import json
import math
from datetime import date, timedelta
from uuid import uuid4

KEY="life_v1"
CATEGORIES=("운동","공부","독서","업무","창작","생활","기타")
FIELDS=(("occupation","직업 / 하는 일",80),("interests","취미 / 관심사",160),("personality","성격 / 나를 표현하는 말",160),("values","가치관",500),("intro","자기소개",1000))
MAX_BYTES=2*1024*1024

def clean_text(value,limit,required=False):
    if not isinstance(value,str):raise ValueError("문자 형식이 올바르지 않습니다.")
    value=value.strip()
    if len(value)>limit or (required and not value):raise ValueError(f"{'필수 입력 · ' if required else ''}{limit}자 이하로 입력해 주세요.")
    return value

def day_string(value):
    if not isinstance(value,str):raise ValueError("날짜를 YYYY-MM-DD 형식으로 입력해 주세요.")
    try:d=date.fromisoformat(value)
    except ValueError:raise ValueError("날짜를 YYYY-MM-DD 형식으로 입력해 주세요.") from None
    if d.isoformat()!=value:raise ValueError("날짜를 YYYY-MM-DD 형식으로 입력해 주세요.")
    return value

def validate_record(r):
    if not isinstance(r,dict) or set(r)!={"id","day","category","title","minutes","km","note"}:raise ValueError("활동 기록 형식이 올바르지 않습니다.")
    if not isinstance(r["id"],str) or len(r["id"])!=32 or any(c not in "0123456789abcdef" for c in r["id"]):raise ValueError("활동 ID 오류")
    day_string(r["day"])
    if r["category"] not in CATEGORIES:raise ValueError("활동 분야를 선택해 주세요.")
    clean_text(r["title"],100,True);clean_text(r["note"],500)
    if type(r["minutes"]) is not int or not 0<=r["minutes"]<=1440:raise ValueError("시간은 0~1440분으로 입력해 주세요.")
    km=r["km"]
    if type(km) not in (float,int) or not math.isfinite(km) or not 0<=km<=1000 or (r["category"]!="운동" and km):raise ValueError("거리는 운동 기록에서만 0~1000km로 입력할 수 있습니다.")

def decode(raw):
    if not raw:return {"profile":{},"activities":[]}
    if len(raw.encode("utf-8"))>MAX_BYTES:raise ValueError("인생 기록 저장 용량을 초과했습니다.")
    data=json.loads(raw)
    if not isinstance(data,dict) or set(data)!={"profile","activities"} or not isinstance(data["profile"],dict) or not isinstance(data["activities"],list):raise ValueError("인생 기록 형식 오류")
    fields={k:n for k,_,n in FIELDS}
    for k,v in data["profile"].items():
        if k not in fields:raise ValueError("인물도감 항목 오류")
        clean_text(v,fields[k])
    ids=set()
    for r in data["activities"]:
        validate_record(r)
        if r["id"] in ids:raise ValueError("중복 활동 기록")
        ids.add(r["id"])
    return data

def load(store):
    return decode(store.get(KEY))

def save(store,data):
    raw=json.dumps(data,ensure_ascii=False,separators=(",",":"),allow_nan=False)
    decode(raw)
    store.set(KEY,raw)  # keep empty journal marker to prevent downgrade data loss

def save_profile(store,values):
    d=load(store)
    d["profile"]={k:clean_text(values.get(k,""),n) for k,_,n in FIELDS}
    save(store,d)

def put_activity(store,day,category,title,minutes,km,note,today,ident=None):
    day_string(day);day_string(today)
    if day>today:raise ValueError("미래 날짜에는 완료 활동을 기록할 수 없습니다.")
    try:
        minutes=int(str(minutes).strip() or "0");km=round(float(str(km).strip() or "0"),2)
    except (ValueError,OverflowError):raise ValueError("시간과 거리는 숫자로 입력해 주세요.") from None
    r={"id":ident or uuid4().hex,"day":day,"category":category,"title":clean_text(title,100,True),"minutes":minutes,"km":km,"note":clean_text(note,500)}
    validate_record(r)
    d=load(store)
    if ident:
        index=next((i for i,x in enumerate(d["activities"]) if x["id"]==ident),None)
        if index is None:raise ValueError("기록을 찾을 수 없습니다.")
        d["activities"][index]=r
    else:d["activities"].append(r)
    save(store,d);return r

def delete_activity(store,ident):
    d=load(store);rows=[r for r in d["activities"] if r["id"]!=ident]
    if len(rows)==len(d["activities"]):return False
    d["activities"]=rows;save(store,d);return True

def summary(store,today):
    d=load(store);rows=[r for r in d["activities"] if r["day"]<=today]
    # Actual timestamps for automatic in-app records. Gift claim dates and
    # growth action completion times are not tracked historically, so omit them.
    automatic={}
    for sql in ("SELECT COALESCE(ld.learned_day,k.day) FROM knowledge k LEFT JOIN learned_dates ld ON k.id=ld.knowledge_id WHERE k.learned=1 AND k.deleted=0",
                "SELECT substr(created,1,10) FROM notes WHERE deleted=0",
                "SELECT answered_day FROM review_letters WHERE answered_day IS NOT NULL"):
        for (day,) in store.rows(sql):
            if day and day<=today:automatic[day]=automatic.get(day,0)+1
    counts=dict(automatic)
    for r in rows:counts[r["day"]]=counts.get(r["day"],0)+1
    cursor=date.fromisoformat(today)
    if cursor.isoformat() not in counts:cursor-=timedelta(days=1)
    streak=0
    while cursor.isoformat() in counts:
        streak+=1;cursor-=timedelta(days=1)
    return {"rows":rows,"counts":counts,"automatic":automatic,"days":len(counts),"streak":streak,
            "minutes":sum(r["minutes"] for r in rows),"km":round(sum(r["km"] for r in rows),2),
            "exercise_days":len({r["day"] for r in rows if r["category"]=="운동"}),
            "study_minutes":sum(r["minutes"] for r in rows if r["category"]=="공부"),
            "reading_days":len({r["day"] for r in rows if r["category"]=="독서"})}

def indicators(store,today):
    s=summary(store,today);k,g,n,lv,xp=store.stats();m,i=store.growth_stats()
    return [("지식",k,100,"학습한 지식"),("체력",s["exercise_days"],30,"운동 기록일"),
            ("탐구",s["study_minutes"],600,"공부 기록 분"),("실행",m+i,30,"완료한 성장 미션"),
            ("성실",s["days"],30,"활동 기록일"),("기록",n,30,"생각 기록")]
