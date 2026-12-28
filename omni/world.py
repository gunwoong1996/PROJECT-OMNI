"""Spatial navigation over the existing record pages; no new player data."""
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import json
import sys
import tkinter as tk
from PIL import Image, ImageTk
from . import life, life_expansion, life_story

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
    def draw(self,event=None):
        w,h=max(1,self.winfo_width()),max(1,self.winfo_height())
        self.delete("all");self.hotspots={};self.labels={};self.markers={};self.hover=None
        self.configure(cursor="")
        try:
            im=artwork(self.space.key,self.phase)
            scale=min(w/im.width,h/im.height)
            size=(max(1,int(im.width*scale)),max(1,int(im.height*scale)))
            self.photo=ImageTk.PhotoImage(im.resize(size,Image.Resampling.NEAREST),master=self)
            x,y=(w-size[0])/2,(h-size[1])/2
            self.create_image(x,y,image=self.photo,anchor="nw")
        except (OSError,ValueError):
            # Keyboard-visible action buttons remain available even if artwork is missing.
            x,y=0,0;size=(w,h)
            self.create_text(w/2,h*.12,text=self.space.title,fill="#d4b483",font=(self.font,16,"bold"))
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
