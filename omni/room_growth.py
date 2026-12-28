"""Optional room customization nested in the synchronized appearance record."""
from dataclasses import dataclass
from functools import lru_cache
from PIL import Image,ImageDraw
from . import life_expansion

SHELVES=(146,190,231,284,326)
X_MIN,X_MAX=161,213
OUTFITS={"rank":("성장 기본 의상",0,None),"forest":("숲길의 여행복",0,("#527b62","#91bc8f")),"indigo":("별밤의 코트",120,("#465b91","#8da8df")),"amber":("황금빛 탐험복",450,("#a4703b","#ebba72"))}
TIERS=((0,0,"작은 서재"),(120,2,"기념 전시실"),(450,4,"확장 전시실"),(800,6,"별빛 기록관"))

def empty():return {"positions":{},"outfit":"rank","exhibits":[None]*6}
def validate(data):
    from . import decor
    if not isinstance(data,dict) or set(data)!={"positions","outfit","exhibits"}:raise ValueError("서재 확장 설정 오류")
    if not isinstance(data["outfit"],str) or data["outfit"] not in OUTFITS:raise ValueError("의상 설정 오류")
    pos=data["positions"]
    if not isinstance(pos,dict) or set(pos)-set(decor.BY_KEY):raise ValueError("장식 위치 오류")
    for xy in pos.values():
        if not isinstance(xy,list) or len(xy)!=2 or any(type(v) is not int for v in xy) or not X_MIN<=xy[0]<=X_MAX or xy[1] not in SHELVES:raise ValueError("장식 배치 범위 오류")
    ids=data["exhibits"]
    if not isinstance(ids,list) or len(ids)!=6 or any(x is not None and not life_expansion.valid_id(x) for x in ids) or len([x for x in ids if x])!=len(set(x for x in ids if x)):raise ValueError("업적 전시 설정 오류")
    return data

def load(store):
    from . import decor
    return decor.load(store).get("room_growth",empty())
def tier(total):return max((t for t in TIERS if total>=t[0]),key=lambda t:t[0])
def outfit(appearance,total):
    key=appearance.get("room_growth",empty())["outfit"]
    return key if total>=OUTFITS[key][1] else "rank"
def set_outfit(store,key,total):
    from . import decor
    if key not in OUTFITS or total<OUTFITS[key][1]:raise ValueError("아직 해금되지 않은 의상입니다.")
    a=decor.load(store);d=a.get("room_growth",empty());d["outfit"]=key;a["room_growth"]=d;decor.save(store,a)

# 42px sprites include transparent padding. Retain the original 41px
# spacing between the middle and lower shelf without an apparent overlap.
def clash(a,b):return abs(a[0]-b[0])<40 and abs(a[1]-b[1])<40
def plan(appearance,total):
    from . import decor
    positions=appearance.get("room_growth",empty())["positions"]
    # Explicit placements first; defaults and newly equipped replacements fill
    # remaining free shelf spots without erasing the stored custom layout.
    result={}
    keys=decor.equipped(appearance,total)
    for key in sorted(keys,key=lambda k:k not in positions):
        default=decor.POSITIONS[decor.BY_KEY[key].slot];want=tuple(positions.get(key,default))
        candidates=[want,default]+[(x,y) for y in SHELVES for x in (187,X_MIN,X_MAX)]
        result[key]=next(p for p in candidates if not any(clash(p,q) for q in result.values()))
    return result

def composition(appearance,total):return tuple((key,*pos) for key,pos in plan(appearance,total).items())
def move(store,key,x,y,total):
    from . import decor
    a=decor.load(store);placed=plan(a,total)
    if key not in placed:raise ValueError("배치한 장식만 이동할 수 있습니다.")
    if not (X_MIN-21<=x<=X_MAX+21 and min(SHELVES)-28<=y<=max(SHELVES)+28):raise ValueError("책장 내부에 놓아 주세요.")
    target=(max(X_MIN,min(X_MAX,round(x))),min(SHELVES,key=lambda p:abs(p-y)))
    if any(clash(target,p) for k,p in placed.items() if k!=key):raise ValueError("다른 장식과 겹치지 않게 배치해 주세요.")
    data=a.get("room_growth",empty());data["positions"]={k:list(p) for k,p in placed.items()}
    data["positions"][key]=list(target);a["room_growth"]=data;decor.save(store,a)
    return target

def exhibits(store,total):
    honors={r["id"]:r for r in life_expansion.load(store)["honors"]}
    d=load(store)
    return [(i,honors.get(ident),ident) for i,ident in enumerate(d["exhibits"][:tier(total)[1]])]

def set_exhibit(store,slot,ident,total):
    from . import decor
    if type(slot) is not int or not 0<=slot<tier(total)[1]:raise ValueError("잠긴 전시 공간입니다.")
    a=decor.load(store);d=a.get("room_growth",empty())
    if ident is not None:
        if not any(r["id"]==ident for r in life_expansion.load(store)["honors"]):raise ValueError("현재 기록된 업적을 선택해 주세요.")
        if ident in d["exhibits"] and d["exhibits"][slot]!=ident:raise ValueError("이미 전시 중인 업적입니다.")
    d["exhibits"][slot]=ident;a["room_growth"]=d;decor.save(store,a)

@lru_cache(maxsize=12)
def gallery_art(capacity,phase):
    """Original compact pixel exhibit annex, distinct from the unchanged study."""
    im=Image.new("RGB",(320,184),"#344150");d=ImageDraw.Draw(im)
    wall="#6d594c" if phase!="밤" else "#403b42";wood="#674936";gold="#ddb878";floor="#8b6650" if phase!="밤" else "#594838"
    d.rectangle((0,0,319,120),fill=wall)
    for y in range(0,121,16):d.line((0,y,319,y),fill="#4c4041")
    for x in (0,105,213,319):d.rectangle((x-3,0,x+3,122),fill=wood)
    d.polygon([(0,120),(319,120),(319,183),(0,183)],fill=floor)
    for y in range(120,184,9):d.line((0,y,319,y),fill=wood)
    for i in range(8):d.line((160+(i-4)*27,120,160+(i-4)*50,184),fill=wood)
    d.rectangle((0,116,319,121),fill=wood)
    for x in (8,311):
        d.rectangle((x-5,15,x+5,43),fill="#392d30");d.rectangle((x-3,22,x+3,37),fill=gold)
    d.rectangle((111,3,208,18),fill=wood,outline=gold)
    for i in range(capacity):
        x=32+i%3*106;y=45+i//3*62
        d.rectangle((x-21,y-16,x+21,y+22),fill="#302e35",outline=gold,width=2)
        d.rectangle((x-16,y-11,x+16,y+17),fill="#514c50")
        d.rectangle((x-25,y+22,x+25,y+29),fill=wood)
    return im
