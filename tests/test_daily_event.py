import copy
import tempfile
import unittest
from datetime import date,timedelta
from pathlib import Path
from omni import character,cloud_state,core,daily_event,life
from omni.cloud_sync import Sync,CloudConflict
from test_cloud_sync import Server,Client

class DailyEventTests(unittest.TestCase):
    def test_calendar_rarity_and_art(self):
        seen=set();base=date(2026,12,28)
        for n in range(365):
            day=(base+timedelta(days=n)).isoformat()
            event=daily_event.for_day(day)
            seen.add(event.key)
            self.assertEqual(event,daily_event.for_day(day))
        self.assertEqual(seen,set(daily_event.BY_KEY))
        for e in daily_event.EVENTS:
            self.assertGreater(daily_event.illustration(e.key).width,250)
        with self.assertRaises(ValueError):daily_event.for_day("2026-13-01")

    def test_once_per_day_and_existing_records_and_cross_pc(self):
        # Pick a guaranteed manual-activity event from the calendar,
        # independently of the host clock.
        today=next((date(2026,12,28)+timedelta(days=n)).isoformat() for n in range(365) if daily_event.for_day((date(2026,12,28)+timedelta(days=n)).isoformat()).key=="hourglass")
        e=daily_event.for_day(today)
        with tempfile.TemporaryDirectory() as temp:
            a=core.Store(Path(temp)/"a.db");b=core.Store(Path(temp)/"b.db");server=Server()
            try:
                a.sync(today)
                prior=cloud_state.snapshot(a)
                self.assertEqual(daily_event.state(a,today)[3],"새로운 사건")
                self.assertEqual(cloud_state.snapshot(a),prior)
                self.assertFalse(daily_event.claim(a,today,today))
                with self.assertRaises(ValueError):daily_event.choose(a,today,2,today)
                with self.assertRaises(ValueError):daily_event.choose(a,today,0,"2000-01-01")
                self.assertTrue(daily_event.choose(a,today,0,today))
                self.assertFalse(daily_event.claim(a,today,today))
                # A previous record from today counts; a past record does not.
                old=(date.fromisoformat(today)-timedelta(days=1)).isoformat()
                life.put_activity(a,old,"공부","옛 기록",60,0,"",today)
                self.assertTrue(daily_event.choose(a,today,1,today))
                self.assertFalse(daily_event.claim(a,today,today))
                row=life.put_activity(a,today,"독서","책",30,0,"",today)
                self.assertEqual(daily_event.state(a,today)[3],"보상 수령 가능")
                before=a.stats();growth=character.calculate(a,today)
                self.assertTrue(daily_event.claim(a,today,today))
                self.assertFalse(daily_event.claim(a,today,today))
                self.assertFalse(daily_event.choose(a,today,0,today))
                self.assertEqual(a.stats(),before);self.assertEqual(character.calculate(a,today),growth)
                counts,shards=daily_event.collection(daily_event.load(a));self.assertEqual(counts[e.key],1)
                self.assertEqual(shards,daily_event.RARITIES[e.rarity][2])
                # Earned fictional keepsakes remain earned even after an edit/deletion.
                life.delete_activity(a,row["id"])
                self.assertEqual(daily_event.state(a,today)[3],"보상 수령 완료")
                self.assertEqual(daily_event.collection(daily_event.load(a))[1],shards)
                x=Sync(Client(server,"a"),a);y=Sync(Client(server,"b"),b)
                x.attach()
                with self.assertRaises(CloudConflict):y.attach()
                x.close();y.attach()
                self.assertEqual(daily_event.load(a),daily_event.load(b))
                self.assertFalse(daily_event.claim(b,today,today))
                state=cloud_state.snapshot(b)
                with self.assertRaises(ValueError):cloud_state.restore(b,prior)
                bad=copy.deepcopy(state);bad["settings"][daily_event.KEY]='{"2026-12-28":{"event":"bad","choice":0,"claimed":true}}'
                with self.assertRaises(ValueError):cloud_state.restore(b,bad)
                self.assertEqual(cloud_state.snapshot(b),state)
                y.close()
            finally:a.close();b.close()

    def test_learn_note_metrics_and_deleted_records(self):
        today=core.now().date().isoformat()
        with tempfile.TemporaryDirectory() as temp:
            s=core.Store(Path(temp)/"s.db")
            try:
                s.sync(today)
                s.save(today,[dict(title="지식 1",category="자연과학",subcategory="과학",body="본문",source="자료")],daily=False)
                choice=daily_event.EVENTS[0].choices[0]
                self.assertEqual(daily_event.progress(s,today,choice),0)
                ident=s.rows("SELECT id FROM knowledge")[0][0];s.learn(ident,today);s.learn(ident,today)
                self.assertEqual(daily_event.progress(s,today,choice),1)
                s.delete_record("knowledge",ident)
                self.assertEqual(daily_event.progress(s,today,choice),0)
                s.note("오늘 생각")
                note=daily_event.EVENTS[0].choices[1]
                self.assertEqual(daily_event.progress(s,today,note),1)
                s.delete_record("note",s.rows("SELECT id FROM notes")[0][0])
                self.assertEqual(daily_event.progress(s,today,note),0)
            finally:s.close()
