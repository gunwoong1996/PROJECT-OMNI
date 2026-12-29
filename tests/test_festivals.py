import tempfile,unittest
from datetime import datetime,timedelta
from pathlib import Path
from omni import festivals,weather,core,decor,cloud_state,room_growth,companion,village_seasons,world

class FestivalTests(unittest.TestCase):
    def test_calendar_boundaries(self):
        self.assertEqual(festivals.periods("2026-12-31"),{"winter":"winter:2026","newyear":"newyear:2027"})
        self.assertEqual(festivals.periods("2027-01-02"),{"winter":"winter:2026","newyear":"newyear:2027"})
        self.assertEqual(festivals.periods("2027-01-03"),{"winter":"winter:2026"})
        self.assertIn("christmas",festivals.periods("2026-12-24"))
        self.assertNotIn("christmas",festivals.periods("2026-12-27"))
        self.assertEqual(festivals.periods("2027-03-01"),{"spring":"spring:2027"})
        self.assertEqual(festivals.periods("2027-06-01"),{"summer":"summer:2027"})
        self.assertEqual(festivals.periods("2027-09-01"),{"autumn":"autumn:2027"})
        self.assertIn("birthday",festivals.periods("2027-02-28","02-29"))
        self.assertNotIn("birthday",festivals.periods("2028-02-28","02-29"))
        self.assertIn("birthday",festivals.periods("2028-02-29","02-29"))
        self.assertNotIn("birthday",festivals.periods("2028-02-29"))
        for x in ("2-01","02-30","13-01","1998-02-07"):
            with self.assertRaises(ValueError):festivals.birthday(x)

    def test_sync_and_idempotence(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=core.Store(Path(tmp)/"a");b=core.Store(Path(tmp)/"b")
            try:
                a.sync("2026-12-24");decor.set_gender(a,"female");companion.rename(a,"구름");room_growth.set_outfit(a,"forest",0)
                old=cloud_state.snapshot(a);stats=a.stats()
                self.assertTrue(festivals.claim(a,"2026-12-24","winter"))
                self.assertFalse(festivals.claim(a,"2027-02-01","winter"))
                self.assertTrue(festivals.claim(a,"2026-12-24","christmas"))
                self.assertFalse(festivals.claim(a,"2026-12-26","christmas"))
                self.assertFalse(festivals.claim(a,"2026-12-29","newyear"))
                festivals.set_birthday(a,"12-24")
                self.assertTrue(festivals.claim(a,"2026-12-24","birthday"))
                festivals.set_birthday(a,"12-29")
                self.assertFalse(festivals.claim(a,"2026-12-29","birthday"))
                festivals.set_birthday(a,"")
                self.assertEqual(festivals.collected(festivals.load(a),"birthday"),["2026-12-24"])
                self.assertEqual(a.stats(),stats)
                save=cloud_state.snapshot(a);cloud_state.restore(b,save)
                self.assertEqual(festivals.load(a),festivals.load(b));self.assertEqual(decor.load(a),decor.load(b))
                with self.assertRaises(ValueError):cloud_state.restore(b,old)
                self.assertEqual(cloud_state.snapshot(b),save)
            finally:a.close();b.close()

    def test_full_birth_date_preserves_legacy_and_sync(self):
        for invalid in ("2027-01-01","2001-02-29","02-07","1998-2-7"):
            with self.assertRaises(ValueError):festivals.birth_date(invalid,"2026-12-29")
        self.assertEqual(festivals.age("1998-02-07","2026-02-06"),27)
        self.assertEqual(festivals.age("1998-02-07","2026-02-07"),28)
        self.assertEqual(festivals.age("2000-02-29","2027-02-28"),26)
        self.assertEqual(festivals.age("2000-02-29","2027-03-01"),27)
        with tempfile.TemporaryDirectory() as tmp:
            a=core.Store(Path(tmp)/"a");b=core.Store(Path(tmp)/"b")
            try:
                a.sync("2026-12-29");festivals.set_birthday(a,"12-29")
                self.assertTrue(festivals.claim(a,"2026-12-29","birthday"))
                old=cloud_state.snapshot(a)
                festivals.set_birth_date(a,"2000-12-29","2026-12-29")
                self.assertEqual(festivals.identity(festivals.load(a),"2026-12-29"),"2000년 12월 29일생 · 만 26세")
                festivals.set_birthday(a,"12-29");self.assertEqual(festivals.load(a)["birth_date"],"2000-12-29")
                self.assertFalse(festivals.claim(a,"2026-12-29","birthday"))
                a.set("sound_enabled","1");a.set("sound_music","23")
                save=cloud_state.snapshot(a);cloud_state.restore(b,save)
                self.assertEqual(festivals.load(a),festivals.load(b))
                self.assertNotIn("sound_enabled",save["settings"]);self.assertNotIn("sound_music",save["settings"])
                with self.assertRaises(ValueError):cloud_state.restore(b,old)
                self.assertEqual(cloud_state.snapshot(b),save)
                festivals.set_birth_date(b,"","2026-12-29")
                self.assertEqual(festivals.load(b)["birth_date"],"")
                self.assertEqual(festivals.load(b)["birthday"],"")
                self.assertEqual(festivals.collected(festivals.load(b),"birthday"),["2026-12-29"])
                with self.assertRaises(ValueError):cloud_state.restore(b,old)
            finally:a.close();b.close()

    def test_season_and_weather_art(self):
        base=world.artwork("world_map","낮");before=base.tobytes()
        variants=[village_seasons.landscape(s,"낮","clear","") for s in ("봄","여름","가을","겨울")]
        self.assertEqual(len({im.tobytes() for im in variants}),4)
        self.assertTrue(all(im.size==base.size for im in variants))
        self.assertEqual(base.tobytes(),before)
        winter=variants[-1]
        self.assertNotEqual(winter.tobytes(),village_seasons.landscape("겨울","낮","clear","christmas").tobytes())
        self.assertNotEqual(winter.tobytes(),village_seasons.landscape("겨울","낮","rain","").tobytes())
        for kind in ("rain","snow","fog"):
            a=village_seasons.particles(kind,0);b=village_seasons.particles(kind,1)
            self.assertNotEqual(a,b);self.assertEqual(len(a),len(b));self.assertLessEqual(len(a),36)
        stamp=datetime(2026,12,29,12,tzinfo=core.KST)
        self.assertEqual(festivals.weather_kind(weather.Weather(1,71,stamp),stamp),"snow")
        self.assertEqual(festivals.weather_kind(weather.Weather(1,71,stamp),stamp+timedelta(hours=2)),"unknown")
        self.assertEqual(festivals.weather_kind(None,stamp),"unknown")
