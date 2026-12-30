import json,tempfile,unittest
from pathlib import Path
from omni import core,engine_search,engine_journal,cloud_state

class UnifiedSearch(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.s=core.Store(self.root/"local.sqlite3");self.day="2026-12-30";self.s.sync(self.day)
        for i in range(9):
            self.s.save(self.day,[dict(title=f"검색 예제 {i}",category="자연과학",subcategory="검증",body="고유한 학습 자료" if i==0 else "일반 설명",source="예시")],daily=False)
            if i<8:self.s.learn(i+1,self.day)
        self.s.note("고유한 개인 생각")
        self.s.save(self.day,gift=dict(title="고유한 미공개 선물",category="기타 수집품",body="비공개",source="예시"))
    def tearDown(self):self.s.close();self.tmp.cleanup()
    def test_search_scope_read_only(self):
        before=cloud_state.snapshot(self.s)
        rows,total=engine_search.search(self.s,self.day,"고유한")
        self.assertEqual(total,2)
        self.assertEqual({r["section"] for r in rows},{"library","notes"})
        self.assertEqual(engine_search.search(self.s,self.day,"고유한 학습","notes")[1],0)
        self.assertEqual(engine_search.search(self.s,self.day,"검색 예제 8")[1],0)
        self.assertEqual(before,cloud_state.snapshot(self.s))
    def test_exact_record_later_page(self):
        row=engine_search.search(self.s,self.day,"검색 예제 0")[0][0]
        q=dict(protocol=1,nonce="test",section="library",search="",page=0,selected=row["key"],serial=1)
        (self.root/"journal_query.json").write_text(json.dumps(q),encoding="utf-8")
        self.assertTrue(engine_journal.serve_query(self.root,self.s,self.day,"test"))
        result=json.loads((self.root/"journal_result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["detail"]["key"],row["key"]);self.assertEqual(result["page"],1)
    def test_sort_is_optional_and_read_only(self):
        before=cloud_state.snapshot(self.s)
        q=dict(protocol=1,nonce="test",section="library",search="",page=0,selected="",serial=2,sort="title")
        (self.root/"journal_query.json").write_text(json.dumps(q),encoding="utf-8")
        self.assertTrue(engine_journal.serve_query(self.root,self.s,self.day,"test"))
        result=json.loads((self.root/"journal_result.json").read_text(encoding="utf-8"))
        self.assertEqual(result["cards"][0]["title"],"검색 예제 0")
        self.assertEqual(before,cloud_state.snapshot(self.s))
    def test_invalid_scope(self):
        q=dict(protocol=1,nonce="test",section="features",term="검색",scope="inbox",serial=1)
        (self.root/"search_query.json").write_text(json.dumps(q),encoding="utf-8")
        self.assertFalse(engine_search.serve(self.root,self.s,self.day,"test"))

if __name__=="__main__":unittest.main()
