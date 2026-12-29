"""Read-only, session-scoped journal projection. All writes stay in Python."""
import json
from PIL import Image, ImageDraw, ImageOps
from . import knowledge_art, collectible_art, life, life_expansion, adventure

SIZE=6
SECTIONS={"daily":"learn","library":"library","collection":"collection","growth":"growth","honor":"honor","activity":"activity","notes":"notes","features":"feature_atlas"}
FEATURES=(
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
    if section=="collection":
        return [row(r["day"],r["title"],r["category"],r["day"],"수집 완료",r["body"]+("\n\n나의 기록\n"+r["personal"] if r["personal"] else ""), "collection",("gift",r["title"],r["category"])) for r in store.rows("SELECT * FROM gifts WHERE claimed=1 AND deleted=0 ORDER BY day DESC")]
    if section=="growth":
        return [row(r["day"]+":"+r["kind"],r["title"],"현실 미션" if r["kind"]=="mission" else "발전 아이디어",r["day"],("실천 대기","실천 완료")[r["progress"]] if r["kind"]=="mission" else ("추천됨","채택됨","구현 완료")[r["progress"]],r["body"]+"\n\n실행 단계\n"+r["action"],"growth:"+r["kind"]) for r in store.rows("SELECT * FROM growth WHERE day<=? ORDER BY day DESC,kind DESC",(day,))]
    if section=="honor":
        return [row(r["id"],r["title"],r["category"],r["day"],"나의 업적",r["body"],"honor",("honor",)) for r in sorted(life_expansion.load(store)["honors"],key=lambda r:r["day"],reverse=True)]
    if section=="activity":
        return [row(r["id"],r["title"],r["category"],r["day"],f'{r["minutes"]}분'+(f' · {r["km"]:g}km' if r["km"] else ""),r["note"] or "메모 없음","activity") for r in sorted(life.load(store)["activities"],key=lambda r:r["day"],reverse=True)]
    if section=="notes":
        return [row(r["id"],r["body"].splitlines()[0][:100] if r["body"].splitlines() else "생각 기록","생각",r["created"][:10],"개인 기록",r["body"],"notes") for r in store.rows("SELECT * FROM notes WHERE deleted=0 ORDER BY id DESC")]
    if section=="features":
        return [row(k,t,c,"","기능 열기",b,k) for k,t,c,b in FEATURES]
    return []

def read(path,nonce,fields):
    try:
        if not path.is_file() or path.is_symlink() or path.stat().st_size>4096:return None
        d=json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(d,dict) or set(d)!=set(fields)|{"protocol","nonce"} or type(d["protocol"]) is not int or d["protocol"]!=1 or d["nonce"]!=nonce:return None
        if not isinstance(d["section"],str) or d["section"] not in SECTIONS:return None
        return d
    except (OSError,ValueError,UnicodeError):return None
    finally:
        try:path.unlink(missing_ok=True)
        except OSError:pass

def art_for(r):
    a=r["art"]
    if a and a[0]=="knowledge":return knowledge_art.illustration(a[1],a[2],1,a[3])[0]
    if a and a[0]=="gift":return collectible_art.illustration(a[1],a[2],1)
    if a and a[0]=="honor":return adventure.keepsake(6,True)
    # Original symbolic icon, not an image of the actual record.
    im=Image.new("RGB",(128,72),"#253547");d=ImageDraw.Draw(im)
    colors={"activity":"#88b8a5","notes":"#ababc9","growth:mission":"#8fbfa5","growth:idea":"#c7a6cd"}
    c=colors.get(r["page"],"#dfbd7c")
    d.rectangle((4,4,123,67),outline="#40536a")
    d.polygon([(64,12),(86,36),(64,60),(42,36)],outline=c,width=2)
    d.polygon([(64,24),(76,36),(64,48),(52,36)],fill=c)
    return im

def serve_query(folder,store,day,nonce):
    from .engine_bridge import atomic_json
    q=read(folder/"journal_query.json",nonce,("section","search","page","selected","serial"))
    if not q:return False
    if not isinstance(q["search"],str) or len(q["search"])>100 or not isinstance(q["selected"],str) or len(q["selected"])>80 or type(q["page"]) is not int or not 0<=q["page"]<=100000 or type(q["serial"]) is not int or not 1<=q["serial"]<=100000000:return False
    rows=records(store,day,q["section"])
    term=q["search"].strip().casefold()
    if term:rows=[r for r in rows if term in (r["title"]+" "+r["tag"]+" "+r["body"]).casefold()]
    total=len(rows);pages=max(1,(total+SIZE-1)//SIZE);page=min(q["page"],pages-1)
    subset=rows[page*SIZE:(page+1)*SIZE]
    selected=next((r for r in subset if r["key"]==q["selected"]),subset[0] if subset else None)
    atlas=Image.new("RGB",(128,72*SIZE),"#172232")
    cards=[]
    for i,r in enumerate(subset):
        im=ImageOps.contain(art_for(r).convert("RGB"),(128,72),Image.Resampling.NEAREST)
        atlas.paste(im,((128-im.width)//2,i*72+(72-im.height)//2))
        cards.append({k:r[k] for k in ("key","title","tag","date","status")})
    tmp=folder/"journal-art.tmp.png";atlas.save(tmp);tmp.replace(folder/"journal-art.png")
    atomic_json(folder/"journal_result.json",dict(protocol=1,nonce=nonce,serial=q["serial"],section=q["section"],page=page,pages=pages,total=total,cards=cards,detail={k:(selected[k][:20000] if k=="body" else selected[k]) for k in ("key","title","tag","date","status","body")} if selected else {}))
    return True

def read_open(folder,store,day,nonce):
    q=read(folder/"journal_open.json",nonce,("section","key"))
    if not q or not isinstance(q["key"],str) or len(q["key"])>80:return None
    if not q["key"]:return SECTIONS[q["section"]],None
    r=next((r for r in records(store,day,q["section"]) if r["key"]==q["key"]),None)
    return (r["page"],(q["section"],r["key"])) if r else (SECTIONS[q["section"]],None)
