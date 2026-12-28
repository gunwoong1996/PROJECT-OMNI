"""Original symbolic collectible sprites; not photos or replicas of branded products."""
from PIL import Image, ImageDraw
import hashlib

PALETTES=[("#b8a0c7","#766788"),("#a9c4b7","#53796f"),("#d5b188","#a77d5e"),("#a6bad2","#7084a7"),("#d9aaa5","#9e726d")]

def specific_kind(title,category):
    text=title.casefold()
    if category=="트레이딩 카드":
        if any(x in text for x in ("야구","baseball","맨틀","mantle","루스","babe ruth")):return "baseball"
        if any(x in text for x in ("축구","football","soccer","메시","호날두")):return "football"
        if any(x in text for x in ("농구","basketball","nba","조던")):return "basketball"
        if any(x in text for x in ("포켓몬","pokemon","포켓몬스터","유희왕","magic","매직")):return "fantasy_card"
    if category in ("전자기기","기타 수집품","골동품"):
        if any(x in text for x in ("카메라","camera","라이카","leica","폴라로이드")):return "camera"
        if any(x in text for x in ("라디오","radio","트랜지스터")):return "radio"
        if any(x in text for x in ("축음기","턴테이블","레코드 플레이어","gramophone")):return "turntable"
    if category=="게임기" and any(x in text for x in ("플레이스테이션","playstation","xbox","엑스박스","콘솔","패미컴","슈퍼패미컴")):return "console"
    if category=="화폐·우표" and any(x in text for x in ("우표","stamp","페니 블랙","penny black")):return "stamp"
    if category=="자동차·기계" and any(x in text for x in ("기차","기관차","열차","locomotive")):return "train"
    if category=="시계" and any(x in text for x in ("회중","pocket watch")):return "pocket"
    return None

def art_caption(title,category):
    labels={"baseball":"야구 카드","football":"축구 카드","basketball":"농구 카드","fantasy_card":"판타지 카드","camera":"카메라","radio":"라디오","turntable":"음반 재생기","console":"거치형 게임기","stamp":"우표","train":"기관차","pocket":"회중시계"}
    key=specific_kind(title,category)
    return (labels[key]+" · 주제 기반 픽셀 표현 (실제 제품 아님)") if key else category+" · 분야 아이콘 (실제 제품 아님)"

def illustration(title,category,scale=2):
    color,shade=PALETTES[int.from_bytes(hashlib.sha256(title.encode()).digest()[:2],"big")%len(PALETTES)]
    w,h=112,72; im=Image.new("RGB",(w,h),"#252a38");d=ImageDraw.Draw(im)
    def b(x,y,x2,y2,c):d.rectangle((x,y,x2,y2),fill=c)
    def e(x,y,x2,y2,c):d.ellipse((x,y,x2,y2),fill=c)
    def p(points,c):d.polygon(points,fill=c)
    # Inset museum niche, soft light and oak pedestal.
    b(4,4,107,67,"#343b48");b(7,7,104,55,"#414a55");b(10,10,101,52,"#394550")
    p([(39,9),(73,9),(97,53),(15,53)],"#49545c")
    e(25,53,88,62,"#2e3038");b(16,60,95,63,"#a78c68");b(13,64,98,67,"#755f4d")
    kind=specific_kind(title,category)
    if kind in ("baseball","football","basketball","fantasy_card"):
        # Original concept card: never reproduce a particular branded card,
        # athlete's portrait, protected layout or character artwork.
        b(35,8,76,58,"#796b62");b(37,7,74,55,"#eee2c9")
        b(40,10,71,43,"#718f7d" if kind=="baseball" else "#748ba6")
        if kind=="baseball":
            b(40,32,71,43,"#a3ac78")
            p([(49,35),(55,29),(64,35),(55,41)],"#dbbc8b")
            p([(45,40),(45,29),(51,23),(61,23),(67,29),(67,40)],"#d9dcd5")
            e(51,13,61,25,"#d1a783");b(50,12,62,16,"#405672");b(59,15,65,17,"#405672")
            d.line((63,32,71,20),fill="#dfbd84",width=2)
            e(41,12,45,16,"#eee5d1")
        elif kind in ("football","basketball"):
            e(49,13,62,25,"#d9ae91");b(47,26,64,39,"#e6b96e");b(53,29,59,34,"#435771")
            e(63,35,70,42,"#d59159" if kind=="basketball" else "#eee1c9")
            d.line((66,36,66,41),fill="#533e37",width=1)
        else:
            e(48,15,63,32,"#d1b895");p([(44,33),(55,24),(68,34),(55,42)],"#b2d0bb");e(53,19,55,22,"#494454")
        b(42,46,69,48,"#ab967a");b(46,51,65,52,"#b7a58b")
    elif kind=="camera":
        b(29,24,83,52,shade);b(31,20,81,48,color);b(39,16,53,21,"#cbd1cd")
        e(43,23,69,49,"#263840");e(47,27,65,45,"#617e8c");e(51,31,61,41,"#243b52");b(70,24,77,29,"#eee0bc")
    elif kind=="radio":
        b(30,16,84,54,shade);b(32,18,82,52,color);b(37,22,78,28,"#e8dbb9")
        for yy in range(32,49,3):b(37,yy,61,yy+1,"#47545a")
        e(67,34,78,45,"#eae2b9");d.line((75,16,83,8),fill="#c3cbd0",width=2)
    elif kind=="turntable":
        b(29,19,84,51,shade);b(31,17,82,47,color);e(35,19,65,45,"#232a32");e(47,29,53,35,"#b76f5f");d.line((75,22,75,34,62,38),fill="#e3d8ba",width=2)
    elif kind=="console":
        b(25,29,87,48,shade);b(27,26,85,45,color);b(32,31,80,35,"#39424b");b(57,38,79,41,"#cbc9b7")
        p([(36,48),(49,48),(54,53),(50,57),(34,57),(30,53)],"#677d86");b(35,51,42,53,"#26343c");e(46,51,50,55,"#d6b78e")
    elif kind=="stamp":
        for x in range(40,73,4):b(x,9,x+2,11,"#e9d9b8");b(x,53,x+2,55,"#e9d9b8")
        b(39,11,73,53,"#e9d9b8");b(43,15,69,49,color);e(50,20,62,36,shade);p([(47,43),(53,34),(60,34),(66,43)],shade);b(46,46,66,47,"#e1d1ae")
    elif kind=="train":
        b(26,35,90,50,shade);b(34,20,65,39,color);b(64,27,85,40,color);b(39,23,48,32,"#344f5b");b(55,12,61,26,shade)
        for x in (39,57,77):e(x-6,46,x+6,57,"#2c333c");e(x-2,50,x+2,54,"#d8c4a3")
    elif kind=="pocket":
        e(35,16,77,57,shade);e(38,18,74,54,"#d4ba86");e(43,23,69,49,"#ede1c6");b(53,10,59,18,shade);e(50,6,62,15,color)
        d.line((56,36,56,26),fill="#4d4a46",width=2);d.line((56,36,64,40),fill="#4d4a46",width=2)
    elif category=="게임기":
        b(39,17,75,55,shade);b(41,15,73,52,color);b(45,19,69,34,"#252c36");b(47,21,67,32,"#8eae9b")
        b(45,40,55,43,"#29343b");b(48,37,51,46,"#29343b");e(61,39,65,43,"#bc7972");e(68,36,72,40,"#bc7972")
        b(51,49,60,50,"#7d706d")
    elif category=="트레이딩 카드":
        b(36,9,75,58,shade);b(38,8,73,55,"#e7d6b7");b(41,12,70,39,color)
        p([(46,33),(56,16),(65,33)],shade);e(58,18,66,26,"#efd5a1")
        b(42,44,69,46,"#b9a68c");b(42,49,62,50,"#b9a68c")
    elif category=="전자기기":
        b(29,20,83,49,shade);b(31,17,81,45,color);b(35,21,77,40,"#253e4a");b(38,24,74,37,"#729da2")
        b(50,45,63,54,shade);b(42,54,71,57,color);e(75,41,77,43,"#dcebad")
    elif category=="시계":
        b(51,8,62,22,shade);b(51,47,62,58,shade);e(37,17,77,55,shade);e(41,20,73,51,color);e(45,24,69,47,"#eee0bd")
        for x,y in [(56,26),(56,44),(47,35),(67,35)]:b(x,y,x+1,y+1,"#605b56")
        d.line((56,35,56,28),fill="#393d45",width=2);d.line((56,35,64,38),fill="#393d45",width=2)
    elif category=="화폐·우표":
        e(31,16,69,54,shade);e(33,14,71,52,"#d4ad64");e(37,18,67,48,"#c49a51");e(41,22,63,44,"#dfbe73")
        b(49,28,54,40,"#ad864e");b(55,26,59,41,"#ad864e")
        b(72,24,84,44,"#d9d2ba");b(75,27,81,40,color)
    elif category=="골동품":
        b(50,12,64,19,"#d9c6ae");p([(52,19),(63,19),(68,29),(74,44),(70,54),(43,54),(39,44),(47,29)],shade)
        p([(53,19),(62,19),(66,30),(70,44),(66,51),(46,51),(43,44),(49,30)],color);b(46,34,68,37,"#d9c6ae");b(44,44,69,46,shade)
    elif category=="장난감·피규어":
        e(44,13,68,36,color);b(48,33,64,47,shade);b(43,35,48,45,color);b(64,35,69,45,color)
        b(49,47,54,55,color);b(58,47,64,55,color);b(50,23,52,24,"#313743");b(61,23,63,24,"#313743")
    elif category=="자동차·기계":
        p([(24,43),(35,40),(42,29),(69,29),(78,40),(88,44),(86,51),(25,51)],shade)
        p([(26,42),(38,38),(45,30),(67,30),(75,40),(86,44),(83,48),(29,48)],color)
        b(44,33,55,38,"#d4e1e1");b(59,33,69,38,"#d4e1e1")
        for x in (39,73):e(x-6,45,x+6,57,"#252b33");e(x-3,48,x+3,54,"#b4bac1")
    elif category=="예술·디자인":
        b(31,11,80,55,"#b99b77");b(35,15,76,51,"#e7d6ac");b(39,19,72,47,color)
        p([(40,46),(52,30),(62,40),(71,25),(71,47)],shade);e(43,22,52,31,"#f3ce8a")
    else:
        b(36,21,76,54,shade);b(38,18,74,50,color);b(36,15,76,21,"#cab18c")
        b(50,20,62,51,"#d9b77d");b(54,27,58,34,"#785b50")
    return im.resize((w*scale,h*scale),Image.Resampling.NEAREST)
