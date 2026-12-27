import tkinter as tk
from tkinter import ttk, messagebox
import threading
import queue
import math
import sqlite3
import json
import webbrowser
from omni import core, ai, chatgpt, local_ai, provider
from omni.room import draw_room

BG="#eee7d8"; PAPER="#fcf7ed"; INK="#3a3934"; ACC="#648777"; MUTED="#756e63"
FONT="Malgun Gothic"

class Omni(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PROJECT : OMNI — 제2의 인생")
        self.geometry("1120x750"); self.minsize(950,660); self.configure(bg=BG)
        self.store=core.Store(core.data_dir()/"omni.sqlite3")
        self.profile=chatgpt.load(); self.model=self.store.get("plan_model",ai.DEFAULT_MODEL)
        self.plan_enabled=self.store.get("plan_enabled","0")=="1"
        self.plan_paused=self.store.get("plan_paused","0")=="1"
        self.local_enabled=self.store.get("local_enabled","0")=="1"
        self.local_model=self.store.get("local_model",local_ai.DEFAULT_MODEL)
        self.host_id=self.store.get("chatgpt_host_id") or chatgpt.new_host()
        self.store.set("chatgpt_host_id",self.host_id)
        self.busy=False; self.results=queue.Queue(); self.attempted=set(); self.login_busy=False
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
        self.label(header,"v.2  |  제2의 인생",10,fg=MUTED).pack(side="left",padx=15)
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
        if self.busy or self.login_busy or not (self.plan_enabled or self.local_enabled) or self.day in self.attempted:return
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
        if not (self.plan_enabled or self.local_enabled):
            self.button(self.content,"AI 연결 및 무료 모드 설정",lambda:self.show("settings"),True).pack(anchor="e")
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
        self.button(row,"ChatGPT 수동 가져오기",lambda:self.manual("daily" if not self.store.daily_count(self.day) else "extra",self.day)).pack(side="left",padx=8)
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
            elif messagebox.askyesno("지난 선물","이 날짜의 선물을 생성할까요? 구독 또는 무료 로컬 AI를 사용합니다."):self.start("gift",r["day"])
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
        self.heading("설정","유료 API Key 호출 없이 구독 또는 무료 로컬 AI를 사용합니다.")
        self.label(self.content,"ChatGPT 구독 연결",13,True).pack(anchor="w")
        info="연결되지 않음"
        if self.profile.get("subject"):info=self.profile.get("email","ChatGPT")+" · "+("구독 권한 승인" if chatgpt.DIRECT in self.profile.get("scopes",[]) else "구독 권한 없음")
        self.label(self.content,info,10,fg=MUTED).pack(anchor="w",pady=4)
        line=tk.Frame(self.content,bg=BG);line.pack(fill="x")
        self.button(line,"Continue with ChatGPT",self.login,True).pack(side="left")
        self.button(line,"구독 사용량 관리",lambda:webbrowser.open(chatgpt.USAGE_URL)).pack(side="left",padx=5)
        self.button(line,"로그아웃",self.logout).pack(side="left",padx=5)
        allowed=tk.BooleanVar(value=self.plan_enabled)
        tk.Checkbutton(self.content,text="ChatGPT에서 추가 크레딧 사용을 끈 것을 확인했고, 구독 사용을 허용합니다.",
          variable=allowed,bg=BG,fg=INK,font=(FONT,10),anchor="w").pack(anchor="w",pady=6)
        self.label(self.content,"확인하지 않으면 ChatGPT 구독 요청은 보내지 않습니다. 사용 한도 및 크레딧은 ChatGPT에서 관리됩니다.",10,fg=MUTED).pack(anchor="w")
        if self.plan_paused:
            self.label(self.content,"구독 한도 도달로 호출 일시 중지됨",11,True,fg="#9a6549").pack(anchor="w")
            self.button(self.content,"사용량 확인 후 구독 재개",self.resume).pack(anchor="w",pady=4)
        self.label(self.content,"무료 로컬 AI · Ollama",13,True).pack(anchor="w",pady=(12,4))
        local=tk.BooleanVar(value=self.local_enabled)
        tk.Checkbutton(self.content,text="구독 사용 불가 시 로컬 AI로 자동 전환",variable=local,bg=BG,fg=INK,font=(FONT,10)).pack(anchor="w")
        model=tk.StringVar(value=self.local_model)
        ttk.Combobox(self.content,textvariable=model,values=local_ai.LOCAL_MODELS,state="readonly",width=20).pack(anchor="w")
        self.label(self.content,"1. Ollama 설치 후 실행   2. Windows 터미널에서 아래 명령 실행",10,fg=MUTED).pack(anchor="w",pady=4)
        cmd=tk.StringVar();cmd.set("ollama pull "+model.get())
        model.trace_add("write",lambda *_:cmd.set("ollama pull "+model.get()))
        row=tk.Frame(self.content,bg=BG);row.pack(anchor="w")
        ttk.Entry(row,textvariable=cmd,state="readonly",width=35).pack(side="left")
        self.button(row,"복사",lambda:(self.clipboard_clear(),self.clipboard_append(cmd.get()))).pack(side="left",padx=4)
        self.button(row,"Ollama 설치",lambda:webbrowser.open("https://ollama.com/download/windows")).pack(side="left")
        def save():
            if self.busy or self.login_busy:return
            self.plan_enabled=bool(allowed.get() and chatgpt.DIRECT in self.profile.get("scopes",[]))
            self.local_enabled=local.get();self.local_model=model.get()
            self.store.set("plan_enabled",str(int(self.plan_enabled)))
            self.store.set("local_enabled",str(int(self.local_enabled)));self.store.set("local_model",self.local_model)
            self.attempted.discard(self.day);self.status.set("설정 저장 완료");self.auto()
        self.button(self.content,"저장 및 오늘의 콘텐츠 준비",save,True).pack(anchor="w",pady=10)
        self.label(self.content,f"데이터 위치: {core.data_dir()}",10,fg=MUTED).pack(anchor="w")
    def login(self):
        if self.busy or self.login_busy:return
        self.login_busy=True;self.status.set("브라우저에서 ChatGPT 계정 로그인 및 권한을 승인하세요.")
        previous=dict(self.profile);host=self.host_id
        def worker():
            try:
                profile=chatgpt.login(host,previous,registration=lambda client:chatgpt.save(dict(previous,client_id=client)))
                saved=chatgpt.save(profile);self.results.put(("login",profile,saved))
            except Exception:self.results.put(("login_error","ChatGPT 연결에 실패했습니다. 브라우저에서 권한을 승인했는지 확인하세요."))
        threading.Thread(target=worker,daemon=True).start()
    def logout(self):
        if self.busy or self.login_busy:return
        self.login_busy=True;self.plan_enabled=False;self.store.set("plan_enabled","0")
        profile=dict(self.profile)
        def worker():
            confirmed=chatgpt.signout(profile);self.results.put(("logout",profile,confirmed))
        threading.Thread(target=worker,daemon=True).start()
    def resume(self):
        if self.busy or self.login_busy:return
        if messagebox.askyesno("구독 재개","ChatGPT 사용량 설정에서 추가 크레딧이 꺼져 있고 사용 한도가 회복되었는지 확인했나요?"):
            self.plan_paused=False;self.store.set("plan_paused","0");self.attempted.discard(self.day);self.show("settings");self.auto()
    def spec(self,kind,day):
        count=3 if kind=="daily" and not self.store.daily_count(day) else 1 if kind=="extra" else 0
        gift=kind in ("daily","gift") and bool(self.store.rows("SELECT 1 FROM gifts WHERE day=? AND title IS NULL",(day,)))
        if not count and not gift:return None
        return ai.prepare(count,gift,self.store.titles(),day),count,gift
    def manual(self,kind,day):
        if self.busy or self.login_busy:return
        prepared=self.spec(kind,day)
        if not prepared:self.status.set("이미 생성되었습니다.");return
        spec,count,gift=prepared
        win=tk.Toplevel(self);win.title("ChatGPT 수동 가져오기");win.geometry("700x520");win.configure(bg=BG);win.transient(self);win.grab_set()
        self.label(win,"무료 ChatGPT 웹에서 생성할 프롬프트",13,True).pack(anchor="w",padx=12,pady=8)
        self.label(win,"프롬프트를 복사하여 ChatGPT에 붙여넣고, 응답 JSON을 아래에 붙여넣으세요.",10).pack(anchor="w",padx=12)
        def copy():
            self.clipboard_clear();self.clipboard_append(ai.manual_prompt(spec));webbrowser.open("https://chatgpt.com/")
        self.button(win,"프롬프트 복사 + ChatGPT 열기",copy,True).pack(anchor="w",padx=12,pady=8)
        t=tk.Text(win,wrap="word",font=(FONT,10));t.pack(fill="both",expand=True,padx=12,pady=8)
        def commit():
            try:
                items,obj=ai.manual_import(t.get("1.0","end"),spec,count,gift)
                self.store.save(day,items,obj,daily=kind!="extra");win.destroy();self.status.set("수동 콘텐츠 등록 완료");self.show(self.page)
            except (ValueError,sqlite3.IntegrityError,IndexError):messagebox.showwarning("가져오기","JSON 형식, 분류 또는 중복 제목을 확인하세요.",parent=win)
        self.button(win,"콘텐츠 등록",commit,True).pack(anchor="e",padx=12,pady=8)
    def start(self,kind,day):
        if self.busy or self.login_busy:self.status.set("AI가 콘텐츠를 준비 중입니다. 잠시 기다려 주세요.");return
        prepared=self.spec(kind,day)
        if not prepared:self.status.set("이미 오늘의 콘텐츠가 준비되어 있습니다.");return
        if not (self.plan_enabled or self.local_enabled):
            self.manual(kind,day);return
        spec,count,gift=prepared
        self.busy=True;self.status.set("새로운 콘텐츠를 준비합니다 · 유료 API 키 사용 안 함")
        profile=dict(self.profile);enabled=self.plan_enabled;paused=self.plan_paused;model=self.model;local=self.local_model;local_enabled=self.local_enabled
        def worker():
            result=provider.run(spec,count,gift,profile,enabled,paused,model,local,local_enabled)
            self.results.put(("generated",kind,day,result,profile))
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:message=self.results.get_nowait()
        except queue.Empty:pass
        else:
            typ=message[0]
            if typ=="login":
                self.login_busy=False;self.profile=message[1]
                self.plan_enabled=False;self.store.set("plan_enabled","0")
                self.status.set("ChatGPT 연결 완료. 구독 사용·크레딧 설정을 확인하세요." if message[2] else "연결 완료 · 자격 증명 저장 실패, 현재 실행 중에만 사용")
                self.show("settings")
            elif typ=="login_error":
                self.login_busy=False;self.status.set(message[1]);messagebox.showwarning("ChatGPT",message[1])
            elif typ=="logout":
                self.login_busy=False;self.profile=message[1];self.status.set("로그아웃 완료" if message[2] else "로컬 로그아웃 완료. 원격 연결은 ChatGPT 설정에서 확인하세요.");self.show("settings")
            elif typ=="generated":
                _,kind,day,result,profile=message;self.busy=False;self.profile=profile
                self.plan_paused=result.paused;self.store.set("plan_paused",str(int(result.paused)))
                if result.content:
                    try:
                        items,gift=result.content;self.store.save(day,items,gift,daily=kind!="extra")
                        self.status.set(f"{result.backend} · 새로운 콘텐츠가 도착했습니다. "+result.warning)
                        if self.page in ("home","learn","gift"):self.show(self.page)
                    except (sqlite3.IntegrityError,ValueError):result.error="중복 또는 잘못된 콘텐츠입니다. 다시 생성해 주세요."
                if result.error:
                    self.status.set(result.warning+" "+result.error)
                    if messagebox.askyesno("콘텐츠 생성",result.warning+" "+result.error+"\n\nChatGPT 수동 가져오기를 이용할까요?"):
                        self.manual(kind,day)
                if day!=self.day:self.auto()
        self.after(150,self.poll)
    def close(self):
        if (self.busy or self.login_busy) and not messagebox.askyesno("종료","AI 생성 중입니다. 종료하면 이번 결과는 저장되지 않을 수 있습니다. 종료할까요?"):return
        self.store.close();self.destroy()

if __name__=="__main__":
    Omni().mainloop()
