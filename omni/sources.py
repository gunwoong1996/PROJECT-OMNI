"""Public live reference lookup. Retrieved metadata is not fact verification."""
import json
import re
from html import unescape
from urllib.parse import urlencode, quote
from urllib.request import Request,urlopen
from datetime import timedelta
from .core import now

def get(url,params):
    req=Request(url+"?"+urlencode(params),headers={"User-Agent":"PROJECT-OMNI/4.3 (personal educational desktop app)","Accept":"application/json"})
    with urlopen(req,timeout=7) as response:
        return json.loads(response.read(750000))
def plain(s):
    return unescape(re.sub(r"<[^>]+>"," ",str(s or ""))).strip()
def wiki(query):
    data=get("https://ko.wikipedia.org/w/api.php",{"action":"query","generator":"search","gsrsearch":query[:140],"gsrlimit":3,"prop":"extracts|info","exintro":1,"explaintext":1,"exchars":500,"inprop":"url","format":"json","formatversion":2})
    out=[]
    for p in data.get("query",{}).get("pages",[]):
        if not p.get("extract") or not p.get("pageid"):continue
        out.append({"title":str(p["title"])[:250],"url":"https://ko.wikipedia.org/?curid="+str(int(p["pageid"])),"publisher":"한국어 위키백과","snippet":plain(p["extract"])[:500],"date":""})
    return out
def crossref(query,recent=False):
    params={"query.bibliographic":query[:140],"rows":4,"select":"DOI,title,publisher,published,abstract"}
    if recent:
        today=now().date()
        params["filter"]=f"type:journal-article,has-abstract:true,from-pub-date:{today-timedelta(days=90)},until-pub-date:{today}"
    data=get("https://api.crossref.org/works",params)
    out=[]
    for p in data.get("message",{}).get("items",[]):
        doi=str(p.get("DOI",""));title=(p.get("title") or [""])[0]
        if not re.fullmatch(r"10\.\d{4,9}/[^\s]+",doi) or not title:continue
        parts=(p.get("published",{}).get("date-parts") or [[]])[0]
        snippet=plain(p.get("abstract"))[:1800]
        if recent and not snippet:continue
        out.append({"title":plain(title)[:300],"url":"https://doi.org/"+quote(doi,safe="/"),"publisher":str(p.get("publisher","Crossref"))[:140],"snippet":snippet,"date":"-".join(str(i).zfill(2) for i in parts)})
    return out
def lookup(title,subtopic=""):
    results=[];fail=0
    for fetch in (wiki,crossref):
        try:
            found=fetch(title)
            if not found and subtopic and subtopic!=title:found=fetch(subtopic[:100])
            results.extend(found[:2])
        except Exception:fail+=1
    return results,("일부 검색 실패" if fail and results else "검색 실패" if fail else "검색 완료")
RECENT_QUERIES={"자연과학":"animal ecology astronomy","역사·지리":"archaeology historical geography","기술·공학":"computer science engineering","인문·철학":"linguistics literature philosophy","사회·경제":"urban studies sociology","문화·예술":"art history music media","생활·건강":"food science exercise physiology","수학·논리":"combinatorics mathematics logic"}
def recent(category):
    return crossref(RECENT_QUERIES[category],True)
