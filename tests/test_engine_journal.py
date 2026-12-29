import tempfile
import unittest
import json
from pathlib import Path
from omni import core,engine_journal as j,engine_bridge as b,cloud_state,life,life_expansion

class JournalTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.folder=Path(self.temp.name);self.s=core.Store(self.folder/"db")
        self.day="2026-12-29";self.s.sync(self.day)
        for i in range(8):
            self.s.db.execute("INSERT INTO knowledge(day,title,norm,category,subcategory,body,source,daily,learned) VALUES (?,?,?,?,?,?,?,?,?)",(self.day,f"제목 {i}",f"unique{i}","자연과학","물리",f"비공개본문 {i}","출처",0,1))
        self.s.db.commit()
        self.s.note("생각 한 줄")
        life.put_activity(self.s,self.day,"운동","러닝",40,6,"활동 메모",self.day)
        life_expansion.put_honor(self.s,self.day,"완주","운동","업적 메모","",self.day)
    def tearDown(self):
        self.s.close();self.temp.cleanup()
    def query(self,**overrides):
        q=dict(protocol=1,nonce="session",section="library",search="",page=0,selected="",serial=1);q.update(overrides)
        b.atomic_json(self.folder/"journal_query.json",q)
        return j.serve_query(self.folder,self.s,self.day,"session")
    def result(self):return json.loads((self.folder/"journal_result.json").read_text(encoding="utf-8"))
    def test_projection_search_and_selection(self):
        before=cloud_state.snapshot(self.s)
        self.assertTrue(self.query())
        res=self.result();self.assertEqual(res["total"],8);self.assertEqual(len(res["cards"]),6);self.assertNotIn("body",res["cards"][0])
        self.assertEqual(res["detail"]["key"],"8");self.assertNotIn("비공개본문 6",str(res))
        self.assertTrue(self.query(page=1,selected="1",serial=2));self.assertEqual(self.result()["detail"]["key"],"1")
        self.assertTrue(self.query(search="제목 3"));self.assertEqual(self.result()["total"],1)
        for section in j.SECTIONS:
            self.assertTrue(self.query(section=section));self.assertEqual(self.result()["section"],section)
        self.assertEqual(cloud_state.snapshot(self.s),before)
    def test_validation_and_deleted(self):
        for q in (dict(nonce="wrong"),dict(section=["library"]),dict(page=-1),dict(serial=True),dict(search="a"*101),dict(extra=1)):
            self.assertFalse(self.query(**q))
        self.s.delete_record("knowledge",8)
        self.assertTrue(self.query());self.assertEqual(self.result()["total"],7)
        for key,expected in (("7",("library",("library","7"))),("8",("library",None)),("",("library",None))):
            b.atomic_json(self.folder/"journal_open.json",dict(protocol=1,nonce="session",section="library",key=key))
            self.assertEqual(j.read_open(self.folder,self.s,self.day,"session"),expected)
