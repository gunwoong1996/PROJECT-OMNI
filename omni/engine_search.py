"""Read-only local unified search. Never returns unrevealed gifts or review answers."""
from . import engine_journal

SECTIONS=("library","collection","notes","activity","honor","timeline","philosophy","journey","skills","connections")
LABELS=dict(zip(SECTIONS,("백과사전","소장품","생각 기록","활동 기록","명예의 전당","인생 연대기","나의 철학","미지의 여정","스킬트리","연결 실험실")))
LIMIT=100

def search(store,day,term,scope="all"):
    tokens=term.casefold().split()
    if not tokens:return [],0
    matches=[]
    for section in SECTIONS if scope=="all" else (scope,):
        for r in engine_journal.records(store,day,section):
            title=r["title"];tag=r["tag"];body=r["body"]
            header=(title+" "+tag+" "+r["date"]).casefold()
            corpus=header+" "+body.casefold()
            if not all(t in corpus for t in tokens):continue
            rank=0 if all(t in title.casefold() for t in tokens) else 1 if all(t in header for t in tokens) else 2
            matches.append((rank,r["date"],{"section":section,"key":r["key"],"title":title[:160],"tag":tag[:80],"date":r["date"],"label":LABELS[section]}))
    matches.sort(key=lambda x:x[1],reverse=True)
    matches.sort(key=lambda x:x[0])
    return [x[2] for x in matches[:LIMIT]],len(matches)

def serve(folder,store,day,nonce):
    from .engine_bridge import atomic_json
    q=engine_journal.read(folder/"search_query.json",nonce,("section","term","scope","serial"))
    if not q or q["section"]!="features" or not isinstance(q["term"],str) or len(q["term"])>100 or not isinstance(q["scope"],str) or q["scope"] not in ("all",*SECTIONS) or type(q["serial"]) is not int or not 1<=q["serial"]<=100000000:return False
    rows,total=search(store,day,q["term"],q["scope"])
    atomic_json(folder/"search_result.json",{"protocol":1,"nonce":nonce,"serial":q["serial"],"rows":rows,"total":total})
    return True
