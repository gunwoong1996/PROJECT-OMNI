"""Local subject hierarchy, conservative similarity and reading layout."""
import re
import unicodedata
from difflib import SequenceMatcher

GROUPS={
 "자연과학":("물리학","화학","생명과학","지구과학","천문학"),
 "역사·지리":("세계사","한국사","지리학","고고학"),
 "기술·공학":("컴퓨터과학","전자·전기","기계·건축","재료·에너지"),
 "인문·철학":("철학","심리학","언어학","문학"),
 "사회·경제":("경제학","사회학","정치·법","경영학"),
 "문화·예술":("미술","음악","영화·공연","게임·미디어","문화사"),
 "생활·건강":("생활과학","식생활","건강과학","스포츠"),
 "수학·논리":("수학","통계학","논리학","퍼즐"),
}
ALIASES={
 "생명과학":("생물","동물","식물","생태","유전","진화","미생물","세포"),"천문학":("우주","행성","천체","별","은하"),
 "지구과학":("지질","기후","기상","해양"),"물리학":("역학","광학","양자","열역학","자기"),
 "지리학":("지리","지도","국경","시간대","날짜 변경선"),"세계사":("세계","로마","유럽","왕조","고대"),
 "컴퓨터과학":("소프트웨어","프로그래밍","알고리즘","컴퓨터","인공지능"),"전자·전기":("반도체","회로","전자","전기"),
 "게임·미디어":("게임","만화","애니메이션","미디어"),"스포츠":("운동","러닝","축구","스포츠"),
 "건강과학":("건강","인체","생리","의학"),"식생활":("음식","영양","요리","식품"),
 "논리학":("논리","추론"),"수학":("기하","대수","정수","수론"),"통계학":("확률","통계")
}
def path(record):
    cat=record["category"];raw=record["subcategory"].strip()
    parts=[p.strip() for p in re.split(r"\s*(?:>|→|›|/|\\|:)\s*",raw) if p.strip()]
    mid=next((g for g in GROUPS.get(cat,()) if parts and parts[0]==g),None)
    if mid:return cat,mid," / ".join(parts[1:]) or mid
    # Legacy free-form values retain their original fine-grained label.
    for g in GROUPS.get(cat,()):
        if any(a in raw for a in (g,)+ALIASES.get(g,())):
            return cat,g,raw or g
    return cat,"기타 탐구",raw or "일반"

def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKC",s).casefold() if c.isalnum())
def words(s):
    return {x for x in re.findall(r"[가-힣a-z0-9]+",s.casefold()) if len(x)>1}
def grams(s,n=2):
    s=norm(s)
    return {s[i:i+n] for i in range(max(0,len(s)-n+1))}
def jac(a,b):
    return len(a&b)/len(a|b) if a and b else 0
def signature(r):
    title=norm(r["title"]);body=norm(r["body"])
    return (title,grams(title),body,words(r["body"]),words(r["title"]+" "+r["subcategory"]))
def duplicate(a,b):
    t,gt,body,wb,wt=a;u,gu,other,wc,wu=b
    if t==u:return True
    if min(len(t),len(u))>=8 and (jac(gt,gu)>=.75 or (jac(gt,gu)>=.48 and SequenceMatcher(None,t,u,autojunk=False).ratio()>=.86)):return True
    if min(len(body),len(other))>=100:
        if body==other:return True
        if min(len(wb),len(wc))>=16 and jac(wb,wc)>=.83:
            return True
    return False
def related(base,rows,limit=6):
    p=path(base);tw=words(base["title"]+" "+base["subcategory"]);bw=words(base["body"]);tg=grams(base["title"])
    ranked=[]
    for r in rows:
        if r["id"]==base["id"]:continue
        q=path(r);title=jac(tg,grams(r["title"]));topic=jac(tw,words(r["title"]+" "+r["subcategory"]));body=jac(bw,words(r["body"]))
        score=3*title+2*topic+body+(.5 if p[:2]==q[:2] and p[1]!="기타 탐구" else 0)+(.45 if p==q else 0)
        if score>=.35:ranked.append((score,r))
    return [r for _,r in sorted(ranked,key=lambda x:(-x[0],x[1]["id"]))[:limit]]
def sections(body):
    """Preserve every word; split legacy prose and recognise simple study headings."""
    blocks=[]
    for raw in body.strip().splitlines():
        line=raw.strip()
        if not line:continue
        clean=re.sub(r"^#{1,6}\s+","",line).strip().strip("*")
        m=re.match(r"^(?:\[([^\]]+)\]|【([^】]+)】|([^:：]{2,28})[:：])\s*(.*)$",clean)
        if m and (m.group(1) or m.group(2) or re.search(r"핵심|비유|정리|기억|원리|배경|설명|왜|요약|사례|발견",m.group(3) or "")):
            blocks.append(("section",next(g for g in m.groups()[:3] if g)))
            if m.group(4):blocks.append(("paragraph",m.group(4)))
        elif line.startswith("#") or (line.startswith("**") and line.endswith("**") and len(clean)<100):
            blocks.append(("section",clean))
        elif re.match(r"^(?:[-•*]\s+|\d+\.\s+)",line):
            blocks.append(("bullet",re.sub(r"^(?:[-•*]\s+|\d+\.\s+)","",line)))
        else:
            # Break very long lines into small sentence groups without discarding text.
            sentences=re.split(r"(?<=[.!?。])\s+",line)
            chunk=""
            for sentence in sentences:
                if chunk and len(chunk)+len(sentence)>260:
                    blocks.append(("paragraph",chunk));chunk=""
                chunk=(chunk+" "+sentence).strip()
            if chunk:blocks.append(("paragraph",chunk))
    return blocks
