import unittest
from omni import interior,world
class InteriorTests(unittest.TestCase):
    def test_all_objects_accessible_and_collision(self):
        self.assertEqual(set(interior.FLOORS),set(world.NAV_KEYS))
        for key,floor in interior.FLOORS.items():
            with self.subTest(key=key):
                self.assertTrue(interior.inside(floor.polygon,floor.spawn))
                if key!="home":self.assertEqual(set(floor.targets),{a.page for a in world.BY_KEY[key].actions})
                for object_key,point in floor.targets.items():
                    walker=interior.Walker(key)
                    self.assertTrue(walker.go(point))
                    for _ in range(250):
                        walker.step(.035)
                        self.assertTrue(interior.inside(floor.polygon,walker.position))
                    self.assertIsNone(walker.target);self.assertEqual(walker.near,object_key)
                walker=interior.Walker(key)
                self.assertFalse(walker.go((.5,.1)))
                for direction in ((1,0),(0,-1),(-1,0),(0,1),(1,-1)):
                    for _ in range(100):
                        walker.step(.035,direction)
                        self.assertTrue(interior.inside(floor.polygon,walker.position))
                walker.cancel();p=walker.position;walker.step(.1);self.assertEqual(walker.position,p)
    def test_camera_bounds_and_inverse(self):
        for key in interior.FLOORS:
            f=interior.FLOORS[key]
            for size in ((700,400),(1280,820),(300,500)):
                for zoom in (1,1.5,1.8):
                    for p in (f.spawn,*f.polygon):
                        w,h=size;x,y,iw,ih=interior.camera(size,(623,392),zoom,p,f.extension)
                        if iw>w:self.assertTrue(w-iw-1<=x<=0)
                        else:self.assertAlmostEqual(x,(w-iw)/2)
                        total=ih*(1+f.extension)
                        if total>h:self.assertTrue(h-total-1<=y<=0)
                        else:self.assertAlmostEqual(y,(h-total)/2)
                        self.assertTrue(0<=x+p[0]*iw<=w);self.assertTrue(0<=y+p[1]*ih<=h)
    def test_cancel_and_movement_preserve_pos(self):
        w=interior.Walker("world_museum")
        w.go(w.floor.targets["collection"]);w.step(.1);self.assertTrue(w.moving)
        w.cancel();p=w.position;self.assertFalse(w.step(.1));self.assertEqual(p,w.position)
        self.assertEqual(interior.Walker("world_museum",p).position,p)
        self.assertEqual(interior.Walker("world_museum",(0,0)).position,w.floor.spawn)
