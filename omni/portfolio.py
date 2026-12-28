"""Opt-in offline portfolio: only selected data enters the document."""
from dataclasses import dataclass
from html import escape
from pathlib import Path
from . import life,life_expansion,life_story

MODES=("인생 포트폴리오","면접용 포트폴리오","소개용 포트폴리오")
@dataclass(frozen=True)
class Item:
    key:str
    section:str
    title:str
    body:str

def candidates(store,today):
    result=[]
    def add(key,section,title,body):
        if body:result.append(Item(key,section,title,str(body)))
    profile=life.load(store)["profile"]
    if store.get("nickname"):add("nickname","인물도감","닉네임",store.get("nickname"))
    for key,label,_ in life.FIELDS:add("profile:"+key,"인물도감",label,profile.get(key,""))
    k,g,n,lv,xp=store.stats();s=life.summary(store,today)
    for key,title,value in (("level","OMNI 레벨",f"Lv. {lv}"),("knowledge","학습한 지식",f"{k:,}개"),("days","누적 활동일",f"{s['days']:,}일"),("minutes","직접 기록한 활동 시간",f"{s['minutes']/60:.1f}시간"),("km","직접 기록한 운동 거리",f"{s['km']:,.2f}km"),("notes","생각 기록 수",f"{n:,}개")):
        add("stat:"+key,"성장 기록",title,value)
    ex=life_expansion.load(store);story=life_story.load(store)
    for r in ex["skills"]:
        p=life_expansion.progress(r,s["rows"])
        add("skill:"+r["id"],"스킬",r["name"],f"{p['minutes']/60:.1f}시간 · {p['days']}일 · 게임 레벨 {p['level']} (자기 기록)")
    for r in ex["honors"]:
        add("honor:"+r["id"],"현실 업적",r["title"],f"{r['day']} · {r['category']} · 자기 기록\n{r['body']}")
        if r["evidence"]:add("link:"+r["id"],"증빙 주소 (사용자 등록·미검증)",r["title"]+" · 증빙 주소",r["evidence"])
    for r in story["events"]:add("event:"+r["id"],"인생 연대기",r["title"],f"{r['day']} · {r['category']}\n{r['body']}")
    for r in story["philosophies"]:add("philosophy:"+r["id"],"나의 철학",r["title"],r["body"])
    for r in story["goals"]:add("goal:"+r["id"],"미지의 여정",r["title"],f"{r['horizon']} · {r['progress']}%"+(f" · 완료 {r['completed']}" if r["completed"] else "")+"\n"+r["body"])
    return result

def selected(items,keys):
    keys=set(keys);return [x for x in items if x.key in keys]
def preview(items,mode):
    if mode not in MODES:raise ValueError("포트폴리오 유형 오류")
    return mode+"\n\n"+"\n\n".join(f"[{i.section}] {i.title}\n{i.body}" for i in items)+"\n\nOMNI 기록 · 자기 보고 및 게임 기록이며 독립적인 인증이 아닙니다."
def html_document(items,mode):
    if mode not in MODES:raise ValueError("포트폴리오 유형 오류")
    if not items:raise ValueError("공개할 기록을 선택해 주세요.")
    cards="".join(f'<article><span>{escape(i.section)}</span><h2>{escape(i.title)}</h2><p>{escape(i.body)}</p></article>' for i in items)
    return f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{escape(mode)} · OMNI</title><style>
:root{{color-scheme:light;background:#f3f0e8;color:#202b37;font:16px/1.75 system-ui,sans-serif}}
*{{box-sizing:border-box}}body{{margin:0}}header{{background:#182535;color:#f4e6c7;padding:48px max(6vw,24px);border-bottom:5px solid #b49155}}
header small{{letter-spacing:.16em;color:#d5b784}}h1{{font-size:clamp(1.8rem,4vw,3rem);margin:.25em 0}}main{{max-width:960px;margin:auto;padding:28px 20px;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:16px}}
article{{background:#fffdf8;border:1px solid #d8d0bf;border-radius:10px;padding:22px;overflow-wrap:anywhere;break-inside:avoid}}article span{{color:#8a6229;font-size:.86rem}}h2{{font-size:1.22rem;margin:.3em 0}}p{{white-space:pre-wrap;margin:0}}footer{{text-align:center;color:#657078;padding:20px;font-size:.85rem}}
@media print{{header{{background:white;color:#202b37;padding:20px}}article{{border-radius:0}}main{{display:block}}article{{margin:10px 0}}}}
</style></head><body><header><small>PROJECT : OMNI</small><h1>{escape(mode)}</h1></header><main>{cards}</main><footer>자기 보고 및 OMNI 게임 기록이며 독립적인 인증이 아닙니다.</footer></body></html>"""
def write_html(path,items,mode):
    html=html_document(items,mode)
    Path(path).write_text(html,encoding="utf-8")
