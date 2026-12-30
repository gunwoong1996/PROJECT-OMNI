import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from omni import core,character,life,life_expansion,decor,room_growth,companion,cloud_state,engine_bridge,engine_studio

class StudioTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.dir=Path(self.tmp.name);self.s=core.Store(self.dir/"db")
        self.day="2026-12-30";self.s.sync(self.day);self.serial=0
    def tearDown(self):
        self.s.close();self.tmp.cleanup()
    def points(self):
        return character.calculate(self.s,self.day).total
    def request(self,**kwargs):
        self.serial+=1
        q=dict(protocol=1,nonce="test",tab="decor",serial=self.serial,day=self.day,revision=engine_studio.revision(decor.load(self.s),self.points()),operation="equip",key="books",x=187,y=146,slot=0,honor="")
        q.update(kwargs);engine_bridge.atomic_json(self.dir/"studio_action.json",q)
        return engine_studio.consume(self.dir,self.s,self.day,"test")
    def query(self,tab="decor",page=0):
        engine_bridge.atomic_json(self.dir/"studio_query.json",dict(protocol=1,nonce="test",tab=tab,serial=1,page=page))
        self.assertTrue(engine_studio.serve(self.dir,self.s,self.day,"test","밤","겨울"))
        return json.loads((self.dir/"studio_result.json").read_text(encoding="utf-8"))
    def unlock(self):
        life.put_activity(self.s,self.day,"운동","검증용 활동",600,450,"",self.day)
    def test_locked_projection_and_no_write(self):
        before=cloud_state.snapshot(self.s)
        d=self.query();self.assertEqual(d["unlocked"],0);self.assertEqual(d["items"][0]["threshold"],15)
        self.assertTrue((self.dir/"studio-preview.png").is_file())
        self.assertFalse(self.request()["ok"])
        self.assertFalse(self.request(tab="wardrobe",operation="outfit",key="indigo")["ok"])
        self.assertFalse(self.request(tab="room_gallery",operation="clear")["ok"])
        self.assertIsNone(self.request(nonce="wrong"))
        self.assertFalse(self.request(day="2026-12-29")["ok"])
        self.assertEqual(cloud_state.snapshot(self.s),before)
    def test_existing_appearance_and_replay(self):
        self.unlock();decor.set_gender(self.s,"female");companion.rename(self.s,"별이")
        before=self.s.stats();old=self.points()
        self.assertTrue(self.request()["ok"])
        self.assertIsNone(self.request(serial=1))
        self.assertFalse(self.request(revision="bad",key="plant")["ok"])
        self.assertTrue(self.request(key="plant")["ok"])
        self.assertFalse(self.request(operation="move",key="plant",x=187,y=146)["ok"])
        self.assertTrue(self.request(operation="move",key="plant",x=213,y=284)["ok"])
        self.assertFalse(self.request(operation="move",key="plant",x=700,y=450)["ok"])
        self.assertTrue(self.request(tab="wardrobe",operation="outfit",key="indigo")["ok"])
        self.assertTrue(self.request(operation="remove",key="books")["ok"])
        self.assertEqual(room_growth.plan(decor.load(self.s),old),{"plant":(213,284)})
        self.assertEqual(decor.load(self.s)["gender"],"female")
        self.assertEqual(companion.load(self.s)["name"],"별이")
        self.assertEqual(room_growth.outfit(decor.load(self.s),old),"indigo")
        self.assertEqual(self.s.stats(),before);self.assertEqual(self.points(),old)
        other=core.Store(self.dir/"other")
        try:
            cloud_state.restore(other,cloud_state.snapshot(self.s))
            self.assertEqual(decor.load(other),decor.load(self.s))
        finally:other.close()
    def test_gallery_pages_and_reference_integrity(self):
        self.unlock()
        honors=[life_expansion.put_honor(self.s,self.day,f"업적 {i}","기타","","",self.day) for i in range(24)]
        q=self.query("room_gallery",1);self.assertEqual(q["pages"],2);self.assertEqual(len(q["honors"]),4)
        key=q["honors"][0]["id"]
        self.assertTrue(self.request(tab="room_gallery",operation="exhibit",slot=0,honor=key)["ok"])
        self.assertFalse(self.request(tab="room_gallery",operation="exhibit",slot=1,honor=key)["ok"])
        self.assertFalse(self.request(tab="room_gallery",operation="exhibit",slot=5,honor=honors[0]["id"])["ok"])
        self.assertEqual(self.query("room_gallery")["slots"][0]["id"],key)
        life_expansion.delete(self.s,"honors",key)
        self.assertEqual(self.query("room_gallery")["slots"][0]["title"],"삭제된 업적")
        self.assertTrue(self.request(tab="room_gallery",operation="clear",slot=0)["ok"])
        self.assertEqual(self.query("room_gallery")["slots"][0]["title"],"빈 전시 공간")

    def test_transient_request_lock_preserves_query_and_prevents_replay(self):
        path=self.dir/"studio_query.json"
        q=dict(protocol=1,nonce="test",tab="decor",serial=1,page=0)
        fields=("tab","serial","page")
        engine_bridge.atomic_json(path,q)
        with patch.object(Path,"read_text",side_effect=PermissionError("temporarily locked")):
            self.assertIsNone(engine_studio.read(path,"test",fields))
        self.assertTrue(path.is_file())
        with patch.object(Path,"unlink",side_effect=PermissionError("temporarily locked")):
            self.assertIsNone(engine_studio.read(path,"test",fields))
        self.assertTrue(path.is_file())
        self.assertEqual(engine_studio.read(path,"test",fields),q)
        self.assertFalse(path.exists())
        self.assertIsNone(engine_studio.read(path,"test",fields))
