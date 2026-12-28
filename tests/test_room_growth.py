import tempfile,unittest
from pathlib import Path
from omni import core,decor,room_growth,life_expansion,companion,cloud_state,village

class RoomGrowthTests(unittest.TestCase):
    def test_custom_room_sync_no_reward(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=core.Store(Path(tmp)/"a");b=core.Store(Path(tmp)/"b")
            try:
                day="2026-12-28";a.sync(day);decor.set_gender(a,"female");companion.rename(a,"구름")
                decor.toggle(a,"books",800);decor.toggle(a,"plant",800)
                decor.toggle(a,"globe",800)
                self.assertEqual(room_growth.plan(decor.load(a),800),{"books":(187,146),"plant":(187,190),"globe":(187,231)})
                decor.toggle(a,"globe",800)
                old=cloud_state.snapshot(a);stats=a.stats()
                self.assertEqual(room_growth.plan(decor.load(a),800),{"books":(187,146),"plant":(187,190)})
                self.assertEqual(room_growth.move(a,"books",201,284,800),(201,284))
                with self.assertRaises(ValueError):room_growth.move(a,"books",187,190,800)
                with self.assertRaises(ValueError):room_growth.move(a,"books",600,400,800)
                room_growth.set_outfit(a,"indigo",120)
                self.assertEqual(room_growth.outfit(decor.load(a),10),"rank")
                self.assertEqual(room_growth.outfit(decor.load(a),120),"indigo")
                self.assertEqual(room_growth.tier(119)[1],0);self.assertEqual(room_growth.tier(800)[1],6)
                h=life_expansion.put_honor(a,day,"나의 업적","기타","","",day)
                with self.assertRaises(ValueError):room_growth.set_exhibit(a,0,h["id"],0)
                room_growth.set_exhibit(a,0,h["id"],120)
                self.assertEqual(room_growth.exhibits(a,120)[0][1]["title"],"나의 업적")
                with self.assertRaises(ValueError):room_growth.set_exhibit(a,1,h["id"],120)
                state=cloud_state.snapshot(a);cloud_state.restore(b,state)
                self.assertEqual(room_growth.load(a),room_growth.load(b))
                self.assertEqual(companion.load(b)["name"],"구름")
                self.assertEqual(a.stats(),stats)
                with self.assertRaises(ValueError):cloud_state.restore(b,old)
                self.assertEqual(cloud_state.snapshot(b),state)
                life_expansion.delete(b,"honors",h["id"])
                self.assertIsNone(room_growth.exhibits(b,120)[0][1])
                decor.toggle(b,"tomes",800)
                self.assertIn("tomes",room_growth.plan(decor.load(b),800))
                self.assertEqual(room_growth.load(b)["outfit"],"indigo")
            finally:a.close();b.close()
    def test_art(self):
        for gender in ("male","female"):
            for face in ("left","right","up","down"):
                self.assertNotEqual(village.sprite(gender,1,face,0).tobytes(),village.sprite(gender,1,face,0,"indigo").tobytes())
        for n in (0,2,4,6):
            self.assertEqual(room_growth.gallery_art(n,"밤").size,(320,184))
