"""OMNI 7.0: read-only adventure progress and authored dialogue.

All milestones are derived from existing synchronized records, not a new
ledger. Fictional interaction never grants EXP, changes evidence, or costs AI.
"""
from dataclasses import dataclass
from datetime import date,timedelta
from functools import lru_cache
from PIL import Image, ImageDraw, ImageOps
from . import character, daily_event, decor, life, life_expansion, rpg_ui

@dataclass(frozen=True)
class Guide:
    name:str
    title:str
    lines:tuple
    action:str
    target:str
    color:str

GUIDES={
    "guide_library":Guide("루미","도서관 사서",("새로운 지식은 별빛 마을의 책장이 됩니다.","오늘의 새로운 발견 하나를 기억해 두세요."),"오늘의 지식","learn","#657c9e"),
    "guide_training":Guide("테오","길잡이",("현실의 작은 실천이 이 세계의 힘이 됩니다.","운동이든 공부든 오늘 한 일을 남겨 보세요."),"활동 기록","activity","#68876a"),
    "guide_observatory":Guide("노아","별지기",("알고 있는 것들이 모여 밤하늘의 별이 됩니다.","지금까지 발견한 별들을 함께 살펴볼까요?"),"지식 우주","map","#7774a2"),
    "guide_museum":Guide("엘라","수집가",("물건마다 시간과 이야기가 깃들어 있죠.","새로운 선물과 오래 모은 발견을 살펴보세요."),"소장품 전시장","collection","#aa795c"),
    "guide_archive":Guide("이든","기록지기",("기록은 지나온 삶을 다시 만나는 문입니다.","다른 사람에게 보여주고 싶은 이야기는 직접 골라 주세요."),"인생 연대기","timeline","#9b835e"),
    "guide_home":Guide("별빛","동행 리트리버",("꼬리를 흔들며 당신을 맞이합니다.","오늘도 함께 천천히 걸어가요."),"오늘의 모험","adventure","#c49a6a"),
}
SPACE_GUIDE={"home":"guide_home","world_library":"guide_library","world_training":"guide_training","world_observatory":"guide_observatory","world_museum":"guide_museum","world_archive":"guide_archive"}
# NPCs anchored on existing path graph, not over doors or existing markers.
FIELD_GUIDES={"guide_training":"west_junction","guide_observatory":"north_trail","guide_museum":"east_turn","guide_library":"fountain_sw","guide_archive":"archive_lane"}

MILESTONES=(
    ("첫 별빛","days",1,"기록일","첫 발걸음"),
    ("일주일의 발자취","days",7,"기록일","청동 나침반"),
    ("작은 우주","days",30,"기록일","은빛 나침반"),
    ("빛나는 서재","points",120,"성장 P","별빛 문장"),
    ("별의 수집가","events",3,"사건 완료","파란 리본"),
    ("은하의 동행","events",10,"사건 완료","황금 리본"),
    ("나의 이야기","honors",1,"현실 업적","기록의 인장"),
    ("백일의 여행","days",100,"기록일","황금 나침반"),
)

def overview(store,today):
    s=life.summary(store,today);c=character.calculate(store,today)
    records=daily_event.load(store);counts,shards=daily_event.collection(records)
    events=sum(counts.values())
    metrics={"days":s["days"],"points":c.total,"events":events,"honors":sum(r["day"]<=today for r in life_expansion.load(store)["honors"])}
    milestones=[dict(title=title,metric=metric,value=metrics[metric],target=target,unit=unit,reward=reward,unlocked=metrics[metric]>=target) for title,metric,target,unit,reward in MILESTONES]
    end=date.fromisoformat(today);week=tuple((end-timedelta(days=i),s["counts"].get((end-timedelta(days=i)).isoformat(),0)) for i in range(6,-1,-1))
    return {"character":c,"summary":s,"quests":rpg_ui.daily_quests(store,today),"event":daily_event.state(store,today),
            "milestones":milestones,"week":week,"shards":shards,"events":events,"decorations":len(decor.unlocked(c.total))}

def ribbon(events):
    return 2 if events>=10 else 1 if events>=3 else 0

@lru_cache(maxsize=16)
def dog(facing="right",frame=0,accessory=0):
    """Original compact golden retriever field sprite; transparent, pixel art."""
    if facing=="left":return ImageOps.mirror(dog("right",frame,accessory))
    im=Image.new("RGBA",(32,24));d=ImageDraw.Draw(im)
    outline="#6b432b";fur="#d7a35d";light="#f4cf86";shadow="#b37b42"
    stride=(0,1,-1)[frame%3]
    d.polygon([(3,13),(1,8+stride),(3,7+stride),(7,12),(9,12),(9,15),(5,16)],fill=shadow)
    d.rectangle((7,11,22,19),fill=outline);d.rectangle((7,10,22,16),fill=fur)
    d.rectangle((9,11,17,13),fill=light);d.rectangle((16,15,22,18),fill=shadow)
    for x,dy in ((9,stride),(17,-stride),(21,stride)):
        d.rectangle((x,17,x+3,21+dy),fill=outline);d.rectangle((x,17,x+2,20+dy),fill=fur)
    d.polygon([(20,5),(26,4),(29,7),(29,11),(31,12),(29,15),(23,15),(19,11)],fill=outline)
    d.polygon([(21,6),(26,5),(28,8),(28,11),(30,12),(27,14),(23,13),(21,10)],fill=light)
    d.polygon([(20,6),(23,6),(24,10),(22,14),(19,12)],fill=shadow)
    d.point((27,8),fill=outline);d.rectangle((29,11,30,12),fill="#49342c")
    d.rectangle((21,14,24,15),fill=("#765344","#78aee7","#f3cf54")[accessory])
    return im

@lru_cache(maxsize=8)
def keepsake(index,unlocked):
    im=Image.new("RGBA",(36,36));d=ImageDraw.Draw(im)
    metal=("#d3a96a","#9ec6ce","#f2ce82")[index%3] if unlocked else "#727985"
    dark="#463c40" if unlocked else "#414650"
    d.rounded_rectangle((2,2,33,33),radius=4,fill=dark,outline=metal,width=1)
    d.ellipse((7,7,28,28),outline=metal,width=2)
    if index in (0,1,2,7):d.polygon([(18,8),(21,16),(27,18),(21,20),(18,28),(15,20),(9,18),(15,16)],fill=metal)
    elif index in (4,5):d.polygon([(10,10),(26,10),(24,25),(18,21),(12,25)],fill=metal)
    else:d.polygon([(10,10),(26,10),(26,23),(18,28),(10,23)],outline=metal,fill=metal)
    return im
