"""Presentation helpers for OMNI's pixel RPG HUD. No writes to game state."""
from dataclasses import dataclass
from functools import lru_cache
import math
import tkinter as tk
from PIL import Image, ImageDraw
from . import knowledge_art

GOLD="#e6bb72"
LIGHT="#ffe9b8"
DARK="#202637"
SUCCESS="#a2dbc1"

@dataclass(frozen=True)
class Quest:
    title:str
    progress:str
    target:str
    complete:bool

def daily_quests(store,day):
    learned=store.rows("SELECT COUNT(*) FROM knowledge WHERE day=? AND daily=1 AND learned=1",(day,))[0][0]
    gift=store.rows("SELECT title,claimed FROM gifts WHERE day=?",(day,))
    gift_done=bool(gift and gift[0]["claimed"])
    gift_state="수령" if gift_done else ("도착" if gift and gift[0]["title"] else "준비 대기")
    progress={r["kind"]:r["progress"] for r in store.rows("SELECT kind,progress FROM growth WHERE day=?",(day,))}
    mission=progress.get("mission")
    idea=progress.get("idea")
    return (
        Quest("지식 학습",f"{min(3,learned)}/3","learn",learned>=3),
        Quest("오늘의 선물",gift_state,"gift",gift_done),
        Quest("현실 미션","완료" if mission==1 else "실천 대기" if mission==0 else "준비 대기","growth:mission",mission==1),
        Quest("발전 아이디어",("구현 대기" if idea==1 else "완료" if idea==2 else "채택 대기") if idea is not None else "준비 대기","growth:idea",idea==2),
    )

def xp_total(stats):
    return (stats[3]-1)*100+stats[4]

def reward_delta(before,after):
    return max(0,xp_total(after)-xp_total(before)),after[3]>before[3]

@lru_cache(maxsize=8)
def emblem(scale=2):
    """Hand-drawn 24×24 pixel constellation crest, independent of room artwork."""
    im=Image.new("RGBA",(24,24),"#202637")
    d=ImageDraw.Draw(im)
    d.rectangle((1,1,22,22),outline="#70573b")
    d.rectangle((3,3,20,20),outline="#aa8854")
    for x,y in ((3,3),(20,3),(3,20),(20,20)):
        d.rectangle((x-1,y-1,x+1,y+1),fill="#d6b375")
    d.polygon([(12,5),(13,10),(18,12),(13,13),(12,19),(11,13),(6,12),(11,10)],fill="#c98e4d")
    d.polygon([(12,6),(13,10),(17,12),(12,13),(12,17),(11,13),(7,12),(11,11)],fill="#ffdfa0")
    d.point((12,11),fill="#fff4cd")
    for x,y in ((6,6),(17,6),(6,17),(17,17)):
        d.point((x,y),fill="#c5a468")
    return im.resize((24*scale,24*scale),Image.Resampling.NEAREST)

@lru_cache(maxsize=128)
def knowledge_icon(category,title="",subcategory=""):
    # Render the same topic motif as the detail pane.
    im,_=knowledge_art.illustration(title,category,scale=1,subcategory=subcategory)
    return im.resize((56,26),Image.Resampling.NEAREST)

def bar_segments(value,count=20):
    """Fractions for a 20-segment meter, including partially filled cells."""
    value=min(100,max(0,value))
    return [max(0,min(1,value*count/100-i)) for i in range(count)]

class PixelMeter(tk.Canvas):
    def __init__(self,parent,value,bg,accent,track,line):
        super().__init__(parent,height=14,bg=bg,highlightthickness=0,bd=0)
        self.accent,self.track,self.line=accent,track,line
        self.goal=max(0,min(100,value));self.value=0
        self._omni_meter=True
        self.bind("<Configure>",lambda e:self.draw())
        self._job=self.after(45,self.step)
        self.bind("<Destroy>",self.cancel,add="+")
    def draw(self):
        if not self.winfo_exists():return
        self.delete("all")
        width=max(20,self.winfo_width()-2)
        for i,part in enumerate(bar_segments(self.value)):
            x0=1+int(width*i/20);x1=1+int(width*(i+1)/20)-2
            if x1<x0:x1=x0
            self.create_rectangle(x0,2,x1,12,fill=self.track,outline="")
            if part:
                end=x0+max(0,round((x1-x0)*part))
                self.create_rectangle(x0,2,end,12,fill=self.accent,outline="")
                self.create_rectangle(x0,2,end,3,fill=self.line,outline="")
    def cancel(self,event=None):
        if self._job is not None:
            try:self.after_cancel(self._job)
            except tk.TclError:pass
        self._job=None
    def step(self):
        self._job=None
        if not self.winfo_exists():return
        self.value=min(self.goal,self.value+max(1,(self.goal-self.value)*.28))
        self.draw()
        if self.value<self.goal:self._job=self.after(35,self.step)

def particle_frame(frame,total=26):
    """Deterministic pixel positions; no perpetual animation or animation threads."""
    t=max(0,min(1,frame/total))
    data=[]
    for i in range(16):
        a=math.tau*i/16
        radius=4+(18+7*(i%3))*t
        x=42+math.cos(a)*radius;y=35+math.sin(a)*radius
        size=3 if i%4==0 and t<.65 else 2
        data.append((round(x),round(y),size,LIGHT if i%3==0 else GOLD))
    return data
