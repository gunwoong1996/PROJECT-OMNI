"""Run native Godot scene and the real file bridge with synthetic records."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from omni import core,engine_bridge,cloud_state

def smoke(args):
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)
        s=core.Store(path/"test.sqlite3")
        p=engine_bridge.Preview(s)
        try:
            day="2026-12-29";s.sync(day);s.set("nickname","검증용 탐구자")
            s.save(day,[dict(title="엔진 검증",category="자연과학",subcategory="물리학",body="테스트 설명",source="예시")],daily=False)
            s.learn(1,day);before=cloud_state.snapshot(s)
            p.folder=path/"bridge";p.folder.mkdir()
            p.refresh(day,"밤","겨울",force=True)
            log=path/"godot.log"
            proc=subprocess.run([*args,"--headless","--log-file",str(log),"--","--bridge-dir",str(p.folder),"--smoke"],timeout=40,capture_output=True,text=True,encoding="utf-8",errors="replace")
            output=proc.stdout+"\n"+proc.stderr+"\n"+(log.read_text(encoding="utf-8",errors="replace") if log.exists() else "")
            print(output)
            if proc.returncode!=0 or "SCRIPT ERROR" in output or "Parse Error" in output or "ERROR:" in output:raise AssertionError(f"Godot failed: {proc.returncode}")
            assert engine_bridge.read_request(p.folder/"request.json",p.nonce)=="learn","Native action did not reach the bridge"
            assert cloud_state.snapshot(s)==before,"Native engine modified account data"
            print("Godot native scene, live snapshot, action bridge: PASS")
        finally:p.close();s.close()
if __name__=="__main__":
    args=sys.argv[1:] or engine_bridge.command()
    if not args:raise SystemExit("Godot not installed")
    smoke(args)
