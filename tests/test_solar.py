from datetime import date,datetime,timedelta,timezone
import unittest
from omni import solar

class SolarTests(unittest.TestCase):
    def test_season_and_daily_difference(self):
        a,b=solar.times(date(2026,6,21));c,d=solar.times(date(2026,12,28))
        self.assertTrue(5<=a.hour<6)
        self.assertTrue(19<=b.hour<20)
        self.assertTrue(7<=c.hour<8)
        self.assertTrue(17<=d.hour<18)
        self.assertGreater((b-a)-(d-c),timedelta(hours=5))
        self.assertNotEqual(solar.times(date(2026,3,20)),solar.times(date(2026,3,21)))
    def test_exact_transitions_and_utc(self):
        a,b=solar.times(date(2026,12,28))
        for stamp,phase in ((a-timedelta(seconds=1),"밤"),(a,"아침"),(a+timedelta(hours=2),"낮"),
                            (b-timedelta(hours=1),"저녁"),(b-timedelta(seconds=1),"저녁"),(b,"밤")):
            self.assertEqual(solar.phase(stamp),phase)
            self.assertEqual(solar.phase(stamp.astimezone(timezone.utc)),phase)
        self.assertEqual(solar.phase(datetime(2026,12,28,18,tzinfo=solar.KST)),"밤")
        self.assertNotEqual(solar.phase(datetime(2026,6,21,18,tzinfo=solar.KST)),"밤")
    def test_leap_and_all_months(self):
        for year in (2024,2026):
            d=date(year,1,1)
            while d.year==year:
                a,b=solar.times(d)
                self.assertEqual(a.date(),d);self.assertEqual(b.date(),d)
                self.assertTrue(timedelta(hours=9)<b-a<timedelta(hours=16))
                d+=timedelta(days=1)

    def test_continuous_illumination(self):
        a,b=solar.times(date(2026,12,30))
        offsets=(-60,-30,-15,0,15,30,60)
        morning=[solar.illumination(a+timedelta(minutes=n)) for n in offsets]
        evening=[solar.illumination(b+timedelta(minutes=n)) for n in offsets]
        self.assertEqual(morning,sorted(morning))
        self.assertEqual(evening,sorted(evening,reverse=True))
        self.assertEqual((morning[0],morning[-1],evening[-1]),(0.,1.,0.))
        self.assertAlmostEqual(solar.illumination(a),.5)
