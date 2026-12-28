"""Grouped and free navigation order. All existing pages remain reachable."""
GROUPS={
    "home":("나의 방",("home",)),
    "profile":("나의 인물도감",("profile",)),
    "real":("현실 성장",("growth","activity","skills","journey")),
    "knowledge":("지식 탐험",("learn","library","map","review")),
    "collect":("수집과 발견",("gift","collection","honor")),
    "life":("인생 기록",("notes","philosophy","timeline")),
    "proof":("나를 증명하기",("proof",)),
    "settings":("설정",("settings",)),
}
DEFAULT_GROUPS=list(GROUPS)
LEGACY=("home","growth","learn","library","map","gift","review","collection","notes","settings")
DEFAULT_ORDER=[p for _,pages in GROUPS.values() for p in pages]
OWNER={p:k for k,(_,pages) in GROUPS.items() for p in pages}
def order_for(store):
    return store.nav_order(DEFAULT_ORDER)
def mode(store):
    val=store.get("nav_mode")
    if val in ("grouped","free"):return val
    # Keep a personalized older sidebar in its exact order until user chooses grouping.
    if not store.get("nav_order"):return "grouped"
    old=[p for p in store.nav_order(LEGACY) if p in LEGACY]
    return "free" if old!=list(LEGACY) else "grouped"
def group_order(store):
    import json
    try:raw=json.loads(store.get("nav_groups","[]"))
    except ValueError:raw=[]
    if not isinstance(raw,list):raw=[]
    return list(dict.fromkeys([x for x in raw if isinstance(x,str) and x in GROUPS]+DEFAULT_GROUPS))
def group_pages(store,group):
    allowed=GROUPS[group][1]
    return [p for p in order_for(store) if p in allowed]
def move(values,source,target):
    values=list(values)
    if source in values and target in values and source!=target:
        index=values.index(target);values.remove(source);values.insert(index,source)
    return values
