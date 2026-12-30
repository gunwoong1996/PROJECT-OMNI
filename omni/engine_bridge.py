"""Godot game client. Python remains the only record/AI/account owner."""
from pathlib import Path
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from PIL import Image
from . import core, solar, art, character, decor, footprints, room_growth, rpg_ui, room_animation, festivals, engine_village, adventure, daily_event, engine_journal, engine_activity, engine_studio, engine_life, engine_extra, engine_system

ROOT=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent.parent))
PROTOCOL=1
PAGES=frozenset(("exit","settings","home","learn","library","map","gift","collection","notes","character","activity","growth","growth:mission","growth:idea","world_map","adventure","life_report","life_museum","companion","profile","world_library","world_training","world_observatory","world_museum","world_archive","decor","wardrobe","room_gallery","daily_event","festivals","discoveries","timeline","philosophy","journey","skills","honor","feature_atlas","proof","connections","connection_graph","footprints","event_journal","review",*engine_village.GUIDES))
MAX_REQUEST=1024

def command():
    packaged=ROOT/"assets"/"engine"/"OMNI-Engine.exe"
    if packaged.is_file():return [str(packaged)]
    # Development only. Frozen distribution never starts an arbitrary PATH program.
    if not getattr(sys,"frozen",False):
        godot=shutil.which("godot") or shutil.which("godot4")
        if godot and (ROOT/"engine"/"project.godot").is_file():
            return [godot,"--path",str(ROOT/"engine")]
    return None

def atomic_replace(src,dst):
    # Windows may temporarily deny replacement while Godot or the runner
    # holds a read handle. Retry the existing temporary file, never the
    # database mutation that produced it.
    for attempt in range(30):
        try:
            os.replace(src,dst)
            return
        except PermissionError:
            if attempt==29:raise
            time.sleep(min(.01*(attempt+1),.05))

def atomic_json(path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    atomic_replace(tmp,path)

def state(store,day,phase,season,nonce,room_revision,weather_code=None):
    k,g,n,lv,xp=store.stats()
    c=character.calculate(store,day)
    quests=rpg_ui.daily_quests(store,day)
    return {"protocol":PROTOCOL,"nonce":nonce,"nickname":store.get("nickname","초보 탐구자")[:80],
            "day":day,"phase":phase,"season":season,"life_day":footprints.clock(store,day).day or 0,
            "level":lv,"xp":xp,"rank":c.title,"points":c.total,
            "knowledge":k,"collection":g,"notes":n,
            "quests":[{"title":q.title,"progress":q.progress,"complete":q.complete} for q in quests],
            "identity":festivals.identity(festivals.load(store),day),
            "weather":room_animation.condition(weather_code),
            "daylight":round(solar.illumination(core.now()),2) if core.now().date().isoformat()==day else {"아침":.65,"낮":1.,"저녁":.4,"밤":0.}.get(phase,.5),
            "animation":store.get("room_animation","1")!="0","room_revision":room_revision}

def read_request(path,nonce):
    try:
        if not path.is_file() or path.is_symlink() or path.stat().st_size>MAX_REQUEST:return None
        data=json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data,dict) or set(data)!={"protocol","nonce","page"}:return None
        if type(data["protocol"]) is not int or data["protocol"]!=PROTOCOL or data["nonce"]!=nonce:return None
        return data["page"] if isinstance(data["page"],str) and data["page"] in PAGES else None
    except (OSError,ValueError,UnicodeError):return None
    finally:
        try:path.unlink(missing_ok=True)
        except OSError:pass

def spawn(args):
    # PyInstaller modifies the Windows DLL search directory. Keep the external
    # engine independent of the bundled Python DLLs.
    if sys.platform=="win32" and getattr(sys,"frozen",False):
        import ctypes
        kernel=ctypes.windll.kernel32
        kernel.SetDllDirectoryW(None)
        try:return subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        finally:kernel.SetDllDirectoryW(str(ROOT))
    return subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)

class Preview:
    def __init__(self,store):
        self.store=store;self.folder=None;self.process=None;self.nonce=secrets.token_hex(24)
        self.revision=0;self.last_art=None;self.last_state=None;self.last_refresh=0
        self.village_revision=0;self.last_village=None;self.start_node="home";self.selected_record=None;self.ready=False;self.notice="";self.last_action=None;self.source_pending=set();self.started=0.0;self.system_info={};self.system_action=None;self.system_serial=0

    def launch(self,day,phase,season,args=None,weather_code=None,start_scene="room",start_node="home"):
        args=args or command()
        if not args:raise RuntimeError("Godot 실행 파일이 없습니다. 최신 정식 EXE를 사용해 주세요.")
        if self.folder:raise RuntimeError("이미 새 엔진이 실행 중입니다.")
        self.folder=Path(tempfile.mkdtemp(prefix="omni-engine-"))
        self.start_node=start_node
        try:
            self.refresh(day,phase,season,force=True,weather_code=weather_code)
            self.started=time.monotonic()
            self.process=spawn([*args,"--","--bridge-dir",str(self.folder),*(["--"+start_scene] if start_scene in ("village","journal") else [])])
        except BaseException:
            self.close();raise

    def refresh(self,day,phase,season,force=False,weather_code=None):
        if not self.folder:return
        now=time.monotonic()
        if not force and now-self.last_refresh<1:return
        self.last_refresh=now
        appearance=decor.load(self.store);current=character.calculate(self.store,day)
        composition=room_growth.composition(appearance,current.total)
        key=(phase,season,appearance["gender"],composition)
        if key!=self.last_art:
            source=art.BASE/("room_female_atlas.webp" if appearance["gender"]=="female" else "room_atlas.webp")
            with Image.open(source) as atlas:
                base=art.room_panel(atlas,phase,season,include_dog=False,decorations=composition)
            scene=room_animation.Scene(base,None,phase,False)
            dog=art.retriever(phase)
            layers={"room":base,"sky":scene.cloud_base,
                    "cloud-mask":scene.cloud_mask.convert("RGB"),"weather-mask":scene.mask.convert("RGB"),"detail-mask":scene.details,
                    "cloud-a":room_animation.cloud_sprite(phase,0),"cloud-b":room_animation.cloud_sprite(phase,1),
                    "dog":dog if dog is not None else Image.new("RGBA",(136,91))}
            for name,image in layers.items():
                temp=self.folder/(name+".tmp.png")
                image.save(temp)
                atomic_replace(temp,self.folder/(name+".png"))
            self.last_art=key;self.revision+=1
        kind=engine_village.weather_kind(weather_code)
        active=festivals.periods(day,festivals.load(self.store)["birthday"])
        holiday=next((k for k in ("birthday","christmas","newyear") if k in active),"")
        accessory=adventure.ribbon(sum(daily_event.collection(daily_event.load(self.store))[0].values()))
        village_key=(phase,season,kind,holiday,appearance["gender"],current.rank,room_growth.outfit(appearance,current.total),accessory)
        if village_key!=self.last_village:
            engine_village.assets(self.folder,appearance,current,phase,season,kind,holiday,accessory)
            self.village_revision+=1;self.last_village=village_key
        payload=state(self.store,day,phase,season,self.nonce,self.revision,weather_code)
        payload["notice"]=self.notice[:120]
        payload["system"]={**engine_system.defaults(self.store),**self.system_info}
        payload["village_revision"]=self.village_revision
        payload["village"]=engine_village.metadata(self.store,day,phase,kind,self.start_node)
        if payload!=self.last_state:
            atomic_json(self.folder/"state.json",payload)
            self.last_state=payload

    def poll(self,store,day,phase,season,blocked=False,weather_code=None):
        if not self.folder:return False,None
        if self.store is not store or blocked:
            self.close();return False,None
        if self.process is None or self.process.poll() is not None:
            self.close();return False,None
        if not self.ready:
            try:
                ready=self.folder/"ready.json"
                if ready.is_file() and not ready.is_symlink() and ready.stat().st_size<=1024:
                    self.ready=json.loads(ready.read_text(encoding="utf-8"))=={"protocol":PROTOCOL,"nonce":self.nonce}
            except (OSError,ValueError,UnicodeError):pass
            if not self.ready and self.started and time.monotonic()-self.started>20:
                self.close();return False,None
        self.system_action=None
        system_request=engine_system.read(self.folder,self.nonce)
        if system_request and system_request["serial"]>self.system_serial:
            self.system_serial=system_request["serial"];self.system_action=system_request
            return True,None
        if self.system_info.get("update_busy"):
            self.refresh(day,phase,season,weather_code=weather_code);return True,None
        if engine_village.consume_discovery(self.folder/"discovery.json",self.store,day,self.nonce,PROTOCOL):
            self.refresh(day,phase,season,force=True,weather_code=weather_code)
        self.last_action=engine_journal.consume_action(self.folder,self.store,day,self.nonce)
        edited=engine_journal.consume_edit(self.folder,self.store,day,self.nonce,self.source_pending)
        if edited:self.last_action=edited
        activity=engine_activity.consume(self.folder,self.store,day,self.nonce)
        if activity:self.last_action=activity
        personal=engine_life.consume(self.folder,self.store,day,self.nonce)
        if personal:self.last_action=personal
        world_action=engine_extra.consume(self.folder,self.store,day,self.nonce)
        if world_action:self.last_action=world_action
        studio=engine_studio.consume(self.folder,self.store,day,self.nonce)
        if studio:self.last_action=studio
        if self.last_action and self.last_action["ok"]:
            self.refresh(day,phase,season,force=True,weather_code=weather_code)
        engine_journal.serve_query(self.folder,self.store,day,self.nonce)
        from . import engine_search
        engine_search.serve(self.folder,self.store,day,self.nonce)
        engine_studio.serve(self.folder,self.store,day,self.nonce,phase,season)
        opened=engine_journal.read_open(self.folder,self.store,day,self.nonce)
        if opened:
            page,self.selected_record=opened
            self.close();return False,page
        page=read_request(self.folder/"request.json",self.nonce)
        if page:
            self.close();return False,page
        self.refresh(day,phase,season,weather_code=weather_code)
        return True,None

    def close(self):
        child=self.process;self.process=None
        if child is not None and child.poll() is None:
            try:
                child.terminate();child.wait(timeout=2)
            except (OSError,subprocess.TimeoutExpired):
                try:child.kill();child.wait(timeout=2)
                except (OSError,subprocess.TimeoutExpired):pass
        folder=self.folder;self.folder=None
        if folder:shutil.rmtree(folder,ignore_errors=True)
