import tempfile
import unittest
from pathlib import Path
from PIL import Image
from omni import core,life,life_expansion as ex,cloud_state,record_images
from omni.cloud_sync import Sync
from test_cloud_sync import Server,Client
from copy import deepcopy

class ExpansionTests(unittest.TestCase):
    def test_activity_link_edit_delete_and_milestone(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"a.db")
            try:
                today="2026-12-28"
                a=life.put_activity(s,today,"공부","Python 심화",120,0,"",today)
                life.put_activity(s,today,"업무","python 자동화",60,0,"",today)
                r=ex.put_skill(s,"Python","공부","PYTHON",180,"성장")
                p=ex.progress(r,life.summary(s,today)["rows"])
                self.assertEqual((p["minutes"],p["count"],p["level"]),(120,1,1))
                r=ex.put_skill(s,"Python","전체","python",180,"",r["id"])
                self.assertEqual(ex.progress(r,life.summary(s,today)["rows"])["percent"],100)
                life.put_activity(s,today,"공부","Python 심화",600,0,"",today,a["id"])
                self.assertEqual(ex.progress(r,life.summary(s,today)["rows"])["level"],2)
                self.assertTrue(ex.delete(s,"skills",r["id"]))
                self.assertEqual(len(life.load(s)["activities"]),2)
                self.assertEqual(s.stats(),(0,0,0,1,0))
                h=ex.put_honor(s,today,"첫 프로젝트","개발·프로젝트","설명","https://example.com/proof",today)
                photo=Path(tmp)/"proof.png";Image.new("RGB",(80,50),"red").save(photo)
                record_images.import_image(s,"honor",h,photo)
                h=ex.put_honor(s,today,"프로젝트 수정","개발·프로젝트","업데이트","",today,h["id"])
                self.assertIsNotNone(record_images.load(s,"honor",h,(192,104)))
                self.assertNotIn("record_image",cloud_state.encoded(cloud_state.snapshot(s)).decode())
                self.assertTrue(ex.delete(s,"honors",h["id"]))
                for value in ("javascript:alert(1)","file:///tmp/a","https://user:pass@example.com","https://example.com/ a"):
                    with self.assertRaises(ValueError):ex.url(value)
                with self.assertRaises(ValueError):ex.put_honor(s,"2026-12-29","업적","운동","","",today)
                with self.assertRaises(ValueError):ex.put_skill(s,"러닝","운동","",600)
                self.assertFalse(next(m for m in ex.milestone_rows(s,today) if m["title"]=="첫 발견")["achieved"])
            finally:s.close()
    def test_cloud_old_and_new_compatible_and_downgrade_guard(self):
        class GuardedClient(Client):
            def save(self,rev,data,finish=False):
                for key in (life.KEY,ex.KEY):
                    if self.s.snapshot and key in self.s.snapshot["settings"] and not data["settings"].get(key):
                        return {"ok":False,"revision":self.s.revision}
                return super().save(rev,data,finish)
        with tempfile.TemporaryDirectory() as tmp:
            a=core.Store(Path(tmp)/"a.db");b=core.Store(Path(tmp)/"b.db");server=Server()
            try:
                life.save_profile(a,{"occupation":"개발"})
                old=cloud_state.snapshot(a);x=Sync(GuardedClient(server,"a"),a);x.attach()
                ex.put_skill(a,"러닝","운동","러닝",600)
                ex.put_honor(a,"2026-12-28","완주","운동","기록","","2026-12-28")
                x.close()
                y=Sync(GuardedClient(server,"b"),b);y.attach()
                self.assertEqual(ex.load(a),ex.load(b));self.assertEqual(life.load(a),life.load(b))
                prior=deepcopy(server.snapshot);downgrade=deepcopy(prior);downgrade["settings"].pop(ex.KEY)
                self.assertFalse(y.client.save(y.rev,downgrade)["ok"])
                self.assertEqual(server.snapshot,prior)
                with self.assertRaises(ValueError):cloud_state.restore(b,old)
                self.assertEqual(ex.load(a),ex.load(b));y.close()
                empty=core.Store(Path(tmp)/"old-import.db")
                try:cloud_state.restore(empty,old);self.assertEqual(ex.load(empty),{"skills":[],"honors":[]})
                finally:empty.close()
            finally:a.close();b.close()
