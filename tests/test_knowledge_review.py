import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from omni import core,knowledge,sources,knowledge_art

def item(title,body,sub="생명과학 > 동물생리학"):
    return dict(title=title,body=body,category="자연과학",subcategory=sub,source="자료")
class KnowledgeReview(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.s=core.Store(Path(self.tmp.name)/"db");self.day="2026-12-20";self.s.sync(self.day)
    def tearDown(self):self.s.close();self.tmp.cleanup()
    def test_duplicate_body_rollback(self):
        body="펭귄은 발의 혈관에서 열을 교환하는 방식으로 차가운 바닥에 적응한다. "*8
        self.s.save(self.day,[item("펭귄의 발은 왜 얼지 않을까",body)],daily=False)
        with self.assertRaises(ValueError):self.s.save(self.day,[item("극지방 조류의 체온 유지",body)],daily=False)
        self.assertEqual(len(self.s.rows("SELECT * FROM knowledge")),1)
    def test_hierarchy_and_related(self):
        self.s.save(self.day,[item("펭귄의 발","열교환"),item("펭귄의 혈관","혈관 열교환"),item("화학 반응","다른 내용","화학 > 반응속도")])
        rows=self.s.rows("SELECT * FROM knowledge ORDER BY id")
        self.assertEqual(knowledge.path(rows[0]),("자연과학","생명과학","동물생리학"))
        self.assertEqual(knowledge.related(rows[0],rows)[0]["id"],rows[1]["id"])
        self.assertEqual(knowledge.path(item("새","내용","동물 생리"))[1],"생명과학")
    def test_review_due_and_repeat(self):
        self.s.save(self.day,[item("지식 하나","핵심 설명")],daily=False)
        r=self.s.rows("SELECT * FROM knowledge")[0];self.s.learn(r["id"],self.day)
        self.s.prepare_review("2026-12-26");self.assertFalse(self.s.review_rows())
        self.s.prepare_review("2026-12-27");self.s.prepare_review("2026-12-27");self.assertEqual(len(self.s.review_rows()),1)
        self.assertTrue(self.s.answer_review("2026-12-27","again","2026-12-27"))
        self.assertFalse(self.s.answer_review("2026-12-27","remembered","2026-12-27"))
        self.assertEqual(self.s.stats()[-1],15)
        self.s.prepare_review("2026-12-28");self.assertEqual(len(self.s.review_rows()),2)
        self.s.prepare_review("2026-12-29");self.assertEqual(len(self.s.review_rows()),2)
    def test_live_references_metadata(self):
        with patch("omni.sources.get",return_value={"message":{"items":[{"DOI":"10.1234/abc","title":["Real paper"],"publisher":"Journal","published":{"date-parts":[[2026,12,20]]},"abstract":"<p>Abstract text</p>"}]}}):
            result=sources.crossref("biology",True)
        self.assertEqual(result[0]["url"],"https://doi.org/10.1234/abc")
        self.assertEqual(result[0]["date"],"2026-12-20")
        self.s.save(self.day,[item("지식","설명")],daily=False)
        row=self.s.rows("SELECT * FROM knowledge")[0]
        self.s.save_sources(row["id"],result,"검색 완료")
        self.assertEqual(self.s.source_record(row["id"])[2],result)
    def test_readability(self):
        blocks=knowledge.sections("[핵심 요약]\n첫째 설명.\n[실생활 비유] 일상 예시\n- 요점")
        self.assertEqual([b[0] for b in blocks],["section","paragraph","section","paragraph","bullet"])
        self.assertEqual(knowledge_art.envelope().size,(192,120))
