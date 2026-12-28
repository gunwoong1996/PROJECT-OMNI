import tempfile
import unittest
from pathlib import Path
from omni import adventure,core,life, daily_event, village, life_expansion
from datetime import date,timedelta

class AdventureTests(unittest.TestCase):
    def test_read_only_growth_and_record_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"state.sqlite3")
            try:
                day="2026-12-28";s.sync(day)
                old=s.db.total_changes;state=adventure.overview(s,day)
                self.assertEqual(s.db.total_changes,old)
                self.assertEqual(sum(m["unlocked"] for m in state["milestones"]),0)
                self.assertEqual(len(state["week"]),7);self.assertEqual(len(state["quests"]),4)
                for i in range(7):
                    d=(date.fromisoformat(day)-timedelta(days=i)).isoformat()
                    life.put_activity(s,d,"운동","산책",30,0,"",day)
                life_expansion.put_honor(s,day,"테스트 업적","기타","","",day)
                old=s.db.total_changes;stats=s.stats();state=adventure.overview(s,day)
                self.assertEqual(s.db.total_changes,old);self.assertEqual(s.stats(),stats)
                self.assertEqual(state["summary"]["days"],7)
                self.assertTrue(all(n==1 for _,n in state["week"]))
                self.assertTrue(state["milestones"][0]["unlocked"]);self.assertTrue(state["milestones"][1]["unlocked"])
                self.assertTrue(state["milestones"][6]["unlocked"])
                self.assertFalse(state["milestones"][2]["unlocked"])
                for m in state["milestones"]:self.assertGreater(m["target"],0)
                # Preserves prior claimed story rewards and derives accessories.
                data={}
                for i in range(10):
                    d=(date.fromisoformat(day)-timedelta(days=i)).isoformat();e=daily_event.for_day(d)
                    data[d]={"event":e.key,"choice":0,"claimed":True}
                daily_event.save(s,data)
                self.assertEqual(adventure.overview(s,day)["events"],10)
                self.assertEqual(adventure.ribbon(10),2)
                self.assertEqual(adventure.ribbon(3),1)
                self.assertEqual(adventure.ribbon(2),0)
            finally:s.close()
    def test_field_guides_and_original_sprites(self):
        self.assertEqual(len(adventure.GUIDES),6)
        for key,node in adventure.FIELD_GUIDES.items():
            self.assertIn(key,adventure.GUIDES);self.assertIn(node,village.NODES);self.assertNotIn(node,village.DOORS)
            self.assertTrue(village.path("home",node)[1])
        pristine=adventure.dog("right",0,0)
        self.assertEqual(pristine.size,(32,24));self.assertEqual(pristine.mode,"RGBA")
        self.assertNotEqual(pristine.tobytes(),adventure.dog("right",1,0).tobytes())
        self.assertNotEqual(pristine.tobytes(),adventure.dog("right",0,2).tobytes())
        for i in range(len(adventure.MILESTONES)):
            self.assertNotEqual(adventure.keepsake(i,True).tobytes(),adventure.keepsake(i,False).tobytes())
