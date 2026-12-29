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

    def test_native_actions_preserve_existing_rewards(self):
        # Existing learned rows are not rewarded twice.
        def action(section,key,name,expected=0,**extra):
            q=dict(protocol=1,nonce="session",section=section,key=key,action=name,expected=expected,day=self.day,serial=1)
            q.update(extra);b.atomic_json(self.folder/"journal_action.json",q)
            return j.consume_action(self.folder,self.s,self.day,"session")
        self.assertFalse(action("daily","8","learn")["ok"])
        self.s.db.execute("UPDATE knowledge SET learned=0 WHERE id=8");self.s.db.commit()
        self.assertFalse(action("daily","8","learn",day="2026-12-28")["ok"])
        self.assertIsNone(action("daily","8","learn",nonce="wrong"))
        self.assertTrue(action("daily","8","learn")["ok"])
        self.assertFalse(action("daily","8","learn")["ok"])
        self.s.save(self.day,gift=dict(title="검증 선물",category="기타 수집품",body="선물",source="자료"),growth={"mission":{"title":"테스트 미션","body":"실천","action":"완료"},"idea":{"title":"테스트 제안","body":"구상","action":"구현"}})
        self.query(section="inbox")
        self.assertNotIn("검증 선물",str(self.result()))
        self.assertEqual(action("inbox",self.day,"claim")["xp"],10)
        self.assertFalse(action("inbox",self.day,"claim")["ok"])
        self.assertEqual(action("growth",self.day+":mission","growth")["xp"],10)
        self.assertFalse(action("growth",self.day+":mission","growth")["ok"])
        self.assertEqual(action("growth",self.day+":idea","growth")["xp"],0)
        self.assertFalse(action("growth",self.day+":idea","growth")["ok"])
        self.assertEqual(action("growth",self.day+":idea","growth",1)["xp"],10)
        self.assertFalse(action("growth",self.day+":idea","growth",1)["ok"])

    def test_review_delivery_and_receipt(self):
        self.s.db.execute("INSERT INTO review_letters(day,knowledge_id) VALUES (?,?)",(self.day,8))
        self.s.db.commit()
        self.query(section="review")
        d=self.result()["detail"]
        self.assertEqual(d["status"],"미개봉")
        self.assertIn("비공개본문 7",d["answer"])
        self.assertNotIn("비공개본문 7",d["body"])
        q=dict(protocol=1,nonce="session",section="review",key=self.day,action="review_again",expected=0,day=self.day,serial=11)
        b.atomic_json(self.folder/"journal_action.json",q)
        r=j.consume_action(self.folder,self.s,self.day,"session")
        self.assertTrue(r["ok"]);self.assertEqual(r["xp"],5)
        self.assertEqual(r["receipt"]["kind"],"review")
        self.assertTrue((self.folder/r["receipt"]["image"]).is_file())
        b.atomic_json(self.folder/"journal_action.json",q)
        self.assertFalse(j.consume_action(self.folder,self.s,self.day,"session")["ok"])
        self.query(section="review");self.assertEqual(self.result()["detail"]["status"],"다시 보기")

    def test_native_edit_exact_fields_and_stale_revision(self):
        self.s.db.execute("UPDATE knowledge SET body=? WHERE id=8",("원문"*5000,))
        self.s.db.commit()
        self.query(selected="8")
        d=self.result()["detail"]["edit"]
        self.assertEqual(d["body"],"원문"*5000)
        before=self.s.stats()
        q=dict(protocol=1,nonce="session",section="library",key="8",day=self.day,operation="edit",revision=d["revision"],title="새 제목",body=d["body"],personal="내 의견",serial=11)
        def edit(**overrides):
            b.atomic_json(self.folder/"journal_edit.json",dict(q,**overrides))
            return j.consume_edit(self.folder,self.s,self.day,"session")
        b.atomic_json(self.folder/"journal_edit.json",q)
        self.assertFalse(j.consume_edit(self.folder,self.s,self.day,"session",{8})["ok"])
        self.assertTrue(edit()["ok"])
        self.assertFalse(edit()["ok"])
        d=j.editable(self.s,"library","8")
        self.assertEqual(d["personal"],"내 의견");self.assertEqual(d["body"],"원문"*5000)
        self.assertTrue(edit(operation="delete",revision=d["revision"])["ok"])
        self.assertIsNone(j.editable(self.s,"library","8"))
        self.assertEqual(self.s.stats()[2:],before[2:])

    def test_collection_receipt_and_edit(self):
        self.s.save(self.day,gift=dict(title="숨은 선물",category="기타 수집품",body="실제 기록",source="검증"))
        self.query(section="inbox");self.assertNotIn("숨은 선물",str(self.result()))
        b.atomic_json(self.folder/"journal_action.json",dict(protocol=1,nonce="session",section="inbox",key=self.day,day=self.day,action="claim",expected=0,serial=5))
        r=j.consume_action(self.folder,self.s,self.day,"session")
        self.assertEqual(r["receipt"]["title"],"숨은 선물");self.assertEqual(r["xp"],10)
        d=j.editable(self.s,"collection",self.day)
        q=dict(protocol=1,nonce="session",section="collection",key=self.day,day=self.day,operation="edit",revision=d["revision"],title=d["title"],body=d["body"],personal="소장품 후기",serial=6)
        b.atomic_json(self.folder/"journal_edit.json",q)
        self.assertTrue(j.consume_edit(self.folder,self.s,self.day,"session")["ok"])
        self.assertEqual(j.editable(self.s,"collection",self.day)["personal"],"소장품 후기")
