"""Session-scoped study customization. All writes use existing appearance APIs."""
import hashlib
import json
from PIL import Image, ImageDraw
from . import art, character, decor, room_growth, life_expansion, village, adventure

TABS=("decor","wardrobe","room_gallery")
PAGE_SIZE=20

def revision(appearance,total):
    return hashlib.sha256(json.dumps([appearance,total],ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def read(path,nonce,fields):
    # Match journal bridge semantics: a transient Windows file lock must
    # neither discard an unread request nor allow an action to be replayed.
    try:
        if not path.is_file() and not path.is_symlink():return None
        invalid=path.is_symlink() or path.stat().st_size>4096
        raw=None if invalid else path.read_text(encoding="utf-8")
    except UnicodeError:
        raw=None
    except OSError:
        return None
    try:path.unlink()
    except OSError:return None
    if raw is None:return None
    try:
        q=json.loads(raw)
        if not isinstance(q,dict) or set(q)!=set(fields)|{"protocol","nonce"} or type(q["protocol"]) is not int or q["protocol"]!=1 or q["nonce"]!=nonce:return None
        if type(q["serial"]) is not int or not 1<=q["serial"]<=100000000 or q["tab"] not in TABS:return None
        return q
    except (ValueError,TypeError,UnicodeError):return None

def image_file(folder,name,image):
    from .engine_bridge import atomic_replace
    temp=folder/(name+".tmp.png");image.save(temp);atomic_replace(temp,folder/(name+".png"))

def projection(store,day,tab,page):
    c=character.calculate(store,day);a=decor.load(store);total=c.total
    owned=decor.unlocked(total);placed=room_growth.plan(a,total)
    active=room_growth.outfit(a,total)
    _,capacity,tier=room_growth.tier(total)
    next_tier=next((t for t in room_growth.TIERS if t[0]>total),None)
    result={"day":day,"tab":tab,"revision":revision(a,total),"total":total,"tier":tier,"capacity":capacity,
            "next_tier":{"name":next_tier[2],"threshold":next_tier[0]} if next_tier else {},
            "unlocked":len(owned),"placed":len(placed),"items":[],"positions":placed,"page":0,"pages":1}
    if tab=="decor":
        result["items"]=[{"key":i.key,"name":i.name,"threshold":i.threshold,"description":i.description,
                         "unlocked":i.key in owned,"active":i.key in placed} for i in decor.ITEMS]
    elif tab=="wardrobe":
        result["items"]=[{"key":key,"name":name,"threshold":threshold,"unlocked":total>=threshold,"active":active==key,
                          "description":"마을을 걷는 탐험 아바타의 외투"} for key,(name,threshold,_) in room_growth.OUTFITS.items()]
    else:
        honors=sorted(life_expansion.load(store)["honors"],key=lambda r:r["day"],reverse=True)
        pages=max(1,(len(honors)+PAGE_SIZE-1)//PAGE_SIZE);page=min(page,pages-1)
        result.update(page=page,pages=pages,honors=[{"id":r["id"],"title":r["title"],"day":r["day"]} for r in honors[page*PAGE_SIZE:(page+1)*PAGE_SIZE]],
                      slots=[{"index":i,"id":ident or "","title":r["title"] if r else ("삭제된 업적" if ident else "빈 전시 공간")} for i,r,ident in room_growth.exhibits(store,total)])
    return result,a,c

def serve(folder,store,day,nonce,phase,season):
    from .engine_bridge import atomic_json
    q=read(folder/"studio_query.json",nonce,("tab","serial","page"))
    if not q or type(q["page"]) is not int or not 0<=q["page"]<=100000:return False
    result,a,c=projection(store,day,q["tab"],q["page"])
    tab=q["tab"]
    sheet=Image.new("RGBA",(64,64*6))
    if tab=="decor":
        with Image.open(art.BASE/("room_female_atlas.webp" if a["gender"]=="female" else "room_atlas.webp")) as atlas:
            preview=art.room_panel(atlas,phase,season,decorations=room_growth.composition(a,c.total))
        for i,item in enumerate(decor.ITEMS):sheet.alpha_composite(decor.sprite(item.key).resize((64,64),Image.Resampling.NEAREST),(0,i*64))
    elif tab=="wardrobe":
        preview=Image.new("RGBA",(768,512),"#182331")
        draw=ImageDraw.Draw(preview);draw.rectangle((248,64,519,433),fill="#253549",outline="#b58f59",width=3)
        avatar=village.sprite(a["gender"],c.rank,"down",0,room_growth.outfit(a,c.total)).resize((320,320),Image.Resampling.NEAREST)
        preview.alpha_composite(avatar,(224,84))
        for i,key in enumerate(room_growth.OUTFITS):
            sheet.alpha_composite(village.sprite(a["gender"],c.rank,"down",0,key).resize((64,64),Image.Resampling.NEAREST),(0,i*64))
    else:
        preview=room_growth.gallery_art(result["capacity"],phase).copy()
        draw=ImageDraw.Draw(preview)
        for i,r,_ in room_growth.exhibits(store,c.total):
            x=32+i%3*106;y=45+i//3*62
            if r:
                badge=adventure.keepsake(i,True).resize((30,30),Image.Resampling.NEAREST)
                preview.paste(badge,(x-15,y-10),badge)
            else:draw.rectangle((x-10,y-5,x+10,y+15),outline="#b0997b")
    image_file(folder,"studio-preview",preview)
    image_file(folder,"studio-items",sheet)
    atomic_json(folder/"studio_result.json",dict(result,protocol=1,nonce=nonce,serial=q["serial"]))
    return True

def consume(folder,store,day,nonce):
    from .engine_bridge import atomic_json
    q=read(folder/"studio_action.json",nonce,("tab","serial","day","revision","operation","key","x","y","slot","honor"))
    if not q or any(not isinstance(q[k],str) for k in ("day","revision","operation","key","honor")) or any(type(q[k]) is not int for k in ("x","y","slot")):return None
    result=dict(protocol=1,nonce=nonce,serial=q["serial"],ok=False,message="기록이 변경되었어요. 다시 확인해 주세요.",xp=0,managed=True)
    # Old action serials cannot be replayed; no extra points or tokens awarded.
    last=folder/"studio_serial.json"
    try:
        prev=json.loads(last.read_text(encoding="utf-8"))
        if prev.get("nonce")==nonce and prev["serial"]>=q["serial"]:return None
    except (OSError,ValueError,KeyError,TypeError):pass
    atomic_json(last,{"nonce":nonce,"serial":q["serial"]})
    total=character.calculate(store,day).total;a=decor.load(store)
    if q["day"]==day and q["revision"]==revision(a,total):
        try:
            op=q["operation"];key=q["key"]
            if q["tab"]=="decor" and op in ("equip","remove"):
                if key not in decor.BY_KEY or key not in decor.unlocked(total):raise ValueError("아직 해금되지 않은 장식입니다.")
                active=key in decor.equipped(a,total)
                if active!=(op=="equip"):decor.toggle(store,key,total)
                message="장식 배치 완료" if op=="equip" else "장식 해제 완료"
            elif q["tab"]=="decor" and op=="move":
                room_growth.move(store,key,q["x"],q["y"],total);message="장식 위치 저장 완료"
            elif q["tab"]=="wardrobe" and op=="outfit":
                room_growth.set_outfit(store,key,total);message="탐험 의상 변경 완료"
            elif q["tab"]=="room_gallery" and op in ("exhibit","clear"):
                room_growth.set_exhibit(store,q["slot"],q["honor"] if op=="exhibit" else None,total);message="업적 전시 설정 완료"
            else:raise ValueError("올바르지 않은 꾸미기 요청입니다.")
            result.update(ok=True,message=message)
        except ValueError as exc:result["message"]=str(exc)
    atomic_json(folder/"studio_action_result.json",result)
    return result
