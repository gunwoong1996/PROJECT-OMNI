"""Explicitly curated, offline exhibits. Viewer receives only immutable selected records."""
import tkinter as tk
from tkinter import ttk
from . import portfolio, life, festivals, world, life_report
from PIL import Image, ImageTk

TITLE="나의 인생 박물관"
PAGE_SIZE=6

def candidates(store,today):
    """No private note bodies, personal annotations, credentials, photos or histories."""
    items=portfolio.candidates(store,today)
    birth=festivals.load(store).get("birth_date","")
    age=festivals.age(birth,today)
    if age is not None:
        # Age is independently opt-in; exact birthday is never a candidate.
        items.append(portfolio.Item("age","인물도감","만 나이",f"만 {age}세"))
    for r in store.rows("SELECT id,title,category,subcategory,body FROM knowledge WHERE learned=1 AND deleted=0 ORDER BY day DESC,id DESC"):
        items.append(portfolio.Item("knowledge:"+str(r["id"]),"지식 전시관",r["title"],
            f"{r['category']} · {r['subcategory']} · 학습 기록 / AI 생성 자료\n{r['body']}"))
    for r in store.rows("SELECT day,title,category,body FROM gifts WHERE claimed=1 AND deleted=0 AND title IS NOT NULL ORDER BY day DESC"):
        items.append(portfolio.Item("collection:"+r["day"],"소장품 전시관",r["title"],
            f"{r['day']} · {r['category']} · OMNI 가상 수집품\n{r['body']}"))
    for r in reversed(life.load(store)["activities"]):
        items.append(portfolio.Item("activity:"+r["id"],"활동의 발자취",r["title"],
            f"{r['day']} · {r['category']} · {r['minutes']}분"+(f" · {r['km']:.2f}km" if r["km"] else "")+" · 자기 기록"))
    ledger=life_report.Ledger(store,today)
    for mode in life_report.MODES:
        report=ledger.report(mode,ledger.today)
        items.append(portfolio.Item("report:"+mode,"인생 결산",report.title+" 인생 결산",life_report.exhibit(report)))
    return items

def sections(items):
    return tuple(dict.fromkeys(i.section for i in items))

def page(items,section,index):
    rows=tuple(i for i in items if section=="전체" or i.section==section)
    pages=max(1,(len(rows)+PAGE_SIZE-1)//PAGE_SIZE)
    index=max(0,min(index,pages-1))
    return rows[index*PAGE_SIZE:(index+1)*PAGE_SIZE],index,pages

class Visitor:
    """Read-only window. No reference to the private store, app data or unselected items."""
    BG="#101923";PANEL="#1C2A39";INK="#F0E9DA";MUTED="#ABB8C6";ACC="#DDC18B";LINE="#3C4C5B"
    def __init__(self,window,items,mode,close,font="Malgun Gothic"):
        self.window=window;self.items=tuple(items);self.mode=mode;self.close=close;self.font=font
        if not self.items:raise ValueError("전시할 기록을 선택해 주세요.")
        self.section="전체";self.index=0
        window.title("PROJECT : OMNI — "+TITLE);window.configure(bg=self.BG);window.minsize(760,510)
        shell=tk.Frame(window,bg=self.BG,padx=22,pady=16);shell.pack(fill="both",expand=True)
        top=tk.Frame(shell,bg=self.BG);top.pack(fill="x")
        # Original fictional museum artwork, independent of the owner's private data.
        try:
            art=world.artwork("world_museum","밤").copy();art.thumbnail((112,78),Image.Resampling.NEAREST)
            self.art=ImageTk.PhotoImage(art,master=window)
            tk.Label(top,image=self.art,bg=self.BG,bd=0).pack(side="left",padx=(0,14))
        except (OSError,ValueError):pass
        title=tk.Frame(top,bg=self.BG);title.pack(side="left",fill="x",expand=True)
        self.label(title,"✦  PROJECT : OMNI",10,True,self.ACC).pack(anchor="w")
        self.label(title,TITLE,23,True).pack(anchor="w",pady=(2,0))
        self.label(title,f"{mode} · 전시 {len(self.items)}점",10,False,self.MUTED).pack(anchor="w")
        self.button(top,"관람 종료",close).pack(side="right")
        footer=tk.Frame(shell,bg=self.BG);footer.pack(side="bottom",fill="x",pady=(8,0))
        self.label(footer,"선택한 기록만 표시 · 자기 기록 및 게임 기록 · 독립적인 인증 아님",9,False,self.MUTED).pack(side="left")
        nav=tk.Frame(shell,bg=self.BG);nav.pack(fill="x",pady=(12,8))
        self.label(nav,"전시관",10,True,self.ACC).pack(side="left",padx=(0,8))
        self.filter=ttk.Combobox(nav,values=("전체",)+sections(self.items),state="readonly",width=24)
        self.filter.set("전체");self.filter.pack(side="left")
        self.filter.bind("<<ComboboxSelected>>",self.change)
        self.counter=self.label(nav,"",10,False,self.MUTED);self.counter.pack(side="right")
        self.body=tk.Frame(shell,bg=self.BG);self.body.pack(fill="both",expand=True)
        self.render()
        window.protocol("WM_DELETE_WINDOW",close);window.bind("<Escape>",lambda e:close())
    def label(self,parent,title,size=11,bold=False,color=None,**kw):
        return tk.Label(parent,text=title,font=(self.font,size,"bold" if bold else "normal"),
            bg=parent.cget("bg"),fg=color or self.INK,**kw)
    def button(self,parent,text,command,color=None):
        return tk.Button(parent,text=text,command=command,bg=color or self.PANEL,
            fg=self.ACC if color is None else self.BG,activebackground=self.LINE,activeforeground=self.INK,
            font=(self.font,10,"bold"),relief="flat",bd=0,padx=12,pady=7,
            highlightthickness=1,highlightbackground=self.LINE,highlightcolor=self.ACC,cursor="hand2",takefocus=True)
    def change(self,event=None):
        self.section=self.filter.get();self.index=0;self.render()
    def clear(self):
        for child in self.body.winfo_children():child.destroy()
    def render(self):
        self.clear();rows,self.index,pages=page(self.items,self.section,self.index)
        self.counter.configure(text=f"{self.index+1} / {pages} 페이지")
        controls=tk.Frame(self.body,bg=self.BG);controls.pack(side="bottom",fill="x",pady=(8,0))
        prev=self.button(controls,"‹ 이전",lambda:self.move(-1));prev.pack(side="left")
        nxt=self.button(controls,"다음 ›",lambda:self.move(1));nxt.pack(side="right")
        if self.index==0:prev.configure(state="disabled")
        if self.index+1==pages:nxt.configure(state="disabled")
        grid=tk.Frame(self.body,bg=self.BG);grid.pack(fill="both",expand=True)
        for c in range(3):grid.columnconfigure(c,weight=1,uniform="col")
        for r in range(2):grid.rowconfigure(r,weight=1,uniform="row")
        for j,item in enumerate(rows):
            card=tk.Frame(grid,bg=self.PANEL,padx=12,pady=10,highlightthickness=1,highlightbackground=self.LINE)
            card.grid(row=j//3,column=j%3,padx=4,pady=4,sticky="nsew");card.pack_propagate(False)
            button=self.button(card,"전시 보기",lambda x=item:self.detail(x));button.pack(side="bottom",fill="x")
            self.label(card,item.section,9,True,self.ACC,anchor="w").pack(fill="x")
            title=self.label(card,item.title[:45]+("…" if len(item.title)>45 else ""),13,True,justify="left",anchor="nw",wraplength=190)
            snippet=" ".join(item.body.split())
            summary=self.label(card,snippet[:40]+("…" if len(snippet)>40 else ""),9,False,self.MUTED,justify="left",anchor="w",wraplength=190)
            summary.pack(side="bottom",fill="x",pady=(0,5))
            summary.bind("<Configure>",lambda e,w=summary:w.configure(wraplength=max(105,e.width-4)))
            title.pack(fill="both",expand=True,pady=4)
            title.bind("<Configure>",lambda e,w=title:w.configure(wraplength=max(105,e.width-4)))
    def move(self,delta):
        self.index+=delta;self.render()
    def detail(self,item):
        self.clear()
        self.button(self.body,"‹ 전시 목록",self.render).pack(anchor="w",pady=(0,8))
        card=tk.Frame(self.body,bg=self.PANEL,padx=18,pady=14,highlightthickness=1,highlightbackground=self.LINE)
        card.pack(fill="both",expand=True)
        self.label(card,item.section,10,True,self.ACC).pack(anchor="w")
        title=self.label(card,item.title,17,True,justify="left",anchor="w",wraplength=660)
        title.pack(fill="x",pady=(2,8));title.bind("<Configure>",lambda e,w=title:w.configure(wraplength=max(160,e.width-4)))
        pane=tk.Frame(card,bg=self.PANEL);pane.pack(fill="both",expand=True)
        text=tk.Text(pane,wrap="word",bg=self.PANEL,fg=self.INK,font=(self.font,12),relief="flat",
            padx=4,pady=6,spacing3=6,highlightthickness=0,width=1,height=1)
        sb=ttk.Scrollbar(pane,command=text.yview);sb.pack(side="right",fill="y")
        text.configure(yscrollcommand=sb.set);text.pack(fill="both",expand=True)
        text.insert("1.0",item.body);text.configure(state="disabled")
