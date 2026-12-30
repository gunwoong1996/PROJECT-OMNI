"""Allowlisted native system controls. No credentials or arbitrary shell commands."""
import json
from . import decor, soundscape, local_ai, updater

COMMANDS={"check_update","install_update","releases","prefs","ai_prefs","ai_usage","ollama","account_dialog","ai_dialog","sync_dialog","time_settings","recovery_ui","generate_daily"}
def read(folder,nonce):
    path=folder/"system_request.json"
    try:
        if not path.is_file():return None
        raw=None if path.is_symlink() or path.stat().st_size>8192 else path.read_text(encoding="utf-8")
    except UnicodeError:raw=None
    except OSError:return None
    try:path.unlink()
    except OSError:return None
    try:q=json.loads(raw)
    except (ValueError,TypeError):return None
    if not isinstance(q,dict) or set(q)!={"protocol","nonce","serial","command","values"} or type(q["protocol"]) is not int or q["protocol"]!=1 or q["nonce"]!=nonce or type(q["serial"]) is not int or not 1<=q["serial"]<=100000000 or not isinstance(q["command"],str) or q["command"] not in COMMANDS or not isinstance(q["values"],dict):return None
    if q["command"] in ("install_update",) and q["values"]!={"confirmed":True}:return None
    if q["command"] not in ("prefs","ai_prefs","install_update") and q["values"]:return None
    return q
def defaults(store):
    enabled,levels=soundscape.preferences(store)
    return {"version":__import__("omni").__version__,"tag":"","can_install":updater.can_install(),"update_busy":False,"update_status":"업데이트 확인 가능","progress":0,
        "animation":store.get("room_animation","1")!="0","gender":decor.load(store)["gender"],"sound":enabled,"levels":levels,"startup":store.get("startup_ui","godot"),
        "local_enabled":store.get("local_enabled","0")=="1","local_model":store.get("local_model",local_ai.DEFAULT_MODEL),"local_models":list(local_ai.LOCAL_MODELS),
        "plan_enabled":store.get("plan_enabled","0")=="1","plan_paused":store.get("plan_paused","0")=="1","has_scope":False,"account":"로컬 모드","ai":"연결 상태 확인 중","busy":False}
def save_prefs(store,v):
    if set(v)!={"animation","gender","sound","levels","startup"} or type(v["animation"]) is not bool or type(v["sound"]) is not bool or v["gender"] not in ("male","female") or v["startup"] not in ("godot","legacy") or not isinstance(v["levels"],dict) or set(v["levels"])!=set(soundscape.DEFAULTS) or any(type(x) is not int or not 0<=x<=100 for x in v["levels"].values()):raise ValueError("환경 설정 값 오류")
    with store.db:
        store.db.executemany("INSERT OR REPLACE INTO settings VALUES (?,?)",[(k,str(x)) for k,x in [("room_animation",int(v["animation"])),("sound_enabled",int(v["sound"])),("startup_ui",v["startup"]),*(("sound_"+k,x) for k,x in v["levels"].items())]])
    decor.set_gender(store,v["gender"])
def save_ai(store,v,has_scope):
    if set(v)!={"plan_enabled","local_enabled","local_model","consent"} or any(type(v[k]) is not bool for k in ("plan_enabled","local_enabled","consent")) or v["local_model"] not in local_ai.LOCAL_MODELS:raise ValueError("AI 설정 값 오류")
    if v["plan_enabled"] and (not has_scope or not v["consent"]):raise ValueError("구독 권한과 추가 크레딧 사용 중지 확인이 필요합니다.")
    with store.db:
        store.db.executemany("INSERT OR REPLACE INTO settings VALUES (?,?)",[(k,str(x)) for k,x in [("plan_enabled",int(v["plan_enabled"])),("local_enabled",int(v["local_enabled"])),("local_model",v["local_model"])]])
