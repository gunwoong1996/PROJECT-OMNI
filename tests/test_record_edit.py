import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from omni import core
from PIL import Image
from omni.art import BASE, PHASES

class RecordEditTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"omni.sqlite3"
        self.s=core.Store(self.path)
        self.day="2026-12-20"
        self.s.sync(self.day)
    def tearDown(self):
        self.s.close()
        self.tmp.cleanup()
    def test_edit_delete_and_reopen_keep_rewards(self):
        items=[dict(title=f"지식 {i}",category=c,subcategory="학문",body=f"내용 {i}",source="출처") for i,c in enumerate(core.CATEGORIES[:3])]
        gift=dict(title="게임보이",category="게임기",body="역사",source="제조사")
        self.s.save(self.day,items,gift)
        key=self.s.rows("SELECT id FROM knowledge")[0][0]
        self.s.learn(key,self.day)
        self.s.claim(self.day)
        self.s.note("처음 메모")
        note=self.s.rows("SELECT id FROM notes")[0][0]
        self.s.prepare_review("2026-12-27")
        self.s.answer_review("2026-12-27","remembered","2026-12-27")
        self.s.save_sources(key,[],"완료")
        self.assertTrue(self.s.edit_record("knowledge",key,"새 제목","새 설명","나의 생각"))
        self.assertIsNone(self.s.source_record(key))
        self.assertTrue(self.s.edit_record("gift",self.day,"새 물건","새 역사","나의 감상"))
        self.assertTrue(self.s.edit_note(note,"수정된 메모"))
        self.assertEqual(self.s.stats(),(1,1,1,1,30))
        self.s.close();self.s=core.Store(self.path)
        self.assertEqual(self.s.rows("SELECT personal FROM knowledge WHERE id=?",(key,))[0][0],"나의 생각")
        self.assertEqual(self.s.rows("SELECT personal FROM gifts")[0][0],"나의 감상")
        self.assertEqual(self.s.rows("SELECT body FROM notes")[0][0],"수정된 메모")
        for kind,id_ in (("knowledge",key),("gift",self.day),("note",note)):
            self.assertTrue(self.s.delete_record(kind,id_))
            self.assertFalse(self.s.delete_record(kind,id_))
        self.assertEqual(self.s.stats(),(0,0,0,1,30))
        self.assertEqual(self.s.daily_count(self.day),3)
        self.assertEqual(self.s.rows("SELECT claimed FROM gifts")[0][0],1)
        self.assertFalse(self.s.review_rows())
        self.s.prepare_review("2027-02-01")
        self.assertFalse(self.s.review_rows())
        self.s.close();self.s=core.Store(self.path)
        self.assertEqual(self.s.stats(),(0,0,0,1,30))
    def test_validation_and_order(self):
        self.s.note("원본")
        with self.assertRaises(ValueError):self.s.edit_note(1," ")
        self.assertFalse(self.s.delete_record("note",999))
        self.s.set("nav_order",json.dumps(["library","library","unknown",None,"home"]))
        self.assertEqual(self.s.nav_order(["home","library","notes"]),["library","home","notes"])
        self.s.save_nav_order(["notes","home","library"])
        self.s.close();self.s=core.Store(self.path)
        self.assertEqual(self.s.nav_order(["home","library","notes"]),["notes","home","library"])
    def test_old_schema_migration(self):
        self.s.close()
        db=sqlite3.connect(self.path)
        for table in ("knowledge","notes","gifts"):
            db.execute(f"ALTER TABLE {table} DROP COLUMN deleted")
            if table!="notes":db.execute(f"ALTER TABLE {table} DROP COLUMN personal")
        db.execute("INSERT INTO notes(created,body) VALUES('2026-12-20','기존 메모')")
        db.commit();db.close()
        self.s=core.Store(self.path)
        self.assertEqual(self.s.rows("SELECT body,deleted FROM notes")[0][:],("기존 메모",0))
        self.assertEqual(self.s.stats(),(0,0,1,1,5))
    def test_room_atlas_four_phases(self):
        with Image.open(BASE/"room_atlas.webp") as atlas:
            self.assertEqual(atlas.size,(1536,1024))
            pixels=[]
            for x,y in PHASES.values():
                pixels.append(atlas.crop((x*768,y*512,(x+1)*768,(y+1)*512)).tobytes())
            self.assertEqual(len(set(pixels)),4)
