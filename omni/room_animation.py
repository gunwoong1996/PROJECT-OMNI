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

INTERVAL=125  # 8 fps, appropriate for subtle pixel art
DOG_POSITION=(448,402)
RAIN={51,53,55,56,57,61,63,65,66,67,80,81,82,95,96,99}
SNOW={71,73,75,77,85,86}
SKY=((327,25,369,70),(375,25,464,70),(472,37,499,70),
     (332,76,369,128),(375,76,464,128),(472,76,527,128),
     (296,135,336,145),(343,135,369,145),(375,135,464,145),(472,135,527,145))
rng=random.Random(516)
DROPS=tuple((rng.randrange(284,529),rng.randrange(0,224),rng.uniform(.7,1.3)) for _ in range(36))
STARS=((352,43),(363,64),(401,37),(422,57),(449,38),(389,92),
       (411,115),(446,86),(505,108),(350,91),(361,116),(476,56))
GIFT_SPARKS=((615,381),(642,378),(650,395),(610,407))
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

def precipitation(code):
    return "snow" if code in SNOW else "rain" if code in RAIN else None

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
        self.mask=self.sky_mask.copy()
        d=ImageDraw.Draw(self.mask)
        for pane in PANES:d.polygon([(250+x,y) for x,y in pane],fill=255)

    def frame(self,t,code=None):
        im=self.base.copy()
        # Gentle, continuous lamp illumination, more visible after sunset.
        wave=(math.sin(t*2.2)+.3*math.sin(t*4.9))/1.3
        amplitude=.8 if self.phase in ("밤","저녁") else .30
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
        else:
            # Tiny translucent wisps slide behind the wood muntins, not over
            # the entire static cloud layer or the foreground character.
            for i,(start,yy) in enumerate(((296,105),(398,136))):
                xx=280+int((start-280+t*(6+i*3))%248)
                color=(255,239,203,57) if self.phase in ("아침","저녁") else (235,246,255,70)
                for dx,dy,ww,hh in ((-14,1,25,3),(-10,-2,18,4),(-5,-5,9,4),(5,0,9,3)):
                    d.rectangle((xx+dx,yy+dy,xx+dx+ww,yy+dy+hh),fill=color)
        alpha=ImageChops.multiply(fx.getchannel("A"),self.mask if weather else self.sky_mask)
        fx.putalpha(alpha)
        im.alpha_composite(fx)

        # Read-only sprite, breathe by two pixels with paws anchored to floor.
        if self.dog is not None:
            breath=(1+math.sin(t*2.1))/2
            shift=round(3*breath)
            dog=self.dog.resize((self.dog.width,self.dog.height+shift),Image.Resampling.NEAREST)
            im.alpha_composite(dog,(DOG_POSITION[0],DOG_POSITION[1]-shift))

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
