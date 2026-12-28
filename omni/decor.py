"""Account appearance and deterministic growth rewards. No spendable currency."""
import json
from dataclasses import dataclass
from functools import lru_cache
from PIL import Image, ImageDraw, ImageEnhance
from . import companion, discoveries, room_growth, knowledge_links, festivals

KEY="appearance_v1"
GENDERS={"male":"남성","female":"여성"}
@dataclass(frozen=True)
class Item:
    key:str
    name:str
    slot:str
    threshold:int
    description:str

ITEMS=(
    Item("books","첫 발견의 책","upper",15,"서재의 첫 번째 성장 보상"),
    Item("plant","푸른 새싹","middle",40,"꾸준한 일상에서 피어난 생명"),
    Item("globe","여행자의 지구본","lower",120,"탐험의 시작을 기념하는 장식"),
    Item("tomes","별빛 전집","upper",250,"금빛 문양을 새긴 탐구자의 책"),
    Item("hourglass","시간의 모래시계","middle",450,"쌓아 온 시간의 상징"),
    Item("trophy","은하의 트로피","lower",800,"오랜 성장의 기념품"),
)
BY_KEY={i.key:i for i in ITEMS}
POSITIONS={"upper":(187,146),"middle":(187,190),"lower":(187,231)}

def decode(raw):
    if not raw:return {"gender":"male","equipped":{}}
    data=json.loads(raw)
    if not isinstance(data,dict) or not {"gender","equipped"}<=set(data) or set(data)-{"gender","equipped","companion","exploration","room_growth","knowledge_links","festivals"} or data["gender"] not in GENDERS or not isinstance(data["equipped"],dict):
        raise ValueError("꾸미기 설정 형식 오류")
    for slot,key in data["equipped"].items():
        if not isinstance(key,str) or key not in BY_KEY or BY_KEY[key].slot!=slot:raise ValueError("가구 설정 오류")
    if "companion" in data:companion.validate(data["companion"])
    if "exploration" in data:discoveries.validate(data["exploration"])
    if "room_growth" in data:room_growth.validate(data["room_growth"])
    if "knowledge_links" in data:knowledge_links.validate(data["knowledge_links"])
    if "festivals" in data:festivals.validate(data["festivals"])
    return data

def load(store):return decode(store.get(KEY))

def save(store,data):
    raw=json.dumps(data,ensure_ascii=False,separators=(",",":"))
    decode(raw);store.set(KEY,raw)

def set_gender(store,gender):
    if gender not in GENDERS:raise ValueError("캐릭터 선택 오류")
    data=load(store);data["gender"]=gender;save(store,data)

def unlocked(total):return tuple(i.key for i in ITEMS if total>=i.threshold)

def equipped(data,total):
    return tuple(key for key in data["equipped"].values() if key in unlocked(total))

def toggle(store,key,total):
    if key not in BY_KEY or key not in unlocked(total):raise ValueError("아직 해금되지 않은 장식입니다.")
    data=load(store);slot=BY_KEY[key].slot
    if data["equipped"].get(slot)==key:del data["equipped"][slot]
    else:data["equipped"][slot]=key
    save(store,data)
    return data

@lru_cache(maxsize=12)
def sprite(key):
    """Original 32px pixel objects; rendered in room and inventory from same source."""
    im=Image.new("RGBA",(32,32));d=ImageDraw.Draw(im)
    def rect(box,c):d.rectangle(box,fill=c)
    def poly(coords,c):d.polygon(coords,fill=c)
    # Soft stepped shadow grounds the furniture on the shelf.
    rect((3,29,28,30),"#402f29")
    if key in ("books","tomes"):
        colors=("#6b8b77","#a45b4b","#c9a066","#476c86") if key=="books" else ("#334c78","#704e85","#345b61","#987444")
        for i,(x,h,w) in enumerate(((4,20,5),(10,24,5),(16,17,5),(22,22,6))):
            rect((x,29-h,x+w,28),"#302829");rect((x+1,30-h,x+w-1,27),colors[i])
            rect((x+1,32-h,x+w-1,33-h),"#e3c58b")
            rect((x+1,24,x+w-1,25),"#d2ad70")
            if key=="tomes":rect((x+2,19,x+w-2,21),"#ead5a0")
    elif key=="plant":
        poly([(8,20),(24,20),(21,29),(11,29)],"#a66c47");rect((8,20,24,22),"#d39b65")
        rect((15,8,16,20),"#526e39")
        for pts,c in [([(15,16),(5,12),(4,7),(11,8),(15,12)],"#477d50"), ([(16,12),(19,4),(27,3),(26,9),(20,14)],"#78a264"), ([(15,9),(9,5),(10,1),(15,3),(18,6)],"#a3b879")]:poly(pts,c)
        rect((11,23,13,27),"#d79c66")
    elif key=="globe":
        d.ellipse((5,1,26,23),fill="#4c433c",outline="#d5a860",width=2)
        d.ellipse((8,3,23,21),fill="#446b87")
        poly([(9,6),(15,4),(18,9),(15,12),(18,16),(14,19),(11,15),(12,11)],"#8d9d69")
        poly([(20,6),(23,11),(19,14),(17,10)],"#c4ae74")
        rect((14,23,17,27),"#b58a51");rect((9,27,22,29),"#d3ac6b")
    elif key=="hourglass":
        rect((5,2,26,5),"#e0b66e");rect((5,26,26,29),"#be8b4e")
        rect((6,6,8,25),"#8b663a");rect((23,6,25,25),"#8b663a")
        poly([(10,6),(21,6),(21,10),(17,15),(21,20),(21,25),(10,25),(10,20),(14,15),(10,10)],"#92c0c0")
        poly([(12,8),(19,8),(16,13),(15,13)],"#f2d59a");poly([(11,24),(15,19),(17,19),(20,24)],"#d9b46d")
        rect((15,14,15,20),"#f3d693")
    elif key=="trophy":
        poly([(16,1),(19,9),(27,10),(21,16),(23,24),(16,20),(9,24),(11,16),(5,10),(13,9)],"#a57630")
        poly([(16,3),(18,10),(24,11),(19,15),(20,20),(16,17),(12,20),(13,15),(8,11),(14,10)],"#f1cf80")
        rect((14,22,17,26),"#ce9e59");rect((8,26,23,29),"#b28a52")
        rect((11,27,20,28),"#ffe1a1")
    return im

def decorate(panel,items,phase):
    # Place only on the original empty wooden bookcase. No hitbox or weather
    # changes; same composition is used in static and animated room scenes.
    for item in items:
        key=item if isinstance(item,str) else item[0]
        if key not in BY_KEY:continue
        x,y=POSITIONS[BY_KEY[key].slot] if isinstance(item,str) else item[1:];im=sprite(key).resize((42,42),Image.Resampling.NEAREST)
        im=ImageEnhance.Brightness(im).enhance({"밤":.78,"저녁":.90}.get(phase,1.0))
        panel.alpha_composite(im,(x-21,y-42))
    return panel
