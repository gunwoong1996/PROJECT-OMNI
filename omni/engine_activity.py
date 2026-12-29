"""Native activity mutations use the existing per-account journal and ability rules."""
import hashlib
import json
from . import life, character

def revision(record):
    return hashlib.sha256(json.dumps(record,ensure_ascii=False,sort_keys=True).encode("utf-8")).hexdigest()

def editable(record):
    return {**record,"revision":revision(record)}

def consume(folder,store,today,nonce):
    from .engine_journal import read
    from .engine_bridge import atomic_json
    q=read(folder/"journal_activity.json",nonce,("section","day","serial","operation","key","revision","record_day","category","title","minutes","km","note"),limit=16000)
    if not q or q["section"]!="activity" or type(q["serial"]) is not int or not 1<=q["serial"]<=100000000:return None
    if any(not isinstance(q[k],str) for k in q if k not in ("protocol","serial")):return None
    if q["operation"] not in ("create","edit","delete") or len(q["key"])>32 or len(q["revision"])>64:return None
    # A serial is scoped to this fresh engine directory and nonce. Never
    # perform a replayed mutation, even if the user returns to the form.
    latest=folder/"activity_serial.json"
    try:
        prior=json.loads(latest.read_text(encoding="utf-8"))
        if prior.get("nonce")==nonce and int(prior["serial"])>=q["serial"]:return None
    except (OSError,ValueError,KeyError,TypeError):pass
    atomic_json(latest,{"nonce":nonce,"serial":q["serial"]})
    result=dict(protocol=1,nonce=nonce,serial=q["serial"],ok=False,message="날짜 또는 기록이 변경되었어요. 다시 열어 주세요.",xp=0,level_up=False,activity=True,managed=True)
    if q["day"]==today:
        try:
            op=q["operation"]
            current=next((r for r in life.load(store)["activities"] if r["id"]==q["key"]),None)
            if op=="create":
                if q["key"] or q["revision"]:raise ValueError("새 기록 요청 오류")
            elif not current or revision(current)!=q["revision"]:raise ValueError("기록이 변경되었어요. 다시 열어 주세요.")
            before=character.calculate(store,today)
            if op=="delete":
                if not life.delete_activity(store,q["key"]):raise ValueError("기록을 찾을 수 없습니다.")
                label=current["title"];key="";message="활동 삭제 완료"
            else:
                r=life.put_activity(store,q["record_day"],q["category"],q["title"],q["minutes"],q["km"],q["note"],today,None if op=="create" else q["key"])
                label=r["title"];key=r["id"];message="활동 기록 완료" if op=="create" else "활동 수정 완료"
            after=character.calculate(store,today)
            changes=[{"title":spec.title,"delta":b.points-a.points,"level":b.level,"level_change":b.level-a.level,"color":spec.color}
                     for spec,a,b in zip(character.SPECS,before.abilities,after.abilities) if a.points!=b.points]
            result.update(ok=True,message=message,activity_receipt={"title":label,"key":key,"changes":changes,"total":after.total,"delta":after.total-before.total,"rank":after.title,"rank_changed":after.rank!=before.rank})
        except ValueError as e:result["message"]=str(e)
    atomic_json(folder/"journal_action_result.json",result)
    return result
