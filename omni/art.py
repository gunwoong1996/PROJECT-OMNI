"""Original art atlas and rendered astronomy map for the desktop UI."""
from pathlib import Path
import math
import random
import sys
import tkinter as tk
from PIL import Image, ImageTk, ImageEnhance
from .core import CATEGORIES
from .room import draw_room
from .season_art import layer
from . import room_animation, decor
from functools import lru_cache

BASE = Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent.parent)) / "assets"
PHASES={"아침":(0,0),"낮":(1,0),"저녁":(0,1),"밤":(1,1)}
DOG_POSITION=(448,402)

@lru_cache(maxsize=4)
def retriever(phase):
    """Separate sprite; the authored room atlas is never modified."""
    try:
        with Image.open(BASE/"retriever.webp") as image:dog=image.convert("RGBA")
    except (OSError,ValueError):return None
    factor={"아침":1.0,"낮":1.03,"저녁":.84,"밤":.65}.get(phase,1)
    return ImageEnhance.Brightness(dog).enhance(factor)

def room_panel(atlas,phase,season="여름",include_dog=True,decorations=()):
    ix,iy=PHASES.get(phase,(1,1));aw,ah=atlas.size
    panel=atlas.crop((ix*aw//2,iy*ah//2,(ix+1)*aw//2,(iy+1)*ah//2)).convert("RGBA")
    if season!="여름":panel.alpha_composite(layer(season,phase),(250,0))
    decor.decorate(panel,decorations,phase)
    dog=retriever(phase)
    if include_dog and dog is not None:
        panel.alpha_composite(dog,DOG_POSITION)
    return panel

ROOM_HOTSPOTS=((.36,.67,"오늘의 지식","learn"),(.76,.42,"망원경","map"),(.16,.37,"책장","library"),(.88,.66,"진열장","collection"),(.79,.83,"선물","gift"),(.67,.88,"동행","companion"))
HOT_RADIUS=12

def room_hotspot_at(hotspots,x,y):
    """Hit-test fixed marker bounds, independently of Tk's current canvas item."""
    candidates=[(abs(x-hx)**2+abs(y-hy)**2,target)
                for target,(hx,hy) in hotspots.items()
                if abs(x-hx)<=HOT_RADIUS and abs(y-hy)<=HOT_RADIUS]
    return min(candidates)[1] if candidates else None

def room_image(canvas,phase,has_gift,callback,season="여름",animated=True,weather_code=lambda:None,gender="male",decorations=()):
    """Keep the original aspect ratio; use stable canvas-level pointer events."""
    source=BASE/("room_female_atlas.webp" if gender=="female" else "room_atlas.webp")
    if not source.is_file():source=BASE/"room_atlas.webp"
    previous=getattr(canvas,"_omni_animator",None)
    if previous is not None:previous.stop()
    canvas._omni_animator=None
    if not getattr(canvas,"_omni_animation_bound",False):
        def cancel_animation(e):
            controller=getattr(canvas,"_omni_animator",None)
            if controller is not None:controller.stop()
        canvas.bind("<Destroy>",cancel_animation,add="+")
        canvas._omni_animation_bound=True
    # Clear only our widget-level bindings when redrawing or using fallback art.
    for event,func_id in getattr(canvas,"_omni_room_bindings",{}).items():
        canvas.unbind(event,func_id)
    canvas._omni_room_bindings={}
    canvas.configure(cursor="")
    canvas._omni_hotspots={}
    canvas._omni_hover=None
    if not source.is_file():
        return draw_room(canvas,phase,has_gift,callback,season)
    try:
        if getattr(canvas,"_omni_atlas_source",None)!=source:
            with Image.open(source) as im:canvas._omni_atlas=im.convert("RGB")
            canvas._omni_atlas_source=source
        panel=room_panel(canvas._omni_atlas,phase,season,decorations=decorations)
        w,h=max(1,canvas.winfo_width()),max(1,canvas.winfo_height())
        scale=min(w/panel.width,h/panel.height)
        size=(max(1,int(panel.width*scale)),max(1,int(panel.height*scale)))
        photo=ImageTk.PhotoImage(panel.resize(size,Image.Resampling.NEAREST),master=canvas)
        canvas.delete("all")
        canvas._omni_photo=photo
        x=(w-size[0])/2;y=(h-size[1])/2
        image_item=canvas.create_image(x,y,image=photo,anchor="nw")
        markers={}
        for u,v,label,target in ROOM_HOTSPOTS:
            px=x+u*size[0];py=y+v*size[1];tag="hot-"+target
            marker=canvas.create_polygon(px-10,py-5,px-5,py-10,px+5,py-10,px+10,py-5,
                px+10,py+5,px+5,py+10,px-5,py+10,px-10,py+5,
                fill="#263442",outline="#edd5a3",width=2,tags=tag)
            canvas.create_polygon(px,py-6,px+2,py-2,px+6,py,px+2,py+2,px,py+6,px-2,py+2,px-6,py,px-2,py-2,fill="#f6deb1",tags=tag)
            markers[target]=(marker,label)
            canvas._omni_hotspots[target]=(px,py)
        # Allocate the tooltip only once. Never create/delete items inside hover
        # callbacks, and never use item-level Enter/Leave (Tk can re-enter
        # those callbacks as its current item changes under the cursor).
        tip_bg=canvas.create_rectangle(0,0,1,1,fill="#202637",outline="#d4b483",state="hidden",tags="hot-tip")
        tip_text=canvas.create_text(0,0,text="",fill="#ffe9b8",font=("Malgun Gothic",9,"bold"),state="hidden",tags="hot-tip")
        def hover(target):
            old=canvas._omni_hover
            if target==old:return
            canvas._omni_hover=target
            if old in markers:canvas.itemconfigure(markers[old][0],fill="#263442")
            if target is None:
                canvas.itemconfigure("hot-tip",state="hidden")
                canvas.configure(cursor="")
                return
            canvas.configure(cursor="hand2")
            mark,label=markers[target];canvas.itemconfigure(mark,fill="#6f5835")
            hx,hy=canvas._omni_hotspots[target]
            half=53 if target=="learn" else 39
            center=max(half+3,min(w-half-3,hx));yy=hy-25 if hy>38 else hy+26
            canvas.coords(tip_bg,center-half,yy-11,center+half,yy+11)
            canvas.coords(tip_text,center,yy)
            canvas.itemconfigure(tip_text,text=label)
            canvas.itemconfigure("hot-tip",state="normal")
        def hit(e):return room_hotspot_at(canvas._omni_hotspots,e.x,e.y)
        def motion(e):hover(hit(e))
        def click(e):
            target=hit(e)
            if target is not None:
                # Navigation destroys this canvas; never touch it afterward.
                callback(target)
                return "break"
        canvas._omni_room_bindings={event:canvas.bind(event,handler) for event,handler in (("<Motion>",motion),("<Leave>",lambda e:hover(None)),("<Button-1>",click))}
        if animated:
            base=room_panel(canvas._omni_atlas,phase,season,include_dog=False,decorations=decorations)
            canvas._omni_animator=room_animation.Controller(canvas,room_animation.Scene(base,retriever(phase),phase,has_gift),size,image_item,weather_code)
    except (OSError,ValueError):draw_room(canvas,phase,has_gift,callback,season)

PLANETS=[("#81a89d","#bcddc5"),("#bc9269","#e9bc8e"),("#6689b5","#a5c9e5"),("#a190c2","#d3bce9"),
         ("#cfaf75","#f4d89c"),("#bd8196","#f0b8c4"),("#8ca775","#cbe1ac"),("#93a5c2","#c7d6ed")]

def galaxy(canvas,counts,callback,connections=None):
    canvas.delete("all")
    w,h=max(canvas.winfo_width(),1),max(canvas.winfo_height(),1)
    cx,cy=w*.5,h*.49
    # Sparse layered, muted night sky and nebula. Fixed seed avoids flicker.
    rng=random.Random(918)
    for _ in range(400):
        x=rng.uniform(0,w);y=rng.uniform(0,h)
        color=rng.choice(("#58617f","#35496b","#a7b4cc","#d4c6a0","#273753"))
        r=rng.choice((.5,.7,1,1.4))
        canvas.create_oval(x-r,y-r,x+r,y+r,fill=color,outline="")
    for i in range(3):
        rx=w*(.18+.11*i);ry=h*(.12+.105*i)
        canvas.create_oval(cx-rx,cy-ry,cx+rx,cy+ry,outline="#354663",dash=(2,7),width=1)
    # Wide ellipse instead of a cramped ring.
    rx=min(w*.35,420);ry=min(h*.32,235)
    positions={cat:(cx+rx*math.cos(i*math.tau/8-math.pi/2),cy+ry*math.sin(i*math.tau/8-math.pi/2)) for i,cat in enumerate(CATEGORIES)}
    for (a,b),n in (connections or {}).items():
        if a in positions and b in positions:
            canvas.create_line(*positions[a],*positions[b],fill="#e6bc73",width=min(4,1+n))
    for i,(cat,palette) in enumerate(zip(CATEGORIES,PLANETS)):
        a=i*math.tau/8-math.pi/2
        x=cx+rx*math.cos(a);y=cy+ry*math.sin(a)
        active=counts.get(cat,0)>0;color,highlight=palette if active else ("#47546e","#7787a2")
        tag="planet-"+str(i)
        canvas.create_line(cx,cy,x,y,fill="#61728b" if active else "#324260",dash=(2,6),width=1)
        for r in (36,30):
            canvas.create_oval(x-r,y-r,x+r,y+r,outline="#293b57" if not active else "#53647c",width=1,tags=tag)
        canvas.create_oval(x-22,y-22,x+22,y+22,fill=color,outline=highlight,width=1,tags=tag)
        canvas.create_arc(x-19,y-19,x+19,y+19,start=40,extent=133,style="arc",outline=highlight,width=4,tags=tag)
        canvas.create_arc(x-32,y-10,x+32,y+10,start=175,extent=190,style="arc",outline=highlight,width=2,tags=tag)
        canvas.create_text(x,y+43,text=cat,font=("Malgun Gothic",10,"bold"),fill="#e4ddcc",tags=tag)
        canvas.create_text(x,y+58,text=f"발견 {counts.get(cat,0)}",font=("Malgun Gothic",8),fill="#9aa8bc",tags=tag)
        if active:
            for n in range(min(counts[cat],8)):
                angle=n*2.39996;rr=29
                sx=x+rr*math.cos(angle);sy=y+rr*math.sin(angle)
                canvas.create_oval(sx-1.7,sy-1.7,sx+1.7,sy+1.7,fill="#fff0bb",outline="",tags=tag)
        canvas.tag_bind(tag,"<Button-1>",lambda e,c=cat:callback(c))
        canvas.tag_bind(tag,"<Enter>",lambda e:canvas.configure(cursor="hand2"))
        canvas.tag_bind(tag,"<Leave>",lambda e:canvas.configure(cursor=""))
    for r,col in [(48,"#24354e"),(37,"#414656"),(30,"#c39e69"),(25,"#f1d8a4")]:
        canvas.create_oval(cx-r,cy-r,cx+r,cy+r,fill=col,outline="")
    canvas.create_text(cx,cy,text="OMNI",fill="#40362d",font=("Georgia",11,"bold"))
    canvas.create_text(cx,cy+70,text="나의 지식 우주",fill="#f0dcb3",font=("Malgun Gothic",11,"bold"))
