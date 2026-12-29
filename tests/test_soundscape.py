import os
import unittest
from unittest.mock import MagicMock,patch
from omni import soundscape

class SoundscapeTests(unittest.TestCase):
    def test_routes_switch_mute_and_failure(self):
        self.assertEqual(soundscape.scene("home"),("room",False))
        self.assertEqual(soundscape.scene("world_map"),("village",True))
        self.assertEqual(soundscape.scene("collection"),("explore",False))
        self.assertEqual(soundscape.scene("guide","world_map"),("village",True))
        mixer=MagicMock();channels=[MagicMock() for _ in range(5)];mixer.Channel.side_effect=lambda i:channels[i]
        engine=soundscape.Soundscape(mixer)
        engine.change("room");mixer.init.assert_not_called()
        engine.configure(True,{"music":35,"ambience":25,"effects":40});engine.change("room")
        self.assertEqual(engine.current,"room");channels[1].play.assert_called_once()
        engine.change("room");channels[1].play.assert_called_once()
        engine.change("village",True);channels[1].fadeout.assert_called_once();channels[2].play.assert_called_once()
        engine.effect("step");engine.effect("step");channels[3].play.assert_called_once()
        engine.configure(False,{});self.assertIsNone(engine.current)
        self.assertTrue(all(ch.stop.called for ch in channels));engine.close();mixer.quit.assert_called_once()
        bad=MagicMock();bad.init.side_effect=RuntimeError("no audio")
        silent=soundscape.Soundscape(bad);silent.configure(True,{});silent.change("room")
        self.assertTrue(silent.failed);self.assertIsNone(silent.current)
    def test_packaged_audio_decodes_with_dummy_device(self):
        for name in soundscape.FILES.values():
            path=soundscape.ASSETS/name
            self.assertTrue(path.is_file(),name);self.assertGreater(path.stat().st_size,4000)
            with path.open("rb") as f:self.assertEqual(f.read(4),b"OggS")
        try:from pygame import mixer
        except ImportError:self.skipTest("pygame not installed in local environment")
        with patch.dict(os.environ,{"SDL_AUDIODRIVER":"dummy"}):
            mixer.quit();engine=soundscape.Soundscape(mixer)
            try:
                engine.configure(True,soundscape.DEFAULTS)
                for key in soundscape.FILES:self.assertGreater(engine._sound(key).get_length(),.1,key)
                for track in ("room","village","explore"):engine.change(track,track=="village")
                for key in ("step","click","transition","reward"):engine.effect(key)
                self.assertFalse(engine.failed)
                self.assertEqual(engine.current,"explore")
            finally:engine.close()
