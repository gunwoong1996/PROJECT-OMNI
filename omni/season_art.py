"""Original low-resolution outdoor scenery layer for the room's glass panes.
The authored room atlas is untouched: this draws an in-game seasonal layer.
"""
import random
from functools import lru_cache
from PIL import Image, ImageDraw

# Warm light at sunrise/sunset; cool tones at night. Pairs: far hills,
# near hills, meadow, shadow, branch/trunk, foliage, highlights.
PALETTES = {
 "봄": ("#91a9a3","#8ca780","#a7b784","#718d68","#78605a","#d995ad","#f6c4ce"),
 "여름": ("#83a9a6","#61947d","#8baf69","#537c58","#665445","#477c50","#91b878"),
 "가을": ("#9ea2a0","#a88a68","#c6a16c","#9a7853","#71574a","#b86c43","#e5b06a"),
 "겨울": ("#a7becd","#b1c7d3","#e2e8e7","#a2b9c9","#726f79","#738c9c","#f4f3ea"),
}
def tone(color, phase):
    rgb=tuple(int(color[i:i+2],16) for i in (1,3,5))
    factors={"아침":(1.04,0.98,0.91),"낮":(1,1,1),"저녁":(1.02,0.76,0.78),"밤":(.39,.49,.70)}
    return tuple(min(255,round(a*b)) for a,b in zip(rgb,factors.get(phase,(1,1,1))))

@lru_cache(maxsize=16)
def scenery(season,phase):
    # Original pixel landscape, two-pixel nearest-neighbor grid at atlas size.
    w,h=126,59
    img=Image.new("RGBA",(w,h));d=ImageDraw.Draw(img)
    far,near,field,shadow,trunk,leaf,light=[tone(c,phase) for c in PALETTES[season]]
    rng=random.Random(80)
    def ridge(points,c):
        d.polygon(points+[(w-1,h-1),(0,h-1)],fill=c)
    ridge([(0,15),(12,11),(23,16),(34,9),(43,13),(56,5),(67,14),(78,10),(90,16),(104,6),(115,11),(125,8)],far)
    ridge([(0,23),(15,17),(29,23),(43,16),(55,22),(71,13),(85,19),(101,15),(115,19),(125,15)],near)
    ridge([(0,35),(15,27),(37,34),(55,26),(75,31),(99,23),(125,30)],field)
    d.polygon([(0,52),(24,42),(46,46),(67,37),(92,43),(125,35),(125,58),(0,58)],fill=shadow)
    d.polygon([(0,55),(27,45),(45,49),(67,40),(91,47),(125,39),(125,58),(0,58)],fill=field)
    # Clustered tiny textures, distant rooftops, and trees at different depths.
    for _ in range(160):
        x=rng.randrange(w);y=rng.randrange(32,58)
        d.line((x,y,min(w-1,x+rng.randrange(1,4)),y),fill=rng.choice((field,shadow,light)),width=1)
    for x,y in [(14,32),(45,33),(85,28),(107,36)]:
        d.rectangle((x,y,x+5,y+4),fill=trunk)
        d.polygon([(x-1,y),(x+2,y-3),(x+6,y)],fill=light if season=="겨울" else shadow)
        if phase=="밤":d.point((x+2,y+2),fill="#c2a175")
    for x,y,size in [(5,45,14),(24,37,8),(40,47,13),(61,34,8),(75,48,14),(100,42,11),(119,51,16)]:
        d.line((x,y-size,x,y),fill=trunk,width=2)
        if season=="겨울":
            for side in (-1,1):
                d.line((x,y-size+7,x+side*4,y-size+3),fill=trunk,width=1)
                d.line((x,y-size+10,x+side*4,y-size+6),fill=trunk,width=1)
            d.point((x,y-size),fill=light)
            d.line((x-3,y+1,x+3,y+1),fill=light,width=1)
        else:
            for dx,dy,r in [(-3,3,3),(3,3,3),(0,0,4),(0,5,4)]:
                d.ellipse((x+dx-r,y-size+dy-r,x+dx+r,y-size+dy+r),fill=leaf)
            for _ in range(10):
                px=x+rng.randint(-3,3);py=y-size+rng.randint(-2,5)
                d.point((px,py),fill=light)
    if season=="겨울":
        # Snow-covered terrain is the seasonal illustration, not a claim of snowfall.
        for x in range(2,125,9):
            y=50+(x%5)
            d.line((x,y,min(x+4,125),y),fill=light)
    return img.resize((252,118),Image.Resampling.NEAREST)

# All bounds in the local window viewport (panel x+250, y+0).
# Preserve the wood muntins, foreground character, lamp and vase.
PANES=(
 ((34,149),(86,149),(86,184),(34,184)),
 ((93,149),(150,149),(150,184),(93,184)),
 ((157,149),(212,149),(212,184),(157,184)),
 ((220,149),(276,149),(276,184),(220,184)),
 ((37,190),(86,190),(86,222),(72,224),(66,220),(61,214),(50,207),(38,208)),
 ((93,190),(150,190),(150,209),(144,208),(135,199),(126,195),(113,194),(104,200),(93,208)),
 ((157,190),(212,190),(212,245),(157,245),(151,240),(151,220)),
 ((220,190),(276,190),(276,245),(260,245),(258,233),(247,224),(244,218),(240,211),(230,211),(226,220),(220,224)),
)
def layer(season,phase):
    """Return a transparent, clipped outdoor layer placed over the window."""
    image=Image.new("RGBA",(310,280))
    image.alpha_composite(scenery(season,phase),(30,131))
    mask=Image.new("L",image.size);d=ImageDraw.Draw(mask)
    for pane in PANES:d.polygon(pane,fill=255)
    # Preserve original transparent sky between the peaks.
    from PIL import ImageChops
    image.putalpha(ImageChops.multiply(image.getchannel("A"),mask))
    return image
