"""Movement is bounded to the authored path graph and never alters records."""
import tempfile
import unittest
from pathlib import Path
from PIL import ImageChops
from omni import core,cloud_state,village,world

class VillageTests(unittest.TestCase):
    def test_graph_connected_door_navigation(self):
        self.assertEqual(set(village.DOORS),set(world.NAV_KEYS))
        for door in village.DOORS:
            walker=village.Walker("home")
            walker.go(door)
            for _ in range(260):
                walker.step(.05)
                self.assertGreaterEqual(walker.position[0],0)
                self.assertLessEqual(walker.position[0],village.WIDTH)
                self.assertGreaterEqual(walker.position[1],0)
                self.assertLessEqual(walker.position[1],village.HEIGHT)
                if not walker.automatic:break
            self.assertEqual(walker.position,village.NODES[door])
            self.assertEqual(walker.near_door,door)
            self.assertFalse(walker.automatic)

    def test_keyboard_reverse_stop_and_click_retarget(self):
        w=village.Walker()
        for _ in range(4):w.step(.05,(1,0))
        self.assertGreater(w.position[0],village.NODES["home"][0])
        old=w.position
        for _ in range(6):w.step(.05)
        self.assertEqual(w.position,old)
        for _ in range(5):w.step(.05,(-1,0))
        self.assertEqual(w.position,village.NODES["home"])
        w.go("world_archive")
        for _ in range(12):w.step(.05)
        self.assertTrue(w.automatic)
        w.go("world_library")
        for _ in range(200):w.step(.05)
        self.assertEqual(w.near_door,"world_library")
        w.go("home");w.step(.05);w.cancel_route();old=w.position
        w.step(.05);self.assertEqual(old,w.position)
        self.assertEqual(village.nearest(village.NODES["bridge"]),"bridge")

    def test_sprites_gender_rank_walk_and_no_save_changes(self):
        for gender in ("male","female"):
            for rank in range(4):
                for facing in ("up","down","left","right"):
                    im=village.sprite(gender,rank,facing,0)
                    self.assertEqual(im.size,(24,32));self.assertEqual(im.mode,"RGBA")
                    walk=village.sprite(gender,rank,facing,1)
                    self.assertNotEqual(im.tobytes(),walk.tobytes())
        self.assertNotEqual(village.sprite("male",0).tobytes(),village.sprite("female",0).tobytes())
        self.assertNotEqual(village.sprite("male",0).tobytes(),village.sprite("male",3).tobytes())
        im=world.artwork("world_map")
        night=village.tint(im,"밤")
        self.assertEqual(night.size,im.size)
        self.assertIsNotNone(ImageChops.difference(night,im).getbbox())
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"local.db")
            try:
                before=cloud_state.snapshot(s);walker=village.Walker();walker.go("world_training")
                for _ in range(200):walker.step(.05)
                self.assertEqual(before,cloud_state.snapshot(s))
            finally:s.close()
