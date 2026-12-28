import tempfile
import unittest
from pathlib import Path
from copy import deepcopy
from omni import core, life, life_expansion as ex, life_story as story, portfolio, cloud_state
from omni.cloud_sync import Sync
from test_cloud_sync import Server, Client

DAY="2026-12-28"
class StoryTests(unittest.TestCase):
    def test_crud_timeline_and_privacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"a.db")
            try:
                stats=s.stats()
                e=story.put_event(s,DAY,"성장","첫 사건","<script>test</script>",DAY)
                p=story.put_philosophy(s,"가치관","나의 철학","secret-history",DAY)
                p=story.put_philosophy(s,"가치관","나의 철학","current-philosophy",DAY,p["id"])
                self.assertEqual(p["history"][0]["body"],"secret-history")
                self.assertEqual(p,story.put_philosophy(s,"가치관","나의 철학","current-philosophy",DAY,p["id"]))
                g=story.put_goal(s,"학습","장기","목표","", "",30,DAY)
                self.assertEqual(len(story.timeline(s)),1)
                g=story.put_goal(s,"학습","장기","목표","", "",100,DAY,g["id"])
                h=ex.put_honor(s,DAY,"업적","운동","secret-honor","https://example.com/private",DAY)
                self.assertEqual({r["source"] for r in story.timeline(s)},{"event","goal","honor"})
                life.save_profile(s,{"intro":"secret-profile"})
                items=portfolio.candidates(s,DAY)
                chosen=portfolio.selected(items,["event:"+e["id"]])
                html=portfolio.html_document(chosen,portfolio.MODES[1])
                self.assertIn("&lt;script&gt;test&lt;/script&gt;",html)
                for hidden in ("<script>","secret-history","current-philosophy","secret-honor","example.com","secret-profile"):
                    self.assertNotIn(hidden,html)
                self.assertIn("default-src 'none'",html)
                path=Path(tmp)/"portfolio.html";portfolio.write_html(path,chosen,portfolio.MODES[1])
                self.assertEqual(path.read_text(encoding="utf-8"),html)
                with self.assertRaises(ValueError):portfolio.html_document([],portfolio.MODES[0])
                with self.assertRaises(ValueError):story.put_event(s,"2026-12-29","성장","미래","",DAY)
                with self.assertRaises(ValueError):story.put_goal(s,"학습","장기","목표","","",101,DAY)
                self.assertTrue(story.delete(s,"goals",g["id"]))
                self.assertTrue(story.delete(s,"events",e["id"]))
                self.assertTrue(story.delete(s,"philosophies",p["id"]))
                self.assertEqual(len(story.timeline(s)),1)
                self.assertEqual(ex.load(s)["honors"],[h])
                self.assertEqual(s.stats(),stats)
            finally:s.close()

    def test_sync_old_import_and_downgrade(self):
        class GuardedClient(Client):
            def save(self,rev,data,finish=False):
                for key in (life.KEY,ex.KEY,story.KEY):
                    if self.s.snapshot and key in self.s.snapshot["settings"] and not data["settings"].get(key):
                        return {"ok":False,"revision":self.s.revision}
                return super().save(rev,data,finish)
        with tempfile.TemporaryDirectory() as tmp:
            a=core.Store(Path(tmp)/"a.db");b=core.Store(Path(tmp)/"b.db");server=Server()
            try:
                life.save_profile(a,{"occupation":"개발"})
                ex.put_skill(a,"Python","공부","Python",600)
                old=cloud_state.snapshot(a);x=Sync(GuardedClient(server,"a"),a);x.attach()
                story.put_event(a,DAY,"성장","사건","기록",DAY)
                story.put_philosophy(a,"가치관","철학","기록",DAY)
                story.put_goal(a,"건강","단기","목표","","",100,DAY)
                x.close();y=Sync(GuardedClient(server,"b"),b);y.attach()
                self.assertEqual(story.load(a),story.load(b))
                self.assertEqual(life.load(a),life.load(b));self.assertEqual(ex.load(a),ex.load(b))
                previous=deepcopy(server.snapshot);down=deepcopy(previous);down["settings"].pop(story.KEY)
                self.assertFalse(y.client.save(y.rev,down)["ok"]);self.assertEqual(server.snapshot,previous)
                with self.assertRaises(ValueError):cloud_state.restore(b,old)
                malformed=deepcopy(previous);malformed["settings"][story.KEY]='{}'
                with self.assertRaises(ValueError):cloud_state.restore(b,malformed)
                self.assertEqual(story.load(a),story.load(b));y.close()
                fresh=core.Store(Path(tmp)/"old.db")
                try:
                    cloud_state.restore(fresh,old)
                    self.assertEqual(story.load(fresh),{"events":[],"philosophies":[],"goals":[]})
                finally:fresh.close()
            finally:a.close();b.close()
