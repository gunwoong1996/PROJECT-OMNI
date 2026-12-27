import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.parse import urlsplit,parse_qs
from omni import core,ai,provider,chatgpt,knowledge_art,collectible_art
from app import Omni

def sample(spec):
    fields=spec[1]["properties"];data={}
    if "knowledge" in fields:data["knowledge"]=[dict(title=f"지식 {j}",category=c,subcategory="분야",body="설명",source="참고") for j,c in enumerate(spec[2])]
    if "gift" in fields:data["gift"]=dict(title="선물",category=spec[3],body="설명",source="참고")
    for key in ("mission","idea"):
        if key in fields:data[key]=dict(title="오늘의 "+key,body="목표의 이유",action="작은 실행 단계")
    return data

class GrowthTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.store=core.Store(Path(self.tmp.name)/"db.sqlite");self.day="2026-12-27";self.store.sync(self.day)
    def tearDown(self):
        self.store.close();self.tmp.cleanup()
    def test_single_request_all_five_items(self):
        spec=ai.prepare(3,True,((),()),self.day,core.GROWTH_KINDS,{})
        self.assertIn("mission",spec[1]["properties"]);self.assertIn("idea",spec[1]["properties"])
        result=provider.run(spec,3,True,{"scopes":[chatgpt.DIRECT]},True,False,"auto","local",False,plan_generate=lambda *args:sample(spec))
        self.assertEqual(len(result.content[0]),3);self.assertEqual(set(result.content[2]),{"mission","idea"})
        self.store.save(self.day,*result.content[:2],growth=result.content[2])
        self.assertEqual(self.store.growth_missing(self.day),())
    def test_existing_data_only_requested_missing_growth_and_midnight(self):
        spec=ai.prepare(3,True,((),()),self.day);raw=sample(spec)
        self.store.save(self.day,raw["knowledge"],raw["gift"])
        fake=SimpleNamespace(store=self.store)
        prepared,count,gift=Omni.spec(fake,"daily",self.day)
        self.assertEqual((count,gift),(0,False))
        self.assertEqual(set(prepared[1]["properties"]),{"mission","idea"})
        data=sample(prepared);validated=ai.validate_response(data,0,False,prepared[2],prepared[3],core.GROWTH_KINDS)
        Omni.save_generation(fake,self.day,"daily",validated)
        self.assertIsNone(Omni.spec(fake,"daily",self.day))
        self.store.sync("2026-12-28")
        self.assertEqual(Omni.spec(fake,"daily","2026-12-28")[1:],(3,True))
        self.assertEqual(self.store.daily_count(self.day),3)
    def test_idempotent_progress(self):
        spec=ai.prepare(0,False,((),()),self.day,core.GROWTH_KINDS)
        self.store.save(self.day,growth=sample(spec))
        self.assertTrue(self.store.advance_growth(self.day,"mission",0));self.assertFalse(self.store.advance_growth(self.day,"mission",0))
        self.assertTrue(self.store.advance_growth(self.day,"idea",0));self.assertEqual(self.store.stats()[-1],10)
        self.assertTrue(self.store.advance_growth(self.day,"idea",1));self.assertFalse(self.store.advance_growth(self.day,"idea",1))
        self.assertEqual(self.store.stats()[-1],20);self.assertEqual(self.store.growth_stats(),(1,1))
    def test_duplicate_growth_rolls_back(self):
        spec=ai.prepare(0,False,((),()),self.day,core.GROWTH_KINDS)
        self.store.save(self.day,growth=sample(spec))
        with self.assertRaises(Exception):self.store.save(self.day,growth=sample(spec))
        self.assertEqual(len(self.store.rows("SELECT * FROM growth")),2)
    def test_media_art_and_links(self):
        a=knowledge_art.illustration("펭귄의 발","자연과학")
        b=knowledge_art.illustration("체스판","수학·논리")
        self.assertNotEqual(a[0].tobytes(),b[0].tobytes())
        self.assertEqual(a[0].size,(320,144))
        self.assertEqual(a[0].tobytes(),knowledge_art.illustration("펭귄의 발","자연과학")[0].tobytes())
        video,visual=map(urlsplit,knowledge_art.links("펭귄의 발"))
        self.assertEqual(video.netloc,"www.youtube.com");self.assertIn("펭귄의 발",parse_qs(video.query)["search_query"][0])
        self.assertEqual(visual.netloc,"commons.wikimedia.org")

    def test_collectible_gallery_sprites(self):
        for category in core.GIFT_CATEGORIES:
            image=collectible_art.illustration("실존 소장품",category)
            self.assertEqual(image.size,(224,144))
        a=collectible_art.illustration("물품","게임기").tobytes()
        b=collectible_art.illustration("물품","시계").tobytes()
        self.assertNotEqual(a,b)
