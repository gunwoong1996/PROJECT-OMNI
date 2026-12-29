import tempfile
import unittest
from datetime import date
from pathlib import Path
from omni import core,life,life_story,life_expansion,life_report,cloud_state,life_museum

class LifeReportTests(unittest.TestCase):
    def test_monthly_periods_and_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"report.db")
            try:
                today="2026-12-05";s.sync("2026-10-01");s.sync(today)
                for d,cat,title,minutes,km in (
                    ("2026-11-05","운동","산책",60,5),
                    ("2026-11-06","공부","공부",30,0),
                    ("2026-12-01","운동","달리기",90,12.35),
                    ("2026-12-01","운동","달리기 2",0,1.15),
                    ("2026-12-02","공부","공부",40,0),
                    ("2026-12-04","독서","읽기",20,0)):
                    life.put_activity(s,d,cat,title,minutes,km,"비공개 메모",today)
                for title in ("첫 지식","삭제할 지식"):
                    s.save("2026-10-01",[dict(title=title,category="자연과학",subcategory="물리",body="설명",source="원본")],daily=False)
                s.learn(1,"2026-12-02");s.learn(2,"2026-12-05");s.delete_record("knowledge",2)
                # The gift issue date is not its claim date.
                s.save("2026-10-01",gift=dict(title="옛 선물",category="기타 수집품",body="설명",source="원본"));s.claim("2026-10-01")
                with s.db:
                    s.db.execute("INSERT INTO notes(created,body) VALUES (?,?)",("2026-12-03T15:00:00+09:00","secret note"))
                    s.db.execute("INSERT INTO notes(created,body,deleted) VALUES (?,?,1)",("2026-12-05T15:00:00+09:00","deleted"))
                    s.db.execute("INSERT INTO review_letters(day,knowledge_id,result,answered_day) VALUES (?,?,?,?)",("2026-12-03",1,"remembered","2026-12-03"))
                life_story.put_event(s,"2026-12-04","성장","이벤트","secret event",today)
                before=cloud_state.snapshot(s)
                ledger=life_report.Ledger(s,today);r=ledger.report("month",date(2026,12,5))
                self.assertEqual((r.start,r.end,r.full_end),(date(2026,12,1),date(2026,12,5),date(2026,12,31)))
                self.assertEqual((r.previous_start,r.previous_end),(date(2026,11,1),date(2026,11,5)))
                self.assertEqual((r.current.days,r.current.streak,r.current.learn,r.current.notes,r.current.review,r.current.achievements),(4,4,1,1,1,1))
                self.assertEqual((r.current.activity,r.current.minutes,r.current.distance),(4,150,13.5))
                self.assertIn(("운동",2,90),r.current.categories);self.assertEqual(r.previous.minutes,60)
                self.assertEqual([b.days for b in r.buckets],[4,0,0,0,0]);self.assertEqual([b.future for b in r.buckets],[False,True,True,True,True])
                self.assertEqual(sum(b.minutes for b in r.buckets),r.current.minutes)
                november=ledger.report("month",date(2026,11,1))
                self.assertEqual(november.current.minutes,90);self.assertEqual(november.previous_end,date(2026,10,31))
                y=ledger.report("year",date(2026,1,1))
                self.assertEqual(y.current.days,6);self.assertEqual(y.current.minutes,240)
                self.assertEqual(sum(b.learn for b in y.buckets),1);self.assertIsNone(y.previous)
                candidates=[i for i in life_museum.candidates(s,today) if i.section=="인생 결산"]
                self.assertEqual(len(candidates),2)
                self.assertIn("150",str(r.current.minutes));self.assertIn("2시간 30분",candidates[0].body)
                self.assertNotIn("secret",candidates[0].body);self.assertNotIn("비공개",candidates[0].body)
                self.assertEqual(cloud_state.snapshot(s),before)
                # Report recomputes rather than retaining a stale cached history.
                row=life.load(s)["activities"][-1]
                life.delete_activity(s,row["id"])
                self.assertEqual(life_report.Ledger(s,today).report("month",date(2026,12,1)).current.minutes,130)
            finally:s.close()

    def test_empty_leap_year_and_bounds(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"empty.db")
            try:
                r=life_report.Ledger(s,"2028-02-29").report("month",date(2000,1,1))
                self.assertEqual(r.start,date(2028,2,1));self.assertEqual(r.full_end,date(2028,2,29))
                self.assertEqual(r.current.days,0);self.assertIsNone(r.previous);self.assertEqual(r.buckets[-1].label,"29–29")
                r=life_report.Ledger(s,"2028-02-15").report("year",date(2099,1,1))
                self.assertEqual(r.start,date(2028,1,1));self.assertEqual(r.end,date(2028,2,15))
                self.assertEqual(sum(b.future for b in r.buckets),10)
                self.assertEqual(life_report.shift(date(2026,12,1),"month",1),date(2027,1,1))
                self.assertEqual(life_report.shift(date(2026,1,1),"year",-1),date(2025,1,1))
                self.assertEqual(life_report.shift(date(1,1,1),"year",-1),date(1,1,1))
                self.assertEqual(life_report.time_text(61),"1시간 1분")
                with self.assertRaises(ValueError):life_report.anchor(date.today(),"bad")
            finally:s.close()
