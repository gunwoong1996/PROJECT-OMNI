"""Capture the actual Windows Godot viewport using synthetic data."""
from pathlib import Path
from PIL import Image, ImageChops
import subprocess
import sys
import tempfile
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from omni import core,engine_bridge,festivals,engine_journal,engine_activity,life,engine_studio,decor,room_growth,character,life_expansion,engine_life,life_story,engine_search

def main():
    out=Path("ui-preview").resolve();out.mkdir(exist_ok=True)
    binary=Path("assets/engine/OMNI-Engine.exe").resolve()
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);s=core.Store(p/"review.sqlite3")
        bridge=engine_bridge.Preview(s);bridge.folder=p/"bridge";bridge.folder.mkdir()
        try:
            day="2026-12-29";s.sync("2026-11-01");s.sync(day);s.set("nickname","별빛 탐구자");festivals.set_birth_date(s,"1998-02-07",day)
            for i in range(3):
                s.save(day,[dict(title=["별빛은 왜 서로 다른 색으로 보일까?","빛의 속도와 시간","물방울이 무지개를 만드는 원리"][i],category="자연과학",subcategory="물리학",body="별은 표면 온도에 따라 서로 다른 색의 빛을 냅니다. 뜨거운 별은 푸른빛을, 상대적으로 차가운 별은 붉은빛을 띱니다.\n\n예를 들어 가열된 금속의 색이 온도에 따라 달라지는 것과 비슷합니다.\n\n핵심 정리: 별빛의 색은 별의 온도를 이해하는 실마리입니다.",source="검증용 예시")],daily=False)
                if i:s.learn(i+1,day)
            s.save(day,gift=dict(title="검증용 오래된 나침반",category="기타 수집품",body="검증 기록",source="검증"))
            bridge.refresh(day,"밤","겨울",force=True)
            def render(target,delay=0,extra=()):
                for driver in ([],["--rendering-driver","opengl3_angle"]):
                    if "--activity-receipt-capture" in extra:
                        # Synthetic fixture; permit a renderer retry without doubling the activity.
                        for row in life.load(s)["activities"]:life.delete_activity(s,row["id"])
                        (bridge.folder/"activity_serial.json").unlink(missing_ok=True)
                    if "--reward-capture" in extra:
                        s.db.execute("UPDATE gifts SET claimed=0 WHERE day=?",(day,));s.db.commit()
                    log=p/"native.log"
                    log.unlink(missing_ok=True);target.unlink(missing_ok=True)
                    cmd=[str(binary),*driver,"--audio-driver","Dummy","--log-file",str(log),"--","--bridge-dir",str(bridge.folder),"--capture",str(target),"--capture-delay",str(delay),*extra]
                    try:
                        if "--journal" in extra or "--studio" in extra or "--search-capture" in extra:
                            for name in ("journal_query.json","journal_result.json","journal_action.json","journal_action_result.json","studio_query.json","studio_result.json"):(bridge.folder/name).unlink(missing_ok=True)
                            r=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
                            try:
                                deadline=time.monotonic()+35
                                while r.poll() is None and time.monotonic()<deadline:
                                    engine_activity.consume(bridge.folder,s,day,bridge.nonce)
                                    engine_life.consume(bridge.folder,s,day,bridge.nonce)
                                    engine_journal.consume_action(bridge.folder,s,day,bridge.nonce)
                                    engine_journal.serve_query(bridge.folder,s,day,bridge.nonce)
                                    engine_search.serve(bridge.folder,s,day,bridge.nonce)
                                    engine_studio.serve(bridge.folder,s,day,bridge.nonce,"밤","겨울")
                                    time.sleep(.03)
                                r.communicate(timeout=2)
                            finally:
                                if r.poll() is None:r.kill();r.wait()
                        else:r=subprocess.run(cmd,timeout=35,capture_output=True)
                        logs=log.read_text(errors="replace") if log.exists() else ""
                        if r.returncode==0 and target.is_file() and "SHADER ERROR" not in logs and "SCRIPT ERROR" not in logs and "ERROR:" not in logs:
                            with Image.open(target) as im:
                                if im.width>=600 and im.height>=400 and im.convert("RGB").getbbox():
                                    print("Godot viewport",im.size);return
                        print("Native render failed",r.returncode,logs[-1800:])
                    except subprocess.TimeoutExpired:
                        print("Native renderer timed out",driver)
                raise RuntimeError("CI desktop could not capture Godot viewport")
            render(out/"godot-journal.png",2.0,("--journal",))
            render(out/"godot-inbox.png",2.0,("--journal","--journal-section","inbox"))
            render(out/"godot-reader.png",0.6,("--journal","--reader-capture"))
            render(out/"godot-reward.png",0.7,("--journal","--journal-section","inbox","--reward-capture"))
            render(out/"godot-collection.png",0.6,("--journal","--journal-section","collection","--reader-capture"))
            render(out/"godot-activity-form.png",0.5,("--journal","--journal-section","activity","--activity-capture"))
            render(out/"godot-activity-receipt.png",0.5,("--journal","--journal-section","activity","--activity-receipt-capture"))
            render(out/"godot-abilities.png",0.5,("--journal","--journal-section","character"))
            render(out/"godot-life-journal.png",2.0,("--journal","--journal-section","activity"))
            s.note("오늘도 새로운 공부를 시작했다. 작은 기록을 꾸준히 남기자.")
            life_story.put_philosophy(s,"성장","매일 한 걸음","완벽보다 꾸준함을 선택하자.",day)
            life_story.put_goal(s,"학습","장기","새로운 기술 익히기","한 주에 조금씩 공부하기","2027-06-01",35,day)
            life.save_profile(s,{"occupation":"개발자","interests":"독서와 러닝","intro":"매일 조금씩 배우는 사람"})
            render(out/"godot-quick-menu.png",0.5,("--quick-menu-capture",))
            render(out/"godot-search.png",0.5,("--search-capture",))
            render(out/"godot-settings.png",0.5,("--settings-capture",))
            render(out/"godot-world-map.png",0.5,("--journal","--journal-section","map","--sky-capture"))
            render(out/"godot-museum.png",0.5,("--journal","--journal-section","proof","--museum-capture"))
            render(out/"godot-life-notes.png",0.5,("--journal","--journal-section","notes"))
            render(out/"godot-life-goal-form.png",0.5,("--journal","--journal-section","journey","--life-form-capture","--edit-life"))
            render(out/"godot-life-profile.png",0.5,("--journal","--journal-section","profile"))
            render(out/"godot-life-philosophy.png",0.5,("--journal","--journal-section","philosophy"))
            s.db.execute("UPDATE notes SET created=?",(day+"T09:00:00",));s.db.commit()
            render(out/"godot-archive.png",0.6,("--journal","--journal-section","archive"))

            life.put_activity(s,day,"운동","검증용 활동",600,450,"",day)
            total=character.calculate(s,day).total
            decor.toggle(s,"books",total);decor.toggle(s,"plant",total)
            achievement=life_expansion.put_honor(s,day,"나의 첫 마라톤 완주","운동","","",day)
            room_growth.set_exhibit(s,0,achievement["id"],total)
            bridge.refresh(day,"밤","겨울",force=True)
            render(out/"godot-studio-decor.png",0.5,("--studio","--studio-tab","decor"))
            render(out/"godot-studio-wardrobe.png",0.5,("--studio","--studio-tab","wardrobe"))
            render(out/"godot-studio-gallery.png",0.5,("--studio","--studio-tab","room_gallery"))
            target=out/"godot-room.png"
            render(target)
            motion=out/"godot-room-motion.png";render(motion,1.6)
            with Image.open(target) as a,Image.open(motion) as b:
                assert a.size==b.size
                # Window/room region only, not text/marker changes elsewhere.
                w,h=a.size
                region=(int(w*.25),int(h*.16),int(w*.46),int(h*.38))
                diff=ImageChops.difference(a.convert("RGB").crop(region),b.convert("RGB").crop(region))
                assert diff.getbbox(),"Window animation did not change pixels"
                # At the documented room bounds (1120×720 design resolution),
                # the head/neck is fixed while the surrounding effects change.
                neck=(int((29+351*750/768)*w/1120),int((99+220*500/512)*h/720),int((29+385*750/768)*w/1120),int((99+260*500/512)*h/720))
                assert not ImageChops.difference(a.convert("RGB").crop(neck),b.convert("RGB").crop(neck)).getbbox(),"Avatar neck pixels changed"
            bridge.refresh(day,"낮","봄",force=True,weather_code=63)
            render(out/"godot-room-day.png",0.9)
            render(out/"godot-village-day.png",0.6,("--village",))
            bridge.refresh(day,"밤","겨울",force=True,weather_code=71)
            village=out/"godot-village-night.png"
            walking=out/"godot-village-walking.png"
            render(village,0.1,("--village",))
            render(walking,2.0,("--village","--walk-demo"))
            with Image.open(village) as a,Image.open(walking) as b:
                assert a.size==b.size
                w,h=a.size
                region=(int(w*.04),int(h*.48),int(w*.68),int(h*.89))
                assert ImageChops.difference(a.convert("RGB").crop(region),b.convert("RGB").crop(region)).getbbox(),"Village movement did not change the map"
        finally:bridge.close();s.close()
if __name__=="__main__":main()
