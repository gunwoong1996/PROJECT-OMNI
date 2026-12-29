"""Explicit, bounded bridge for the native village; existing records stay Python-owned."""
import json
import math
import os
from PIL import Image
from . import adventure, companion, daily_event, discoveries, festivals, residents, room_growth, village, village_seasons, weather, world

DIRECTIONS=("down","left","right","up")
DOG_POSES=("sit","rest","walk")
GUIDES=tuple(adventure.FIELD_GUIDES)
DOORS=tuple((key,world.BY_KEY[key].title) for key in village.DOORS)

def weather_kind(code):
    if code is None:return "unknown"
    return {"눈":"snow","비":"rain","이슬비":"rain","뇌우":"rain","안개":"fog","흐림":"cloud","맑음":"clear","구름 조금":"clear"}.get(weather.description(code),"unknown")

def assets(folder,appearance,current,phase,season,kind,holiday,accessory):
    """Reuse the exact original scenery and procedurally authored character sprites."""
    bg=village_seasons.landscape(season,phase,kind,holiday)
    sheet=Image.new("RGBA",(12*32,(2+len(GUIDES))*32))
    outfit=room_growth.outfit(appearance,current.total)
    for d,direction in enumerate(DIRECTIONS):
        for frame in range(3):
            x=(d*3+frame)*32
            sheet.alpha_composite(village.sprite(appearance["gender"],current.rank,direction,frame,outfit),(x,0))
            for i,key in enumerate(GUIDES):
                sheet.alpha_composite(residents.sprite(key,direction,frame),(x,(i+2)*32))
    for p,pose in enumerate(DOG_POSES):
        for frame in range(3):
            sheet.alpha_composite(companion.pose_sprite(pose,frame,accessory),( (p*3+frame)*32,32))
    for name,image in (("village",bg),("village-sprites",sheet)):
        from .engine_bridge import atomic_replace
        tmp=folder/(name+".tmp.png");image.save(tmp);atomic_replace(tmp,folder/(name+".png"))

def metadata(store,day,phase,kind,start):
    item,node,clue=discoveries.today(day)
    found=day in discoveries.load(store)["days"]
    return {
        "nodes":village.NODES,"lanes":village.LANES,"doors":[{"key":key,"title":title} for key,title in DOORS],
        "guides":[{"key":key,"name":adventure.GUIDES[key].name,"role":adventure.GUIDES[key].title,
                   "route":residents.ROUTES[key][residents.PHASES.index(phase)],
                   "routine":residents.routine(key,phase),"dialogue":residents.dialogue(key,phase,day)+(clue,)} for key in GUIDES],
        "start":start if start in village.NODES else "home","weather":kind,
        "dog_name":companion.load(store)["name"],
        "discovery":{"node":node if not found else "","clue":clue,"found":found,"title":item.title if found else "",
                     "reach":discoveries.REACH,"visible_radius":discoveries.VISIBLE_RADIUS},
    }

def consume_discovery(path,store,day,nonce,protocol):
    """Only the current day's close-range discovery, never arbitrary mutations."""
    try:
        if not path.is_file() or path.is_symlink() or path.stat().st_size>1024:return False
        data=json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data,dict) or set(data)!={"protocol","nonce","day","position"}:return False
        if type(data["protocol"]) is not int or data["protocol"]!=protocol or data["nonce"]!=nonce or data["day"]!=day:return False
        pos=data["position"]
        if not isinstance(pos,list) or len(pos)!=2 or any(type(x) not in (int,float) or not math.isfinite(x) for x in pos):return False
        if not (0<=pos[0]<=village.WIDTH and 0<=pos[1]<=village.HEIGHT):return False
        return discoveries.claim(store,day,pos)
    except (OSError,ValueError,UnicodeError,OverflowError):return False
    finally:
        try:path.unlink(missing_ok=True)
        except OSError:pass
