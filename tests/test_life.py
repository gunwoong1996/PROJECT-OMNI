import tempfile
import unittest
from pathlib import Path
from omni import life,core,cloud_state,navigation
from test_cloud_sync import Server,Client
from omni.cloud_sync import Sync,CloudConflict
from copy import deepcopy

class LifeTests(unittest.TestCase):
    def test_profile_activities_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"a.sqlite3")
            try:
                old=cloud_state.snapshot(s)
                life.save_profile(s,{"occupation":"개발","values":"성실함","intro":"기록하는 사람"})
                a=life.put_activity(s,"2026-12-27","운동","러닝",60,10,"메모","2026-12-28")
                b=life.put_activity(s,"2026-12-28","공부","Python",30,0,"","2026-12-28")
                self.assertEqual(life.load(s)["profile"]["occupation"],"개발")
                self.assertEqual(life.summary(s,"2026-12-28")["streak"],2)
                self.assertEqual(life.summary(s,"2026-12-28")["minutes"],90)
                life.put_activity(s,a["day"],"운동","러닝",50,9,"수정","2026-12-28",a["id"])
                self.assertEqual(life.summary(s,"2026-12-28")["km"],9)
                self.assertEqual(len(life.load(s)["activities"]),2)
                self.assertEqual(life.summary(s,"2026-12-29")["streak"],2)
                self.assertEqual(life.summary(s,"2026-12-30")["streak"],0)
                self.assertTrue(life.delete_activity(s,b["id"]))
                self.assertFalse(life.delete_activity(s,b["id"]))
                self.assertEqual(cloud_state.snapshot(s)["tables"],old["tables"])
                self.assertEqual(s.stats(),(0,0,0,1,0))
                with self.assertRaises(ValueError):cloud_state.restore(s,old)
                self.assertEqual(life.load(s)["profile"]["intro"],"기록하는 사람")
                for args in [("2026-12-29","운동","러닝",60,10),("2026-12-28","공부","",30,0),("2026-12-28","운동","러닝",-1,0),("2026-12-28","공부","Python",30,10),("2026-12-28","운동","러닝",30,"nan")]:
                    with self.assertRaises(ValueError):life.put_activity(s,*args,"","2026-12-28")
            finally:s.close()
    def test_cross_pc_account_and_downgrade_protection(self):
        class ProtectedClient(Client):
            def save(self,rev,data,finish=False):
                if self.s.snapshot and life.KEY in self.s.snapshot["settings"] and not data["settings"].get(life.KEY):
                    return {"ok":False,"revision":self.s.revision}
                return super().save(rev,data,finish)
        with tempfile.TemporaryDirectory() as tmp:
            a=core.Store(Path(tmp)/"a.sqlite3");b=core.Store(Path(tmp)/"b.sqlite3");server=Server()
            try:
                x=Sync(ProtectedClient(server,"a"),a);x.attach()
                a.note("기존 생각 기록")
                life.save_profile(a,{"occupation":"개발"})
                life.put_activity(a,"2026-12-28","운동","러닝",60,10,"","2026-12-28")
                x.close()
                y=Sync(ProtectedClient(server,"b"),b);y.attach()
                self.assertEqual(life.load(a),life.load(b))
                self.assertEqual(a.stats(),b.stats())
                prior=deepcopy(server.snapshot)
                old=deepcopy(prior);old["settings"].pop(life.KEY)
                self.assertFalse(y.client.save(y.rev,old)["ok"])
                self.assertEqual(server.snapshot,prior)
                y.close()
            finally:a.close();b.close()
    def test_automatic_dates_and_nav_migration(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"a.sqlite3")
            try:
                self.assertEqual(navigation.mode(s),"grouped")
                old=list(navigation.LEGACY);old.remove("library");old.insert(0,"library")
                s.save_nav_order(old)
                self.assertEqual(navigation.mode(s),"free")
                self.assertEqual(navigation.order_for(s)[:10],old)
                self.assertEqual(set(navigation.order_for(s)),set(navigation.DEFAULT_ORDER))
                self.assertEqual(navigation.move(["a","b","c"],"a","c"),["b","c","a"])
                day="2026-12-28";s.sync(day);s.save(day,[dict(title="지식",category="자연과학",subcategory="학문",body="본문",source="자료")],daily=False);s.learn(1,day)
                self.assertEqual(life.summary(s,day)["days"],1)
                self.assertEqual(life.summary(s,day)["automatic"],{day:1})
                self.assertEqual(life.summary(s,day)["minutes"],0)
            finally:s.close()
