"""Spatial navigation over the existing record pages; no new player data."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import json
import sys
import time
import math
import tkinter as tk
from PIL import Image, ImageTk
from . import life, life_expansion, life_story, village, adventure

ASSETS=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent.parent))/"assets"

@dataclass(frozen=True)
class Action:
    page:str
    label:str
    x:float
    y:float

@dataclass(frozen=True)
class Space:
    key:str
    title:str
    icon:str
    cell:tuple
    actions:tuple

SPACES=(
    Space("home","나의 서재","home",None,(Action("learn","오늘의 지식",.36,.67),Action("gift","별빛 우편함",.79,.83),Action("notes","생각 기록",.52,.74))),
    Space("world_library","대도서관","library",(0,0),(Action("library","백과사전",.20,.39),Action("review","망각 우체통",.79,.40))),
    Space("world_observatory","천문대","map",(1,0),(Action("map","지식 우주",.52,.51),)),
    Space("world_training","훈련장","skills",(0,1),(Action("activity","성실함의 기록",.16,.68),Action("growth","두 세계의 성장",.48,.49),Action("skills","인생 스킬트리",.50,.77),Action("journey","미지의 여정",.83,.36))),
    Space("world_museum","박물관","honor",(1,1),(Action("collection","소장품 전시장",.23,.48),Action("honor","명예의 전당",.76,.42))),
    Space("world_archive","인생 기록관","timeline",(0,2),(Action("profile","나의 인물도감",.17,.69),Action("timeline","인생 연대기",.49,.40),Action("philosophy","나의 철학",.50,.72),Action("proof","나를 증명하기",.82,.44))),
)
BY_KEY={s.key:s for s in SPACES}
MAP=Space("world_map","별빛 마을","map",(1,2),(
    Action("world_library","대도서관",.24,.18),Action("world_observatory","천문대",.70,.16),
    Action("world_training","훈련장",.19,.38),Action("world_museum","박물관",.80,.37),
    Action("home","나의 서재",.20,.68),Action("world_archive","인생 기록관",.83,.68)))
# Generated atlas cells have nonuniform row heights; explicit normalized bounds exclude dividers.
BOUNDS=((0,389/1254,785/1254,1),(0,.5,1))

PAGE_SPACE={a.page:s.key for s in SPACES for a in s.actions}
NAV_KEYS=tuple(BY_KEY)
def spatial(store):
    return store.get("world_navigation","1")!="0"

def order(store):
    try:raw=json.loads(store.get("world_order","[]"))
    except (TypeError,ValueError):raw=[]
    return list(dict.fromkeys([k for k in raw if isinstance(k,str) and k in BY_KEY]+list(NAV_KEYS))) if isinstance(raw,list) else list(NAV_KEYS)

def destination(page):
    return page if page in BY_KEY else "world_training" if page=="character" else "home" if page in ("decor","daily_event","event_journal") else PAGE_SPACE.get(page)

def page_status(store,today):
    k,g,n,lv,xp=store.stats()
    ex=life_expansion.load(store);story=life_story.load(store)
    activity=life.load(store)["activities"]
    missions,ideas=store.growth_stats()
    learned=store.rows("SELECT COUNT(*) FROM knowledge WHERE day=? AND daily=1 AND learned=1 AND deleted=0",(today,))[0][0]
    gifts=store.rows("SELECT COUNT(*) FROM gifts WHERE claimed=0 AND deleted=0 AND day<=? AND title IS NOT NULL",(today,))[0][0]
    reviews=sum(r["result"] is None for r in store.review_rows())
    return {"learn":f"{learned}/3 학습","gift":f"{gifts}개 미수령","notes":f"{n}개 기록","library":f"{k}개 발견","review":f"{reviews}개 편지",
        "map":f"{k}개 지식","activity":f"{len(activity)}개 활동","growth":f"{missions+ideas}개 완료","skills":f"{len(ex['skills'])}개 스킬",
        "journey":f"{sum(r['progress']==100 for r in story['goals'])}/{len(story['goals'])} 달성",
        "collection":f"{g}개 소장","honor":f"{len(ex['honors'])}개 업적","profile":f"Lv. {lv:02}",
        "timeline":f"{len(life_story.timeline(store))}개 사건","philosophy":f"{len(story['philosophies'])}개 기록","proof":"선택하여 공유"}

@lru_cache(maxsize=8)
def artwork(key,phase="밤"):
    if key=="home":
        from .art import room_panel
        with Image.open(ASSETS/"room_atlas.webp") as im:return room_panel(im,phase,include_dog=True).convert("RGB")
    cell=MAP.cell if key==MAP.key else BY_KEY[key].cell
    with Image.open(ASSETS/"world_atlas.webp") as im:
        w,h=im.size;x,y=cell
        ys,xs=BOUNDS
        return im.crop((round(xs[x]*w)+2,round(ys[y]*h)+2,round(xs[x+1]*w)-2,round(ys[y+1]*h)-2)).convert("RGB")

def hit(hotspots,x,y):
    candidates=[((x-hx)**2+(y-hy)**2,p) for p,(hx,hy) in hotspots.items() if abs(x-hx)<=18 and abs(y-hy)<=18]
    return min(candidates)[1] if candidates else None

class Scene(tk.Canvas):
    """Stable, resize-aware object markers; only widget-level pointer bindings."""
    def __init__(self,parent,space,callback,phase="밤",font="Malgun Gothic"):
        super().__init__(parent,bg=parent.cget("bg"),highlightthickness=0,bd=0,height=180)
        self.space=space;self.callback=callback;self.phase=phase;self.font=font
        self.hotspots={};self.labels={};self.hover=None;self.markers={};self.photo=None
        self.bind("<Configure>",self.draw)
        self.bind("<Motion>",self.motion);self.bind("<Leave>",lambda e:self.highlight(None))
        self.bind("<Button-1>",self.click)
    def get_artwork(self):return artwork(self.space.key,self.phase)
    def draw(self,event=None):
        w,h=max(1,self.winfo_width()),max(1,self.winfo_height())
        self.delete("all");self.hotspots={};self.labels={};self.markers={};self.hover=None
        self.configure(cursor="")
        try:
            im=self.get_artwork()
            scale=min(w/im.width,h/im.height)
            size=(max(1,int(im.width*scale)),max(1,int(im.height*scale)))
            self.photo=ImageTk.PhotoImage(im.resize(size,Image.Resampling.NEAREST),master=self)
            x,y=(w-size[0])/2,(h-size[1])/2
            self.create_image(x,y,image=self.photo,anchor="nw")
        except (OSError,ValueError):
            # Keyboard-visible action buttons remain available even if artwork is missing.
            x,y=0,0;size=(w,h)
            self.create_text(w/2,h*.12,text=self.space.title,fill="#d4b483",font=(self.font,16,"bold"))
        self.view_rect=(x,y,size[0],size[1])
        for action in self.space.actions:
            px,py=x+size[0]*action.x,y+size[1]*action.y
            self.hotspots[action.page]=(px,py)
            marker=self.create_oval(px-12,py-12,px+12,py+12,fill="#1b2934",outline="#f0d5a1",width=2)
            self.create_polygon(px,py-6,px+6,py,px,py+6,px-6,py,fill="#ffe4ac",outline="")
            self.markers[action.page]=marker
            label=self.create_text(px,py-23,text=action.label,fill="#fff3db",font=(self.font,9,"bold"))
            x1,y1,x2,y2=self.bbox(label)
            bg=self.create_rectangle(x1-5,y1-2,x2+5,y2+2,fill="#202b38",outline="#9d8057")
            self.tag_lower(bg,label)
            self.labels[action.page]=(x1-5,y1-2,x2+5,y2+2)
    def highlight(self,target):
        if target==self.hover:return
        if self.hover in self.markers:self.itemconfigure(self.markers[self.hover],fill="#1b2934")
        self.hover=target
        if target in self.markers:self.itemconfigure(self.markers[target],fill="#a7793b")
        self.configure(cursor="hand2" if target else "")
    def target_at(self,x,y):
        return hit(self.hotspots,x,y) or next((p for p,(x1,y1,x2,y2) in self.labels.items() if x1<=x<=x2 and y1<=y<=y2),None)
    def motion(self,e):self.highlight(self.target_at(e.x,e.y))
    def click(self,e):
        target=self.target_at(e.x,e.y)
        if target:self.callback(target)


class VillageScene(Scene):
    """A local walking layer over the original illustrated map.

    One timer, fixed canvas items and widget-local key events. No global
    key bindings, nested event loops, fullscreen capture, or state writes.
    """
    KEYS={"left":(-1,0),"a":(-1,0),"right":(1,0),"d":(1,0),"up":(0,-1),"w":(0,-1),"down":(0,1),"s":(0,1)}
    def __init__(self,parent,callback,phase="밤",font="Malgun Gothic",gender="male",rank=0,start="home",status=None,remember=None,animated=True,guide=None,accessory=0):
        super().__init__(parent,MAP,callback,phase,font)
        self.walker=village.Walker(start);self.gender=gender;self.rank=rank
        self.status=status or (lambda text:None);self.remember=remember or (lambda node:None)
        self.guide=guide;self.accessory=accessory;self.dog_photos={};self.npc_boxes={};self.npc_photos=[]
        self.trail=[self.walker.position];self.dog_position=self.walker.position;self.dog_facing="right"
        self.animated=animated;self.held_keys=set();self.destination=None;self.sprite_photos={}
        self._job=None;self._closed=False;self._last=time.monotonic();self._last_node=None;self._last_caption=None
        self._sprite_item=None;self._sprite_key=None
        self.configure(takefocus=True)
        self.bind("<KeyPress>",self.key_press);self.bind("<KeyRelease>",self.key_release)
        self.bind("<FocusOut>",self.unfocus);self.bind("<Destroy>",self.destroyed,add="+")
        self._job=self.after(35,self.tick)
    def get_artwork(self):return village.tint(artwork(self.space.key,self.phase),self.phase)
    def map_point(self,point):
        x,y,w,h=self.view_rect
        return x+point[0]*w/village.WIDTH,y+point[1]*h/village.HEIGHT
    def logical_point(self,x,y):
        ox,oy,w,h=self.view_rect
        return (x-ox)*village.WIDTH/w,(y-oy)*village.HEIGHT/h
    def draw(self,event=None):
        super().draw(event)
        self.sprite_photos={};self._sprite_key=None;self.dog_photos={};self.npc_boxes={};self.npc_photos=[]
        # Ambient objects and travel ring are allocated only on resize.
        self._lights=[self.create_oval(0,0,0,0,outline="",fill="#f4db99",state="hidden") for _ in range(5)]
        self._petals=[self.create_rectangle(0,0,0,0,outline="",fill="#f5c0ce",state="hidden") for _ in range(6)]
        self._ripples=[self.create_line(0,0,0,0,fill="#b3dce8",width=1,state="hidden") for _ in range(3)]
        self._ring=self.create_oval(0,0,0,0,outline="#f3d390",width=2,state="hidden")
        self._shadow=self.create_oval(0,0,0,0,fill="#2b2730",outline="")
        self._dog_item=self.create_image(0,0,anchor="s")
        if self.guide:
            _,_,w,h=self.view_rect
            size=max(22,round(34*min(w/village.WIDTH,h/village.HEIGHT)))
            for key,node in adventure.FIELD_GUIDES.items():
                x,y=self.map_point(village.NODES[node])
                # Stand on the verge, allowing the player to use the original lane.
                x+=14;y-=5
                pic=ImageTk.PhotoImage(village.sprite("female" if key in ("guide_library","guide_museum") else "male",2,"down",0).resize((round(size*.75),size),Image.Resampling.NEAREST),master=self)
                self.npc_photos.append(pic)
                self.create_image(x,y,image=pic,anchor="s")
                self.create_oval(x-6,y-size-11,x+6,y-size+1,fill="#263746",outline="#eed49d")
                self.create_text(x,y-size-5,text="!",font=(self.font,8,"bold"),fill="#ffe6b4")
                self.npc_boxes[key]=(x-11,y-size-12,x+11,y+3)
        self._sprite_item=self.create_image(0,0,anchor="s")
        self._hint_bg=self.create_rectangle(0,0,0,0,fill="#25313b",outline="#edcf96",state="hidden")
        self._hint=self.create_text(0,0,text="E",font=(self.font,8,"bold"),fill="#ffdf9f",state="hidden")
        self.paint()
    def paint(self):
        if self._sprite_item is None:return
        px,py=self.map_point(self.walker.position)
        _,_,w,h=self.view_rect;scale=min(w/village.WIDTH,h/village.HEIGHT)
        # Remain legible even at the minimum supported window size.
        height=max(24,round(40*scale));width=max(18,round(height*24/32))
        f=1+int(self.walker.walked/8)%2 if self.walker.moving else 0
        key=(self.walker.facing,f,width,height)
        if self._sprite_key!=key:
            if key not in self.sprite_photos:
                im=village.sprite(self.gender,self.rank,key[0],key[1]).resize((width,height),Image.Resampling.NEAREST)
                self.sprite_photos[key]=ImageTk.PhotoImage(im,master=self)
            self.itemconfigure(self._sprite_item,image=self.sprite_photos[key]);self._sprite_key=key
        self.coords(self._shadow,px-width*.32,py-4,px+width*.32,py+2)
        self.coords(self._sprite_item,px,py)
        self.paint_dog(height)
        door=self.walker.near_door
        npc=self.near_guide() if not door else None
        if door or npc:
            hx=px+width*.65+8;hy=py-height*.42
            self.coords(self._hint_bg,hx-9,hy-7,hx+9,hy+7)
            self.coords(self._hint,hx,hy)
            self.itemconfigure(self._hint_bg,state="normal");self.itemconfigure(self._hint,state="normal")
            caption="E · "+BY_KEY[door].title+" 입장" if door else "E · "+adventure.GUIDES[npc].name+" 대화"
        else:
            self.itemconfigure(self._hint_bg,state="hidden");self.itemconfigure(self._hint,state="hidden")
            caption="이동 중" if self.walker.moving else "길을 따라 탐험"
        if caption!=self._last_caption:self.status(caption);self._last_caption=caption
        if self.walker.node!=self._last_node:
            self._last_node=self.walker.node;self.remember(self._last_node)
        if self.destination and self.walker.automatic:
            xx,yy=self.map_point(village.NODES[self.destination]);r=max(4,6*scale)
            self.coords(self._ring,xx-r,yy-r,xx+r,yy+r);self.itemconfigure(self._ring,state="normal")
        else:
            self.destination=None;self.itemconfigure(self._ring,state="hidden")
        if self.animated:self.ambient(time.monotonic())
    def near_guide(self):
        if not self.guide:return None
        key=min(adventure.FIELD_GUIDES,key=lambda k:village.distance(self.walker.position,village.NODES[adventure.FIELD_GUIDES[k]]))
        return key if village.distance(self.walker.position,village.NODES[adventure.FIELD_GUIDES[key]])<=23 else None
    def paint_dog(self,height):
        # Follow the previously walked path, not a straight line through river.
        pos=self.walker.position
        if village.distance(pos,self.trail[-1])>=2:
            self.trail.append(pos)
            if len(self.trail)>40:self.trail=self.trail[-40:]
        remain=27;target=self.trail[0]
        for a,b in zip(reversed(self.trail[1:]),reversed(self.trail[:-1])):
            d=village.distance(a,b)
            if d>=remain:
                ratio=remain/d;target=(a[0]+(b[0]-a[0])*ratio,a[1]+(b[1]-a[1])*ratio);break
            remain-=d
        old=self.dog_position;moving=village.distance(old,target)>.4
        if abs(target[0]-old[0])>.2:self.dog_facing="right" if target[0]>old[0] else "left"
        self.dog_position=target
        width=max(20,round(height*.86));h=max(15,round(width*.75))
        frame=1+int(self.walker.walked/8)%2 if moving else 0
        key=(self.dog_facing,frame,width,h)
        if key not in self.dog_photos:
            im=adventure.dog(key[0],key[1],self.accessory).resize((width,h),Image.Resampling.NEAREST)
            self.dog_photos[key]=ImageTk.PhotoImage(im,master=self)
        self.itemconfigure(self._dog_item,image=self.dog_photos[key])
        x,y=self.map_point(target)
        # At spawn, offset the resting dog a few pixels so both are visible.
        if village.distance(pos,target)<3:x-=width*.8
        self.coords(self._dog_item,x,y)
        self.dog_box=(x-width/2,y-h,x+width/2,y)
    def guide_at(self,x,y):
        if not self.guide:return None
        for key,(a,b,c,d) in self.npc_boxes.items():
            if a<=x<=c and b<=y<=d:return key
        a,b,c,d=getattr(self,"dog_box",(0,0,0,0))
        return "guide_home" if a<=x<=c and b<=y<=d else None
    def motion(self,e):
        super().motion(e)
        if not self.hover:self.configure(cursor="hand2" if self.guide_at(e.x,e.y) else "")
    def ambient(self,t):
        # Glints, falling petals and river ripples use stable, bounded items.
        for i,(xx,yy) in enumerate(((272,250),(427,221),(211,322),(57,222),(338,243))):
            x,y=self.map_point((xx,yy));r=1+max(0,math.sin(t*2.0+i*1.3))*1.7
            self.coords(self._lights[i],x-r,y-r,x+r,y+r)
            self.itemconfigure(self._lights[i],state="normal",fill="#fff0b5" if math.sin(t*2+i)>0 else "#d9ae6a")
        for i in range(len(self._petals)):
            q=(t*(9+i%2*2)+i*17)%86
            x,y=self.map_point((302+i*11+math.sin(q*.08+i)*9,179+q))
            self.coords(self._petals[i],x,y,x+2,y+1)
            self.itemconfigure(self._petals[i],state="normal" if q<78 else "hidden")
        for i in range(len(self._ripples)):
            q=(t*11+i*31)%86;x,y=self.map_point((351+q*1.55,391+q*.50))
            self.coords(self._ripples[i],x,y,x+5+math.sin(t+i)*2,y)
            self.itemconfigure(self._ripples[i],state="normal")
    def tick(self):
        if self._closed:return
        t=time.monotonic();dt=min(.12,t-self._last);self._last=t
        dx=sum(self.KEYS[k][0] for k in self.held_keys);dy=sum(self.KEYS[k][1] for k in self.held_keys)
        self.walker.step(dt,(dx,dy) if dx or dy else None)
        self.paint();self._job=self.after(35,self.tick)
    def key_press(self,event):
        key=event.keysym.lower()
        if key in self.KEYS:
            self.held_keys.add(key);self.walker.cancel_route();self.destination=None
            return "break"
        if key in ("e","return","space"):
            target=self.walker.near_door
            if target:self.callback(target)
            elif self.near_guide():self.guide(self.near_guide())
            return "break"
        if key=="escape":
            self.held_keys.clear();self.walker.cancel_route();self.destination=None;self.paint()
            return "break"
    def key_release(self,event):
        key=event.keysym.lower()
        if key in self.KEYS:self.held_keys.discard(key);return "break"
    def unfocus(self,event=None):
        self.held_keys.clear();self.walker.cancel_route();self.destination=None
    def destroyed(self,event):
        if event.widget is not self:return
        self._closed=True;self.held_keys.clear()
        if self._job is not None:
            try:self.after_cancel(self._job)
            except tk.TclError:pass
        self._job=None
    def click(self,event):
        target=self.target_at(event.x,event.y)
        if target:
            self.callback(target);return
        guide=self.guide_at(event.x,event.y)
        if guide:self.guide(guide);return
        self.focus_set()
        if not hasattr(self,"view_rect"):return
        point=self.logical_point(event.x,event.y)
        if not (0<=point[0]<=village.WIDTH and 0<=point[1]<=village.HEIGHT):return
        goal=village.nearest(point)
        # Clicking the nearby path starts a walk; scenery is not passable.
        if village.distance(point,village.NODES[goal])<=33:
            self.held_keys.clear();self.destination=goal;self.walker.go(goal);self.paint()
