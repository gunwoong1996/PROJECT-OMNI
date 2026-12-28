import copy
import json
import tempfile
import unittest
from pathlib import Path
from omni import companion, decor, cloud_state, core

class CompanionTests(unittest.TestCase):
    def test_account_roundtrip_and_no_reward(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=core.Store(Path(tmp)/"a");b=core.Store(Path(tmp)/"b")
            try:
                decor.set_gender(a,"female");decor.toggle(a,"books",15)
                before=cloud_state.snapshot(a);stats=a.stats()
                self.assertEqual(companion.load(a),{"name":"별빛","days":[]})
                self.assertEqual(cloud_state.snapshot(a),before)
                self.assertTrue(companion.rename(a,"  구름  "))
                self.assertFalse(companion.rename(a,"구름"))
                self.assertTrue(companion.interact(a,"2026-12-28","pet"))
                self.assertFalse(companion.interact(a,"2026-12-28","play"))
                self.assertTrue(companion.interact(a,"2026-12-30","greet"))
                self.assertEqual(companion.bond(companion.load(a)),(2,"친근한 친구",7))
                decor.toggle(a,"plant",40)
                self.assertEqual(a.stats(),stats)
                snapshot=cloud_state.snapshot(a);cloud_state.restore(b,snapshot)
                self.assertEqual(companion.load(a),companion.load(b))
                self.assertEqual(decor.load(b)["gender"],"female")
                self.assertEqual(set(decor.equipped(decor.load(b),40)),{"books","plant"})
                with self.assertRaises(ValueError):cloud_state.restore(b,before)
                malformed=copy.deepcopy(snapshot)
                appearance=json.loads(malformed["settings"][decor.KEY])
                appearance["companion"]["days"]*=2
                malformed["settings"][decor.KEY]=json.dumps(appearance)
                with self.assertRaises(ValueError):cloud_state.restore(b,malformed)
                self.assertEqual(cloud_state.snapshot(b),snapshot)
                for name in ("","a\nb","x"*17):
                    with self.assertRaises(ValueError):companion.rename(a,name)
                with self.assertRaises(ValueError):companion.interact(a,"2026-02-30","pet")
                self.assertEqual(cloud_state.snapshot(a),snapshot)
            finally:a.close();b.close()
    def test_poses(self):
        for pose in ("walk","idle","sit","pet","rest","play"):
            for frame in range(3):
                for facing in ("left","right"):
                    im=companion.pose_sprite(pose,frame,2,facing)
                    self.assertEqual(im.size,(32,24));self.assertTrue(im.getbbox())
