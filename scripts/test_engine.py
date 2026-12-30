"""Run native Godot scene and the real file bridge with synthetic records."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import time
# Windows runner output is commonly cp1252; retain Korean diagnostic messages.
if hasattr(sys.stdout,"reconfigure"):sys.stdout.reconfigure(encoding="utf-8",errors="backslashreplace")
if hasattr(sys.stderr,"reconfigure"):sys.stderr.reconfigure(encoding="utf-8",errors="backslashreplace")
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from omni import core,engine_bridge,cloud_state,engine_village,discoveries,engine_journal,engine_activity,life,character,engine_studio,decor,room_growth,life_expansion,companion,engine_life,life_story,festivals,engine_extra,engine_system,engine_search

def smoke(args,require_fonts=False):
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
            proc=subprocess.run([*args,"--headless","--log-file",str(log),"--","--bridge-dir",str(p.folder),"--smoke",*(["--require-fonts"] if require_fonts else [])],timeout=40,capture_output=True,text=True,encoding="utf-8",errors="replace")
            output=proc.stdout+"\n"+proc.stderr+"\n"+(log.read_text(encoding="utf-8",errors="replace") if log.exists() else "")
            print(output)
            if proc.returncode!=0 or "SCRIPT ERROR" in output or "Parse Error" in output or "ERROR:" in output:raise AssertionError(f"Godot failed: {proc.returncode}")
            assert engine_bridge.read_request(p.folder/"request.json",p.nonce)=="learn","Native action did not reach the bridge"
            assert cloud_state.snapshot(s)==before,"Native engine modified account data"
            s.set("room_animation","0")
            p.refresh(day,"낮","봄",force=True,weather_code=63)
            proc=subprocess.run([*args,"--headless","--","--bridge-dir",str(p.folder),"--smoke",*(["--require-fonts"] if require_fonts else [])],timeout=40,capture_output=True,text=True,encoding="utf-8",errors="replace")
            print(proc.stdout,proc.stderr)
            assert proc.returncode==0 and "SCRIPT ERROR" not in proc.stdout+proc.stderr and "ERROR:" not in proc.stdout+proc.stderr,"Static room failed"
            assert engine_bridge.read_request(p.folder/"request.json",p.nonce)=="learn"
            print("Godot native scene, animated/static mode, live snapshot, action bridge: PASS")
            # Native village traverses the real graph, sends an explicit discovery
            # and enters an existing building without direct database access.
            s.set("room_animation","1")
            p.refresh(day,"밤","겨울",force=True,weather_code=71)
            village_before=cloud_state.snapshot(s)
            proc=subprocess.run([*args,"--headless","--","--bridge-dir",str(p.folder),"--village-smoke",*(["--require-fonts"] if require_fonts else [])],timeout=40,capture_output=True,text=True,encoding="utf-8",errors="replace")
            print(proc.stdout,proc.stderr)
            assert proc.returncode==0 and "SCRIPT ERROR" not in proc.stdout+proc.stderr and "ERROR:" not in proc.stdout+proc.stderr,"Native village failed"
            assert cloud_state.snapshot(s)==village_before
            assert engine_village.consume_discovery(p.folder/"discovery.json",s,day,p.nonce,engine_bridge.PROTOCOL)
            assert day in discoveries.load(s)["days"]
            assert cloud_state.snapshot(s)["tables"]==village_before["tables"]
            assert json.loads((p.folder/"journal_query.json").read_text(encoding="utf-8"))["section"]=="library"
            (p.folder/"journal_query.json").unlink(missing_ok=True)
            print("Godot village movement, conversation, discovery, return, door interaction: PASS")
            journal_before=cloud_state.snapshot(s)
            child=subprocess.Popen([*args,"--headless","--","--bridge-dir",str(p.folder),"--journal-smoke",*(["--require-fonts"] if require_fonts else [])],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace")
            deadline=time.monotonic()+30
            try:
                while child.poll() is None and time.monotonic()<deadline:
                    engine_journal.serve_query(p.folder,s,day,p.nonce)
                    time.sleep(.03)
                output=child.communicate(timeout=2)[0];print(output)
                assert child.returncode==0 and "SCRIPT ERROR" not in output and "ERROR:" not in output,"Native journal failed"
            finally:
                if child.poll() is None:child.kill();child.wait()
            assert engine_journal.read_open(p.folder,s,day,p.nonce)==("library",("library","1"))
            assert cloud_state.snapshot(s)==journal_before
            print("Godot journal projection, selection and existing screen handoff: PASS")
            s.save(day,[dict(title="광합성 예제",category="자연과학",subcategory="생물학",body="빛과 엽록소를 이용해 에너지를 저장합니다.",source="검증")],daily=False)
            before=s.stats()
            for name in ("journal_query.json","journal_result.json","journal_action_result.json","journal_action.json"):
                (p.folder/name).unlink(missing_ok=True)
            child=subprocess.Popen([*args,"--headless","--","--bridge-dir",str(p.folder),"--action-smoke",*(["--require-fonts"] if require_fonts else [])],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace")
            deadline=time.monotonic()+30
            try:
                while child.poll() is None and time.monotonic()<deadline:
                    engine_journal.consume_action(p.folder,s,day,p.nonce)
                    engine_journal.serve_query(p.folder,s,day,p.nonce)
                    time.sleep(.03)
                output=child.communicate(timeout=2)[0];print(output)
                assert child.returncode==0 and "SCRIPT ERROR" not in output and "ERROR:" not in output,"Native journal action failed"
            finally:
                if child.poll() is None:child.kill();child.wait()
            assert s.stats()[0]==before[0]+1
            assert s.rows("SELECT learned FROM knowledge WHERE id=2")[0][0]==1
            print("Native learning action, live record refresh and EXP: PASS")
            receipt=json.loads((p.folder/"journal_action_result.json").read_text(encoding="utf-8"))["receipt"]
            assert receipt["kind"]=="knowledge" and (p.folder/receipt["image"]).is_file()
            s.save(day,gift=dict(title="검증용 소장품",category="기타 수집품",body="검증 기록",source="검증"))
            s.db.execute("INSERT OR REPLACE INTO review_letters(day,knowledge_id) VALUES (?,?)",(day,1));s.db.commit()
            before=s.stats()
            for name in ("journal_query.json","journal_result.json","journal_action_result.json","journal_action.json","journal_edit.json"):
                (p.folder/name).unlink(missing_ok=True)
            child=subprocess.Popen([*args,"--headless","--","--bridge-dir",str(p.folder),"--collection-smoke",*(["--require-fonts"] if require_fonts else [])],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace")
            deadline=time.monotonic()+40
            try:
                while child.poll() is None and time.monotonic()<deadline:
                    engine_journal.consume_action(p.folder,s,day,p.nonce)
                    engine_journal.consume_edit(p.folder,s,day,p.nonce)
                    engine_journal.serve_query(p.folder,s,day,p.nonce)
                    time.sleep(.03)
                output=child.communicate(timeout=2)[0];print(output)
                assert child.returncode==0 and "SCRIPT ERROR" not in output and "ERROR:" not in output,f"Native collection/review failed: {child.returncode}"
            finally:
                if child.poll() is None:child.kill();child.wait()
            assert s.stats()[1]==before[1]+1
            assert s.rows("SELECT personal FROM gifts WHERE day=?",(day,))[0][0]=="Godot 수정 검증"
            assert s.rows("SELECT result FROM review_letters WHERE day=?",(day,))[0][0]=="again"
            assert (s.stats()[3]-before[3])*100+s.stats()[4]-before[4]==15
            print("Native gift reveal, collection editing, review and rewards: PASS")
            before=s.stats();old_character=character.calculate(s,day)
            for name in ("journal_query.json","journal_result.json","journal_action_result.json","journal_activity.json","activity_serial.json"):
                (p.folder/name).unlink(missing_ok=True)
            (p.folder/"broken-snapshot.json").write_text('{"protocol":',encoding="utf-8")
            child=subprocess.Popen([*args,"--headless","--","--bridge-dir",str(p.folder),"--activity-smoke",*(["--require-fonts"] if require_fonts else [])],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace")
            deadline=time.monotonic()+40
            try:
                while child.poll() is None and time.monotonic()<deadline:
                    engine_activity.consume(p.folder,s,day,p.nonce)
                    engine_journal.serve_query(p.folder,s,day,p.nonce)
                    time.sleep(.03)
                output=child.communicate(timeout=2)[0];print(output)
                assert child.returncode==0 and "SCRIPT ERROR" not in output and "ERROR:" not in output,f"Native activity failed: {child.returncode}"
            finally:
                if child.poll() is None:child.kill();child.wait()
            assert life.load(s)["activities"]==[] and s.stats()==before and character.calculate(s,day)==old_character
            print("Native activity create, ability progress, edit, delete and EXP preservation: PASS")
            # Synthetic progress unlocks several existing rewards, not a new ledger.
            life.put_activity(s,day,"운동","검증용 활동",600,450,"",day)
            decor.set_gender(s,"female");companion.rename(s,"검증용 동행")
            decor.toggle(s,"books",character.calculate(s,day).total)
            honor=life_expansion.put_honor(s,day,"검증용 업적","기타","","",day)
            before=s.stats();old=character.calculate(s,day);p.refresh(day,"밤","겨울",force=True)
            for name in ("studio_query.json","studio_result.json","studio_action.json","studio_action_result.json","studio_serial.json"):
                (p.folder/name).unlink(missing_ok=True)
            child=subprocess.Popen([*args,"--headless","--","--bridge-dir",str(p.folder),"--studio-smoke",*(["--require-fonts"] if require_fonts else [])],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace")
            deadline=time.monotonic()+45
            try:
                while child.poll() is None and time.monotonic()<deadline:
                    result=engine_studio.consume(p.folder,s,day,p.nonce)
                    if result and result["ok"]:p.refresh(day,"밤","겨울",force=True)
                    engine_studio.serve(p.folder,s,day,p.nonce,"밤","겨울")
                    time.sleep(.03)
                output=child.communicate(timeout=2)[0];print(output)
                assert child.returncode==0 and "SCRIPT ERROR" not in output and "ERROR:" not in output,f"Native studio failed: {child.returncode}"
            finally:
                if child.poll() is None:child.kill();child.wait()
            appearance=decor.load(s)
            assert set(decor.equipped(appearance,old.total))=={"books","plant"}
            assert room_growth.plan(appearance,old.total)["plant"]==(213,284)
            assert room_growth.outfit(appearance,old.total)=="indigo"
            assert room_growth.exhibits(s,old.total)[0][2]==honor["id"]
            assert appearance["gender"]=="female" and companion.load(s)["name"]=="검증용 동행"
            assert s.stats()==before and character.calculate(s,day)==old
            print("Native studio unlock, equip, move, wardrobe, exhibit, live room and data preservation: PASS")
            # Use fresh synthetic records so the native personal editor can
            # verify empty states, create/edit/delete, profile and rewards.
            life_store=core.Store(path/"life.sqlite3")
            try:
                life_store.sync(day);p.store=life_store;p.refresh(day,"밤","겨울",force=True)
                for name in ("journal_query.json","journal_result.json","journal_action_result.json","journal_life.json","life_serial.json"):
                    (p.folder/name).unlink(missing_ok=True)
                child=subprocess.Popen([*args,"--headless","--","--bridge-dir",str(p.folder),"--life-smoke",*(["--require-fonts"] if require_fonts else [])],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace")
                deadline=time.monotonic()+65
                try:
                    while child.poll() is None and time.monotonic()<deadline:
                        result=engine_life.consume(p.folder,life_store,day,p.nonce)
                        if result and result["ok"]:p.refresh(day,"밤","겨울",force=True)
                        engine_journal.serve_query(p.folder,life_store,day,p.nonce)
                        time.sleep(.03)
                    output=child.communicate(timeout=2)[0];print(output)
                    assert child.returncode==0 and "SCRIPT ERROR" not in output and "ERROR:" not in output,f"Native personal records failed: {child.returncode}"
                finally:
                    if child.poll() is None:child.kill();child.wait()
                assert life_store.stats()==(0,0,0,1,5)
                assert len(life_expansion.load(life_store)["honors"])==1
                assert len(life_expansion.load(life_store)["skills"])==1
                assert len(life_story.load(life_store)["philosophies"][0]["history"])==1
                assert life_story.load(life_store)["goals"][0]["progress"]==100
                assert life_store.get("nickname")=="새 탐구자" and festivals.load(life_store)["birth_date"]=="1998-02-07"
                assert life.load(life_store)["profile"]["occupation"]=="개발자"
                print("Native personal notes, honor, timeline, philosophy history, goals, skills and profile: PASS")
            finally:life_store.close()
            p.store=s;p.refresh(day,"밤","겨울",force=True)
            for name in ("journal_query.json","journal_result.json","journal_action_result.json","world_action.json","world_serial.json","system_request.json"):
                (p.folder/name).unlink(missing_ok=True)
            commands=[]
            child=subprocess.Popen([*args,"--headless","--","--bridge-dir",str(p.folder),"--world-smoke",*(["--require-fonts"] if require_fonts else [])],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace")
            deadline=time.monotonic()+45
            try:
                while child.poll() is None and time.monotonic()<deadline:
                    engine_extra.consume(p.folder,s,day,p.nonce)
                    engine_journal.serve_query(p.folder,s,day,p.nonce)
                    q=engine_system.read(p.folder,p.nonce)
                    if q:
                        commands.append(q["command"])
                        if q["command"]=="prefs":engine_system.save_prefs(s,q["values"])
                    time.sleep(.03)
                output=child.communicate(timeout=2)[0];print(output)
                assert child.returncode==0 and "SCRIPT ERROR" not in output and "ERROR:" not in output,f"Native world failed: {child.returncode}"
            finally:
                if child.poll() is None:child.kill();child.wait()
            assert day in companion.load(s)["days"]
            html=(p.folder/"test-exhibit.html").read_text(encoding="utf-8")
            assert "검증용 탐구자" in html and "검증용 업적" not in html and "검증용 활동" not in html
            assert commands==["prefs","check_update"] and s.get("room_animation")=="0"
            print("Native world, constellation, companion, private exhibit HTML and update/settings requests: PASS")
            for name in ("journal_query.json","journal_result.json","journal_action_result.json","journal_life.json","life_serial.json","search_query.json","search_result.json"):
                (p.folder/name).unlink(missing_ok=True)
            child=subprocess.Popen([*args,"--headless","--","--bridge-dir",str(p.folder),"--quick-smoke",*(["--require-fonts"] if require_fonts else [])],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding="utf-8",errors="replace")
            deadline=time.monotonic()+45
            try:
                while child.poll() is None and time.monotonic()<deadline:
                    engine_life.consume(p.folder,s,day,p.nonce)
                    engine_journal.consume_action(p.folder,s,day,p.nonce)
                    engine_journal.serve_query(p.folder,s,day,p.nonce)
                    engine_search.serve(p.folder,s,day,p.nonce)
                    time.sleep(.03)
                output=child.communicate(timeout=2)[0];print(output)
                assert child.returncode==0 and "SCRIPT ERROR" not in output and "ERROR:" not in output,f"Native quick access failed: {child.returncode}"
            finally:
                if child.poll() is None:child.kill();child.wait()
            assert len(engine_search.search(s,day,"고유 검증메모")[0])==1
            print("Native quick navigation, direct notes/activity forms, search, archive and favorites: PASS")



        finally:p.close();s.close()
if __name__=="__main__":
    require_fonts="--require-fonts" in sys.argv
    args=[a for a in sys.argv[1:] if a!="--require-fonts"] or engine_bridge.command()
    if not args:raise SystemExit("Godot not installed")
    smoke(args,require_fonts)
