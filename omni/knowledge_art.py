"""Deterministic, original pixel illustrations and honest media-search links."""
from PIL import Image, ImageDraw
import hashlib
import random
from . import subject_art
from urllib.parse import urlencode, quote

FALLBACK={"자연과학":"science","역사·지리":"history","기술·공학":"circuit","인문·철학":"books",
          "사회·경제":"economy","문화·예술":"art","생활·건강":"garden","수학·논리":"math"}
MOTIFS=[
    ("chess",("체스","장기","도미노","chess","바둑")),
    ("penguin",("펭귄","penguin")),
    ("island",("키리바시","섬","태평양","날짜 변경선","해안","해양","island")),
    ("space",("우주","행성","별빛","블랙홀","태양","달의","은하","천문","space")),
    ("garden",("식물","나무","꽃","숲","정원","광합성","생태")),
    ("ocean",("문어","고래","물고기","해파리","심해","산호","바다")),
    ("circuit",("컴퓨터","반도체","알고리즘","로봇","전자","인공지능","회로")),
    ("science",("세포","분자","화학","실험","현미경","미생물")),
    ("history",("왕국","유적","고대","건축","성곽","피라미드","왕조")),
    ("art",("음악","그림","회화","예술","미술","사진","영화")),
    ("math",("수학","정리","도형","기하","소수","확률","퍼즐")),
    ("economy",("경제","화폐","무역","은행","시장","주식")),
    ("books",("철학","책","언어","문학","기억","심리")),
]
NAMES={"chess":"논리 퍼즐","penguin":"극지 생물","island":"섬과 바다","space":"천체","garden":"자연과 일상",
       "ocean":"물속 생물","circuit":"기술","science":"탐구 실험","history":"역사와 건축","art":"예술과 창작",
       "math":"수학과 논리","economy":"사회와 경제","books":"인문과 책"}

def explicit_motif(text):
    key=subject_art.match(text)
    if key:return key
    for key,words in MOTIFS:
        if any(w.casefold() in text.casefold() for w in words):return key
    return None

def motif(title,category,subcategory=""):
    return explicit_motif(title) or explicit_motif(subcategory) or FALLBACK.get(category,"books")

def art_caption(title,category,subcategory=""):
    key=explicit_motif(title) or explicit_motif(subcategory)
    if key:return (subject_art.NAMES.get(key) or NAMES.get(key))+" · 주제 기반 픽셀 삽화"
    return category+" · 분야 아이콘 (주제 삽화 없음)"

def links(title):
    # These are search destinations, not invented specific video/source URLs.
    query=title.strip()[:160]
    return ("https://www.youtube.com/results?"+urlencode({"search_query":query+" 설명"}),
            "https://www.google.com/search?"+urlencode({"q":query,"tbm":"isch"}))

def illustration(title,category,scale=2,subcategory=""):
    key=motif(title,category,subcategory)
    if key in subject_art.NAMES:
        seed=int.from_bytes(hashlib.sha256(title.encode()).digest()[:8],"big")
        im=subject_art.draw(key,seed)
        return im.resize((160*scale,72*scale),Image.Resampling.NEAREST),subject_art.NAMES[key]
    rng=random.Random(int.from_bytes(hashlib.sha256(title.encode()).digest()[:8],"big"))
    w,h=160,72
    palettes={
        "penguin":("#23364f","#7196ad","#c4e2e5"),"island":("#1d3b50","#387c87","#e6ca8d"),
        "space":("#172339","#39476e","#c2ad81"),"ocean":("#163742","#266477","#a7d5c6"),
        "garden":("#273b38","#537a63","#d7c991"),"history":("#3b3542","#886e66","#dbc3a0"),
        "art":("#382d46","#795c83","#e4c2b0"),"circuit":("#1f3443","#427b77","#c6e1c1"),
        "chess":("#2d3547","#626d7d","#e5cb9b"),"math":("#293349","#697ba1","#c9d7df"),
        "science":("#254052","#4e8198","#c6dfda"),"books":("#40343d","#987461","#e2c399"),
        "economy":("#253b41","#648178","#e4c48a")}
    dark,mid,light=palettes[key]
    im=Image.new("RGB",(w,h),dark);d=ImageDraw.Draw(im)
    # Layered atmosphere and tiny highlights.
    for y in range(0,h,4):
        if y>38:d.rectangle((0,y,w,y+3),fill=mid if y>56 else dark)
    for _ in range(75):
        x=rng.randrange(w);y=rng.randrange(2,49)
        d.point((x,y),fill=rng.choice((mid,mid,light)))
    d.rectangle((3,3,156,68),outline=mid)
    d.rectangle((5,5,154,66),outline=dark)
    def box(x,y,x2,y2,c):d.rectangle((x,y,x2,y2),fill=c)
    def ellipse(x,y,x2,y2,c):d.ellipse((x,y,x2,y2),fill=c)
    def poly(points,c):d.polygon(points,fill=c)
    if key=="chess":
        for j in range(6):
            for i in range(8):
                box(47+i*8,15+j*8,54+i*8,22+j*8,"#ded1ae" if (i+j)%2==0 else "#65585a")
        for x,y,c in [(67,24,"#263745"),(91,40,"#f6e5ba"),(51,48,"#263745")]:
            ellipse(x-3,y-6,x+3,y,c);box(x-2,y,x+2,y+6,c);box(x-4,y+6,x+4,y+8,c)
    elif key=="penguin":
        poly([(5,52),(30,43),(64,52),(108,44),(155,55),(155,66),(5,66)],"#d5e6e2")
        for x,y in [(77,26),(101,36)]:
            ellipse(x-10,y-10,x+10,y+28,"#142332");ellipse(x-7,y+1,x+7,y+24,"#eee4d0")
            ellipse(x-7,y-8,x+7,y+4,"#172736");box(x-2,y-5,x-1,y-4,"#f5dfac");poly([(x+1,y-1),(x+9,y+2),(x+1,y+4)],"#e8b468")
            box(x-8,y+25,x-1,y+28,"#ca925b");box(x+2,y+25,x+8,y+28,"#ca925b")
    elif key=="island":
        ellipse(113,9,132,28,light);box(6,39,153,64,"#40828b")
        poly([(29,52),(48,44),(70,42),(100,49),(122,56),(101,62),(50,59)],"#d5bd8b")
        for x,y in [(62,34),(87,29)]:
            d.line((x,y,x-3,y+20),fill="#735640",width=3)
            for dx,dy in [(-15,1),(-8,-9),(5,-11),(15,2)]:d.line((x,y,x+dx,y+dy),fill="#8bb57e",width=3)
        for x in range(12,146,16):box(x,45+(x%7),x+6,46+(x%7),"#a8d1c5")
    elif key=="space":
        ellipse(62,13,106,57,"#a1a8c8");ellipse(62,13,98,51,"#7386a8");d.ellipse((45,28,121,47),outline="#d7c58e",width=2)
        ellipse(24,13,39,29,"#b07d74");ellipse(124,46,134,56,"#b1c7c3")
    elif key=="garden":
        for x,y in [(50,47),(80,50),(103,45)]:
            d.line((x,y,x,y-28),fill="#8eaf78",width=2)
            ellipse(x-13,y-23,x,y-15,"#93a968");ellipse(x,y-31,x+10,y-21,"#bbc77e")
            ellipse(x-6,y-35,x+6,y-23,"#e4bc96")
        box(33,51,119,57,"#9e7256")
    elif key=="ocean":
        for x,y,c in [(65,27,"#e5b68e"),(103,40,"#a9d9c8"),(38,45,"#829fb7")]:
            ellipse(x-11,y-6,x+10,y+6,c);poly([(x-10,y),(x-21,y-8),(x-21,y+8)],c);box(x+5,y-2,x+6,y-1,dark)
        for x in range(14,150,14):d.line((x,66,x+3,55,x-1,50),fill="#6b9f83",width=2)
    elif key=="history":
        box(45,49,119,55,light);poly([(48,25),(82,10),(116,25)],light);box(46,26,118,30,light)
        for x in (54,69,84,99,112):box(x,31,x+4,48,"#c1a888")
        box(40,56,124,59,"#9f826f")
    elif key=="circuit":
        box(48,16,111,56,"#2b5858");box(64,22,95,50,"#182b35");box(68,26,91,46,light)
        for i in range(5):
            y=24+i*5;d.line((62,y,50-i*2,y,50-i*2,y-8),fill=light);d.line((97,y,112+i*2,y,112+i*2,y+8),fill=light)
        for x in (25,125):ellipse(x,17,x+7,24,light)
    elif key=="science":
        for x,y in [(57,18),(94,23)]:
            box(x,y,x+13,y+19,light);poly([(x,y+17),(x-9,y+40),(x+22,y+40),(x+13,y+17)],"#b8d6cf")
            box(x-5,y+32,x+18,y+37,"#67b9a6")
        d.line((28,55,132,55),fill=light,width=3)
    elif key=="art":
        ellipse(45,15,112,56,"#c0a184");ellipse(94,21,107,33,dark)
        for x,y,c in [(62,26,"#a95769"),(80,22,"#e4bd73"),(57,39,"#779b93"),(79,47,"#877ca5")]:ellipse(x-6,y-5,x+6,y+5,c)
        d.line((105,54,129,16),fill="#e5c9ab",width=4)
    elif key=="math":
        for i in range(7):
            d.line((48+i*10,13,48+i*10,59),fill=mid);d.line((45,13+i*7,115,13+i*7),fill=mid)
        poly([(54,53),(82,20),(107,53)],"#b5cbd7");d.line((54,53,82,20,107,53,54,53),fill=light,width=2)
    elif key=="economy":
        for x,top in [(47,45),(64,36),(81,28),(98,19)]:box(x,top,x+9,56,"#a3b8a2")
        ellipse(106,12,128,34,"#d6b76e");ellipse(110,16,124,30,"#ae9155")
    else:
        poly([(43,23),(77,28),(77,57),(43,51)],"#e4d0ae");poly([(78,28),(115,23),(115,51),(78,57)],"#f0dfbc")
        for y in range(31,48,5):d.line((48,y,72,y+3),fill="#9f8a72");d.line((84,y+3,110,y),fill="#9f8a72")
        d.line((78,28,78,57),fill=dark,width=2)
    return im.resize((w*scale,h*scale),Image.Resampling.NEAREST),NAMES[key]

def envelope(scale=3):
    """Original pixel letter icon for the memory postbox."""
    im=Image.new("RGBA",(64,40));d=ImageDraw.Draw(im)
    d.rectangle((9,10,55,34),fill="#283748")
    d.rectangle((8,8,53,32),fill="#b59064")
    d.rectangle((10,10,51,30),fill="#f2ddba")
    d.polygon([(10,30),(30,15),(51,30)],fill="#d9b88b")
    d.polygon([(10,10),(51,10),(30,24)],fill="#f8e9cf")
    d.rectangle((27,20,33,26),fill="#a86666")
    d.rectangle((29,21,31,25),fill="#e4bc86");d.rectangle((28,22,32,24),fill="#e4bc86")
    return im.resize((64*scale,40*scale),Image.Resampling.NEAREST)
