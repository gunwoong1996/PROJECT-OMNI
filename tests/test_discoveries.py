import copy
import json
import tempfile
import unittest
from datetime import date,timedelta
from pathlib import Path
from omni import discoveries, core, decor, companion, cloud_state, village

class DiscoveryTests(unittest.TestCase):
    def test_rotation_paths_art(self):
        start=date(2026,12,28)
        schedule=[discoveries.today((start+timedelta(days=i)).isoformat()) for i in range(64)]
        self.assertEqual(len({x[0].key for x in schedule[:8]}),8)
        self.assertEqual(len({x[1] for x in schedule}),8)
        for item,node,clue in schedule:
            self.assertNotIn(node,village.DOORS)
            self.assertTrue(village.path("home",node)[1]);self.assertTrue(clue)
            self.assertEqual(discoveries.sprite(item.key).size,(32,32))
            self.assertNotEqual(discoveries.sprite(item.key).tobytes(),discoveries.sprite(item.key,False).tobytes())
        self.assertTrue(all(a[0]!=b[0] for a,b in zip(schedule,schedule[1:])))
    def test_explicit_daily_claim_and_sync(self):
        with tempfile.TemporaryDirectory() as temp:
            a=core.Store(Path(temp)/"a");b=core.Store(Path(temp)/"b")
            try:
                day="2026-12-28";item,node,_=discoveries.today(day)
                decor.set_gender(a,"female");decor.toggle(a,"books",15);companion.rename(a,"구름")
                baseline=cloud_state.snapshot(a);stats=a.stats()
                self.assertEqual(discoveries.load(a),{"days":{}})
                self.assertEqual(cloud_state.snapshot(a),baseline)
                self.assertFalse(discoveries.claim(a,day,village.NODES["home"]))
                self.assertEqual(cloud_state.snapshot(a),baseline)
                self.assertTrue(discoveries.claim(a,day,village.NODES[node]))
                self.assertFalse(discoveries.claim(a,day,village.NODES[node]))
                alt="2026-12-29";other,spot,_=discoveries.today(alt)
                self.assertTrue(discoveries.claim(a,alt,village.NODES[spot]))
                self.assertEqual(discoveries.collection(discoveries.load(a))[item.key],[day])
                self.assertEqual(a.stats(),stats)
                companion.interact(a,day,"pet");decor.toggle(a,"plant",40)
                state=cloud_state.snapshot(a);cloud_state.restore(b,state)
                self.assertEqual(discoveries.load(a),discoveries.load(b))
                self.assertEqual(companion.load(b),{"name":"구름","days":[day]})
                self.assertEqual(decor.load(b)["gender"],"female")
                self.assertEqual(decor.load(b)["equipped"],{"upper":"books","middle":"plant"})
                with self.assertRaises(ValueError):cloud_state.restore(b,baseline)
                malformed=copy.deepcopy(state);value=json.loads(malformed["settings"][decor.KEY])
                value["exploration"]["days"][day]=other.key
                malformed["settings"][decor.KEY]=json.dumps(value)
                with self.assertRaises(ValueError):cloud_state.restore(b,malformed)
                self.assertEqual(cloud_state.snapshot(b),state)
            finally:a.close();b.close()
