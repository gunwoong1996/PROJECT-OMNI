import tempfile
import unittest
from pathlib import Path
from omni import world, core, navigation, cloud_state
class WorldTests(unittest.TestCase):
    def test_every_record_page_is_reachable_and_atlas_is_valid(self):
        self.assertEqual(set(world.PAGE_SPACE)|{"home","settings"},set(navigation.DEFAULT_ORDER))
        self.assertEqual(sum(len(s.actions) for s in world.SPACES),len(world.PAGE_SPACE))
        self.assertEqual({a.page for a in world.MAP.actions},set(world.NAV_KEYS))
        for space in (*world.SPACES,world.MAP):
            im=world.artwork(space.key)
            self.assertGreater(im.width,300)
            self.assertGreater(im.height,300)
            for a in space.actions:
                self.assertTrue(0<a.x<1 and 0<a.y<1)
    def test_spatial_choice_preserves_legacy_order_and_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"old.db")
            try:
                old=["library","home","settings"];s.save_nav_order(old)
                before=cloud_state.snapshot(s);self.assertTrue(world.spatial(s))
                s.set("world_order",'["world_museum","world_museum","bad",7]')
                self.assertEqual(world.order(s)[0],"world_museum")
                self.assertEqual(set(world.order(s)),set(world.NAV_KEYS))
                s.set("world_navigation","0");self.assertFalse(world.spatial(s))
                self.assertEqual(navigation.order_for(s)[:3],old)
                self.assertEqual(before,cloud_state.snapshot(s))
                self.assertEqual(world.page_status(s,"2026-12-28")["learn"],"0/3 학습")
                self.assertEqual(before,cloud_state.snapshot(s))
            finally:s.close()
    def test_stable_hit_detection(self):
        points={"a":(100,100),"b":(150,100)}
        self.assertEqual(world.hit(points,100,100),"a")
        self.assertIsNone(world.hit(points,120,100))
        self.assertEqual(world.hit(points,150,100),"b")
