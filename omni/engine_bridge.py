"""Optional Godot client. Python remains the only record/AI/account owner."""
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
from . import art, character, decor, footprints, room_growth, rpg_ui

ROOT=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent.parent))
PROTOCOL=1
PAGES=frozenset(("home","learn","library","map","gift","collection","notes","character","activity","growth","growth:mission","growth:idea","world_map","adventure","life_report","life_museum"))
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

def atomic_json(path,data):
    tmp=path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    os.replace(tmp,path)

def state(store,day,phase,season,nonce,room_revision):
    k,g,n,lv,xp=store.stats()
    c=character.calculate(store,day)
    quests=rpg_ui.daily_quests(store,day)
    return {"protocol":PROTOCOL,"nonce":nonce,"nickname":store.get("nickname","초보 탐구자")[:80],
            "day":day,"phase":phase,"season":season,"life_day":footprints.clock(store,day).day or 0,
            "level":lv,"xp":xp,"rank":c.title,"points":c.total,
            "knowledge":k,"collection":g,"notes":n,
            "quests":[{"title":q.title,"progress":q.progress,"complete":q.complete} for q in quests],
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

    def launch(self,day,phase,season,args=None):
        args=args or command()
        if not args:raise RuntimeError("Godot 실행 파일이 없습니다. 최신 정식 EXE를 사용해 주세요.")
        if self.folder:raise RuntimeError("이미 새 엔진이 실행 중입니다.")
        self.folder=Path(tempfile.mkdtemp(prefix="omni-engine-"))
        try:
            self.refresh(day,phase,season,force=True)
            self.process=spawn([*args,"--","--bridge-dir",str(self.folder)])
        except BaseException:
            self.close();raise

    def refresh(self,day,phase,season,force=False):
        if not self.folder:return
        now=time.monotonic()
        if not force and now-self.last_refresh<1:return
        self.last_refresh=now
        appearance=decor.load(self.store);current=character.calculate(self.store,day)
        composition=room_growth.composition(appearance,current.total)
        key=(phase,season,appearance["gender"],composition)
        if key!=self.last_art:
            source=art.BASE/("room_female_atlas.webp" if appearance["gender"]=="female" else "room_atlas.webp")
            temp=self.folder/"room.tmp.png"
            with Image.open(source) as atlas:
                art.room_panel(atlas,phase,season,decorations=composition).save(temp)
            os.replace(temp,self.folder/"room.png")
            self.last_art=key;self.revision+=1
        payload=state(self.store,day,phase,season,self.nonce,self.revision)
        if payload!=self.last_state:
            atomic_json(self.folder/"state.json",payload)
            self.last_state=payload

    def poll(self,store,day,phase,season,blocked=False):
        if not self.folder:return False,None
        if self.store is not store or blocked:
            self.close();return False,None
        page=read_request(self.folder/"request.json",self.nonce)
        if page:
            self.close();return False,page
        if self.process is None or self.process.poll() is not None:
            self.close();return False,None
        self.refresh(day,phase,season)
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
