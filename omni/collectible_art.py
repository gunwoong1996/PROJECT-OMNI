"""Original symbolic collectible sprites; not photos or replicas of branded products."""
from PIL import Image, ImageDraw
import hashlib

PALETTES=[("#b8a0c7","#766788"),("#a9c4b7","#53796f"),("#d5b188","#a77d5e"),("#a6bad2","#7084a7"),("#d9aaa5","#9e726d")]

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
    if category=="게임기":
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
