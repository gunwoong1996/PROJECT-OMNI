import tempfile,unittest
from pathlib import Path
from omni import core,decor,knowledge_links,cloud_state,room_growth

class KnowledgeLinkTests(unittest.TestCase):
    def test_link_edit_delete_and_missing_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"a");b=core.Store(Path(tmp)/"b")
            try:
                day="2026-12-28";s.sync(day)
                for title,cat in (("별의 복사 에너지","자연과학"),("철학의 인식론","인문·철학"),("고분자 결정 구조","자연과학")):
                    s.save(day,[dict(title=title,category=cat,subcategory=title,body=title,source="자료")],daily=False)
                s.learn(1,day);s.learn(2,day);s.learn(3,day)
                decor.set_gender(s,"female");room_growth.set_outfit(s,"forest",0)
                old=cloud_state.snapshot(s);stats=s.stats()
                self.assertIn(2,knowledge_links.recommend(knowledge_links.learned(s)))
                with self.assertRaises(ValueError):knowledge_links.save_link(s,[1,3],"이름","공통점",day)
                link=knowledge_links.save_link(s,[2,1],"연결","차이점",day)
                self.assertEqual(link["pair"],[1,2]);self.assertEqual(sum(knowledge_links.edges(s).values()),1)
                with self.assertRaises(ValueError):knowledge_links.save_link(s,[1,2],"중복","문장",day)
                self.assertEqual(knowledge_links.save_link(s,[1,2],"수정","새 생각",day,link["id"])["name"],"수정")
                self.assertEqual(s.stats(),stats)
                state=cloud_state.snapshot(s);cloud_state.restore(b,state)
                self.assertEqual(knowledge_links.load(s),knowledge_links.load(b))
                with self.assertRaises(ValueError):cloud_state.restore(b,old)
                self.assertEqual(cloud_state.snapshot(b),state)
                s.delete_record("knowledge",1);self.assertEqual(knowledge_links.edges(s),{})
                self.assertEqual(knowledge_links.save_link(s,[1,2],"보존","기록",day,link["id"])["name"],"보존")
                self.assertTrue(knowledge_links.delete(s,link["id"]))
                self.assertEqual(knowledge_links.load(s),{"rows":[]})
                self.assertEqual(room_growth.load(s)["outfit"],"forest")
            finally:s.close();b.close()
