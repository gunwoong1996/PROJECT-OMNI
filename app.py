import tkinter as tk
from tkinter import ttk, messagebox
import threading
import queue
import math
import sqlite3
from omni import core, ai, secrets
from omni.room import draw_room

BG="#eee7d8"; PAPER="#fcf7ed"; INK="#3a3934"; ACC="#648777"; MUTED="#756e63"
FONT="Malgun Gothic"

class Omni(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PROJECT : OMNI — 제2의 인생")
        self.geometry("1120x750"); self.minsize(950,660); self.configure(bg=BG)
        self.store=core.Store(core.data_dir()/"omni.sqlite3")
        self.key=secrets.load(); self.model=self.store.get("model",ai.DEFAULT_MODEL)
        self.busy=False; self.results=queue.Queue(); self.attempted=set()
        self.day=""; self.phase=""; self.page="home"; self.clock=tk.StringVar()
        self.status=tk.StringVar(value="작은 방에서 시작하는 무한한 세계")
        self.styles(); self.build(); self.tick(); self.show("home")
        self.after(150,self.poll)
        self.protocol("WM_DELETE_WINDOW",self.close)
    def styles(self):
        s=ttk.Style(self); s.theme_use("clam")
        s.configure("TButton",font=(FONT,10),padding=(11,8),background="#e2ddce",foreground=INK,borderwidth=0)
        s.map("TButton",background=[("active","#c9d5c7"),("disabled","#d8d4c8")])
        s.configure("Accent.TButton",background=ACC,foreground="white")
        s.configure("TEntry",padding=6)
        s.configure("Treeview",background=PAPER,fieldbackground=PAPER,foreground=INK,rowheight=34,font=(FONT,10))
        s.configure("Treeview.Heading",font=(FONT,10,"bold"))
        s.configure("Horizontal.TProgressbar",background=ACC,troughcolor="#d9d4c7")
    def label(self,parent,text="",size=11,bold=False,**kw):
        bg=kw.pop("bg",parent.cget("bg"))
        return tk.Label(parent,text=text,bg=bg,fg=kw.pop("fg",INK),font=(FONT,size,"bold" if bold else "normal"),**kw)
    def button(self,parent,text,command,accent=False):
        return ttk.Button(parent,text=text,command=command,style="Accent.TButton" if accent else "TButton")
    def build(self):
        header=tk.Frame(self,bg=BG,padx=25,pady=13);header.pack(fill="x")
        self.label(header,"PROJECT : OMNI",22,True).pack(side="left")
        self.label(header,"v.1  |  제2의 인생",10,fg=MUTED).pack(side="left",padx=15)
        clock=self.label(header,size=13,bold=True,textvariable=self.clock);clock.pack(side="right")
        self.nav=tk.Frame(self,bg="#dfd8c9",padx=14,pady=7);self.nav.pack(fill="x")
        for page,title in [("home","나의 방"),("learn","오늘의 지식"),("library","백과사전"),("map","지식 우주"),("gift","우편함"),("collection","소장품"),("notes","생각 기록"),("settings","설정")]:
            self.button(self.nav,title,lambda x=page:self.show(x)).pack(side="left",padx=3)
        self.content=tk.Frame(self,bg=BG,padx=24,pady=16);self.content.pack(fill="both",expand=True)
        self.label(self,size=10,fg=MUTED,textvariable=self.status,anchor="w",padx=24,pady=8).pack(fill="x",side="bottom")
    def tick(self):
        t=core.now(); day=t.date().isoformat(); phase=core.phase(t.hour)
        self.clock.set(f"{t:%Y.%m.%d} ({'월화수목금토일'[t.weekday()]})  {t:%H:%M:%S}  KST · {phase}")
        changed=(day!=self.day or phase!=self.phase)
        day_changed=day!=self.day; self.day=day;self.phase=phase
        if day_changed:
            self.store.sync(day)
        if changed:
            if self.page in ("home","learn","gift","map"):
                self.show(self.page)
            if day_changed:self.auto()
        self.after(500,self.tick)
    def auto(self):
        if self.busy or not self.key or self.day in self.attempted:return
        if not self.store.daily_count(self.day) or not self.store.rows("SELECT title FROM gifts WHERE day=? AND title IS NOT NULL",(self.day,)):
            self.attempted.add(self.day); self.start("daily",self.day)
    def show(self,page):
        self.page=page
        for child in self.content.winfo_children():child.destroy()
        getattr(self,"view_"+page)()
    def heading(self,title,subtitle=""):
        self.label(self.content,title,20,True).pack(anchor="w")
        if subtitle:self.label(self.content,subtitle,10,fg=MUTED).pack(anchor="w",pady=(2,12))
    def view_home(self):
        k,g,n,lv,xp=self.store.stats()
        self.heading("나의 방",f"Lv. {lv:02} · 초보 탐구자   |   {self.phase}")
        room=tk.Canvas(self.content,bg="#393b49" if self.phase=="밤" else "#d3c4ac",highlightthickness=0,height=310)
        room.pack(fill="both",expand=True)
        has_gift=bool(self.store.rows("SELECT 1 FROM gifts WHERE claimed=0 AND day<=?",(self.day,)))
        room.bind("<Configure>",lambda e:draw_room(room,self.phase,has_gift,self.show))
        bar=tk.Frame(self.content,bg=BG,pady=8);bar.pack(fill="x")
        self.label(bar,f"Lv. {lv}  ·  EXP {xp}/100",11,True).pack(side="left")
        ttk.Progressbar(bar,value=xp,maximum=100,length=160).pack(side="left",padx=10)
        completed=self.store.rows("SELECT COUNT(*) FROM knowledge WHERE day=? AND daily=1 AND learned=1",(self.day,))[0][0]
        self.label(bar,f"오늘 {completed}/3  |  지식 {k}  ·  소장품 {g}  ·  메모 {n}",11).pack(side="right")
        if not self.key:
            self.button(self.content,"OpenAI API 연결하기",lambda:self.show("settings"),True).pack(anchor="e")
        else:
            self.button(self.content,"오늘의 학습",lambda:self.show("learn"),True).pack(anchor="e")
    def list_detail(self,rows,labels,detail,action=None,action_title=""):
        split=tk.PanedWindow(self.content,orient="horizontal",bg=BG,sashwidth=8,bd=0)
        split.pack(fill="both",expand=True)
        left=tk.Frame(split,bg=PAPER);right=tk.Frame(split,bg=PAPER,padx=12,pady=12)
        split.add(left,minsize=250,width=330);split.add(right,minsize=370)
        lb=tk.Listbox(left,bg=PAPER,fg=INK,selectbackground=ACC,font=(FONT,11),bd=0,highlightthickness=0,activestyle="none")
        scroll=ttk.Scrollbar(left,command=lb.yview);lb.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y");lb.pack(fill="both",expand=True)
        for label in labels:lb.insert("end",label)
        text=tk.Text(right,wrap="word",bg=PAPER,fg=INK,font=(FONT,12),padx=8,pady=8,bd=0,spacing1=4,spacing3=6)
        sy=ttk.Scrollbar(right,command=text.yview);text.configure(yscrollcommand=sy.set)
        sy.pack(side="right",fill="y");text.pack(fill="both",expand=True);text.configure(state="disabled")
        btn=None
        def display(event=None):
            sel=lb.curselection()
            if not sel:return
            value=detail(rows[sel[0]])
            text.configure(state="normal");text.delete("1.0","end");text.insert("1.0",value);text.configure(state="disabled")
            if btn:btn.configure(state="normal")
        if action:
            def act():
                if lb.curselection():action(rows[lb.curselection()[0]])
            btn=self.button(right,action_title,act,True);btn.pack(anchor="e",pady=8);btn.configure(state="disabled")
        lb.bind("<<ListboxSelect>>",display)
        if rows:lb.selection_set(0);display()
        else:text.configure(state="normal");text.insert("1.0","아직 기록이 없습니다.");text.configure(state="disabled")
    def knowledge_detail(self,r):
        return f"{r['title']}\n{r['category']} / {r['subcategory']}\n{r['day']}\n\n{r['body']}\n\n참고 자료 (AI 제안 · 미검증)\n{r['source']}"
    def view_learn(self):
        self.heading("오늘의 지식","매일 3가지 랜덤 주제를 추천합니다. 더 알고 싶다면 추가 학습을 시작하세요.")
        row=tk.Frame(self.content,bg=BG);row.pack(fill="x",pady=(0,9))
        self.button(row,"오늘의 지식 준비 / 다시 시도",lambda:self.start("daily",self.day),True).pack(side="left")
        self.button(row,"+ 추가 지식",lambda:self.start("extra",self.day)).pack(side="left",padx=8)
        rows=self.store.rows("SELECT * FROM knowledge WHERE day=? ORDER BY daily DESC,id",(self.day,))
        self.list_detail(rows,[("✓ " if r["learned"] else "○ ")+r["title"] for r in rows],self.knowledge_detail,self.learn,"학습 완료 (+10 EXP)")
    def learn(self,r):
        self.store.learn(r["id"]);self.status.set("지식 우주에 새로운 별이 밝혀졌습니다.");self.show(self.page)
    def view_library(self):
        self.heading("백과사전","학습 완료한 지식 · 분야별 분류")
        rows=self.store.rows("SELECT * FROM knowledge WHERE learned=1 ORDER BY category,subcategory,title")
        self.list_detail(rows,[f"{r['category']} · {r['title']}" for r in rows],self.knowledge_detail)
    def view_map(self):
        self.heading("지식 우주","행성을 선택하면 해당 분야에서 밝혀진 별을 볼 수 있습니다.")
        c=tk.Canvas(self.content,bg="#1e2542",highlightthickness=0);c.pack(fill="both",expand=True)
        counts={r[0]:r[1] for r in self.store.rows("SELECT category,COUNT(*) FROM knowledge WHERE learned=1 GROUP BY category")}
        def render(e):
            c.delete("all");w,h=e.width,e.height;cx,cy=w/2,h/2
            for i in range(100):
                x=(i*137.51)%w;y=(i*73.17)%h
                c.create_oval(x,y,x+2,y+2,fill="#8893ae",outline="")
            radius=min(w*.34,h*.34)
            colors=["#86afa4","#d4a47c","#8fa9d5","#b8a3cf","#d4c184","#d5a1ae","#adc78b","#a7b8c9"]
            for i,cat in enumerate(core.CATEGORIES):
                angle=i*math.tau/8-math.pi/2;x=cx+radius*math.cos(angle);y=cy+radius*math.sin(angle)
                tag="planet"+str(i);color=colors[i] if counts.get(cat) else "#505873"
                c.create_line(cx,cy,x,y,fill="#69748e",dash=(3,5))
                c.create_oval(x-23,y-23,x+23,y+23,fill=color,outline="#a5abc1",tags=tag)
                c.create_text(x,y+37,text=f"{cat} · {counts.get(cat,0)}",fill="#eee7d8",font=(FONT,10),tags=tag)
                c.tag_bind(tag,"<Button-1>",lambda ev,cat=cat:self.category_detail(cat))
            c.create_oval(cx-30,cy-30,cx+30,cy+30,fill="#f0d5a2",outline="#e6b771",width=2)
            c.create_text(cx,cy,text="OMNI",font=(FONT,11,"bold"),fill="#403831")
        c.bind("<Configure>",render)
    def category_detail(self,cat):
        for child in self.content.winfo_children():child.destroy()
        self.heading(cat)
        self.button(self.content,"← 지식 우주",lambda:self.show("map")).pack(anchor="w",pady=5)
        rows=self.store.rows("SELECT * FROM knowledge WHERE learned=1 AND category=? ORDER BY subcategory,title",(cat,))
        self.list_detail(rows,[f"{r['subcategory']} · {r['title']}" for r in rows],self.knowledge_detail)
    def view_gift(self):
        self.heading("별빛 우편함","매일 자정에 한 개씩 도착합니다. 미수령 선물은 사라지지 않습니다.")
        rows=self.store.rows("SELECT * FROM gifts WHERE claimed=0 AND day<=? ORDER BY day DESC",(self.day,))
        def detail(r):return f"{r['day']} 00:00 KST\n\n미스터리 선물\n\n{'선물이 준비되었습니다. 열어 보세요!' if r['title'] else 'AI가 아직 내용물을 생성하지 않았습니다. 선물을 열면 생성합니다.'}"
        self.list_detail(rows,[f"{r['day']} · {'도착' if r['title'] else '생성 대기'}" for r in rows],detail,self.open_gift,"선물 열기")
    def open_gift(self,r):
        if not r["title"]:
            if r["day"]==self.day:self.start("daily",r["day"])
            elif messagebox.askyesno("지난 선물","이 날짜의 선물을 생성할까요? API 사용량이 발생합니다."):self.start("gift",r["day"])
            return
        self.store.claim(r["day"]);messagebox.showinfo("오늘의 선물",f"{r['title']}\n\n{r['category']}\n\n{r['body']}\n\n소장품 도감에 등록되었습니다.");self.show("gift")
    def view_collection(self):
        self.heading("소장품 도감","받은 실존 소장품의 디지털 기록")
        rows=self.store.rows("SELECT * FROM gifts WHERE claimed=1 ORDER BY day DESC")
        self.list_detail(rows,[f"{r['category']} · {r['title']}" for r in rows],lambda r:f"{r['title']}\n{r['category']} | 수령 기준일 {r['day']}\n\n{r['body']}\n\n참고 자료 (AI 제안 · 미검증)\n{r['source']}")
    def view_notes(self):
        self.heading("생각 기록","나만의 이야기. 메모는 PC에만 저장됩니다.")
        t=tk.Text(self.content,height=5,wrap="word",bg=PAPER,fg=INK,font=(FONT,11),padx=10,pady=8,bd=0);t.pack(fill="x")
        def save():
            try:self.store.note(t.get("1.0","end"));self.show("notes")
            except ValueError as e:messagebox.showwarning("기록",str(e))
        self.button(self.content,"메모 저장 (+5 EXP)",save,True).pack(anchor="e",pady=8)
        rows=self.store.rows("SELECT * FROM notes ORDER BY id DESC")
        self.list_detail(rows,[r["created"][:16].replace("T"," ")+" · "+r["body"].replace("\n"," ")[:35] for r in rows],lambda r:r["created"]+"\n\n"+r["body"])
    def view_settings(self):
        self.heading("설정","OpenAI 연결 및 로컬 데이터")
        self.label(self.content,"OpenAI API Key (입력 내용은 가려집니다)",11,True).pack(anchor="w",pady=(8,4))
        key=tk.StringVar(value=self.key);ttk.Entry(self.content,textvariable=key,show="•",width=65).pack(anchor="w")
        self.label(self.content,"모델",11,True).pack(anchor="w",pady=(15,4))
        model=tk.StringVar(value=self.model);ttk.Entry(self.content,textvariable=model,width=40).pack(anchor="w")
        self.label(self.content,"키는 Windows 자격 증명 관리자에 저장됩니다. API 비용은 별도입니다.",10,fg=MUTED).pack(anchor="w",pady=10)
        def save():
            if self.busy:messagebox.showinfo("설정","생성이 끝난 뒤 다시 시도하세요.");return
            k=key.get().strip();m=model.get().strip()
            if not m:messagebox.showwarning("설정","모델 이름을 입력하세요.");return
            if k and not k.startswith("sk-"):messagebox.showwarning("설정","OpenAI API 키 형식을 확인하세요.");return
            self.key=k;self.model=m;self.store.set("model",m)
            saved=secrets.save(k)
            self.status.set("설정 저장 완료" if saved else "키는 현재 실행 중에만 사용됩니다. OS 자격 증명 저장을 확인하세요.")
            self.attempted.discard(self.day);self.auto()
        self.button(self.content,"저장 및 오늘의 콘텐츠 준비",save,True).pack(anchor="w")
        self.label(self.content,f"데이터 위치: {core.data_dir()}",10,fg=MUTED).pack(anchor="w",pady=20)
        self.label(self.content,"API 키 발급: https://platform.openai.com/api-keys",10,fg=MUTED).pack(anchor="w")
    def start(self,kind,day):
        if self.busy:self.status.set("AI가 콘텐츠를 준비 중입니다. 잠시 기다려 주세요.");return
        if not self.key:self.show("settings");self.status.set("OpenAI API 키를 등록해 주세요.");return
        count=3 if kind=="daily" and not self.store.daily_count(day) else 1 if kind=="extra" else 0
        gift=kind in ("daily","gift") and bool(self.store.rows("SELECT 1 FROM gifts WHERE day=? AND title IS NULL",(day,)))
        if not count and not gift:self.status.set("이미 오늘의 콘텐츠가 준비되어 있습니다.");return
        history=self.store.titles();key=self.key;model=self.model
        self.busy=True;self.status.set("AI가 새로운 지식과 선물을 준비하고 있습니다…")
        def worker():
            try:self.results.put((kind,day,ai.generate(key,model,count,gift,history,day),None))
            except Exception as e:self.results.put((kind,day,None,str(e)))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:
            kind,day,result,error=self.results.get_nowait()
        except queue.Empty:pass
        else:
            self.busy=False
            if not error:
                try:
                    items,gift=result;self.store.save(day,items,gift,daily=kind!="extra")
                    self.status.set("새로운 콘텐츠가 도착했습니다.")
                    if self.page in ("home","learn","gift"):self.show(self.page)
                except (sqlite3.IntegrityError,ValueError):error="중복 또는 잘못된 콘텐츠입니다. 다시 생성해 주세요."
            if error:
                self.status.set(error);messagebox.showwarning("콘텐츠 생성",error)
            if day!=self.day:self.auto()
        self.after(150,self.poll)
    def close(self):
        if self.busy and not messagebox.askyesno("종료","AI 생성 중입니다. 종료하면 이번 결과는 저장되지 않을 수 있습니다. 종료할까요?"):return
        self.store.close();self.destroy()

if __name__=="__main__":
    Omni().mainloop()
