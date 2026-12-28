"""Daily fictional field discoveries, separate from real-life and AI records."""
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from PIL import Image, ImageDraw
from . import village

@dataclass(frozen=True)
class Find:
    key:str
    title:str
    description:str
    color:str

# IDs and rotation order are persistent: append new content only in a versioned rotation.
ITEMS=(
    Find("feather","새벽 깃털","바람의 길을 기억하는 작은 깃털.","#b6d9df"),
    Find("stone","강물의 조약돌","오랜 시간 물살에 다듬어진 마을의 돌.","#8fc3ba"),
    Find("petal","별꽃잎","별빛 마을의 꽃나무에서 내려온 꽃잎.","#e7a5b9"),
    Find("leaf","황금 잎사귀","햇빛이 머문 듯 반짝이는 나뭇잎.","#eac676"),
    Find("key","푸른 열쇠","아주 오래된 이야기 속 문을 닮은 열쇠.","#96b4db"),
    Find("shell","달빛 조개","강가에 놓인 작은 달 모양의 조개.","#d7b5eb"),
    Find("glass","별빛 유리","밤하늘을 닮은 반투명한 유리 조각.","#a4a4e3"),
    Find("seed","여행자의 씨앗","언젠가 새 싹을 틔울지도 모르는 작은 씨앗.","#c9aa73"),
)
BY_KEY={i.key:i for i in ITEMS}
# Destinations sit on a navigable path, not on an entry door.
SPOTS=(
    ("home_lane","서재를 나와 첫 번째 오솔길을 살펴보세요."),
    ("west_bridge","서재와 마을을 잇는 다리의 서쪽을 살펴보세요."),
    ("south_turn","남쪽 마을 입구로 굽어 내려가는 길에 무언가 있어요."),
    ("bridge_e","강을 건너 마을에 닿는 다리의 동쪽을 살펴보세요."),
    ("central","분수 광장으로 올라가는 중앙 길을 걸어 보세요."),
    ("north_fork","도서관과 천문대 사이의 갈림길을 찾아보세요."),
    ("east_lane","박물관으로 이어지는 동쪽 산책길을 살펴보세요."),
    ("archive_turn","인생 기록관 앞 굽은 길을 따라가 보세요."),
)
VISIBLE_RADIUS=95
REACH=20

def day_number(day):
    if not isinstance(day,str):raise ValueError("발견 날짜 오류")
    try:d=date.fromisoformat(day)
    except ValueError:raise ValueError("발견 날짜 오류") from None
    if d.isoformat()!=day:raise ValueError("발견 날짜 오류")
    return d.toordinal()

def today(day):
    n=day_number(day);i=n%len(ITEMS)
    node,clue=SPOTS[(i+n//len(ITEMS))%len(SPOTS)]
    return ITEMS[i],node,clue

def validate(data):
    if not isinstance(data,dict) or set(data)!={"days"} or not isinstance(data["days"],dict) or len(data["days"])>36600:
        raise ValueError("발견 도감 형식 오류")
    for day,key in data["days"].items():
        if not isinstance(key,str) or today(day)[0].key!=key:raise ValueError("발견 기록 형식 오류")
    return data

def load(store):
    from . import decor
    return decor.load(store).get("exploration",{"days":{}})

def claim(store,day,position):
    """Explicit close-range interaction only; idempotent on a KST date."""
    from . import decor
    item,node,_=today(day)
    if village.distance(position,village.NODES[node])>REACH:return False
    appearance=decor.load(store);profile=appearance.get("exploration",{"days":{}})
    if day in profile["days"]:return False
    profile["days"][day]=item.key;appearance["exploration"]=profile;decor.save(store,appearance)
    return True

def collection(profile):
    result={i.key:[] for i in ITEMS}
    for day,key in sorted(profile["days"].items()):result[key].append(day)
    return result

@lru_cache(maxsize=16)
def sprite(key,unlocked=True):
    item=BY_KEY[key];im=Image.new("RGBA",(32,32));d=ImageDraw.Draw(im)
    c=item.color if unlocked else "#626b79";dark="#3e3b48";hi="#fff1ca" if unlocked else "#9298a0"
    d.rounded_rectangle((2,2,29,29),radius=4,fill="#253441",outline="#b89968" if unlocked else "#626b79")
    if key=="feather":
        d.polygon([(7,24),(10,12),(22,6),(25,8),(22,19),(13,22)],fill=c,outline=dark);d.line((7,25,22,9),fill=hi,width=1)
        d.line((12,19,10,14),fill=hi);d.line((15,16,20,17),fill=hi)
    elif key=="stone":
        d.polygon([(6,20),(9,12),(18,9),(25,15),(26,21),(19,25),(9,24)],fill=c,outline=dark);d.line((10,13,17,11,21,13),fill=hi,width=2)
    elif key=="petal":
        for box in ((8,7,17,17),(15,7,24,17),(17,15,26,24),(6,15,15,24),(12,19,20,27)):d.ellipse(box,fill=c,outline=dark)
        d.rectangle((14,14,17,17),fill=hi)
    elif key=="leaf":
        d.polygon([(7,24),(9,13),(17,7),(25,6),(23,16),(17,24)],fill=c,outline=dark);d.line((7,25,24,7),fill=hi);d.line((13,19,11,14),fill=hi)
    elif key=="key":
        d.ellipse((7,7,19,19),fill=c,outline=dark);d.ellipse((11,11,15,15),fill="#253441");d.line((17,17,25,25),fill=c,width=4);d.line((21,21,24,18),fill=c,width=3)
    elif key=="shell":
        d.polygon([(6,21),(6,13),(11,7),(20,7),(26,13),(26,21),(16,26)],fill=c,outline=dark)
        for x in (9,13,19,23):d.line((16,24,x,11),fill=hi)
    elif key=="glass":
        d.polygon([(16,5),(26,15),(21,25),(11,25),(6,15)],fill=c,outline=dark);d.polygon([(16,6),(22,15),(16,23),(10,15)],outline=hi)
    else:
        d.ellipse((10,12,23,26),fill=c,outline=dark);d.line((16,15,13,23),fill=hi);d.line((16,12,16,7,21,6),fill=c,width=2)
    if not unlocked:
        # Keep silhouette discoverable but obscure color and identity.
        d.rectangle((23,22,28,27),fill=dark);d.arc((24,19,27,25),180,360,fill=hi)
    return im
