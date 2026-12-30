"""Account-scoped archive projection and bookmarks; no rewards or synthetic dates."""
import json
from datetime import date,timedelta
from . import footprints,life,life_story,life_report

KEY="archive_favorites_v1"
KINDS=("library","collection","notes")
LIMIT=5000
PAGE=40

def decode(raw):
    data=json.loads(raw) if raw else []
    if not isinstance(data,list) or len(data)>LIMIT or any(not isinstance(x,list) or len(x)!=2 or x[0] not in KINDS or not isinstance(x[1],str) or not x[1] or len(x[1])>80 for x in data):
        raise ValueError("즐겨찾기 저장 형식 오류")
    if len({tuple(x) for x in data})!=len(data):raise ValueError("즐겨찾기 중복")
    return data

def load(store):return decode(store.get(KEY))

def present(store,section,key):
    if section=="library":return bool(store.rows("SELECT 1 FROM knowledge WHERE CAST(id AS TEXT)=? AND learned=1 AND deleted=0",(key,)))
    if section=="collection":return bool(store.rows("SELECT 1 FROM gifts WHERE day=? AND claimed=1 AND deleted=0",(key,)))
    if section=="notes":return bool(store.rows("SELECT 1 FROM notes WHERE CAST(id AS TEXT)=? AND deleted=0",(key,)))
    return False

def set_favorite(store,section,key,desired):
    if not present(store,section,key):return False
    data=load(store);pair=[section,key]
    if desired and pair not in data:
        if len(data)>=LIMIT:raise ValueError("즐겨찾기 한도에 도달했습니다.")
        data.append(pair)
    elif not desired and pair in data:data.remove(pair)
    store.set(KEY,json.dumps(data,ensure_ascii=False,separators=(",",":")))
    return True

def _entry(section,key,title,tag,day):
    return dict(section=section,key=str(key),title=title[:180],tag=tag[:80],date=day)

def daily_rows(store,selected):
    result=[]
    for r in store.rows("SELECT k.id,k.title,k.category FROM learned_dates ld JOIN knowledge k ON k.id=ld.knowledge_id WHERE ld.learned_day=? AND k.learned=1 AND k.deleted=0 ORDER BY k.id",(selected,)):
        result.append(_entry("library",r["id"],r["title"],"학습 · "+r["category"],selected))
    for r in store.rows("SELECT id,body FROM notes WHERE deleted=0 AND substr(created,1,10)=? ORDER BY id DESC",(selected,)):
        result.append(_entry("notes",r["id"],r["body"].splitlines()[0] if r["body"].splitlines() else "생각 기록","생각",selected))
    for r in life.load(store)["activities"]:
        if r["day"]==selected:result.append(_entry("activity",r["id"],r["title"],f'{r["category"]} · {r["minutes"]}분',selected))
    for r in life_story.timeline(store):
        if r["day"]==selected:result.append(_entry("timeline",r["key"],r["title"],r["category"],selected))
    for r in store.rows("SELECT r.day,k.title FROM review_letters r JOIN knowledge k ON r.knowledge_id=k.id WHERE r.answered_day=? AND k.deleted=0",(selected,)):
        result.append(_entry("review",r["day"],r["title"],"복습",selected))
    return result

def favorite_rows(store):
    order=load(store);saved={tuple(x) for x in order}
    if not saved:return []
    records={}
    for r in store.rows("SELECT id,title,category,day FROM knowledge WHERE learned=1 AND deleted=0"):
        k=("library",str(r["id"]))
        if k in saved:records[k]=_entry(*k,r["title"],r["category"],r["day"])
    for r in store.rows("SELECT day,title,category FROM gifts WHERE claimed=1 AND deleted=0"):
        k=("collection",r["day"])
        if k in saved:records[k]=_entry(*k,r["title"],r["category"],r["day"])
    for r in store.rows("SELECT id,substr(body,1,180) title,substr(created,1,10) day FROM notes WHERE deleted=0"):
        k=("notes",str(r["id"]))
        if k in saved:records[k]=_entry(*k,r["title"].splitlines()[0] if r["title"].splitlines() else "생각 기록","생각",r["day"])
    return [records[tuple(x)] for x in reversed(order) if tuple(x) in records]

def projection(store,today,selected="",favorites=False,page=0):
    upper=date.fromisoformat(today);target=footprints.parse(selected) or upper
    ledger=life_report.Ledger(store,today)
    target=max(ledger.earliest.replace(day=1),min(upper,target))
    month=target.replace(day=1);report=ledger.report("month",month)
    def cell(d):
        rec=ledger.index.get(d,{})
        return dict(date=d.isoformat(),count=footprints.totals(rec)[0],future=d>upper)
    cells=[cell(month.replace(day=n)) if n else dict(date="",count=0,future=True) for n in footprints.month_days(month)]
    start=upper-timedelta(days=min(upper.toordinal()-1,83))
    heat=[cell(start+timedelta(days=i)) for i in range((upper-start).days+1)]
    rows=favorite_rows(store) if favorites else daily_rows(store,target.isoformat())
    pages=max(1,(len(rows)+PAGE-1)//PAGE);page=min(page,pages-1)
    prev=footprints.shift_month(month,-1);nxt=footprints.shift_month(month,1)
    s=report.current
    return dict(today=today,selected=target.isoformat(),month=f"{month.year}년 {month.month}월",cells=cells,heat=heat,
        prev=max(prev,ledger.earliest).isoformat() if prev<month and prev>=ledger.earliest.replace(day=1) else "",
        next=nxt.isoformat() if nxt<=upper else "",favorites=favorites,rows=rows[page*PAGE:(page+1)*PAGE],page=page,pages=pages,total=len(rows),
        days=s.days,learn=s.learn,notes=s.notes,minutes=s.minutes,categories=[dict(name=c,count=n,minutes=m) for c,n,m in s.categories])
