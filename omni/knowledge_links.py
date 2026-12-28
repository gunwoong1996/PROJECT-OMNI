"""User-authored connections between learned knowledge, no model calls."""
import json,random
from uuid import uuid4
from . import life,life_expansion

MAX_ROWS=5000
def empty():return {"rows":[]}
def validate(data):
    if not isinstance(data,dict) or set(data)!={"rows"} or not isinstance(data["rows"],list) or len(data["rows"])>MAX_ROWS:raise ValueError("지식 연결 기록 오류")
    ids=set();pairs=set()
    for r in data["rows"]:
        if not isinstance(r,dict) or set(r)!={"id","pair","titles","categories","name","body","day"} or not life_expansion.valid_id(r["id"]) or r["id"] in ids:raise ValueError("지식 연결 형식 오류")
        pair=r["pair"];titles=r["titles"];categories=r["categories"]
        if not isinstance(pair,list) or len(pair)!=2 or any(type(x) is not int or x<=0 for x in pair) or pair[0]>=pair[1] or tuple(pair) in pairs:raise ValueError("지식 연결 대상 오류")
        if not isinstance(titles,list) or len(titles)!=2 or not isinstance(categories,list) or len(categories)!=2 or categories[0]==categories[1]:raise ValueError("지식 분야 오류")
        for t in titles:life.clean_text(t,500,True)
        for c in categories:life.clean_text(c,100,True)
        life.clean_text(r["name"],80,True);life.clean_text(r["body"],1000,True);life.day_string(r["day"])
        ids.add(r["id"]);pairs.add(tuple(pair))
    if len(json.dumps(data,ensure_ascii=False).encode())>2*1024*1024:raise ValueError("지식 연결 저장 용량 초과")
    return data
def load(store):
    from . import decor
    return decor.load(store).get("knowledge_links",empty())
def learned(store):return {r["id"]:dict(r) for r in store.rows("SELECT * FROM knowledge WHERE learned=1 AND deleted=0 ORDER BY id DESC")}
def recommend(rows):
    groups={}
    for row in rows.values():groups.setdefault(row["category"],[]).append(row["id"])
    if len(groups)<2:return None
    a,b=random.sample(list(groups),2)
    return tuple(sorted((random.choice(groups[a]),random.choice(groups[b]))))
def save_link(store,pair,name,body,day,ident=None):
    from . import decor
    a=decor.load(store);d=a.get("knowledge_links",empty());rows=d["rows"]
    if len(pair)!=2 or any(type(x) is not int or x<=0 for x in pair) or pair[0]==pair[1]:raise ValueError("서로 다른 지식 2개를 선택해 주세요.")
    pair=sorted(pair);old=next((r for r in rows if r["id"]==ident),None)
    if ident and not old:raise ValueError("연결을 찾을 수 없습니다.")
    if any(r["pair"]==pair and r["id"]!=ident for r in rows):raise ValueError("이미 연결한 지식입니다. 기존 연결을 수정해 주세요.")
    current=learned(store)
    if old and old["pair"]==pair:
        titles=old["titles"];cats=old["categories"]
        if all(i in current for i in pair) and current[pair[0]]["category"]!=current[pair[1]]["category"]:
            titles=[current[i]["title"][:500] for i in pair];cats=[current[i]["category"] for i in pair]
    else:
        if any(i not in current for i in pair):raise ValueError("학습 완료한 지식만 연결할 수 있습니다.")
        titles=[current[i]["title"][:500] for i in pair];cats=[current[i]["category"] for i in pair]
        if cats[0]==cats[1]:raise ValueError("서로 다른 분야를 선택해 주세요.")
    r={"id":ident or uuid4().hex,"pair":pair,"titles":titles,"categories":cats,"name":life.clean_text(name,80,True),"body":life.clean_text(body,1000,True),"day":day}
    if old:rows[rows.index(old)]=r
    else:rows.append(r)
    a["knowledge_links"]=d;decor.save(store,a);return r
def delete(store,ident):
    from . import decor
    a=decor.load(store);d=a.get("knowledge_links",empty())
    rows=[r for r in d["rows"] if r["id"]!=ident]
    if len(rows)==len(d["rows"]):return False
    d["rows"]=rows;a["knowledge_links"]=d;decor.save(store,a);return True
def edges(store):
    current=learned(store);result={}
    for r in load(store)["rows"]:
        if all(i in current for i in r["pair"]):
            a,b=(current[i]["category"] for i in r["pair"])
            if a!=b:
                key=tuple(sorted((a,b)));result[key]=result.get(key,0)+1
    return result
