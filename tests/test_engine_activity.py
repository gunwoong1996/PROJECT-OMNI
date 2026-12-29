import tempfile
import unittest
from pathlib import Path
from omni import core,character,life,engine_activity,engine_bridge,engine_journal,cloud_state

class NativeActivityTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.dir=Path(self.tmp.name)
        self.store=core.Store(self.dir/"test.sqlite3")
        self.day="2026-12-30";self.store.sync(self.day)
        self.serial=0
    def tearDown(self):
        self.store.close();self.tmp.cleanup()
    def request(self,**kw):
        self.serial+=1
        q=dict(protocol=1,nonce="test",section="activity",day=self.day,serial=self.serial,operation="create",key="",revision="",record_day=self.day,category="운동",title="10km 러닝",minutes="60",km="10",note="개인 메모")
        q.update(kw)
        engine_bridge.atomic_json(self.dir/"journal_activity.json",q)
        return engine_activity.consume(self.dir,self.store,self.day,"test")
    def test_create_edit_delete_recompute_and_no_exp(self):
        before=self.store.stats()
        result=self.request()
        self.assertTrue(result["ok"]);self.assertEqual(result["xp"],0)
        self.assertEqual(result["activity_receipt"]["delta"],13)
        self.assertIsNone(self.request(serial=1))
        state=life.load(self.store);self.assertEqual(len(state["activities"]),1)
        r=state["activities"][0]
        rev=engine_activity.revision(r)
        self.assertFalse(self.request(operation="edit",key=r["id"],revision="a"*64)["ok"])
        result=self.request(operation="edit",key=r["id"],revision=rev,minutes="20",km="2")
        self.assertTrue(result["ok"]);self.assertEqual(result["activity_receipt"]["delta"],-8)
        self.assertFalse(self.request(operation="delete",key=r["id"],revision=rev)["ok"])
        r=life.load(self.store)["activities"][0]
        self.assertTrue(self.request(operation="delete",key=r["id"],revision=engine_activity.revision(r))["ok"])
        self.assertEqual(life.load(self.store)["activities"],[])
        self.assertEqual(self.store.stats(),before)
        self.assertEqual(character.calculate(self.store,self.day).total,0)
    def test_invalid_and_wrong_session(self):
        before=cloud_state.snapshot(self.store)
        for kwargs in ({"record_day":"2026-12-31"},{"category":"독서","km":"2"},{"minutes":"nan"},{"km":"inf"},{"title":""},{"day":"2026-12-29"}):
            self.assertFalse(self.request(**kwargs)["ok"])
        self.assertIsNone(self.request(nonce="wrong"))
        self.assertEqual(cloud_state.snapshot(self.store),before)
    def test_projection_private_fields_and_abilities(self):
        self.request()
        engine_bridge.atomic_json(self.dir/"journal_query.json",dict(protocol=1,nonce="test",section="activity",search="",page=0,selected="",serial=1))
        self.assertTrue(engine_journal.serve_query(self.dir,self.store,self.day,"test"))
        import json
        data=json.loads((self.dir/"journal_result.json").read_text(encoding="utf-8"))
        self.assertNotIn("activity",data["cards"][0]);self.assertEqual(data["detail"]["activity"]["note"],"개인 메모")
        engine_bridge.atomic_json(self.dir/"journal_query.json",dict(protocol=1,nonce="test",section="character",search="",page=0,selected="",serial=2))
        self.assertTrue(engine_journal.serve_query(self.dir,self.store,self.day,"test"))
        data=json.loads((self.dir/"journal_result.json").read_text(encoding="utf-8"))
        self.assertEqual(data["cards"][0]["ability"]["points"],10)
        self.assertEqual(data["summary"]["done"],13)
