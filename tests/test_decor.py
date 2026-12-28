import copy
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageChops
from omni import art,character,cloud_state,core,decor,life,room_animation

class DecorTests(unittest.TestCase):
    def test_unlock_equip_cross_pc_and_legacy_protection(self):
        with tempfile.TemporaryDirectory() as temp:
            a=core.Store(Path(temp)/"a");b=core.Store(Path(temp)/"b")
            try:
                today=core.now().date().isoformat();a.sync(today)
                baseline=cloud_state.snapshot(a);original=a.stats()
                self.assertEqual(decor.load(a),{"gender":"male","equipped":{}})
                self.assertEqual(cloud_state.snapshot(a),baseline)
                self.assertEqual(decor.unlocked(14),())
                self.assertEqual(decor.unlocked(15),("books",))
                self.assertEqual(len(decor.unlocked(800)),6)
                with self.assertRaises(ValueError):decor.toggle(a,"trophy",15)
                decor.set_gender(a,"female");decor.toggle(a,"books",250);decor.toggle(a,"tomes",250);decor.toggle(a,"plant",250)
                self.assertEqual(set(decor.equipped(decor.load(a),250)),{"tomes","plant"})
                self.assertEqual(decor.equipped(decor.load(a),15),())
                self.assertEqual(set(decor.equipped(decor.load(a),250)),{"tomes","plant"})
                self.assertEqual(a.stats(),original)
                state=cloud_state.snapshot(a);cloud_state.restore(b,state)
                self.assertEqual(decor.load(a),decor.load(b));self.assertEqual(a.stats(),b.stats())
                with self.assertRaises(ValueError):cloud_state.restore(b,baseline)
                invalid=copy.deepcopy(state);invalid["settings"][decor.KEY]='{"gender":"bad","equipped":{}}'
                with self.assertRaises(ValueError):cloud_state.restore(b,invalid)
                self.assertEqual(cloud_state.snapshot(b),state)
                decor.toggle(b,"tomes",250);self.assertEqual(decor.equipped(decor.load(b),250),("plant",))
                decor.set_gender(b,"male");self.assertEqual(decor.load(b)["gender"],"male")
            finally:a.close();b.close()

    def test_female_assets_and_animated_decorations(self):
        for rank in range(4):
            male=character.portrait(rank);female=character.portrait(rank,"female")
            self.assertEqual(male.size,female.size)
            self.assertIsNotNone(ImageChops.difference(male,female).getbbox())
        for gender in ("male","female"):
            with Image.open(art.BASE/("room_female_atlas.webp" if gender=="female" else "room_atlas.webp")) as atlas:
                self.assertEqual(atlas.size,(1536,1024))
                for phase in art.PHASES:
                    base=art.room_panel(atlas,phase,include_dog=False)
                    furnished=art.room_panel(atlas,phase,include_dog=False,decorations=("books","plant","globe"))
                    self.assertEqual(furnished.size,(768,512))
                    box=ImageChops.difference(base.convert("RGB"),furnished.convert("RGB")).getbbox()
                    self.assertIsNotNone(box)
                    self.assertLess(box[2],250)
                    result=room_animation.Scene(furnished,art.retriever(phase),phase,False).frame(1)
                    self.assertEqual(result.crop((166,104,208,231)).tobytes(),furnished.crop((166,104,208,231)).tobytes())
