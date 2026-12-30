import hashlib
import unittest
from pathlib import Path
from PIL import Image, ImageChops
from omni import art, room_animation as motion

class RoomAnimationTests(unittest.TestCase):
    def test_assets_preserved_and_motion_localized(self):
        self.assertEqual(hashlib.sha256((art.BASE/"room_atlas.webp").read_bytes()).hexdigest(),"6d69e3281706c7afca28c288f5d80fd2261a546803e899d3950ed8461fd20e3d")
        self.assertEqual(hashlib.sha256((art.BASE/"retriever.webp").read_bytes()).hexdigest(),"2cf2fba23062f34d66dc321289623bcbb24a1afd4565d826dc6be950a7ceb716")
        with Image.open(art.BASE/"room_atlas.webp") as atlas:
            for phase in art.PHASES:
                base=art.room_panel(atlas,phase,"겨울",include_dog=False)
                original=base.tobytes()
                scene=motion.Scene(base,art.retriever(phase),phase,True)
                a,b=scene.frame(.1),scene.frame(1.2)
                self.assertEqual(a.size,base.size)
                self.assertNotEqual(a.tobytes(),b.tobytes(),phase)
                # Never touch the bed, walls or the foreground character.
                for box in ((0,255,244,512),(330,250,395,400),(650,200,768,350)):
                    self.assertEqual(a.crop(box).tobytes(),base.crop(box).tobytes(),phase)
                self.assertEqual(base.tobytes(),original)
                for code in (61,71):
                    self.assertNotEqual(scene.frame(2,code).tobytes(),scene.frame(3,code).tobytes())
                    self.assertNotEqual(scene.frame(2,code).tobytes(),scene.frame(2,None).tobytes())
    def test_cloud_motion_visible_and_clipped(self):
        self.assertLessEqual(motion.INTERVAL,84)
        with Image.open(art.BASE/"room_atlas.webp") as atlas:
            for phase in art.PHASES:
                base=art.room_panel(atlas,phase,"겨울",include_dog=False)
                scene=motion.Scene(base,None,phase,False)
                a,b=scene.frame(0),scene.frame(2)
                box=(285,76,528,129)
                diff=ImageChops.difference(a.crop(box).convert("RGB"),b.crop(box).convert("RGB"))
                changed=sum(1 for px in diff.getdata() if max(px)>15)
                self.assertGreater(changed,100,phase)
                self.assertEqual(a.crop((470,77,471,128)).tobytes(),base.crop((470,77,471,128)).tobytes(),phase)
    def test_weather_codes_and_gift_gate(self):
        self.assertEqual(motion.precipitation(71),"snow")
        self.assertEqual(motion.precipitation(61),"rain")
        self.assertIsNone(motion.precipitation(None))
        self.assertIsNone(motion.precipitation(3))
        with Image.open(art.BASE/"room_atlas.webp") as atlas:
            base=art.room_panel(atlas,"밤",include_dog=False)
            empty=motion.Scene(base,None,"밤",False).frame(.5)
            full=motion.Scene(base,None,"밤",True).frame(.5)
            self.assertNotEqual(empty.tobytes(),full.tobytes())
            self.assertEqual(empty.crop((0,0,600,512)).tobytes(),full.crop((0,0,600,512)).tobytes())

    def test_avatar_pixels_unchanged_in_weather(self):
        for filename in ("room_atlas.webp","room_female_atlas.webp"):
            with Image.open(art.BASE/filename) as atlas:
                for phase in art.PHASES:
                    base=art.room_panel(atlas,phase,"겨울",include_dog=False)
                    scene=motion.Scene(base,None,phase,False)
                    box=(351,220,385,260)
                    self.assertIsNone(scene.details.crop(box).getbbox())
                    self.assertIsNone(scene.mask.crop(box).getbbox())
                    for code in (None,3,45,61,71):
                        self.assertEqual(scene.frame(1.8,code).crop(box).tobytes(),base.crop(box).tobytes(),(filename,phase,code))
        self.assertEqual(motion.condition(45),"fog")
        self.assertEqual(motion.condition(3),"cloud")
