"""Optional local mixer. No network, no account credentials, no gameplay writes."""
from pathlib import Path
import sys
import time

ASSETS=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent.parent))/"assets"/"audio"
DEFAULTS={"music":35,"ambience":25,"effects":40}
FILES={k:k+".ogg" for k in ("room","village","explore","ambience","step","click","transition","reward")}

def volume(value,default):
    try:return min(100,max(0,int(value)))
    except (TypeError,ValueError):return default

def preferences(store):
    return (store.get("sound_enabled","0")=="1",{k:volume(store.get("sound_"+k,str(v)),v) for k,v in DEFAULTS.items()})

def scene(page,origin=None):
    from . import world
    if page in ("settings","feature_atlas"):return "room",False
    if page=="guide":page=origin or "home"
    if page in ("world_map","festivals","adventure","discoveries","footprints"):return "village",page=="world_map"
    if world.destination(page) in ("world_library","world_observatory","world_museum","world_archive"):return "explore",False
    if world.destination(page)=="world_training":return "village",False
    return "room",False

class Soundscape:
    def __init__(self,mixer=None,assets=ASSETS):
        self.mixer=mixer;self.assets=Path(assets);self.ready=False;self.failed=False
        self.enabled=False;self.levels=DEFAULTS.copy();self.sounds={};self.current=None;self.outdoor=False;self.slot=0;self.last={}
    def _init(self):
        if self.ready:return True
        if self.failed:return False
        try:
            if self.mixer is None:
                from pygame import mixer
                self.mixer=mixer
            self.mixer.init(frequency=44100,size=-16,channels=2,buffer=1024)
            self.mixer.set_num_channels(5);self.mixer.set_reserved(5)
            self.ready=True
            return True
        except Exception:
            self.failed=True;return False
    def _sound(self,key):
        if key not in self.sounds:self.sounds[key]=self.mixer.Sound(str(self.assets/FILES[key]))
        return self.sounds[key]
    def _channel(self,index):return self.mixer.Channel(index)
    def _stop(self):
        if self.ready:
            try:
                for i in range(5):self._channel(i).stop()
            except Exception:pass
        self.current=None;self.outdoor=False
    def configure(self,enabled,levels):
        self.enabled=bool(enabled);self.levels={k:volume(levels.get(k),v) for k,v in DEFAULTS.items()}
        if not self.enabled:self._stop();return
        if not self._init():return
        try:
            for i in (0,1):self._channel(i).set_volume(self.levels["music"]/100)
            self._channel(2).set_volume(self.levels["ambience"]/100)
            for i in (3,4):self._channel(i).set_volume(self.levels["effects"]/100)
        except Exception:self.failed=True;self._stop()
    def change(self,track,outdoor=False):
        if not self.enabled or not self._init() or self.failed:return
        try:
            if track!=self.current:
                if self.current is not None:self._channel(self.slot).fadeout(450)
                self.slot=1-self.slot
                ch=self._channel(self.slot);ch.stop();ch.set_volume(self.levels["music"]/100)
                ch.play(self._sound(track),loops=-1,fade_ms=450);self.current=track
            if outdoor!=self.outdoor:
                ch=self._channel(2)
                if outdoor:
                    ch.set_volume(self.levels["ambience"]/100);ch.play(self._sound("ambience"),loops=-1,fade_ms=450)
                else:ch.fadeout(450)
                self.outdoor=outdoor
        except Exception:self.failed=True;self._stop()
    def effect(self,key):
        if not self.enabled or not self.ready or self.failed or not self.levels["effects"]:return
        now=time.monotonic();gap=.34 if key=="step" else .12
        if now-self.last.get(key,-100)<gap:return
        try:
            self.last[key]=now;ch=self._channel(3 if key=="step" else 4)
            ch.set_volume(self.levels["effects"]/100);ch.play(self._sound(key))
        except Exception:self.failed=True;self._stop()
    def close(self):
        self._stop()
        if self.ready:
            try:self.mixer.quit()
            except Exception:pass
            self.ready=False;self.sounds.clear()
