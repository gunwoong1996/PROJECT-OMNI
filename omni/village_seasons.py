"""Seasonal color treatment of the original map, with bounded weather effects."""
from functools import lru_cache
from PIL import Image, ImageDraw, ImageEnhance
import random
from . import village

@lru_cache(maxsize=16)
def landscape(season,phase,kind,holiday):
    from .world import artwork
    base=artwork("world_map",phase).copy().convert("RGB")
    # Transform greens and blossom colors only; preserve buildings, paths and river.
    px=base.load()
    for y in range(38,base.height):
        for x in range(base.width):
            r,g,b=px[x,y]
            green=g>r*1.04 and g>b*1.13 and g>47
            flower=r>b*1.06 and b>g*1.10 and r>120 and any(((x-cx)/rx)**2+((y-cy)/ry)**2<=1 for cx,cy,rx,ry in ((345,182,78,48),(530,58,35,28),(25,270,50,44),(585,235,47,40)))
            if not (green or flower):continue
            if season=="겨울":
                v=max(r,g,b);light=(min(231,round(v*.87+30)),min(239,round(v*.90+35)),min(245,round(v*.92+42)))
                px[x,y]=light
            elif season=="가을":
                if green:px[x,y]=(min(240,int(g*1.32)),min(213,int(g*.93)),min(165,int(b*.83)))
                else:px[x,y]=(min(255,r+9),min(230,int(r*.67)),min(170,int(b*.56)))
            elif season=="여름":
                if flower:px[x,y]=(int(g*.76),min(200,int(r*.68)),int(g*.75))
                else:px[x,y]=(int(r*.91),min(240,int(g*1.09)),int(b*.94))
    d=ImageDraw.Draw(base)
    # Small seasonal decorations off the walking lanes near the central tree.
    if holiday in ("christmas","newyear","birthday"):
        colors={"christmas":("#a84e4b","#f2ca83"),"newyear":("#7b9fca","#f5d47d"),"birthday":("#bd8bc7","#f7d0a1")}
        c,h=colors[holiday]
        for x,y in ((282,224),(397,219),(259,278),(390,267)):
            d.line((x,y,x,y-17),fill="#513b38",width=2)
            d.rectangle((x-4,y-20,x+4,y-12),fill=c,outline=h)
            d.rectangle((x-2,y-18,x+2,y-14),fill=h)
        d.line((282,204,305,217,343,222,375,215,397,199),fill=h,width=1)
        for x,y in ((295,211),(323,220),(354,220),(382,208)):d.polygon([(x-4,y),(x+4,y),(x,y+7)],fill=c)
    base=village.tint(base,phase)
    if kind in ("cloud","rain","fog","snow"):
        opacity={"cloud":.09,"rain":.16,"fog":.25,"snow":.07}[kind]
        base=Image.blend(base,Image.new("RGB",base.size,"#acb8c7" if phase!="밤" else "#56647c"),opacity)
    return base

# Fixed particles, sampled deterministically instead of adding canvas objects.
def particles(kind,t,width=623,height=465):
    if kind not in ("rain","snow","fog"):return ()
    rng=random.Random(753)
    out=[]
    for i in range(36 if kind=="rain" else 24 if kind=="snow" else 5):
        x=rng.randrange(width);y=rng.randrange(height)
        if kind=="rain":
            x=(x-t*18)%width;y=(y+t*105)%height
            out.append((x,y,min(width,x+2),min(height,y+8),"#a9c5dc"))
        elif kind=="snow":
            x=(x+t*(3+i%3))%width;y=(y+t*(10+i%7))%height
            out.append((x,y,min(width,x+2),min(height,y+2),"#f0efdf"))
        else:
            x=(x+t*5)%width
            out.append((x,y,min(width,x+42),y,"#a3b1ba"))
    return tuple(out)
