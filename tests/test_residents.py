import unittest
from omni import residents,village,adventure

class ResidentsTests(unittest.TestCase):
    def test_routines_and_patrols(self):
        self.assertEqual(set(residents.ROUTES),set(adventure.FIELD_GUIDES))
        for key in residents.ROUTES:
            self.assertGreater(len(set(residents.ROUTES[key])),1)
            for phase in residents.PHASES:
                patrol=residents.Patrol(key,phase)
                a,b=patrol.nodes
                self.assertIn(b,village.NEIGHBORS[a])
                seen=set()
                for i in range(500):
                    patrol.step(.1);seen.add(patrol.walker.node)
                self.assertEqual(seen,{a,b})
                self.assertNotEqual(residents.dialogue(key,phase,"2026-12-28"),residents.dialogue(key,phase,"2026-12-29"))
                self.assertEqual(residents.dialogue(key,phase,"2026-12-28")[-2:],adventure.GUIDES[key].lines)
            self.assertEqual(len(set(residents.routine(key,p) for p in residents.PHASES)),4)
    def test_art(self):
        for key in residents.ROUTES:
            for facing in ("left","right","up","down"):
                self.assertEqual(residents.sprite(key,facing,1).size,(24,32))
