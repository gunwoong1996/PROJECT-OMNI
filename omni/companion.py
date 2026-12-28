"""Optional companion profile nested in the existing synced appearance record.

A positive, non-decaying memory of days spent together. No reward, resource
cost, hunger, streak loss, or EXP. All writes occur only on explicit actions.
"""
from datetime import date
from functools import lru_cache
import unicodedata
from PIL import Image,ImageDraw,ImageOps

DEFAULT_NAME="별빛"
ACTIONS=("pet","play","greet")
LEVELS=((0,"첫 만남"),(1,"친근한 친구"),(7,"마음의 친구"),(30,"소중한 동료"),(100,"평생의 동행"))

def valid_name(value):
    if not isinstance(value,str):raise ValueError("이름을 입력해 주세요.")
    value=value.strip()
    if not 1<=len(value)<=16 or any(unicodedata.category(c).startswith("C") for c in value):
        raise ValueError("이름은 1~16자이며 줄바꿈·제어 문자를 사용할 수 없습니다.")
    return value

def day_string(value):
    if not isinstance(value,str):raise ValueError("교감 날짜 오류")
    try:d=date.fromisoformat(value)
    except ValueError:raise ValueError("교감 날짜 오류") from None
    if d.isoformat()!=value:raise ValueError("교감 날짜 오류")
    return value

def validate(data):
    if not isinstance(data,dict) or set(data)!={"name","days"} or not isinstance(data["days"],list) or len(data["days"])>36600:
        raise ValueError("동행 기록 형식 오류")
    if valid_name(data["name"])!=data["name"]:raise ValueError("동행 이름 형식 오류")
    days=[day_string(d) for d in data["days"]]
    if days!=sorted(set(days)):raise ValueError("동행 기록 날짜 중복 또는 순서 오류")
    return data

def load(store):
    from . import decor
    data=decor.load(store)
    return data.get("companion",{"name":DEFAULT_NAME,"days":[]})

def rename(store,name):
    from . import decor
    name=valid_name(name);appearance=decor.load(store)
    profile=appearance.get("companion",{"name":DEFAULT_NAME,"days":[]})
    if profile["name"]==name:return False
    profile["name"]=name;appearance["companion"]=profile;decor.save(store,appearance)
    return True

def interact(store,today,action):
    from . import decor
    day_string(today)
    if action not in ACTIONS:raise ValueError("동행 행동 오류")
    appearance=decor.load(store);profile=appearance.get("companion",{"name":DEFAULT_NAME,"days":[]})
    if today in profile["days"]:return False
    profile["days"]=sorted(profile["days"]+[today]);appearance["companion"]=profile
    decor.save(store,appearance);return True

def bond(profile):
    n=len(profile["days"]);i=max(i for i,(threshold,_) in enumerate(LEVELS) if n>=threshold)
    return n,LEVELS[i][1],LEVELS[i+1][0] if i+1<len(LEVELS) else None

@lru_cache(maxsize=48)
def pose_sprite(pose="idle",frame=0,accessory=0,facing="right"):
    """New original 32×24 seated/resting/play poses; original walk sprite retained."""
    from . import adventure
    if facing=="left":return ImageOps.mirror(pose_sprite(pose,frame,accessory,"right"))
    if pose=="play":
        base=adventure.dog("right",1+frame%2,accessory)
        im=Image.new("RGBA",(32,24));im.alpha_composite(base,(0,-(1+frame%2)))
        d=ImageDraw.Draw(im);d.rectangle((28,19,31,22),fill="#a9514d");d.point((29,19),fill="#ffb491")
        return im
    if pose=="walk":return adventure.dog("right",frame,accessory)
    if pose=="idle":return adventure.dog("right",frame%3,accessory)
    im=Image.new("RGBA",(32,24));d=ImageDraw.Draw(im)
    dark="#6b432b";gold="#d7a35d";light="#f4cf86";shade="#b37b42"
    collar=("#765344","#78aee7","#f3cf54")[accessory]
    if pose=="rest":
        d.rounded_rectangle((4,13,25,21),radius=4,fill=gold,outline=dark)
        d.rectangle((8,14,17,16),fill=light)
        d.polygon([(19,11),(25,10),(29,13),(30,18),(26,20),(19,19),(17,15)],fill=light,outline=dark)
        d.rectangle((19,12,21,16),fill=shade);d.line((25,14,27,14),fill=dark)
        d.rectangle((19,17,21,18),fill=collar);d.point((29,17),fill=dark)
        d.line((4,17,1,15+frame%2),fill=shade,width=3)
    else:
        # Sitting up, with a different expression when petted.
        d.polygon([(9,20),(7,13),(11,10),(19,14),(23,20),(21,22),(9,22)],fill=gold,outline=dark)
        d.rectangle((10,15,15,18),fill=light)
        d.polygon([(18,4),(24,3),(28,6),(29,11),(31,12),(29,15),(22,15),(18,11)],fill=light,outline=dark)
        d.polygon([(18,5),(21,5),(23,10),(21,14),(18,11)],fill=shade)
        d.rectangle((21,14,24,15),fill=collar);d.rectangle((20,17,22,22),fill=gold,outline=dark)
        d.line((9,18,4,20,1,17+frame%2),fill=shade,width=3)
        if pose=="pet":d.line((26,8,27,8),fill=dark)
        else:d.point((27,8),fill=dark)
        d.point((30,11),fill=dark)
        if pose=="pet" and frame%2:d.point((27,16),fill="#c47e76")
    return im
