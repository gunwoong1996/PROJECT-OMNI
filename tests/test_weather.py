import io
import json
import unittest
from datetime import datetime, timedelta
from unittest.mock import patch
from omni import core, weather
from omni.season_art import layer, scenery

class WeatherTests(unittest.TestCase):
    def test_seasons(self):
        self.assertEqual([weather.season(m) for m in range(1,13)],
                         ["겨울","겨울","봄","봄","봄","여름","여름","여름","가을","가을","가을","겨울"])
        with self.assertRaises(ValueError):weather.season(0)

    def test_fetch_and_freshness(self):
        data={"current":{"temperature_2m":-3.2,"weather_code":73,"time":"2026-12-27T22:30"}}
        with patch("omni.weather.urlopen",return_value=io.BytesIO(json.dumps(data).encode())) as call:
            r=weather.fetch()
        self.assertIn("latitude=37.5665",call.call_args.args[0])
        self.assertIn("timezone=Asia%2FSeoul",call.call_args.args[0])
        self.assertEqual(r.observed,datetime(2026,12,27,22,30,tzinfo=core.KST))
        self.assertIn("서울 -3.2°C · 눈",r.label())
        self.assertTrue(r.fresh(r.observed+timedelta(minutes=15)))
        self.assertFalse(r.fresh(r.observed+timedelta(hours=2)))
        self.assertFalse(r.fresh(r.observed-timedelta(hours=1)))

    def test_invalid_temp(self):
        data={"current":{"temperature_2m":99,"weather_code":0,"time":"2026-12-27T22:30"}}
        with patch("omni.weather.urlopen",return_value=io.BytesIO(json.dumps(data).encode())):
            with self.assertRaises(ValueError):weather.fetch()

    def test_original_seasonal_window_layers(self):
        for phase in ("아침","낮","저녁","밤"):
            images=[layer(s,phase) for s in ("봄","여름","가을","겨울")]
            for image in images:
                self.assertEqual(image.size,(310,280))
                self.assertEqual(image.getpixel((88,170))[3],0) # muntin
                self.assertEqual(image.getpixel((125,222))[3],0) # foreground
                self.assertGreater(image.getpixel((175,230))[3],0)
            self.assertEqual(len({im.tobytes() for im in images}),4)
        self.assertNotEqual(scenery("겨울","밤").tobytes(),scenery("겨울","낮").tobytes())
