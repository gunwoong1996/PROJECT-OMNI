"""Native personal record forms, using the existing account-owned stores."""
import json
import sqlite3
from . import life, life_story, life_expansion, festivals, cloud_state, record_images, engine_activity, rpg_ui

SECTIONS=("notes","honor","timeline","philosophy","journey","skills","profile")
KINDS={"timeline":"events","philosophy":"philosophies","journey":"goals","skills":"skills","honor":"honors"}
LABELS={"notes":"생각 기록","honor":"업적","timeline":"인생 사건","philosophy":"철학","journey":"목표","skills":"스킬","profile":"프로필"}

def field(key,label,default="",limit=100,choices=(),multiline=False):
    return dict(key=key,label=label,default=default,limit=limit,choices=list(choices),multiline=multiline)

def fields(section,today,key=""):
    title=field("title","제목",limit=100)
    body=field("body","나의 이야기 / 설명",limit=2000,multiline=True)
    cat=lambda values:field("category","분야",values[0],choices=values)
    if section=="notes":return [field("body","나의 생각",limit=0,multiline=True)]
    if section=="honor":return [field("day","달성일 (YYYY-MM-DD)",today,10),title,cat(life_expansion.ACHIEVEMENT_CATEGORIES),field("evidence","증빙 링크 (선택 · http/https)",limit=700),field("body","업적 설명 (1500자)",limit=1500,multiline=True)]
    if section=="timeline":return [field("day","사건 날짜 (YYYY-MM-DD)",today,10),title,cat(life_story.EVENT_CATEGORIES),body]
    if section=="philosophy":return [title,cat(life_story.PHILOSOPHY_CATEGORIES),body]
    if section=="journey":return [title,cat(life_story.GOAL_CATEGORIES),field("horizon","기간","단기",choices=life_story.HORIZONS),field("due","목표 날짜 (선택 · YYYY-MM-DD)",limit=10),field("progress","진행률 (0~100)","0",3),body]
    if section=="skills":return [field("name","스킬 이름",limit=80),cat(life_expansion.SKILL_CATEGORIES),field("keyword","활동 제목에 포함될 검색어",limit=100),field("goal_minutes","누적 목표 시간 (분)","600",6),field("note","메모 (500자)",limit=500,multiline=True)]
    if section=="profile":
        if key=="name":return [field("nickname","닉네임 (1~24자)",limit=24)]
        if key=="birthday":return [field("birth","생년월일 (YYYY-MM-DD) · 비우면 해제",limit=10)]
        if key=="bio":return [field(k,label,limit=n,multiline=n>160) for k,label,n in life.FIELDS]
    return []

def raw(store,section,key):
    if section=="notes":
        rows=store.rows("SELECT id,created,body FROM notes WHERE CAST(id AS TEXT)=? AND deleted=0",(key,))
        return dict(rows[0]) if rows else None
    if section=="profile":
        if key=="name":return {"nickname":store.get("nickname","초보 탐구자")}
        if key=="birthday":
            d=festivals.load(store);return {"birth":d.get("birth_date") or d["birthday"]}
        if key=="bio":return {k:life.load(store)["profile"].get(k,"") for k,_,_ in life.FIELDS}
        return None
    if section=="timeline":
        if not key.startswith("event:"):return None
        key=key[6:]
    kind=KINDS.get(section)
    if kind:return next((r for r in (life_expansion.load(store) if section in ("skills","honor") else life_story.load(store))[kind] if r["id"]==key),None)
    return None

def form(store,today,section,key):
    r=raw(store,section,key) if key else None
    schema=fields(section,today,key)
    if not schema or (key and r is None):return None
    values={f["key"]:str(r.get(f["key"],f["default"])) if r is not None else str(f["default"]) for f in schema}
    # Preserve arbitrarily large existing notes through the legacy editor.
    if len(json.dumps(values,ensure_ascii=False).encode())>180000:return None
    return dict(key=key,revision=engine_activity.revision(r) if r is not None else "",fields=schema,values=values,can_delete=bool(key) and section!="profile",label=LABELS[section])

def rows(store,day,section,row):
    if section=="timeline":
        return [row(r["key"],r["title"],r["category"],r["day"],"직접 기록" if r["source"]=="event" else "원본 기록",r["body"]+("\n\n업적·목표에서 원본을 수정할 수 있습니다." if r["source"]!="event" else ""),"timeline") for r in life_story.timeline(store)]
    if section=="philosophy":
        return [row(r["id"],r["title"],r["category"],r["day"],f"변화 기록 {len(r['history'])}개",r["body"]+"\n\n이전 생각\n"+"\n\n".join(f"{old['day']} · {old['category']}\n{old['title']}\n{old['body']}" for old in reversed(r["history"])),"philosophy") for r in reversed(life_story.load(store)["philosophies"])]
    if section=="journey":
        return [row(r["id"],r["title"],r["category"]+" · "+r["horizon"],r["created"],f"{r['progress']}%"+(" · 달성" if r["completed"] else ""),f"시작 {r['created']} · 목표일 {r['due'] or '미정'}\n"+(f"달성 {r['completed']}\n" if r["completed"] else "")+"\n"+r["body"],"journey") for r in reversed(life_story.load(store)["goals"])]
    if section=="skills":
        result=[];activities=life.load(store)["activities"]
        for r in life_expansion.load(store)["skills"]:
            p=life_expansion.progress(r,activities)
            result.append(row(r["id"],r["name"],r["category"],"",f"Lv. {p['level']} · {p['percent']:.0f}%",f"누적 {p['minutes']} / {r['goal_minutes']}분 · {p['days']}일\n연결 검색어: {r['keyword']}\n\n{r['note']}\n\n연결 활동\n"+"\n".join(f"{a['day']} · {a['title']} ({a['minutes']}분)" for a in p["rows"]),"skills"))
        return result
    if section=="profile":
        name=raw(store,section,"name")["nickname"];identity=festivals.identity(festivals.load(store),day)
        bio=raw(store,section,"bio");_,_,_,lv,xp=store.stats()
        return [row("name",name,"나의 탐구자","",f"Lv. {lv:02} · EXP {xp}/100",identity,"profile"),
                row("birthday","생년월일","나의 탐구자","",identity,"서재 프로필과 생일 축제에 반영됩니다.","profile"),
                row("bio","나라는 사람","인물도감","","개인 기록","\n\n".join(label+"\n"+(bio[k] or "미설정") for k,label,_ in life.FIELDS),"profile")]
    return []

def consume(folder,store,today,nonce):
    from .engine_journal import read
    from . import engine_extra
    from .engine_bridge import atomic_json
    q=read(folder/"journal_life.json",nonce,("section","day","serial","operation","key","revision","values"),limit=220000)
    if not q or q["section"] not in SECTIONS+engine_extra.FORM_SECTIONS or type(q["serial"]) is not int or not 1<=q["serial"]<=100000000:return None
    if any(not isinstance(q[k],str) for k in ("day","operation","key","revision")) or len(q["key"])>80 or len(q["revision"])>64 or q["operation"] not in ("create","edit","delete"):return None
    if not isinstance(q["values"],dict) or any(not isinstance(v,str) for v in q["values"].values()):return None
    latest=folder/"life_serial.json"
    try:
        prior=json.loads(latest.read_text(encoding="utf-8"))
        if prior.get("nonce")==nonce and int(prior["serial"])>=q["serial"]:return None
    except (OSError,ValueError,TypeError,KeyError):pass
    atomic_json(latest,{"nonce":nonce,"serial":q["serial"]})
    result=dict(protocol=1,nonce=nonce,serial=q["serial"],ok=False,message="날짜 또는 기록이 변경되었어요. 다시 열어 주세요.",xp=0,level_up=False,life_form=True,managed=True)
    if q["day"]==today:
        try:
            section,op,key=q["section"],q["operation"],q["key"]
            if section in engine_extra.FORM_SECTIONS:
                message=engine_extra.mutate_form(store,today,section,op,key,q["revision"],q["values"])
                result.update(ok=True,message=message)
                atomic_json(folder/"journal_action_result.json",result)
                return result
            schema=fields(section,today,key);values=q["values"]
            if not schema:raise ValueError("잘못된 기록 종류")
            if op=="create":
                if key or q["revision"] or section=="profile":raise ValueError("새 기록 요청 오류")
                current=None
            else:
                current=raw(store,section,key)
                if current is None or engine_activity.revision(current)!=q["revision"]:raise ValueError("기록이 변경되었어요. 다시 열어 주세요.")
            if op=="delete":
                if section=="profile":raise ValueError("프로필은 수정만 가능합니다.")
                if values:raise ValueError("삭제 요청 오류")
            elif set(values)!={f["key"] for f in schema}:raise ValueError("입력 항목 오류")
            before=store.stats()
            ident=current["id"] if current and section!="profile" else None
            if op=="delete":
                if section=="notes":ok=store.delete_record("note",ident)
                elif section in ("honor","skills"):
                    ok=life_expansion.delete(store,KINDS[section],ident)
                    if ok and section=="honor":record_images.remove(store,"honor",current)
                else:ok=life_story.delete(store,KINDS[section],ident)
                if not ok:raise ValueError("기록을 찾을 수 없습니다.")
            elif section=="notes":
                if op=="create":store.note(values["body"])
                elif not store.edit_note(ident,values["body"]):raise ValueError("기록을 찾을 수 없습니다.")
            elif section=="honor":life_expansion.put_honor(store,**values,today=today,ident=ident)
            elif section=="skills":life_expansion.put_skill(store,**values,ident=ident)
            elif section=="timeline":life_story.put_event(store,values["day"],values["category"],values["title"],values["body"],today,ident)
            elif section=="philosophy":life_story.put_philosophy(store,values["category"],values["title"],values["body"],today,ident)
            elif section=="journey":life_story.put_goal(store,values["category"],values["horizon"],values["title"],values["body"],values["due"],values["progress"],today,ident)
            elif section=="profile":
                if key=="name":store.set("nickname",cloud_state.nickname(values["nickname"]))
                elif key=="bio":life.save_profile(store,values)
                elif key=="birthday":
                    v=values["birth"].strip()
                    if len(v)==5:festivals.set_birthday(store,v)
                    else:festivals.set_birth_date(store,v,today)
            xp,level_up=rpg_ui.reward_delta(before,store.stats())
            result.update(ok=True,message=LABELS[section]+(" 삭제 완료" if op=="delete" else " 저장 완료"),xp=xp,level_up=level_up)
        except (ValueError,sqlite3.Error) as e:result["message"]=str(e)[:200]
    atomic_json(folder/"journal_action_result.json",result)
    return result
