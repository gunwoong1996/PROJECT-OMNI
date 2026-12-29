"""Calendar-bound fictional village souvenirs: no AI, EXP or real achievements."""
from dataclasses import dataclass
from calendar import isleap
from datetime import date
from functools import lru_cache
from PIL import Image, ImageDraw
from . import weather

@dataclass(frozen=True)
class Festival:
    key: str
    title: str
    souvenir: str
    period: str
    color: str
    greeting: str

ITEMS=(
    Festival("spring","봄꽃 축제","벚꽃 등불","3~5월","#efaac3","새로운 시작을 위한 꽃등을 밝혀요."),
    Festival("summer","여름 별빛제","푸른 물결 유리","6~8월","#70c9d6","시원한 분수 곁에서 여름을 기억해요."),
    Festival("autumn","가을 수확제","황금 단풍 문장","9~11월","#e5a758","한 해의 작은 결실을 돌아봐요."),
    Festival("winter","겨울 등불제","눈송이 수정","12~2월","#b9d9ee","조용한 겨울 산책을 기념해요."),
    Festival("christmas","크리스마스","별빛 장식구","12월 24~26일","#dfa17a","따뜻한 빛으로 마을을 장식해요."),
    Festival("newyear","새해 맞이","새벽의 별","12월 31일~1월 2일","#efd18a","새로운 한 해의 소망을 떠올려요."),
    Festival("birthday","나의 생일","생일 케이크 문장","설정한 생일","#d5ace9","당신의 특별한 하루를 축하해요."),
)
BY_KEY={i.key:i for i in ITEMS}
SEASONS={"봄":"spring","여름":"summer","가을":"autumn","겨울":"winter"}

def empty():return {"birthday":"","claims":{}}
def birthday(value):
    if value=="":return ""
    if not isinstance(value,str):raise ValueError("생일은 MM-DD 형식으로 입력해 주세요.")
    try:d=date.fromisoformat("2000-"+value)
    except ValueError:raise ValueError("생일은 MM-DD 형식으로 입력해 주세요.") from None
    if d.strftime("%m-%d")!=value:raise ValueError("생일은 MM-DD 형식으로 입력해 주세요.")
    return value

def birth_date(value,today=None):
    if value=="":return ""
    if not isinstance(value,str):raise ValueError("생년월일은 YYYY-MM-DD 형식으로 입력해 주세요.")
    try:d=date.fromisoformat(value)
    except ValueError:raise ValueError("생년월일은 YYYY-MM-DD 형식으로 입력해 주세요.") from None
    if d.isoformat()!=value:raise ValueError("생년월일은 YYYY-MM-DD 형식으로 입력해 주세요.")
    if today and d>date.fromisoformat(today):raise ValueError("미래의 생년월일은 입력할 수 없습니다.")
    return value

def age(value,today):
    if not value:return None
    d=date.fromisoformat(birth_date(value));t=date.fromisoformat(today)
    if d>t:return None
    return t.year-d.year-((t.month,t.day)<(d.month,d.day))

def identity(data,today):
    value=data.get("birth_date","")
    if value:
        d=date.fromisoformat(value);years=age(value,today)
        return f"{d.year}년 {d.month}월 {d.day}일생"+(f" · 만 {years}세" if years is not None else "")
    if data["birthday"]:
        m,d=map(int,data["birthday"].split("-"))
        return f"{m}월 {d}일생 · 출생연도 미설정"
    return "생년월일 미설정"

def periods(day,birth=""):
    d=date.fromisoformat(day);s=SEASONS[weather.season(d.month)]
    out={s:f"{s}:{d.year-1 if s=='winter' and d.month<3 else d.year}"}
    if d.month==12 and 24<=d.day<=26:out["christmas"]=f"christmas:{d.year}"
    if (d.month==12 and d.day==31) or (d.month==1 and d.day<=2):
        out["newyear"]=f"newyear:{d.year+1 if d.month==12 else d.year}"
    if birth and (d.strftime("%m-%d")==birth or (birth=="02-29" and d.month==2 and d.day==28 and not isleap(d.year))):
        out["birthday"]=f"birthday:{d.year}"
    return out

def validate(data):
    if not isinstance(data,dict) or not {"birthday","claims"}<=set(data) or set(data)-{"birthday","claims","birth_date"} or not isinstance(data["claims"],dict) or len(data["claims"])>7000:raise ValueError("축제 기록 오류")
    birthday(data["birthday"])
    if "birth_date" in data:
        full=birth_date(data["birth_date"])
        if full and full[5:]!=data["birthday"]:raise ValueError("생일과 생년월일이 일치하지 않습니다.")
    for ident,day in data["claims"].items():
        if not isinstance(ident,str) or not isinstance(day,str):raise ValueError("축제 날짜 오류")
        key,sep,year=ident.partition(":")
        if key not in BY_KEY or not sep or not year.isdecimal() or len(year)>4:raise ValueError("축제 ID 오류")
        d=date.fromisoformat(day)
        # Historical birthdays remain valid after changing/clearing the setting.
        active=periods(day,d.strftime("%m-%d") if key=="birthday" else "")
        if active.get(key)!=ident:raise ValueError("축제 기간 오류")
    return data

def load(store):
    from . import decor
    return decor.load(store).get("festivals",empty())

def set_birthday(store,value):
    from . import decor
    value=birthday(value);a=decor.load(store);data=a.get("festivals",empty())
    # Keep the full date if the legacy month/day is unchanged. An explicit
    # change or clearing of the old setting clears the now-inconsistent year.
    if "birth_date" in data and value!=data["birthday"]:data["birth_date"]=""
    data["birthday"]=value;a["festivals"]=data;decor.save(store,a)

def set_birth_date(store,value,today):
    from . import decor
    full=birth_date(value,today);a=decor.load(store);data=a.get("festivals",empty())
    data["birth_date"]=full;data["birthday"]=full[5:] if full else ""
    a["festivals"]=data;decor.save(store,a)

def claim(store,day,key):
    from . import decor
    a=decor.load(store);data=a.get("festivals",empty())
    ident=periods(day,data["birthday"]).get(key)
    if not ident or ident in data["claims"]:return False
    data["claims"][ident]=day;a["festivals"]=data;decor.save(store,a);return True

def collected(data,key):return sorted(day for ident,day in data["claims"].items() if ident.startswith(key+":"))

def weather_kind(reading,now):
    if not reading or not reading.fresh(now):return "unknown"
    descr=weather.description(reading.code)
    return {"눈":"snow","비":"rain","이슬비":"rain","뇌우":"rain","안개":"fog","흐림":"cloud","맑음":"clear","구름 조금":"clear"}.get(descr,"unknown")

@lru_cache(maxsize=14)
def sprite(key,owned=True):
    f=BY_KEY[key];im=Image.new("RGBA",(40,40));d=ImageDraw.Draw(im)
    c=f.color if owned else "#717a86";hi="#fff2c8" if owned else "#a1aab7";dark="#243044"
    d.rounded_rectangle((1,1,38,38),radius=5,fill=dark,outline=c,width=1)
    if key=="spring":
        for x,y in ((20,11),(12,17),(28,17),(15,26),(25,26)):d.ellipse((x-6,y-6,x+6,y+6),fill=c,outline=dark)
        d.rectangle((17,17,22,22),fill=hi)
    elif key=="summer":
        d.polygon([(20,6),(30,17),(28,29),(20,34),(10,29),(9,17)],fill=c,outline=hi)
        d.line((11,22,17,18,24,24,29,19),fill=dark,width=2)
    elif key=="autumn":
        d.polygon([(20,6),(24,15),(33,12),(29,23),(20,31),(11,23),(7,12),(16,15)],fill=c,outline=hi)
        d.line((20,10,20,34),fill=hi,width=2)
    elif key=="winter":
        for a,b in (((20,7),(20,33)),((9,13),(31,27)),((9,27),(31,13))):d.line((*a,*b),fill=c,width=3)
        d.ellipse((16,16,24,24),fill=hi)
    elif key=="christmas":
        d.rectangle((17,5,23,10),fill=hi);d.ellipse((8,10,32,33),fill=c,outline=hi,width=2)
        d.line((11,21,29,21),fill=dark,width=3);d.point((15,16),fill=hi)
    elif key=="newyear":
        d.polygon([(20,5),(24,15),(35,20),(24,24),(20,35),(16,24),(5,20),(16,15)],fill=c,outline=hi)
        d.ellipse((17,17,23,23),fill=hi)
    else:
        d.rectangle((9,19,31,30),fill=c,outline=hi);d.rectangle((9,19,31,22),fill=hi)
        for x in (14,20,26):d.line((x,12,x,18),fill=hi,width=2);d.point((x,10),fill=c)
    return im
