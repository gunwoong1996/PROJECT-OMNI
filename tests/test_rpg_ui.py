import tempfile
import unittest
from pathlib import Path
from omni import core, rpg_ui, art

class RpgUiTests(unittest.TestCase):
    def test_quests_and_actual_rewards(self):
        with tempfile.TemporaryDirectory() as tmp:
            day="2026-12-28";s=core.Store(Path(tmp)/"game.db")
            try:
                s.sync(day)
                self.assertEqual(sum(x.complete for x in rpg_ui.daily_quests(s,day)),0)
                before=s.stats()
                s.save(day,[{"title":str(i),"category":c,"subcategory":"학문","body":f"내용 {i}","source":"참고"} for i,c in enumerate(core.CATEGORIES[:3])],gift={"title":"선물","category":core.GIFT_CATEGORIES[0],"body":"내용","source":"참고"},growth={k:{"title":k,"body":"내용","action":"실행"} for k in ("mission","idea")})
                self.assertEqual(rpg_ui.reward_delta(before,s.stats()),(0,False))
                for row in s.rows("SELECT id FROM knowledge"):s.learn(row["id"],day)
                s.claim(day);s.advance_growth(day,"mission",0);s.advance_growth(day,"idea",0)
                q=rpg_ui.daily_quests(s,day)
                self.assertEqual([x.complete for x in q],[True,True,True,False])
                self.assertEqual(q[3].progress,"구현 대기")
                s.advance_growth(day,"idea",1)
                self.assertTrue(all(x.complete for x in rpg_ui.daily_quests(s,day)))
                self.assertEqual(rpg_ui.reward_delta(before,s.stats()),(60,False))
                old=s.stats();s.claim(day);s.learn(1,day);self.assertEqual(rpg_ui.reward_delta(old,s.stats()),(0,False))
                self.assertEqual(rpg_ui.reward_delta((0,0,0,1,95),(0,0,0,2,5)),(10,True))
            finally:s.close()
    def test_pixel_meter_and_assets(self):
        self.assertEqual(sum(rpg_ui.bar_segments(0)),0)
        self.assertEqual(sum(rpg_ui.bar_segments(100)),20)
        self.assertEqual(sum(rpg_ui.bar_segments(53)),10.6)
        self.assertEqual(rpg_ui.emblem(2).size,(48,48))
        self.assertEqual(rpg_ui.knowledge_icon("자연과학").size,(56,26))
        self.assertNotEqual(rpg_ui.particle_frame(0),rpg_ui.particle_frame(26))

    def test_room_hit_testing_ignores_empty_space(self):
        spots={"learn":(100,100),"map":(240,140)}
        for x,y in [(100,100),(88,100),(112,112)]:
            self.assertEqual(art.room_hotspot_at(spots,x,y),"learn")
        self.assertIsNone(art.room_hotspot_at(spots,113,100))
        self.assertIsNone(art.room_hotspot_at(spots,100,75))
        self.assertIsNone(art.room_hotspot_at(spots,5,5))
        self.assertEqual(art.room_hotspot_at(spots,240,140),"map")
        self.assertEqual(art.room_hotspot_at({"first":(10,10),"second":(20,20)},19,19),"second")
