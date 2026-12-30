"""Native projections for world records; no new data or reward system."""
import json
from datetime import date
from . import core, knowledge_links, daily_event, festivals, discoveries, companion, adventure, footprints, life_report, life_expansion, portfolio, life_museum

SECTIONS=("map","connections","connection_graph","festivals","daily_event","event_journal","discoveries","adventure","footprints","life_report","life_museum","proof","companion","milestones")
FORM_SECTIONS=("connections","companion")

def entries(store,day,section,row):
    if section=="map":
        learned=knowledge_links.learned(store);edges=knowledge_links.edges(store)
        results=[]
        for cat in core.CATEGORIES:
            known=[r for r in learned.values() if r["category"]==cat]
            connected=[f"{b if a==cat else a} · {n}개" for (a,b),n in edges.items() if cat in (a,b)]
            results.append(row(cat,cat,"지식 행성","",f"발견 {len(known)}개","\n".join(r["title"] for r in known[:30])+"\n\n직접 만든 분야 연결\n"+("\n".join(connected) or "아직 연결이 없어요."),"map",("planet",cat)))
        return results
    if section in ("connections","connection_graph"):
        learned=knowledge_links.learned(store)
        return [row(r["id"],r["name"]," ↔ ".join(r["categories"]),r["day"],"연결 기록","\n".join(f"{t} · {c}"+(" (현재 미등록)" if i not in learned else "") for i,t,c in zip(r["pair"],r["titles"],r["categories"]))+"\n\n"+r["body"],"connections",("link",)) for r in reversed(knowledge_links.load(store)["rows"])]
    if section=="festivals":
        d=festivals.load(store);active=festivals.periods(day,d["birthday"]);result=[]
        for f in festivals.ITEMS:
            dates=festivals.collected(d,f.key);available=f.key in active and active[f.key] not in d["claims"]
            r=row(f.key,f.title,f.period,"","참여 가능" if available else "수령 완료" if active.get(f.key) in d["claims"] else "기간 외",f.greeting+"\n\n기념품: "+f.souvenir+"\n"+f"수집 {len(dates)}회\n"+"\n".join(dates[-20:]),"festivals",("festival",f.key,bool(dates)))
            if available:r["world_action"]="festival";r["world_label"]="축제 참여"
            result.append(r)
        return result
    if section=="daily_event":
        e,entry,_,status=daily_event.state(store,day);rarity,_,amount=daily_event.RARITIES[e.rarity]
        result=[]
        for i,c in enumerate(e.choices):
            p=daily_event.progress(store,day,c);selected=bool(entry and entry["choice"]==i)
            r=row(str(i),c.label,e.title,day,f"{min(p,c.amount)}/{c.amount}{c.unit}"+(" · 선택됨" if selected else ""),e.story+f"\n\n{rarity} · {status}\n보상: {e.souvenir} · 별빛 조각 +{amount}\n이미 오늘 완료한 활동도 인정됩니다.","daily_event",("event",e.key))
            r["jump"]=c.target
            if not entry or not entry["claimed"]:
                if selected and p>=c.amount:r["world_action"]="event_claim";r["world_label"]="특별 보상 받기"
                elif not selected:r["world_action"]="event_choose";r["world_label"]="이 길 선택"
            result.append(r)
        return result
    if section=="event_journal":
        count,shards=daily_event.collection(daily_event.load(store))
        return [row(e.key,e.souvenir if count[e.key] else "미발견 기념품",daily_event.RARITIES[e.rarity][0],"",f"{count[e.key]}회",e.title+f"\n\n별빛 조각 총 {shards}개","event_journal",("event",e.key) if count[e.key] else None) for e in daily_event.EVENTS]
    if section=="discoveries":
        p=discoveries.load(store);counts=discoveries.collection(p);item,_,clue=discoveries.today(day)
        return [row(i.key,i.title if counts[i.key] else "미발견","발견 도감","",f"{len(counts[i.key])}회",((i.description+"\n"+"\n".join(counts[i.key][-20:])) if counts[i.key] else "마을에서 발견해 보세요.")+"\n\n오늘의 단서: "+clue,"discoveries",("discovery",i.key,bool(counts[i.key]))) for i in discoveries.ITEMS]
    if section in ("adventure","milestones"):
        d=adventure.overview(store,day);s=d["summary"];c=d["character"]
        result=[row(str(i),m["title"],m["reward"],"","해금" if m["unlocked"] else "잠김",f"{m['value']}/{m['target']} {m['unit']}","adventure",("milestone",i,m["unlocked"])) for i,m in enumerate(d["milestones"])]
        if section=="milestones":
            return [row(str(i),m["title"],"성장 배지","","달성" if m["achieved"] else "진행 중",f"{m['value']}/{m['target']} {m['unit']}","honor",("milestone",i%8,m["achieved"])) for i,m in enumerate(life_expansion.milestone_rows(store,day))]
        quests="\n".join(q.title+" · "+q.progress for q in d["quests"])
        result.insert(0,row("today","오늘의 여정",c.title,day,footprints.clock(store,day).label,quests+f"\n\n누적 기록일 {s['days']}일 · 연속 {s['streak']}일\n별빛 조각 {d['shards']}개","adventure"))
        return result
    if section=="footprints":
        c=footprints.clock(store,day);index=footprints.index(store,day)
        result=[row("clock",c.label,"제2의 인생",day,"시작일 "+(c.start.isoformat() if c.start else "미확인"),f"다음 기념일: {c.next_milestone or '미정'}일차\n누적 기록 날짜: {len(index)}일","footprints")]
        result += [row(d.isoformat(),d.isoformat(),"인생 기록",d.isoformat(),f"현실 {footprints.totals(v)[0]} · 가상 {footprints.totals(v)[1]}","\n".join(f"{footprints.LABELS[k]} · {v.get(k,0)}" for k in footprints.LABELS if v.get(k,0)),"footprints") for d,v in sorted(index.items(),reverse=True)]
        return result
    if section=="life_report":
        ledger=life_report.Ledger(store,day);result=[]
        # A bounded list of recent monthly/yearly periods; old calendar remains available.
        for mode,n in (("month",24),("year",20)):
            when=life_report.anchor(ledger.today,mode)
            for i in range(n):
                if when<life_report.anchor(ledger.earliest,mode):break
                r=ledger.report(mode,when);body=life_report.exhibit(r)
                if r.previous:body+=f"\n\n이전 비교 · 기록일 {r.previous.days}일 / 지식 {r.previous.learn}개 / {life_report.time_text(r.previous.minutes)}"
                body+="\n\n기간별 기록\n"+"\n".join(f"{b.label} · {'미래' if b.future else f'{b.days}일 / {b.learn}개 / {life_report.time_text(b.minutes)}'}" for b in r.buckets)
                result.append(row(mode+":"+when.isoformat(),r.title,"월간 결산" if mode=="month" else "연간 결산",r.end.isoformat(),f"기록일 {r.current.days}일",body,"life_report"))
                prev=life_report.shift(when,mode,-1)
                if prev==when:break
                when=prev
        return result
    if section in ("life_museum","proof"):
        items=life_museum.candidates(store,day) if section=="life_museum" else portfolio.candidates(store,day)
        return [row(i.key,i.title,i.section,"","비공개 후보",i.body,section) for i in items]
    if section=="companion":
        p=companion.load(store);n,stage,target=companion.bond(p)
        result=[]
        for act,label in (("pet","쓰다듬기"),("play","함께 놀기"),("greet","인사하기")):
            r=row(act,label,p["name"],day,stage,f"함께한 {n}일 · 다음 {target or '최고 단계'}\n"+("오늘 교감 완료" if day in p["days"] else "오늘 함께할 수 있어요.")+"\n하루 한 번 교감 기록 · EXP나 재화 변화 없음.","companion",("dog",act))
            r["world_action"]="companion";r["world_label"]=label
            result.append(r)
        return result
    return []

def art(a):
    if a[0]=="festival":return festivals.sprite(a[1],a[2])
    if a[0]=="discovery":return discoveries.sprite(a[1],a[2])
    if a[0]=="event":return daily_event.illustration(a[1])
    if a[0]=="milestone":return adventure.keepsake(a[1],a[2])
    if a[0]=="dog":return companion.pose_sprite(a[1] if a[1] in ("pet","play") else "sit")
    if a[0]=="planet":
        from PIL import Image,ImageDraw
        import hashlib
        im=Image.new("RGB",(128,72),"#111b31");d=ImageDraw.Draw(im);h=hashlib.sha256(a[1].encode()).digest()
        for i in range(30):d.point((h[i%32]%128,(h[(i+7)%32]+i*71)%72),fill="#aab9c9")
        c=tuple(90+x%125 for x in h[:3]);d.ellipse((43,15,85,57),fill=c,outline="#f1d7a7",width=2);d.arc((32,26,96,48),0,180,fill="#d3ba82",width=2);return im
    return None

def raw(store,section,key):
    if section=="companion":return companion.load(store) if key=="pet" else None
    if section=="connections":return next((r for r in knowledge_links.load(store)["rows"] if r["id"]==key),None)
    return None

def form(store,day,section,key):
    from .engine_life import field
    from .engine_activity import revision
    r=raw(store,section,key) if key else None
    if section=="companion":
        if r is None:return None
        return dict(key=key,revision=revision(r),fields=[field("name","동행 이름",limit=16)],values={"name":r["name"]},can_delete=False,label="동행 이름")
    if section!="connections" or (key and not r):return None
    learned=knowledge_links.learned(store)
    # Keep large libraries in the legacy searchable editor, rather than truncating selectable records.
    if len(learned)>1500:return None
    choices={i:f"{i} · {x['category']} · {x['title'][:160]}" for i,x in learned.items()}
    if r:
        for i in r["pair"]:choices.setdefault(i,f"{i} · (현재 미등록)")
    pair=r["pair"] if r else knowledge_links.recommend(learned)
    if not pair:return None
    opts=list(choices.values())
    if len(json.dumps(opts,ensure_ascii=False).encode("utf-8"))>180000:return None
    fields=[field("first","첫 번째 지식",choices=opts),field("second","두 번째 지식",choices=opts),field("name","연결 이름",limit=80),field("body","공통점·차이점·나의 생각",limit=1000,multiline=True)]
    return dict(key=key,revision=revision(r) if r else "",fields=fields,values={"first":choices[pair[0]],"second":choices[pair[1]],"name":r["name"] if r else "","body":r["body"] if r else ""},can_delete=bool(r),label="지식 연결")

def mutate_form(store,day,section,op,key,rev,values):
    from .engine_activity import revision
    r=raw(store,section,key) if key else None
    if op=="create":
        if key or rev or section!="connections":raise ValueError("새 기록 요청 오류")
    elif not r or revision(r)!=rev:raise ValueError("기록이 변경되었어요.")
    if section=="companion":
        if op!="edit" or set(values)!={"name"}:raise ValueError("이름 수정 요청 오류")
        companion.rename(store,values["name"]);return "동행 이름 저장 완료"
    if section!="connections":raise ValueError("잘못된 종류")
    if op=="delete":
        if values or not knowledge_links.delete(store,key):raise ValueError("연결을 찾을 수 없습니다.")
        return "연결 삭제 완료 · 원래 지식 유지"
    if set(values)!={"first","second","name","body"}:raise ValueError("입력 항목 오류")
    try:pair=[int(values[k].split(" · ",1)[0]) for k in ("first","second")]
    except ValueError:raise ValueError("지식을 선택해 주세요.") from None
    knowledge_links.save_link(store,pair,values["name"],values["body"],day,key or None)
    return "지식 연결 저장 완료"

def consume(folder,store,day,nonce):
    from .engine_journal import read
    from .engine_bridge import atomic_json
    from .engine_activity import revision
    q=read(folder/"world_action.json",nonce,("section","key","day","action","serial"))
    if not q or type(q["serial"]) is not int or not 1<=q["serial"]<=100000000 or any(not isinstance(q[k],str) for k in ("key","day","action")):return None
    latest=folder/"world_serial.json"
    try:
        prior=json.loads(latest.read_text(encoding="utf-8"))
        if prior.get("nonce")==nonce and int(prior["serial"])>=q["serial"]:return None
    except (OSError,ValueError,KeyError,TypeError):pass
    atomic_json(latest,{"nonce":nonce,"serial":q["serial"]})
    result=dict(protocol=1,nonce=nonce,serial=q["serial"],ok=False,message="이미 완료되었거나 조건을 확인해 주세요.",xp=0,level_up=False,managed=True)
    if q["day"]==day:
        try:
            section,key,action=q["section"],q["key"],q["action"];ok=False
            if section=="festivals" and action=="festival" and key in festivals.BY_KEY:ok=festivals.claim(store,day,key)
            elif section=="daily_event" and key in ("0","1"):
                entry=daily_event.load(store).get(day)
                if action=="event_choose":ok=daily_event.choose(store,day,int(key),day)
                elif action=="event_claim" and entry and entry["choice"]==int(key):ok=daily_event.claim(store,day,day)
            elif section=="companion" and action=="companion" and key in companion.ACTIONS:
                companion.interact(store,day,key);ok=True
            if ok:result.update(ok=True,message="기록 완료 · 게임 보상 및 교감 반영")
        except ValueError as ex:result["message"]=str(ex)[:200]
    atomic_json(folder/"journal_action_result.json",result)
    return result
