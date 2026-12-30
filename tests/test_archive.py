import tempfile,unittest,json
from pathlib import Path
from omni import archive,core,life,life_story,engine_journal,cloud_state
class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name);self.s=core.Store(self.p/"a");self.day="2026-12-31"
        self.s.sync("2026-11-01");self.s.sync(self.day)
        self.s.save("2026-11-01",[dict(title="잎과 빛",category="자연과학",subcategory="생명과학 > 광합성",body="설명",source="자료")],daily=False)
        self.s.learn(1,self.day)
        self.s.note("나의 생각");self.s.db.execute("UPDATE notes SET created=?", (self.day+"T09:00:00",));self.s.db.commit()
        life.put_activity(self.s,self.day,"운동","검증 러닝",30,4,"",self.day)
        self.s.save(self.day,gift=dict(title="나침반",category="골동품",body="내용",source="자료"))
    def tearDown(self):self.s.close();self.tmp.cleanup()
    def test_date_real_records_and_rollover(self):
        before=cloud_state.snapshot(self.s)
        d=archive.projection(self.s,self.day)
        self.assertEqual((d["days"],d["learn"],d["notes"],d["minutes"]),(1,1,1,30))
        self.assertEqual({r["section"] for r in d["rows"]},{"library","notes","activity"})
        self.assertEqual(len(d["heat"]),84);self.assertEqual(len(d["cells"]),42)
        self.assertEqual(d["prev"],"2026-11-01")
        self.assertEqual(archive.projection(self.s,self.day,"2026-11-01")["rows"],[])
        self.assertEqual(archive.projection(self.s,self.day,"2027-01-01")["selected"],self.day)
        self.assertEqual(before,cloud_state.snapshot(self.s))
    def test_bookmark_idempotent_replay_cloud_and_deleted(self):
        self.assertFalse(archive.set_favorite(self.s,"collection",self.day,True))
        self.s.claim(self.day)
        before=self.s.stats()
        for section,key in (("collection",self.day),("library","1"),("notes","1")):
            self.assertTrue(archive.set_favorite(self.s,section,key,True))
            self.assertTrue(archive.set_favorite(self.s,section,key,True))
        self.assertEqual(len(archive.load(self.s)),3)
        other=core.Store(self.p/"b")
        try:
            cloud_state.restore(other,cloud_state.snapshot(self.s))
            self.assertEqual(archive.load(other),archive.load(self.s))
        finally:other.close()
        self.assertEqual(len(archive.projection(self.s,self.day,favorites=True)["rows"]),3)
        self.assertTrue(archive.set_favorite(self.s,"notes","1",False))
        self.assertEqual(before,self.s.stats())
        self.s.delete_record("knowledge",1)
        self.assertEqual(len(archive.favorite_rows(self.s)),1)
    def test_older_snapshot_cannot_strip_bookmarks(self):
        old=cloud_state.snapshot(self.s)
        archive.set_favorite(self.s,"notes","1",True)
        after=cloud_state.snapshot(self.s)
        with self.assertRaises(ValueError):cloud_state.restore(self.s,old)
        self.assertEqual(after,cloud_state.snapshot(self.s))
        archive.set_favorite(self.s,"notes","1",False)
        self.assertEqual(cloud_state.snapshot(self.s)["settings"][archive.KEY],"[]")
    def test_bridge_read_and_action(self):
        def request(name,q):(self.p/name).write_text(json.dumps(dict(protocol=1,nonce="test",serial=1,**q)),encoding="utf-8")
        request("journal_query.json",dict(section="library",search="",page=0,selected="1"))
        self.assertTrue(engine_journal.serve_query(self.p,self.s,self.day,"test"))
        self.assertFalse(json.loads((self.p/"journal_result.json").read_text(encoding="utf-8"))["detail"]["favorite"])
        request("journal_action.json",dict(section="library",key="1",day=self.day,action="favorite_set",expected=1))
        self.assertTrue(engine_journal.consume_action(self.p,self.s,self.day,"test")["ok"])
        request("journal_query.json",dict(section="archive",search="favorites",page=0,selected=self.day))
        self.assertTrue(engine_journal.serve_query(self.p,self.s,self.day,"test"))
        d=json.loads((self.p/"journal_result.json").read_text(encoding="utf-8"))["archive"]
        self.assertEqual(d["rows"][0]["key"],"1")
