"""Local, low-rate pixel motion for the original OMNI room.
The atlas and retriever are read-only. All effects are clipped to small regions.
"""
import math
import random
import time
import tkinter as tk
from functools import lru_cache
from PIL import Image, ImageDraw, ImageChops, ImageEnhance
from .season_art import PANES

INTERVAL=83  # 12 fps, smooth pixel motion without busy looping
DOG_POSITION=(448,402)
RAIN={51,53,55,56,57,61,63,65,66,67,80,81,82,95,96,99}
SNOW={71,73,75,77,85,86}
FOG={45,48}
SKY=((327,25,369,70),(375,25,464,70),(472,37,499,70),
     (332,76,369,128),(375,76,464,128),(472,76,527,128),
     (296,135,336,145),(343,135,369,145),(375,135,464,145),(472,135,527,145))
rng=random.Random(516)
DROPS=tuple((rng.randrange(284,529),rng.randrange(0,224),rng.uniform(.7,1.3)) for _ in range(36))
STARS=((352,43),(363,64),(401,37),(422,57),(449,38),(389,92),
       (411,115),(446,86),(505,108),(350,91),(361,116),(476,56))
GIFT_SPARKS=((615,381),(642,378),(650,395),(610,407))
CLOUD_PANES=((287,76,336,128),(344,76,399,128),(407,76,464,128),(472,76,527,128),
             (285,135,336,148),(344,135,399,148),(407,135,464,148),(472,135,527,148))
LAMP_BOX=(437,201,537,313)
LEAF_BOX=(503,0,584,76)

@lru_cache(maxsize=1)
def lamp_mask():
    # Broad, softly feathered light on the shade and existing desk illumination.
    x0,y0,x1,y1=LAMP_BOX
    mask=Image.new("L",(x1-x0,y1-y0))
    mask.putdata([round(255*max(0,1-((x+x0-486)/48)**2-((y+y0-244)/56)**2)**2)
                  for y in range(y1-y0) for x in range(x1-x0)])
    return mask

@lru_cache(maxsize=1)
def leaf_mask():
    x0,y0,x1,y1=LEAF_BOX
    mask=Image.new("L",(x1-x0,y1-y0))
    # Keep the attached stem and the surrounding region fixed at the edges.
    mask.putdata([round(255*min(1,x/7,(x1-x0-1-x)/7,y/13,(y1-y0-1-y)/7))
                  for y in range(y1-y0) for x in range(x1-x0)])
    return mask

@lru_cache(maxsize=16)
def cloud_sprite(phase,variant):
    """Hand-drawn stepped cloud with layered silhouette, shadows and highlights."""
    palette={"아침":((238,218,189),(192,184,192),(255,240,211)),
             "낮":((220,232,242),(157,183,213),(248,248,237)),
             "저녁":((224,171,157),(150,128,155),(248,201,166)),
             "밤":((78,93,142),(49,67,112),(102,117,156))}[phase]
    main,shadow,light=palette
    im=Image.new("RGBA",(94,34));d=ImageDraw.Draw(im)
    if variant==0:
        outline=[(1,26),(1,22),(8,22),(8,17),(18,17),(18,12),(27,12),(27,7),(35,7),(35,3),(49,3),(49,7),(57,7),(57,13),(66,13),(66,10),(75,10),(75,16),(84,16),(84,21),(92,21),(92,29),(82,29),(82,32),(14,32),(14,29),(1,29)]
    else:
        outline=[(1,24),(8,24),(8,18),(20,18),(20,10),(30,10),(30,5),(41,5),(41,9),(53,9),(53,14),(64,14),(64,7),(76,7),(76,12),(84,12),(84,20),(92,20),(92,29),(76,29),(76,32),(16,32),(16,29),(1,29)]
    d.polygon(outline,fill=(*shadow,245))
    d.polygon([(4,25),(12,20),(24,20),(24,15),(33,15),(33,9),(45,9),(45,14),(55,14),(55,18),(66,18),(66,14),(77,14),(77,19),(86,22),(86,25)],fill=(*main,250))
    d.line((25,14,33,14,33,9,45,9,45,13),fill=(*light,255),width=2)
    d.line((66,17,66,14,77,14,77,19),fill=(*light,235),width=2)
    # A few clipped, dithered highlights soften the block silhouette while
    # remaining pixel art; the sprite is cached rather than regenerated.
    rng=random.Random(772+variant)
    pixels=im.load()
    for _ in range(120):
        x,y=rng.randrange(8,86),rng.randrange(4,29)
        r,g,b,a=pixels[x,y]
        if a and y<23:
            pixels[x,y]=tuple(min(255,c+8) for c in (r,g,b))+(a,)
    return im

def precipitation(code):
    return "snow" if code in SNOW else "rain" if code in RAIN else None

def condition(code):
    return precipitation(code) or ("fog" if code in FOG else "cloud" if code==3 else "")

def detail_mask(base):
    """Only existing paper/foliage and deliberately small light cone."""
    mask=Image.new("RGB",base.size)
    src=base.load();dst=mask.load()
    for y in range(268,298):
        for x in range(407,463):
            r,g,b=src[x,y][:3]
            if r>148 and g>104 and r>g and g>b*1.12:dst[x,y]=(min(255,int((g-104)*5)),0,0)
    for y in range(0,83):
        for x in range(504,581):
            r,g,b=src[x,y][:3]
            if g>r*1.02 and g>b*1.35:dst[x,y]=(0,min(255,int((g-r)*7)),0)
    for y in range(192,250):
        for x in range(461,524):
            r,g,b=dst[x,y]
            strength=max(0.,1-((x-492)/32)**2-((y-228)/35)**2)
            dst[x,y]=(r,g,round(strength*255))
    return mask

class Scene:
    """Immutable base plus deterministic effects, independent of Tk."""
    def __init__(self,base,dog,phase,has_gift):
        self.base=base
        self.dog=dog
        self.phase=phase
        self.has_gift=has_gift
        crop=base.crop(LAMP_BOX)
        self.lamp_bright=ImageEnhance.Brightness(crop).enhance(1.19)
        self.lamp_dark=ImageEnhance.Brightness(crop).enhance(.93)
        self.leaves=base.crop(LEAF_BOX)
        # Exclude original foliage and wooden window frame from the sky overlay.
        # Geometry is authored for the fixed 768×512 panel.
        self.sky_mask=Image.new("L",base.size)
        m=self.sky_mask.load();pixels=base.load()
        for x0,y0,x1,y1 in SKY:
            for y in range(y0,y1+1):
                for x in range(x0,x1+1):
                    r,g,b=pixels[x,y][:3]
                    if b>=g*.96 and b>r*1.04:m[x,y]=255
        # Precipitation can also pass over the outdoor terrain, but not the
        # actual wooden frame, indoor objects, or the foreground character.
        # Animate the actual visible cloud silhouettes, not faint overlays
        # over static clouds. Rebuild only sky-colored glass pixels inside
        # the middle window panes; retain all foreground wood/foliage.
        self.cloud_mask=Image.new("L",base.size)
        cm=self.cloud_mask.load()
        for x0,y0,x1,y1 in CLOUD_PANES:
            if y0>=135:continue  # preserve distant landscape and lower cloud bank
            if phase=="밤":y0=max(y0,103)
            for y in range(y0,y1+1):
                for x in range(x0,x1+1):
                    r,g,b=pixels[x,y][:3]
                    if phase=="밤" and (max(r,g,b)>145 or b<r*1.2):continue  # stars and moon
                    if ((phase in ("아침","저녁") and r>135 and g>100 and b>95 and g<r*1.18 and b>g*.72) or (b>=g*.90 and b>=r*.91 and (b>r*1.06 or max(r,g,b)-min(r,g,b)<42))):
                        cm[x,y]=255
        self.cloud_base=base.copy()
        # Median of original blue sky, sampled from the same window row.
        # Night uses the lower lane only, preserving the moon and stars.
        sky_rows={}
        for y in range(76,149):
            candidates=[]
            for x in range(343,528):
                if not cm[x,y]:continue
                r,g,b=pixels[x,y][:3]
                if b>r*1.30 and b>g*1.05:candidates.append((r,g,b))
            if candidates:
                candidates.sort(key=lambda c:sum(c))
                sky_rows[y]=candidates[len(candidates)//3]
        default=(29,48,85) if phase=="밤" else ((127,137,186) if phase=="저녁" else (91,161,223))
        backdrop=Image.new("RGBA",base.size)
        draw=ImageDraw.Draw(backdrop)
        for y in range(76,149):
            nearest=min(sky_rows,key=lambda yy:abs(yy-y)) if sky_rows else None
            rgb=sky_rows.get(nearest,default)
            if phase in ("아침","저녁"):
                top,bottom=((229,218,205),(250,225,185)) if phase=="아침" else ((195,143,178),(240,153,155))
                fraction=(y-76)/72
                rgb=tuple(round(a+(b-a)*fraction) for a,b in zip(top,bottom))
            draw.line((280,y,529,y),fill=(*rgb,255))
        if phase!="밤":self.cloud_base.paste(backdrop,(0,0),self.cloud_mask)
        self.mask=self.sky_mask.copy()
        d=ImageDraw.Draw(self.mask)
        for pane in PANES:d.polygon([(250+x,y) for x,y in pane],fill=255)
        # Conservative foreground protection for both authored avatars:
        # the lower glass layer is not permitted to spill over hair or neck.
        # The rest of the window remains animated.
        d.polygon(((340,194),(358,188),(386,188),(402,202),(403,245),(392,262),(338,262),(333,235)),fill=0)
        self.details=detail_mask(base)

    def frame(self,t,code=None):
        im=self.cloud_base.copy()
        # Independent near/far clouds travel ~10–16 screen px/s in the
        # minimum-size room and wrap only off the edges of the window.
        clouds=Image.new("RGBA",im.size)
        for i,(start,yy,speed) in enumerate(((288,91,22),(416,105,30),(190,82,16))):
            sprite=cloud_sprite(self.phase,i%2)
            if self.phase=="밤":
                yy=104+i*3
                sprite=sprite.resize((75,20),Image.Resampling.NEAREST)
            xx=184+int((start-184+t*speed)%450)
            clouds.alpha_composite(sprite,(xx,yy))
        clouds.putalpha(ImageChops.multiply(clouds.getchannel("A"),self.cloud_mask))
        im.alpha_composite(clouds)
        # Gentle, continuous lamp illumination, more visible after sunset.
        wave=(math.sin(t*2.2)+.3*math.sin(t*4.9))/1.3
        amplitude=.85 if self.phase in ("밤","저녁") else .40
        lamp=self.lamp_bright if wave>=0 else self.lamp_dark
        mask=lamp_mask().point(lambda p:round(p*abs(wave)*amplitude))
        im.paste(lamp,LAMP_BOX[:2],mask)
        if self.phase!="밤":
            sway=round(2*math.sin(t*.9))
            if sway:im.paste(ImageChops.offset(self.leaves,sway,0),LEAF_BOX[:2],leaf_mask())
        fx=Image.new("RGBA",im.size);d=ImageDraw.Draw(fx)
        weather=precipitation(code)
        if weather:
            for i,(x,y,speed) in enumerate(DROPS):
                yy=25+int((y+t*speed*(15 if weather=="snow" else 150))%222)
                xx=x+int(3*math.sin(t*.9+i)) if weather=="snow" else x+int((t*14)%7)
                if weather=="snow":
                    r=1 if i%4 else 2
                    d.rectangle((xx,yy,xx+r,yy+r),fill=(237,246,255,145 if self.phase=="밤" else 185))
                else:d.line((xx,yy,xx-2,yy+7),fill=(177,213,238,130),width=1)
        elif self.phase=="밤":
            for i,(x,y) in enumerate(STARS):
                pulse=(1+math.sin(t*1.7+i*1.8))/2
                alpha=round(25+165*pulse**3)
                d.rectangle((x,y,x+1,y+1),fill=(241,234,207,alpha))
                if pulse>.92:
                    d.point((x-1,y),fill=(214,224,255,125));d.point((x+2,y),fill=(214,224,255,125))
            # One short meteor after ~6 seconds, then every 26 seconds.
            progress=((t-6)%26)/1.15
            if t>=6 and progress<1:
                x=round(337+progress*166);y=round(34+progress*66)
                for j in range(11):
                    d.rectangle((x-j*2,y-j,x-j*2+1,y-j+1),fill=(250,235,200,max(0,235-j*20)))
        if condition(code) in ("fog","cloud"):
            haze=Image.new("RGBA",im.size,(98,110,131,0) if self.phase=="밤" else (182,194,202,0))
            haze.putalpha(self.mask.point(lambda p:round(p*(.23 if code in FOG else .11))))
            im.alpha_composite(haze)
        alpha=ImageChops.multiply(fx.getchannel("A"),self.mask if weather else self.sky_mask)
        fx.putalpha(alpha)
        im.alpha_composite(fx)

        # Preserve the original silhouette and anchored paws.
        if self.dog is not None:
            im.alpha_composite(self.dog,DOG_POSITION)

        if self.has_gift:
            spark=Image.new("RGBA",im.size);d=ImageDraw.Draw(spark)
            for i,(x,y) in enumerate(GIFT_SPARKS):
                pulse=(1+math.sin(t*2.6+i*2.2))/2
                if pulse>.6:
                    a=round(215*pulse)
                    d.rectangle((x,y-2,x+1,y+3),fill=(255,224,148,a))
                    d.rectangle((x-2,y,x+3,y+1),fill=(255,224,148,a))
            im.alpha_composite(spark)
        return im

class Controller:
    """Exactly one cancellable timer per room canvas; no item hover bindings."""
    def __init__(self,canvas,scene,size,image_item,weather_code):
        self.canvas=canvas;self.scene=scene;self.size=size
        self.image_item=image_item;self.weather_code=weather_code
        self.job=None;self.active=True;self.frames=0
        self.started=time.monotonic()
        self.job=canvas.after(INTERVAL,self.step)

    def stop(self):
        self.active=False
        if self.job is not None:
            try:self.canvas.after_cancel(self.job)
            except tk.TclError:pass  # Tk may already be destroying the window
            self.job=None

    def step(self):
        self.job=None
        if not self.active or not self.canvas.winfo_exists():return
        # Minimized/unmapped windows do not render frames.
        if not self.canvas.winfo_ismapped():
            self.job=self.canvas.after(500,self.step);return
        frame=self.scene.frame(time.monotonic()-self.started,self.weather_code())
        # Update the existing PhotoImage: no canvas-item creation/deletion
        # and no pointer event re-entry while playing the animation.
        self.canvas._omni_photo.paste(frame.resize(self.size,Image.Resampling.NEAREST))
        self.frames+=1
        self.job=self.canvas.after(INTERVAL,self.step)
