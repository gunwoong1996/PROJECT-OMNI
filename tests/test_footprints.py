import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from omni import footprints, core, life, life_story, daily_event, companion, discoveries, village, cloud_state

class FootprintTests(unittest.TestCase):
    def test_life_clock_and_existing_account_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=core.Store(Path(tmp)/"a");b=core.Store(Path(tmp)/"b")
            try:
                day="2026-12-28"
                self.assertIsNone(footprints.clock(a,day).day)
                a.sync("2026-12-27");a.sync(day)
                before=cloud_state.snapshot(a)
                self.assertEqual(footprints.clock(a,day).label,"제2의 인생 2일차")
                self.assertEqual(footprints.clock(a,"2027-01-02").day,7)
                self.assertEqual(footprints.clock(a,"2027-01-02").next_milestone,30)
                self.assertEqual(footprints.clock(a,"2027-01-02").reached,(1,7))
                self.assertEqual(cloud_state.snapshot(a),before)
                cloud_state.restore(b,before);b.sync("2027-01-01")
                self.assertEqual(footprints.clock(b,"2027-01-01").day,6)
                self.assertEqual(b.get("start_day"),"2026-12-27")
                b.set("start_day","invalid")
                self.assertEqual(footprints.clock(b,day).day,2)
                self.assertEqual(b.get("start_day"),"invalid")
                b.set("start_day","2027-01-01")
                self.assertIsNone(footprints.clock(b,day).day)
            finally:a.close();b.close()
    def test_index_separates_dates_and_game(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"a")
            try:
                before="2026-12-26";day="2026-12-28";s.sync(before);s.sync(day)
                s.save(before,[dict(title="기록 지식",category="자연과학",subcategory="물리",body="본문",source="자료")],daily=False)
                s.learn(1,day)
                with s.db:
                    s.db.execute("INSERT INTO notes(created,body) VALUES (?,?)",(day+"T12:00:00+09:00","생각"))
                    s.db.execute("INSERT INTO notes(created,body,deleted) VALUES (?,?,1)",(day+"T12:00:00+09:00","삭제"))
                    s.db.execute("INSERT INTO review_letters(day,knowledge_id,result,answered_day) VALUES (?,?,?,?)",(before,1,"remembered",day))
                activity=life.put_activity(s,before,"운동","산책",35,0,"",day)
                life_story.put_event(s,day,"성장","오늘의 성취","",day)
                e=daily_event.for_day(day);daily_event.save(s,{day:{"event":e.key,"choice":0,"claimed":True}})
                companion.interact(s,day,"pet")
                _,node,_=discoveries.today(day);discoveries.claim(s,day,village.NODES[node])
                original=cloud_state.snapshot(s);records=footprints.index(s,day)
                self.assertEqual(records[date.fromisoformat(before)],{"activity":1,"minutes":35})
                r=records[date.fromisoformat(day)]
                self.assertEqual(footprints.totals(r),(4,3));self.assertEqual(r["learn"],1);self.assertEqual(r["notes"],1)
                self.assertEqual(cloud_state.snapshot(s),original)
                life.delete_activity(s,activity["id"])
                self.assertNotIn(date.fromisoformat(before),footprints.index(s,day))
                self.assertEqual(footprints.index(s,before),{})
            finally:s.close()
    def test_month_navigation_and_leap_day(self):
        feb=footprints.month_days(date(2028,2,1))
        self.assertEqual(len(feb),42);self.assertEqual([n for n in feb if n],list(range(1,30)))
        self.assertEqual(footprints.shift_month(date(2026,12,10),1),date(2027,1,1))
        self.assertEqual(footprints.shift_month(date(2027,1,1),-1),date(2026,12,1))
        self.assertEqual(footprints.LifeClock(date(2028,2,28),date(2028,3,1)).day,3)
