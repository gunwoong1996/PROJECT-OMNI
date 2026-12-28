"""Original, topic-specific pixel diagrams. No image download or extra AI calls."""
from PIL import Image, ImageDraw
import random

# Priority rules classify explicit title concepts before broad disciplines.
RULES=(
 ("ice_lake",("물의 밀도","물은 왜 얼","물의 이상 팽창","얼음이 물","빙결")),
 ("deixis",("직시 표현","직시어","화용론","지시 표현","대명사","'나'와","‘나’와","'여기'","‘여기’")),
 ("birthday",("생일","birthday paradox")),
 ("probability",("확률","주사위","동전 던지","통계","기댓값","표본")),
 ("language",("언어학","언어","문법","음운","형태소","의미론","말의 의미","말할 때","번역","문자")),
 ("brain",("뇌","신경","기억","인지","심리","착시")),
 ("weather",("기상","기후","구름","태풍","번개","강수","바람","기압","무지개")),
 ("geology",("화산","지진","판구조","암석","지층","지질","광물")),
 ("anatomy",("심장","혈액","혈관","폐","근육","장기 이식","호흡","소화","인체","해부","면역")),
 ("cell",("세포","유전자","DNA","유전","미생물","바이러스","염색체")),
 ("mechanics",("기어","톱니","수레","기계","동력","지렛대","마찰","관성","역학")),
 ("optics",("빛의","광학","렌즈","굴절","반사","프리즘","스펙트럼","색의 대비")),
 ("map",("지도","지리","교역로","항해","대륙","국경","지형","해상 교역")),
 ("music",("음악","악기","음계","화음","리듬","소리","음향")),
 ("time",("달력","시간","시계","윤년","시간대")),
 ("food",("발효","효모","빵","음식","식품","요리","커피","단백질","영양")),
)
NAMES={"ice_lake":"얼어붙은 호수와 물의 층","deixis":"화자·청자와 위치 지시","birthday":"생일을 비교하는 달력",
 "probability":"확률과 표본","language":"대화와 언어","brain":"뇌와 신경","weather":"날씨와 대기",
 "geology":"지층과 지질","anatomy":"인체 구조","cell":"세포와 유전","mechanics":"기계와 힘",
 "optics":"빛과 광학","map":"지도와 이동","music":"음악과 소리","time":"시간과 달력","food":"식품과 발효"}

def match(text):
    text=text.casefold()
    if ("호수" in text or "연못" in text) and any(w in text for w in ("얼","겨울","빙결","밀도")):return "ice_lake"
    for key,terms in RULES:
        if any(t.casefold() in text for t in terms):return key
    return None

def draw(key,seed=0):
    w,h=160,72
    palettes={"ice_lake":("#20384d","#496d86","#d2e6f0"),"deixis":("#353744","#837b91","#f0d5ab"),
        "birthday":("#2b344d","#6f779f","#edc690"),"language":("#343948","#796d84","#e8d2b1"),
        "weather":("#284358","#527a91","#ebd9ad"),"geology":("#463a3b","#936d59","#e5c69d"),
        "brain":("#3d3448","#997b93","#efc5b9"),"anatomy":("#383b48","#8d6b77","#edc1ab"),
        "cell":("#264545","#54877e","#d1e5bd"),"mechanics":("#273b48","#607e8e","#c7c4ac"),
        "optics":("#283249","#616f99","#e3dabc"),"map":("#263b47","#729182","#e0c18e"),
        "music":("#3b3448","#7a6488","#ebd7b3"),"time":("#323a49","#7c818a","#e3c89d"),
        "food":("#403c35","#917957","#e6ca9b"),"probability":("#28364d","#697b9b","#e2d4b2")}
    dark,mid,light=palettes[key]
    im=Image.new("RGB",(w,h),dark);d=ImageDraw.Draw(im);r=random.Random(seed)
    def b(x,y,x1,y1,c):d.rectangle((x,y,x1,y1),fill=c)
    def e(x,y,x1,y1,c):d.ellipse((x,y,x1,y1),fill=c)
    def p(points,c):d.polygon(points,fill=c)
    def line(points,c,width=1):d.line(points,fill=c,width=width)
    b(3,3,156,68,mid);b(5,5,154,66,dark);b(5,55,154,66,mid)
    for _ in range(36):
        x,y=r.randrange(8,151),r.randrange(7,55);d.point((x,y),fill=mid)
    if key=="ice_lake":
        p([(6,34),(24,22),(39,29),(58,14),(75,27),(94,16),(111,30),(136,19),(153,33)],"#89aabd")
        p([(6,36),(30,21),(40,28),(57,14),(64,24),(91,17),(104,27),(113,30),(137,19),(153,36)],"#c0d7e4")
        b(6,36,153,40,"#e5f2f5");b(6,41,153,48,"#79b2cf");b(6,49,153,58,"#407eaa");b(6,59,153,65,"#28587e")
        for i in range(10):
            x=11+r.randrange(136);y=r.randrange(43,64);line((x,y,x+6,y),"#a3c5d9" if y<49 else "#4f89ab")
        line((63,36,68,39,82,36,90,39),"#649db9")
        e(88,54,105,60,"#e8bd81");p([(105,57),(112,53),(112,61)],"#d1a16d");b(91,55,92,56,dark)
    elif key in ("deixis","language"):
        # Two speakers, directed speech bubbles and spatial arrow (no text).
        for x,c in ((38,"#c09770"),(117,"#789bba")):
            e(x-8,29,x+8,45,"#e8c3a0");b(x-8,29,x+8,33,"#59444b");b(x-11,45,x+11,61,c)
            b(x+3 if x<80 else x-4,37,x+4 if x<80 else x-3,38,dark)
        for x,y,c in ((11,8,"#e9d7b9"),(89,11,"#c6dbea")):
            b(x,y,x+59,y+15,c);p([(x+22,y+15),(x+29,y+22),(x+32,y+15)],c)
            for i in range(3):b(x+12+i*13,y+6,x+17+i*13,y+8,mid)
        if key=="deixis":
            line((53,56,105,56),"#e9c57e",3);p([(76,52),(69,56),(76,60)],light);p([(83,52),(90,56),(83,60)],light)
            e(76,33,85,42,"#e6b567");p([(77,40),(85,40),(81,49)],"#e6b567");e(79,35,82,38,dark)
        else:
            line((57,49,66,43,76,48,85,43,96,49),light,2)
    elif key in ("birthday","time"):
        b(47,11,113,61,"#eaddbf");b(47,11,113,22,"#ba7474");b(57,7,61,16,light);b(99,7,103,16,light)
        for yy in range(4):
            for xx in range(7):
                color="#be7979" if key=="birthday" and (xx,yy) in ((2,1),(5,2)) else "#9aadb6"
                b(52+xx*8,26+yy*8,57+xx*8,31+yy*8,color)
        if key=="birthday":
            for x,y,c in ((25,40,"#deb28a"),(135,40,"#8bbab5")):
                e(x-6,y-9,x+6,y+3,c);b(x-9,y+4,x+9,y+15,c);line((x,y-11,x,y-14),light,2)
        else:
            e(122,30,149,57,light);line((135,44,135,34,141,46),dark,2)
    elif key=="probability":
        for x,y,dots in ((30,20,((1,1),(0,0),(2,2))),(84,27,((0,0),(2,0),(0,2),(2,2),(1,1)))):
            b(x+4,y+4,x+34,y+34,mid);b(x,y,x+30,y+30,light)
            for i,j in dots:e(x+4+i*10,y+4+j*10,x+7+i*10,y+7+j*10,dark)
    elif key=="brain":
        for x,y in ((57,27),(68,19),(81,20),(94,27),(99,39),(83,46),(66,44),(54,37)):e(x-11,y-9,x+11,y+9,light)
        line((77,15,74,25,83,32,75,39,81,49),mid,2)
        for x,y in ((63,27),(87,26),(94,40),(61,40)):line((x-5,y,x,y-3,x+5,y),mid,2)
        line((80,49,80,61),light,3)
    elif key=="weather":
        e(24,10,52,37,"#edc981")
        for x,y in ((52,26),(74,20),(91,26),(107,35)):e(x-15,y-11,x+15,y+11,"#a6c3d6")
        b(40,34,124,43,"#d4e6ed")
        for x in (50,72,94,116):line((x,47,x-4,57),"#82b5d4",2)
        p([(85,42),(76,54),(84,54),(79,63),(94,51),(87,51)],"#e8c477")
    elif key=="geology":
        p([(10,38),(48,21),(67,35),(89,11),(116,34),(151,39)],light)
        for i,c in enumerate(("#b99a78","#8c6658","#d0ae83","#685d60")):
            p([(6,39+i*6),(68,36+i*6),(106,41+i*6),(153,38+i*6),(153,45+i*6),(6,45+i*6)],c)
        line((89,12,83,38,94,47,88,64),"#e7a16e",2)
    elif key=="anatomy":
        e(48,13,80,44,"#b36a77");e(80,13,112,44,"#b36a77");p([(48,30),(112,30),(80,61)],"#c77d87")
        line((80,17,80,35,67,45),light,3);line((15,43,39,43,45,31,53,53,60,40,75,40),light,2)
    elif key=="cell":
        e(41,9,118,62,"#639889");e(45,13,114,58,"#acd1b1");e(65,23,96,49,"#54788c");e(75,29,88,42,"#d2d7b4")
        for x,y in ((52,28),(102,22),(55,46),(101,47)):e(x-3,y-2,x+4,y+3,"#6f9d89")
    elif key=="mechanics":
        import math
        for x,y,radius in ((61,34,22),(104,42,15)):
            for i in range(12):
                a=i*math.pi/6;b(round(x+math.cos(a)*radius)-3,round(y+math.sin(a)*radius)-3,round(x+math.cos(a)*radius)+3,round(y+math.sin(a)*radius)+3,light)
            e(x-radius+3,y-radius+3,x+radius-3,y+radius-3,mid);e(x-6,y-6,x+6,y+6,dark)
    elif key=="optics":
        p([(63,15),(104,53),(38,53)],"#8da9cd")
        line((8,36,65,36),light,2)
        for i,c in enumerate(("#d98487","#e8b473","#e8d98e","#9bc291","#8db8d7","#b89ad1")):line((73,36,148,28+i*5),c,2)
    elif key=="map":
        p([(10,18),(37,11),(54,22),(39,35),(52,51),(13,57)],"#a0b5a0")
        p([(100,13),(128,10),(146,27),(134,43),(151,52),(110,59),(97,41)],"#b7b992")
        for i in range(9):e(43+i*8,30+int(8*((i%3)-1)),45+i*8,32+int(8*((i%3)-1)),light)
        p([(64,42),(94,42),(87,50),(70,50)],"#dcaf7a");p([(78,18),(78,40),(96,40)],light)
    elif key=="music":
        for i in range(5):line((23,20+i*7,139,20+i*7),mid)
        for x,y in ((49,45),(82,34),(117,27)):e(x-6,y-3,x+4,y+5,light);line((x+4,y,x+4,y-24),light,3)
        line((53,21,86,10,121,10),light,3)
    else:
        b(39,26,72,59,"#b88d68");b(43,17,68,27,light);b(43,31,68,52,"#ead3ac")
        e(86,26,121,57,"#a7bf99");b(89,26,118,31,"#d0d4b1")
        for i in range(5):e(94+i*4,34+(i%3)*5,97+i*4,37+(i%3)*5,"#f1d7a1")
    return im
