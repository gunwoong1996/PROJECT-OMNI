import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
from PIL import Image
from omni import core,cloud_state,engine_bridge,engine_village,discoveries,village,decor

class NativeVillageTest(unittest.TestCase):
    def test_village_assets_and_validated_discovery(self):
        with tempfile.TemporaryDirectory() as td:
            s=core.Store(Path(td)/"db")
            other=core.Store(Path(td)/"other")
            p=engine_bridge.Preview(s)
            try:
                day="2026-12-29";s.sync(day);other.sync(day)
                decor.set_gender(s,"female")
                before=cloud_state.snapshot(s)
                proc=Mock();proc.poll.return_value=None
                with patch("omni.engine_bridge.spawn",return_value=proc) as launch:
                    p.launch(day,"밤","겨울",args=["fake"],weather_code=71,start_scene="village",start_node="central")
                self.assertEqual(launch.call_args[0][0][-1],"--village")
                meta=p.last_state["village"]
                self.assertEqual(meta["start"],"central")
                self.assertEqual(meta["nodes"],village.NODES)
                self.assertEqual(meta["weather"],"snow")
                self.assertEqual(len(meta["guides"]),5)
                with Image.open(p.folder/"village.png") as im:self.assertEqual(im.size,(623,465))
                with Image.open(p.folder/"village-sprites.png") as im:self.assertEqual(im.size,(384,224))
                self.assertEqual(cloud_state.snapshot(s),before)
                _,node,_=discoveries.today(day)
                valid={"protocol":1,"nonce":p.nonce,"day":day,"position":list(village.NODES[node])}
                for request in ({**valid,"nonce":"wrong"},{**valid,"day":"2026-12-28"},{**valid,"position":[0,0]},{**valid,"position":[True,False]},{**valid,"position":[float("nan"),0]},{**valid,"extra":1}):
                    engine_bridge.atomic_json(p.folder/"discovery.json",request)
                    self.assertEqual(p.poll(s,day,"밤","겨울",weather_code=71),(True,None))
                    self.assertEqual(cloud_state.snapshot(s),before)
                engine_bridge.atomic_json(p.folder/"discovery.json",valid)
                self.assertEqual(p.poll(s,day,"밤","겨울",weather_code=71),(True,None))
                self.assertTrue(p.last_state["village"]["discovery"]["found"])
                self.assertIn(day,discoveries.load(s)["days"])
                after=cloud_state.snapshot(s)
                self.assertEqual(after["tables"],before["tables"])
                self.assertEqual(after["settings"].get("nickname"),before["settings"].get("nickname"))
                engine_bridge.atomic_json(p.folder/"discovery.json",valid)
                p.poll(s,day,"밤","겨울",weather_code=71)
                self.assertEqual(cloud_state.snapshot(s),after)
                engine_bridge.atomic_json(p.folder/"discovery.json",valid)
                self.assertEqual(p.poll(other,day,"밤","겨울"),(False,None))
                self.assertNotIn(day,discoveries.load(other)["days"])
            finally:p.close();s.close();other.close()
