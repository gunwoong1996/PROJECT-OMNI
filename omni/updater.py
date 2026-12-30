"""Opt-in Windows EXE updater using the project's public GitHub releases."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.request import Request, urlopen
from urllib.parse import urlsplit

from omni import __version__

REPO="gunwoong1996/PROJECT-OMNI"
RELEASES="https://github.com/"+REPO+"/releases/latest"
API="https://api.github.com/repos/"+REPO+"/releases/latest"
ASSET="PROJECT-OMNI.exe"
MAX_SIZE=200*1024*1024

def version(value):
    m=re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)",value)
    return tuple(map(int,m.groups())) if m else None

def parse_release(data):
    tag=data.get("tag_name","")
    v=version(tag)
    if not v or v<=version(__version__) or data.get("draft") or data.get("prerelease"):return None
    for asset in data.get("assets",[]):
        expected=f"https://github.com/{REPO}/releases/download/{tag}/{ASSET}"
        digest=asset.get("digest") or ""
        size=asset.get("size",0)
        if (asset.get("name")==ASSET and asset.get("browser_download_url")==expected
            and isinstance(size,int) and 0<size<=MAX_SIZE and re.fullmatch(r"sha256:[a-fA-F0-9]{64}",digest)):
            return dict(tag=tag,url=expected,sha256=digest[7:].lower(),size=size)
    return None

def check():
    from urllib.error import HTTPError
    try:
        with urlopen(Request(API,headers={"Accept":"application/vnd.github+json","User-Agent":"PROJECT-OMNI"}),timeout=12) as r:
            return parse_release(json.load(r))
    except HTTPError as e:
        if e.code==404:return None
        raise

def can_install():
    return sys.platform=="win32" and bool(getattr(sys,"frozen",False))

def verify(path,sha,size):
    if path.stat().st_size!=size:raise ValueError("Unexpected download size")
    with path.open("rb") as f:
        if f.read(2)!=b"MZ":raise ValueError("Not a Windows executable")
        f.seek(0)
        if hashlib.file_digest(f,"sha256").hexdigest()!=sha:raise ValueError("Checksum mismatch")

def download(release,progress=None):
    if not can_install():raise RuntimeError("Windows EXE only")
    target=Path(sys.executable).resolve()
    folder=Path(tempfile.mkdtemp(prefix=".omni-update-",dir=target.parent))
    path=folder/ASSET
    try:
        last=-5
        with urlopen(Request(release["url"],headers={"User-Agent":"PROJECT-OMNI"}),timeout=45) as r, path.open("wb") as f:
            if urlsplit(r.geturl()).scheme!="https":raise ValueError("HTTPS required")
            total=0
            while chunk:=r.read(1024*1024):
                total+=len(chunk)
                if total>release["size"]:raise ValueError("Download exceeds expected size")
                f.write(chunk)
                if progress:
                    percent=min(100,total*100//release["size"])
                    if percent>=last+5 or percent==100:progress(percent);last=percent
        verify(path,release["sha256"],release["size"])
        return {"file":str(path),"sha":release["sha256"],"size":release["size"],"target":str(target)}
    except Exception:
        shutil.rmtree(folder,ignore_errors=True);raise

def clean_env():
    env=dict(os.environ)
    env["PYINSTALLER_RESET_ENVIRONMENT"]="1"
    return env

def launch(plan):
    if not can_install():raise RuntimeError("Windows EXE only")
    path=Path(plan["file"]);target=Path(plan["target"])
    helper=path.parent/"omni-update-helper.exe"
    shutil.copy2(target,helper)
    manifest=path.parent/"plan.json"
    manifest.write_text(json.dumps(plan),encoding="utf-8")
    subprocess.Popen([str(helper),"--omni-apply-update",str(manifest)],env=clean_env(),
                     cwd=str(target.parent),creationflags=subprocess.CREATE_NEW_PROCESS_GROUP|subprocess.DETACHED_PROCESS)

def handle_helper():
    if len(sys.argv)!=3 or sys.argv[1]!="--omni-apply-update":return False
    if not can_install():return True
    manifest=Path(sys.argv[2]).resolve()
    folder=Path(sys.executable).resolve().parent
    target=None;backup=None;moved=False;installed=False
    try:
        if manifest.parent!=folder or not folder.name.startswith(".omni-update-"):raise ValueError("Invalid updater path")
        plan=json.loads(manifest.read_text(encoding="utf-8"))
        target=Path(plan["target"]).resolve();source=Path(plan["file"]).resolve()
        if target.parent!=folder.parent or target.suffix.lower()!=".exe" or source!=folder/ASSET:
            raise ValueError("Invalid destination")
        verify(source,plan["sha"],plan["size"])
        backup=folder/"previous.exe"
        # The original one-file bootloader may take time to release its file lock.
        deadline=time.monotonic()+75
        while True:
            try:os.replace(target,backup);moved=True;break
            except PermissionError:
                if time.monotonic()>=deadline:raise
                time.sleep(.5)
        os.replace(source,target);installed=True
        subprocess.Popen([str(target)],cwd=str(target.parent),env=clean_env())
    except Exception:
        if moved:
            try:
                if installed:os.replace(target,folder/"failed.exe")
                os.replace(backup,target)
                subprocess.Popen([str(target)],cwd=str(target.parent),env=clean_env())
            except Exception:pass
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None,"자동 업데이트 실패. 기존 EXE 또는 GitHub Releases의 새 EXE를 실행하세요.","PROJECT : OMNI",0x10)
        except Exception:pass
    return True
