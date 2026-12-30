"""Session-scoped journal projection; mutations are executed by Python only."""
import json
import hashlib
from PIL import Image, ImageDraw, ImageOps
from . import knowledge_art, collectible_art, life, life_expansion, adventure, character, engine_activity, engine_life, engine_extra, archive

SIZE=6
SECTIONS={"inbox":"gift","daily":"learn","library":"library","review":"review","collection":"collection","growth":"growth","growth_mission":"growth:mission","growth_idea":"growth:idea","honor":"honor","activity":"activity","character":"character","notes":"notes","features":"feature_atlas","timeline":"timeline","philosophy":"philosophy","journey":"journey","skills":"skills","profile":"profile"}
SECTIONS.update({k:k for k in engine_extra.SECTIONS})
SECTIONS["milestones"]="honor"
SECTIONS["archive"]="footprints"
FEATURES=(
 ("archive","인생 아카이브","인생","달력과 기록 히트맵, 즐겨찾기"),
 ("profile","나의 인물도감","인생","닉네임, 생일, 나를 표현하는 프로필"),("character","능력치","성장","나의 능력과 탐험 등급"),("skills","인생 스킬트리","성장","실제 활동으로 키워가는 능력"),
 ("journey","미지의 여정","성장","목표와 장기 계획"),("map","지식 우주","탐구","발견한 지식의 별자리"),("review","망각 우체통","탐구","이전에 배운 지식 복습"),
 ("gift","별빛 우편함","수집","오늘의 선물 수령"),("connections","지식 연결 실험실","탐구","서로 다른 지식 연결"),("timeline","인생 연대기","인생","삶의 중요한 순간"),
 ("philosophy","나의 철학","인생","가치관과 생각"),("proof","나를 증명하기","인생","공유할 기록 선택"),("life_report","인생 결산","인생","월간·연간 기록 통계"),
 ("life_museum","인생 박물관","인생","선택한 인생 기록 전시"),("adventure","모험 일지","마을","모험의 발자취"),("discoveries","발견 도감","마을","마을에서 발견한 것"),
 ("daily_event","오늘의 사건","마을","오늘의 작은 사건"),("festivals","계절 축제","마을","계절과 기념일"),("companion","동행","마을","리트리버와 함께"),
 ("decor","서재 꾸미기","서재","장식과 분위기"),("wardrobe","옷장","서재","캐릭터 의상"),("room_gallery","서재 갤러리","서재","서재의 모습"),
 ("footprints","인생의 발자취","인생","인생의 시간과 기록"),("event_journal","사건 기록","마을","지난 사건"),("connection_graph","지식 연결망","탐구","연결한 지식 탐색"),("settings","설정","시스템","계정과 AI, 업데이트"),("feature_atlas","기능 도감","시스템","모든 기능 안내"))
def records(store,day,section):
    def row(key,title,tag,date,status,body,page,art=None):
        return dict(key=str(key),title=title,tag=tag,date=date,status=status,body=body,page=page,art=art)
    if section in ("daily","library"):
        data=store.rows("SELECT * FROM knowledge WHERE deleted=0 AND "+("day=? ORDER BY daily DESC,id" if section=="daily" else "learned=1 ORDER BY id DESC"),(day,) if section=="daily" else ())
        return [row(r["id"],r["title"],r["category"],r["day"],"학습 완료" if r["learned"] else "학습 대기",r["body"]+("\n\n나의 생각\n"+r["personal"] if r["personal"] else "")+("\n\n출처\n"+r["source"] if r["source"] else ""),SECTIONS[section],("knowledge",r["title"],r["category"],r["subcategory"])) for r in data]
    if section=="review":
        result=[]
        for r in store.review_rows():
            if r["letter_day"]>day:continue
            status="기억함" if r["result"]=="remembered" else "다시 보기" if r["result"]=="again" else "미개봉"
            item=row(r["letter_day"],r["title"],r["category"],r["letter_day"],status,"이 지식의 핵심 원리나 흥미로운 사실을 기억나는 대로 떠올려 보세요. 실생활의 예도 생각해 보세요.","review",("knowledge",r["title"],r["category"],r["subcategory"]))
            item["answer"]=r["body"]+("\n\n출처\n"+r["source"] if r["source"] else "")
            result.append(item)
        return result
    if section=="inbox":
        return [row(r["day"],"미스터리 선물","별빛 우편함",r["day"],"도착" if r["title"] else "생성 대기","선물을 열면 소장품 전시장에 등록됩니다." if r["title"] else "아직 준비되지 않았어요. 기존 우편함에서 생성하거나 다시 시도할 수 있습니다.","gift") for r in store.rows("SELECT * FROM gifts WHERE claimed=0 AND deleted=0 AND day<=? ORDER BY day DESC",(day,))]
    if section=="collection":
        return [row(r["day"],r["title"],r["category"],r["day"],"수집 완료",r["body"]+("\n\n나의 기록\n"+r["personal"] if r["personal"] else "")+("\n\n출처\n"+r["source"] if r["source"] else ""), "collection",("gift",r["title"],r["category"])) for r in store.rows("SELECT * FROM gifts WHERE claimed=1 AND deleted=0 ORDER BY day DESC")]
    if section in ("growth","growth_mission","growth_idea"):
        return [row(r["day"]+":"+r["kind"],r["title"],"현실 미션" if r["kind"]=="mission" else "발전 아이디어",r["day"],("실천 대기","실천 완료")[r["progress"]] if r["kind"]=="mission" else ("추천됨","채택됨","구현 완료")[r["progress"]],r["body"]+"\n\n실행 단계\n"+r["action"],"growth:"+r["kind"]) for r in store.rows("SELECT * FROM growth WHERE day<=? ORDER BY day DESC,kind DESC",(day,)) if section=="growth" or r["kind"]==section.split("_")[1]]
    if section=="honor":
        return [row(r["id"],r["title"],r["category"],r["day"],"나의 업적",r["body"]+("\n\n증빙 링크\n"+r["evidence"] if r["evidence"] else ""),"honor",("honor",)) for r in sorted(life_expansion.load(store)["honors"],key=lambda r:r["day"],reverse=True)]
    if section=="activity":
        result=[]
        for r in sorted(life.load(store)["activities"],key=lambda r:r["day"],reverse=True):
            item=row(r["id"],r["title"],r["category"],r["day"],f'{r["minutes"]}분'+(f' · {r["km"]:g}km' if r["km"] else ""),r["note"] or "메모 없음","activity",("activity",r["category"]))
            item["activity"]=engine_activity.editable(r)
            result.append(item)
        return result
    if section=="character":
        c=character.calculate(store,day)
        result=[]
        for spec,a in zip(character.SPECS,c.abilities):
            item=row(spec.key,spec.title,"능력치","","Lv. %d · %dP"%(a.level,a.points),spec.rule+"\n\n다음 레벨까지 %dP\n\n실제 자기 기록에서 계산한 게임 능력치입니다. 기존 EXP와 별개이며 기록 수정·삭제 시 다시 계산됩니다."%(character.STEP-a.progress),"character",("ability",spec.color))
            item["ability"]={"points":a.points,"level":a.level,"progress":a.progress,"target":character.STEP,"color":spec.color}
            result.append(item)
        return result
    if section=="notes":
        return [row(r["id"],r["body"].splitlines()[0][:100] if r["body"].splitlines() else "생각 기록","생각",r["created"][:10],"개인 기록",r["body"],"notes") for r in store.rows("SELECT * FROM notes WHERE deleted=0 ORDER BY id DESC")]
    if section=="features":
        return [row(k,t,c,"","기능 열기",b,k) for k,t,c,b in FEATURES]
    if section in engine_extra.SECTIONS:return engine_extra.entries(store,day,section,row)
    return engine_life.rows(store,day,section,row)

def read(path,nonce,fields,limit=4096,optional=()):
    # Godot writes by atomic rename, but Windows scanners/read handles can
    # transiently deny reading or unlinking. Never discard an unread request
    # and never execute a request until its file has been consumed.
    try:
        if not path.is_file() and not path.is_symlink():return None
        invalid=path.is_symlink() or path.stat().st_size>limit
        raw=None if invalid else path.read_text(encoding="utf-8")
    except UnicodeError:
        raw=None
    except OSError:
        return None
    try:path.unlink()
    except OSError:return None
    if raw is None:return None
    try:
        d=json.loads(raw)
        if not isinstance(d,dict) or not (set(fields)|{"protocol","nonce"} <= set(d) <= set(fields)|{"protocol","nonce"}|set(optional)) or type(d["protocol"]) is not int or d["protocol"]!=1 or d["nonce"]!=nonce:return None
        if not isinstance(d["section"],str) or d["section"] not in SECTIONS:return None
        return d
    except (ValueError,UnicodeError):return None

def art_for(r):
    a=r["art"]
    if a and a[0]=="knowledge":return knowledge_art.illustration(a[1],a[2],1,a[3])[0]
    if a and a[0]=="gift":return collectible_art.illustration(a[1],a[2],1)
    if a and a[0]=="honor":return adventure.keepsake(6,True)
    if a:
        image=engine_extra.art(a)
        if image is not None:return image
    if r["page"]=="gift":return knowledge_art.envelope(2)
    # Original symbolic icon, not an image of the actual record.
    im=Image.new("RGB",(128,72),"#253547");d=ImageDraw.Draw(im)
    colors={"activity":"#88b8a5","notes":"#ababc9","growth:mission":"#8fbfa5","growth:idea":"#c7a6cd"}
    c=a[1] if a and a[0]=="ability" else ({"운동":"#69C8A9","공부":"#79AFFF","독서":"#79AFFF","업무":"#D8ABF4","창작":"#D8ABF4","생활":"#F2D277"}.get(a[1],"#88b8a5") if a and a[0]=="activity" else colors.get(r["page"],"#dfbd7c"))
    d.rectangle((4,4,123,67),outline="#40536a")
    d.polygon([(64,12),(86,36),(64,60),(42,36)],outline=c,width=2)
    d.polygon([(64,24),(76,36),(64,48),(52,36)],fill=c)
    return im

def serve_query(folder,store,day,nonce):
    from .engine_bridge import atomic_json, atomic_replace
    q=read(folder/"journal_query.json",nonce,("section","search","page","selected","serial"),optional=("sort",))
    if not q:return False
    if not isinstance(q["search"],str) or len(q["search"])>100 or not isinstance(q["selected"],str) or len(q["selected"])>80 or type(q["page"]) is not int or not 0<=q["page"]<=100000 or type(q["serial"]) is not int or not 1<=q["serial"]<=100000000:return False
    if q["section"]=="archive":
        if q["search"] not in ("","favorites"):return False
        projection=archive.projection(store,day,q["selected"],q["search"]=="favorites",q["page"])
        atomic_json(folder/"journal_result.json",dict(protocol=1,nonce=nonce,serial=q["serial"],section="archive",day=day,archive=projection))
        return True
    rows=records(store,day,q["section"])
    term=q["search"].strip().casefold()
    all_rows=rows
    if q["section"]=="library" and term.startswith("category:"):
        rows=[r for r in rows if r["tag"].casefold()==term[9:]]
    elif term:rows=[r for r in rows if term in (r["title"]+" "+r["tag"]+" "+r["date"]+" "+r["body"]).casefold()]
    order=q.get("sort","default")
    if not isinstance(order,str) or order not in ("default","title","newest","oldest"):return False
    if order=="title":rows=sorted(rows,key=lambda r:r["title"].casefold())
    elif order in ("newest","oldest"):rows=sorted(rows,key=lambda r:r["date"],reverse=order=="newest")
    total=len(rows);pages=max(1,(total+SIZE-1)//SIZE);page=min(q["page"],pages-1)
    if q["selected"]:
        location=next((i for i,r in enumerate(rows) if r["key"]==q["selected"]),None)
        if location is not None:page=location//SIZE
    subset=rows[page*SIZE:(page+1)*SIZE]
    selected=next((r for r in subset if r["key"]==q["selected"]),subset[0] if subset else None)
    atlas=Image.new("RGB",(128,72*SIZE),"#172232")
    cards=[]
    for i,r in enumerate(subset):
        im=ImageOps.contain(art_for(r).convert("RGB"),(128,72),Image.Resampling.NEAREST)
        atlas.paste(im,((128-im.width)//2,i*72+(72-im.height)//2))
        card={k:r[k] for k in ("key","title","tag","date","status")}
        if "ability" in r:card["ability"]=r["ability"]
        cards.append(card)
    tmp=folder/"journal-art.tmp.png";atlas.save(tmp);atomic_replace(tmp,folder/"journal-art.png")
    detail={k:(selected[k][:20000] if k=="body" else selected[k]) for k in ("key","title","tag","date","status","body")} if selected else {}
    if selected:
        if q["section"] in ("life_museum","proof"):detail["selectable"]=len(selected["body"])<=20000
        detail.update(action_for(q["section"],selected))
        if "answer" in selected:detail["answer"]=selected["answer"][:20000]
        if "activity" in selected:detail["activity"]=selected["activity"]
        if q["section"] in archive.KINDS and archive.present(store,q["section"],selected["key"]):
            detail["favorite"]=[q["section"],selected["key"]] in archive.load(store)
        edit=editable(store,q["section"],selected["key"])
        if edit:detail["edit"]=edit
        for k in ("world_action","world_label","jump"):
            if k in selected:detail[k]=selected[k]
        if q["section"] in engine_extra.FORM_SECTIONS:
            f=engine_extra.form(store,day,q["section"],selected["key"])
            if f:detail["life_form"]=f
        if q["section"] in engine_life.SECTIONS:
            f=engine_life.form(store,day,q["section"],selected["key"])
            if f:detail["life_form"]=f
    # Unfiltered progress is derived from the same records, not new counters.
    summary={}
    if q["section"]=="daily":
        daily=store.rows("SELECT learned FROM knowledge WHERE day=? AND daily=1 AND deleted=0",(day,))
        summary={"done":sum(r["learned"] for r in daily),"target":3,"label":"오늘의 지식"}
    elif q["section"]=="inbox":summary={"done":sum(r["status"]=="도착" for r in all_rows),"target":len(all_rows),"label":"수령 가능"}
    elif q["section"]=="review":summary={"done":sum(r["status"]=="미개봉" for r in all_rows),"target":len(all_rows),"label":"복습 대기"}
    elif q["section"]=="collection":
        from . import core
        categories={r["tag"] for r in all_rows}
        summary={"done":len(categories),"target":len(core.GIFT_CATEGORIES),"label":"수집 분야"}
    elif q["section"]=="library":summary={"done":len(all_rows),"target":0,"label":"발견한 지식"}
    elif q["section"]=="activity":
        ss=life.summary(store,day);summary={"done":ss["days"],"target":0,"label":"누적 활동일","streak":ss["streak"],"minutes":ss["minutes"],"km":ss["km"]}
    elif q["section"]=="character":
        c=character.calculate(store,day);summary={"done":c.total,"target":0,"label":c.title,"next_rank":c.next_rank[1] if c.next_rank else "최고 등급","rank_percent":c.rank_percent}
    new_form=engine_life.form(store,day,q["section"],"") if q["section"] in engine_life.SECTIONS else None
    if q["section"] in engine_extra.FORM_SECTIONS:new_form=engine_extra.form(store,day,q["section"],"")
    graph={}
    if q["section"] in ("map","connection_graph"):
        from . import knowledge_links,core
        learned=knowledge_links.learned(store)
        graph={"nodes":[{"name":cat,"count":sum(r["category"]==cat for r in learned.values())} for cat in core.CATEGORIES],"edges":[{"a":a,"b":b,"count":n} for (a,b),n in knowledge_links.edges(store).items()]}
    atomic_json(folder/"journal_result.json",dict(graph=graph,new_form=new_form,protocol=1,nonce=nonce,serial=q["serial"],section=q["section"],day=day,page=page,pages=pages,total=total,cards=cards,detail=detail,summary=summary))
    return True

def read_open(folder,store,day,nonce):
    q=read(folder/"journal_open.json",nonce,("section","key"))
    if not q or not isinstance(q["key"],str) or len(q["key"])>80:return None
    if not q["key"]:return SECTIONS[q["section"]],None
    r=next((r for r in records(store,day,q["section"]) if r["key"]==q["key"]),None)
    return (r["page"],(q["section"],r["key"])) if r else (SECTIONS[q["section"]],None)


def action_for(section,r):
    if section=="daily" and r["status"]=="학습 대기":return {"action":"learn","expected":0,"action_label":"학습 완료  +10 EXP"}
    if section=="review" and r["status"]=="미개봉":return {"action":"review","expected":0,"action_label":"기억을 깨우는 편지"}
    if section=="inbox" and r["status"]=="도착":return {"action":"claim","expected":0,"action_label":"선물 열기  +10 EXP"}
    if section.startswith("growth"):
        status=r["status"]
        if status=="실천 대기":return {"action":"growth","expected":0,"action_label":"현실 미션 완료  +10 EXP"}
        if status=="추천됨":return {"action":"growth","expected":0,"action_label":"아이디어 채택"}
        if status=="채택됨":return {"action":"growth","expected":1,"action_label":"실제 구현 완료  +10 EXP"}
    return {}

def consume_action(folder,store,day,nonce):
    """Strict session/day/record validation and idempotent existing store operations."""
    from .engine_bridge import atomic_json, atomic_replace
    from . import rpg_ui
    q=read(folder/"journal_action.json",nonce,("section","key","day","action","expected","serial"))
    if not q:return None
    if type(q["serial"]) is not int or not 1<=q["serial"]<=100000000:return None
    if not isinstance(q["key"],str) or not q["key"] or len(q["key"])>80 or not isinstance(q["action"],str) or type(q["expected"]) is not int:return None
    ok=False;message="기록이 변경되었거나 이미 완료됐어요. 다시 확인해 주세요."
    before=store.stats();receipt=None
    if q["day"]==day and q["section"] in archive.KINDS and q["action"]=="favorite_set" and q["expected"] in (0,1):
        try:
            ok=archive.set_favorite(store,q["section"],q["key"],bool(q["expected"]))
            if ok:message="즐겨찾기 추가" if q["expected"] else "즐겨찾기 해제"
        except ValueError as e:message=str(e)
    elif q["day"]==day and q["section"]=="daily" and q["action"]=="learn" and q["expected"]==0:
        rows=store.rows("SELECT id,title,category,subcategory FROM knowledge WHERE CAST(id AS TEXT)=? AND day=? AND deleted=0 AND learned=0",(q["key"],day))
        if rows:
            store.learn(rows[0]["id"],day);ok=True;message="지식 발견 완료";receipt={"kind":"knowledge","title":rows[0]["title"],"category":rows[0]["category"],"art":("knowledge",rows[0]["title"],rows[0]["category"],rows[0]["subcategory"])}
    elif q["day"]==day and q["section"]=="inbox" and q["action"]=="claim" and q["expected"]==0:
        rows=store.rows("SELECT title,category FROM gifts WHERE day=? AND day<=? AND title IS NOT NULL AND claimed=0 AND deleted=0",(q["key"],day))
        if rows:
            store.claim(q["key"]);ok=True;message="소장품 획득 · "+rows[0]["title"];receipt={"kind":"gift","title":rows[0]["title"],"category":rows[0]["category"],"art":("gift",rows[0]["title"],rows[0]["category"])}
    elif q["day"]==day and q["section"]=="review" and q["action"] in ("review_remembered","review_again") and q["expected"]==0:
        rows=[r for r in store.review_rows() if r["letter_day"]==q["key"] and r["letter_day"]<=day and r["result"] is None]
        if rows:
            r=rows[0];ok=store.answer_review(q["key"],q["action"].removeprefix("review_"),day)
            if ok:
                message="복습 완료";receipt={"kind":"review","title":r["title"],"category":r["category"],"art":("knowledge",r["title"],r["category"],r["subcategory"])}
    elif q["day"]==day and q["section"] in ("growth","growth_mission","growth_idea") and q["action"]=="growth":
        record_day,sep,kind=q["key"].partition(":")
        if sep and record_day<=day and kind in ("mission","idea") and (q["section"]=="growth" or q["section"]=="growth_"+kind) and q["expected"] in (0,1):
            ok=store.advance_growth(record_day,kind,q["expected"])
            if ok:message="아이디어 채택 완료" if kind=="idea" and q["expected"]==0 else "성장 퀘스트 완료"
    delta,level_up=rpg_ui.reward_delta(before,store.stats())
    result=dict(protocol=1,nonce=nonce,serial=q["serial"],ok=ok,message=message[:200],xp=delta,level_up=level_up)
    if q["action"]=="favorite_set":result["managed"]=True
    if receipt:
        # Reveal only the already committed item. Use a serial-specific immutable image.
        try:
            im=art_for({"art":receipt.pop("art"),"page":""})
            tmp=folder/f"receipt-{q['serial']}.tmp.png";im.save(tmp);atomic_replace(tmp,folder/f"receipt-{q['serial']}.png")
            receipt["image"]=f"receipt-{q['serial']}.png"
            for old in folder.glob("receipt-*.png"):
                if old.name!=receipt["image"]:
                    try:old.unlink()
                    except OSError:pass
        except (OSError,ValueError):
            receipt.pop("art",None)
        result["receipt"]=receipt
    atomic_json(folder/"journal_action_result.json",result)
    return result


def editable(store,section,key):
    """Send exact fields only for a selected, editable record."""
    if section in ("daily","library"):
        rows=store.rows("SELECT id,title,body,personal FROM knowledge WHERE CAST(id AS TEXT)=? AND learned=1 AND deleted=0",(key,))
        kind="knowledge"
    elif section=="collection":
        rows=store.rows("SELECT day,title,body,personal FROM gifts WHERE day=? AND claimed=1 AND deleted=0",(key,))
        kind="gift"
    else:return None
    if not rows:return None
    r=rows[0];data={k:r[k] for k in ("title","body","personal")}
    # Old unusually large records remain accessible in the legacy editor; no truncation.
    if len(json.dumps(data,ensure_ascii=False).encode("utf-8"))>180000:return None
    data["revision"]=hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True).encode("utf-8")).hexdigest()
    return data

def consume_edit(folder,store,day,nonce,source_pending=()):
    from .engine_bridge import atomic_json, atomic_replace
    q=read(folder/"journal_edit.json",nonce,("section","key","day","operation","revision","title","body","personal","serial"),limit=220000)
    if not q:return None
    if type(q["serial"]) is not int or not 1<=q["serial"]<=100000000:return None
    if any(not isinstance(q[k],str) for k in ("key","operation","revision","title","body","personal","day")):return None
    if len(q["key"])>80 or len(q["revision"])!=64 or q["operation"] not in ("edit","delete"):return None
    ok=False;message="기록이 변경되었어요. 다시 열고 확인해 주세요."
    current=editable(store,q["section"],q["key"]) if q["day"]==day else None
    if current and current["revision"]==q["revision"]:
        kind="gift" if q["section"]=="collection" else "knowledge"
        key=q["key"] if kind=="gift" else int(q["key"])
        try:
            if q["operation"]=="delete":
                ok=store.delete_record(kind,key);message="기록 삭제 완료 · 획득 경험치 유지"
            elif kind=="knowledge" and key in source_pending and q["title"].strip()!=current["title"]:
                message="출처 조회가 완료된 후 제목을 변경해 주세요."
            else:
                ok=store.edit_record(kind,key,q["title"],q["body"],q["personal"]);message="기록 수정 완료"
        except ValueError as exc:message=str(exc)
    result=dict(protocol=1,nonce=nonce,serial=q["serial"],ok=ok,message=message[:200],xp=0,level_up=False,managed=True)
    atomic_json(folder/"journal_action_result.json",result)
    return result
