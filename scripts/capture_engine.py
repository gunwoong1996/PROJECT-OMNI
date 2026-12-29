"""Capture the actual Windows Godot viewport using synthetic data."""
from pathlib import Path
from PIL import Image
import subprocess
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from omni import core,engine_bridge

def main():
    out=Path("ui-preview").resolve();out.mkdir(exist_ok=True)
    binary=Path("assets/engine/OMNI-Engine.exe").resolve()
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);s=core.Store(p/"review.sqlite3")
        bridge=engine_bridge.Preview(s);bridge.folder=p/"bridge";bridge.folder.mkdir()
        try:
            day="2026-12-29";s.sync("2026-11-01");s.sync(day);s.set("nickname","별빛 탐구자")
            for i in range(3):
                s.save(day,[dict(title=f"검증용 지식 {i+1}",category="자연과학",subcategory="물리학",body="예시",source="검증")],daily=False)
                s.learn(i+1,day)
            bridge.refresh(day,"밤","겨울",force=True)
            target=out/"godot-room.png"
            for driver in ([],["--rendering-driver","opengl3_angle"]):
                log=p/"native.log"
                cmd=[str(binary),*driver,"--log-file",str(log),"--","--bridge-dir",str(bridge.folder),"--capture",str(target)]
                try:
                    r=subprocess.run(cmd,timeout=35,capture_output=True)
                    if r.returncode==0 and target.is_file():
                        with Image.open(target) as im:
                            if im.width>=600 and im.height>=400 and im.convert("RGB").getbbox():
                                print("Godot viewport",im.size);return
                    print("Native render failed",r.returncode,log.read_text(errors="replace")[-1800:] if log.exists() else "")
                except subprocess.TimeoutExpired:
                    print("Native renderer timed out",driver)
            raise RuntimeError("CI desktop could not capture Godot viewport; native headless bridge tests are separate")
        finally:bridge.close();s.close()
if __name__=="__main__":main()
