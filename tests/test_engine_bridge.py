import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch,Mock
from PIL import Image
from omni import core,cloud_state,engine_bridge,decor

class EngineBridgeTests(unittest.TestCase):
    def test_readonly_state_and_native_page_requests(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"a.sqlite3")
            other=core.Store(Path(tmp)/"b.sqlite3")
            try:
                now="2026-12-29";s.sync(now);s.set("nickname","탐구자");s.set("private_secret","secret-token")
                s.save(now,[dict(title="개인 지식",category="자연과학",subcategory="물리학",body="private-body",source="자료")],daily=False)
                s.learn(1,now);s.set("room_animation","0")
                before=cloud_state.snapshot(s)
                child=Mock();child.poll.return_value=None
                p=engine_bridge.Preview(s)
                with patch("omni.engine_bridge.spawn",return_value=child) as spawn:
                    p.launch(now,"낮","겨울",args=["fake-engine"])
                folder=p.folder
                self.assertEqual(spawn.call_args[0][0],["fake-engine","--","--bridge-dir",str(folder)])
                payload=json.loads((folder/"state.json").read_text(encoding="utf-8"))
                self.assertEqual(payload["nickname"],"탐구자");self.assertEqual(payload["knowledge"],1)
                self.assertFalse(payload["animation"]);self.assertEqual(len(payload["quests"]),4)
                self.assertNotIn("private-body",str(payload));self.assertNotIn("secret-token",str(payload))
                with Image.open(folder/"room.png") as room:self.assertEqual(room.size,(768,512))
                for name,size in (("dog",(136,91)),("cloud-mask",(768,512)),("sky",(768,512)),("weather-mask",(768,512)),("cloud-a",(94,34))):
                    with Image.open(folder/(name+".png")) as layer:self.assertEqual(layer.size,size)
                self.assertEqual(cloud_state.snapshot(s),before)
                p.refresh(now,"밤","겨울",force=True,weather_code=71)
                self.assertEqual(p.revision,2);self.assertEqual(p.last_state["phase"],"밤");self.assertEqual(p.last_state["weather"],"snow")
                engine_bridge.atomic_json(folder/"request.json",{"protocol":1,"nonce":"bad","page":"learn"})
                self.assertEqual(p.poll(s,now,"밤","겨울"),(True,None))
                engine_bridge.atomic_json(folder/"request.json",{"protocol":1,"nonce":p.nonce,"page":"drop database"})
                self.assertEqual(p.poll(s,now,"밤","겨울"),(True,None))
                engine_bridge.atomic_json(folder/"request.json",{"protocol":1,"nonce":p.nonce,"page":"growth:idea"})
                self.assertEqual(p.poll(s,now,"밤","겨울"),(False,"growth:idea"))
                self.assertFalse(folder.exists());child.terminate.assert_called_once()
                self.assertEqual(cloud_state.snapshot(s),before)
                p=engine_bridge.Preview(s)
                with patch("omni.engine_bridge.spawn",return_value=child):p.launch(now,"낮","여름",args=["mock"])
                folder=p.folder
                engine_bridge.atomic_json(folder/"request.json",{"protocol":1,"nonce":p.nonce,"page":"learn"})
                self.assertEqual(p.poll(other,now,"낮","여름"),(False,None))
                self.assertFalse(folder.exists())
            finally:s.close();other.close()
    def test_missing_binary_bad_file_and_launch_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp);req=folder/"request.json";s=core.Store(folder/"db")
            try:
                req.write_bytes(b"x"*2048);self.assertIsNone(engine_bridge.read_request(req,"nonce"));self.assertFalse(req.exists())
                for data in ([1,2],{"protocol":True,"nonce":"nonce","page":"home"},{"protocol":1,"nonce":"nonce","page":["home"]}):
                    engine_bridge.atomic_json(req,data);self.assertIsNone(engine_bridge.read_request(req,"nonce"))
                p=engine_bridge.Preview(s)
                with patch("omni.engine_bridge.command",return_value=None):
                    with self.assertRaises(RuntimeError):p.launch("2026-12-29","낮","겨울")
                self.assertIsNone(p.folder)
                with patch("omni.engine_bridge.spawn",side_effect=OSError("cannot launch")):
                    with self.assertRaises(OSError):p.launch("2026-12-29","낮","겨울",args=["mock"])
                self.assertIsNone(p.folder)
            finally:s.close()

    def test_native_action_blocked_session_and_ready(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"db");other=core.Store(Path(tmp)/"other")
            try:
                day="2026-12-29";s.sync(day)
                s.save(day,[dict(title="대기 지식",category="자연과학",subcategory="물리",body="설명",source="자료")],daily=False)
                fake=Mock();fake.poll.return_value=None
                p=engine_bridge.Preview(s)
                with patch("omni.engine_bridge.spawn",return_value=fake):p.launch(day,"밤","겨울",args=["mock"])
                folder=p.folder
                engine_bridge.atomic_json(folder/"ready.json",{"protocol":1,"nonce":p.nonce})
                self.assertEqual(p.poll(s,day,"밤","겨울"),(True,None));self.assertTrue(p.ready)
                engine_bridge.atomic_json(folder/"journal_action.json",dict(protocol=1,nonce=p.nonce,section="daily",key="1",day=day,action="learn",expected=0,serial=1))
                self.assertEqual(p.poll(other,day,"밤","겨울"),(False,None))
                self.assertEqual(s.stats()[0],0);self.assertFalse(folder.exists())
            finally:s.close();other.close()

    def test_atomic_publish_retries_sharing_violation(self):
        import os
        real_replace=os.replace
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"snapshot.json"
            engine_bridge.atomic_json(path,{"state":"old"})
            attempts=[]
            def replace(src,dst):
                attempts.append(1)
                if len(attempts)<4:
                    self.assertEqual(json.loads(path.read_text()),{"state":"old"})
                    raise PermissionError("temporary file sharing violation")
                real_replace(src,dst)
            with patch("omni.engine_bridge.os.replace",side_effect=replace):
                engine_bridge.atomic_json(path,{"state":"new"})
            self.assertEqual(len(attempts),4)
            self.assertEqual(json.loads(path.read_text()),{"state":"new"})
