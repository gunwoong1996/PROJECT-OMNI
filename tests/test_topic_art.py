import tempfile
import unittest
from pathlib import Path
from PIL import Image
from omni import knowledge_art, collectible_art, rpg_ui, record_images, core, cloud_state

class TopicArtTests(unittest.TestCase):
    def test_examples(self):
        cases=[
            ("겨울 호수는 왜 위에서부터 얼어붙을까?","자연과학","물리학","ice_lake"),
            ("‘나’와 ‘여기’는 왜 말할 때마다 의미가 달라질까?","인문·철학","화용론과 직시 표현","deixis"),
            ("13명이 모이면 생일이 같은 달인 사람이 반드시 있다","수학·논리","수학","birthday")]
        for title,cat,sub,expected in cases:
            self.assertEqual(knowledge_art.motif(title,cat,sub),expected)
            im,_=knowledge_art.illustration(title,cat,scale=1,subcategory=sub)
            self.assertEqual(im.resize((56,26),Image.Resampling.NEAREST).tobytes(),rpg_ui.knowledge_icon(cat,title,sub).tobytes())
            self.assertIn("주제 기반",knowledge_art.art_caption(title,cat,sub))
        self.assertIn("분야 아이콘",knowledge_art.art_caption("새로운 생각","인문·철학",""))
        self.assertEqual(knowledge_art.motif("알아보기","인문·철학","화용론과 직시 표현"),"deixis")
    def test_collectibles(self):
        title="1952년 톱스 미키 맨틀 야구 카드 #311"
        cat="트레이딩 카드"
        self.assertEqual(collectible_art.specific_kind(title,cat),"baseball")
        self.assertIn("실제 제품 아님",collectible_art.art_caption(title,cat))
        self.assertNotEqual(collectible_art.illustration(title,cat).tobytes(),collectible_art.illustration("축구 카드",cat).tobytes())
    def test_custom_image_local_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);s=core.Store(p/"one.sqlite3");other=core.Store(p/"two.sqlite3")
            try:
                record={"id":1,"title":"예시"};photo=p/"sample.png"
                Image.new("RGB",(900,300),"red").save(photo)
                before=cloud_state.snapshot(s)
                record_images.import_image(s,"knowledge",record,photo)
                self.assertEqual(record_images.load(s,"knowledge",record,(320,144)).size,(320,144))
                self.assertIsNone(record_images.load(other,"knowledge",record,(320,144)))
                self.assertIsNone(record_images.load(s,"knowledge",dict(record,title="다른 제목"),(320,144)))
                self.assertEqual(cloud_state.snapshot(s),before)
                bad=p/"bad.png";bad.write_bytes(b"invalid")
                with self.assertRaises(OSError):record_images.import_image(s,"knowledge",record,bad)
                self.assertIsNotNone(record_images.load(s,"knowledge",record,(320,144)))
                record_images.remove(s,"knowledge",record)
                self.assertIsNone(record_images.load(s,"knowledge",record,(320,144)))
            finally:s.close();other.close()
