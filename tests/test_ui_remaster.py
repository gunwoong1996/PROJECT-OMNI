import unittest
from PIL import Image, ImageChops
from omni import ui_theme, art
from unittest.mock import patch

class RemasterTests(unittest.TestCase):
    def test_outline_icons_and_round_button(self):
        for name in ("home","growth","learn","library","map","gift","review","collection","notes","settings"):
            im=ui_theme.line_icon(name,"#D4B483")
            self.assertEqual(im.size,(18,18))
            self.assertEqual(im.getpixel((0,0))[3],0)
            self.assertGreater(im.getchannel("A").getextrema()[1],100)
        im=ui_theme.rounded_image("#D4B483")
        self.assertEqual(im.getpixel((0,0))[3],0)
        self.assertEqual(im.getpixel((16,16)),(212,180,131,255))
    def test_retriever_overlay_preserves_original(self):
        with Image.open(art.BASE/"room_atlas.webp") as atlas:
            for phase in art.PHASES:
                dog=art.retriever(phase)
                self.assertIsNotNone(dog)
                self.assertEqual(dog.mode,"RGBA")
                self.assertEqual(dog.getchannel("A").getextrema()[0],0)
                self.assertGreaterEqual(dog.getchannel("A").getextrema()[1],250)
                for season in ("여름","겨울"):
                    with patch("omni.art.retriever",return_value=None):
                        original=art.room_panel(atlas,phase,season)
                    rendered=art.room_panel(atlas,phase,season)
                    diff=ImageChops.difference(rendered.convert("RGB"),original.convert("RGB")).getbbox()
                    self.assertIsNotNone(diff)
                    x,y=art.DOG_POSITION
                    self.assertGreaterEqual(diff[0],x)
                    self.assertGreaterEqual(diff[1],y)
                    self.assertLessEqual(diff[2],x+dog.width)
                    self.assertLessEqual(diff[3],y+dog.height)
        self.assertNotEqual(art.retriever("낮").tobytes(),art.retriever("밤").tobytes())
