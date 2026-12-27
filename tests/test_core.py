import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from omni import core, ai

def item(title="문어의 심장",category=core.CATEGORIES[0]):
    return dict(title=title,category=category,subcategory="세부 분야",body="설명",source="참고 기관")
def gift(title="게임보이"):
    return dict(title=title,category=core.GIFT_CATEGORIES[0],body="역사",source="제조사")
class GameTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"test.sqlite3"
        self.store=core.Store(self.path)
        self.day="2026-12-27";self.store.sync(self.day)
    def tearDown(self):
        self.store.close();self.tmp.cleanup()
    def test_days_and_clock_rollback(self):
        self.store.sync("2026-12-30");self.store.sync("2026-12-28")
        self.assertEqual(len(self.store.rows("SELECT * FROM gifts")),4)
    def test_daily_claim_and_persistence(self):
        self.store.save(self.day,[item("a"),item("b"),item("c")],gift())
        self.assertEqual(self.store.daily_count(self.day),3)
        r=self.store.rows("SELECT id FROM knowledge")[0]
        self.store.learn(r["id"]);self.store.learn(r["id"])
        self.store.claim(self.day);self.store.claim(self.day)
        self.store.note("생각")
        self.assertEqual(self.store.stats(),(1,1,1,1,25))
        self.store.close();self.store=core.Store(self.path)
        self.assertEqual(self.store.stats(),(1,1,1,1,25))
    def test_duplicate_rollback(self):
        self.store.save(self.day,[item("a"),item("b"),item("c")],gift())
        self.store.sync("2026-12-28")
        with self.assertRaises(Exception):self.store.save("2026-12-28",[item("x"),item("a"),item("y")],gift("other"))
        self.assertEqual(self.store.daily_count("2026-12-28"),0)
    def test_extra_and_gift_only(self):
        self.store.save(self.day,[item("extra")],daily=False)
        self.store.save(self.day,gift=gift())
        self.assertEqual(self.store.daily_count(self.day),0)
        self.assertIsNotNone(self.store.rows("SELECT title FROM gifts")[0][0])
    def test_phase(self):
        self.assertEqual([core.phase(x) for x in (0,6,11,17,20)],["밤","아침","낮","저녁","밤"])
    def test_generation_mock(self):
        def fake(key,model,prompt,schema):
            self.assertEqual(key,"mock")
            self.assertNotIn("mock",prompt)
            return {"knowledge":[item(str(i),cat) for i,cat in enumerate(core.CATEGORIES[:3])],"gift":gift()}
        with patch("omni.ai.random.sample",return_value=list(core.CATEGORIES[:3])),patch("omni.ai.random.choice",return_value=core.GIFT_CATEGORIES[0]):
            items,g=ai.generate("mock","model",3,True,([],[]),self.day,transport=fake)
        self.assertEqual(len(items),3);self.assertEqual(g["title"],"게임보이")
    def test_incomplete_generation(self):
        with self.assertRaises(ValueError):
            ai.generate("mock","model",3,False,([],[]),self.day,transport=lambda *x:{"knowledge":[]})
if __name__=="__main__":unittest.main()
