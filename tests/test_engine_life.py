import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from omni import core,engine_life,engine_bridge,engine_journal,life,life_story,life_expansion,festivals,cloud_state,decor,character

class LifeFormsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.dir=Path(self.tmp.name)
        self.s=core.Store(self.dir/"db");self.day="2026-12-30";self.s.sync(self.day);self.serial=0
    def tearDown(self):
        self.s.close();self.tmp.cleanup()
    def send(self,section,op="create",key="",values=None,**kwargs):
        f=engine_life.form(self.s,self.day,section,key)
        self.serial+=1
        q=dict(protocol=1,nonce="test",section=section,day=self.day,serial=self.serial,operation=op,key=key,revision=f["revision"] if f else "",values={} if op=="delete" else {**(f["values"] if f else {}),**(values or {})})
        q.update(kwargs);engine_bridge.atomic_json(self.dir/"journal_life.json",q)
        return engine_life.consume(self.dir,self.s,self.day,"test")
    def query(self,section):
        engine_bridge.atomic_json(self.dir/"journal_query.json",dict(protocol=1,nonce="test",section=section,search="",page=0,selected="",serial=1))
        self.assertTrue(engine_journal.serve_query(self.dir,self.s,self.day,"test"))
        return json.loads((self.dir/"journal_result.json").read_text(encoding="utf-8"))
    def test_notes_rewards_stale_replay_delete(self):
        self.assertIsNotNone(self.query("notes")["new_form"])
        self.assertFalse(self.send("notes",values={"body":" "})["ok"])
        r=self.send("notes",values={"body":"원래 생각"});self.assertTrue(r["ok"]);self.assertEqual(r["xp"],5)
        self.assertIsNone(self.send("notes",values={"body":"중복"},serial=self.serial))
        key=self.query("notes")["detail"]["key"]
        self.assertFalse(self.send("notes","edit",key,{"body":"변경"},revision="bad")["ok"])
        self.assertTrue(self.send("notes","edit",key,{"body":"변경"})["ok"])
        self.assertEqual(self.query("notes")["detail"]["body"],"변경")
        self.assertTrue(self.send("notes","delete",key)["ok"])
        self.assertEqual(self.s.stats(),(0,0,0,1,5))
    def test_story_skill_honor_original_apis(self):
        self.assertTrue(self.send("honor",values={"title":"완주","evidence":"https://example.com/proof"})["ok"])
        self.assertFalse(self.send("honor",values={"title":"미래","day":"2027-01-01"})["ok"])
        self.assertFalse(self.send("honor",values={"title":"잘못된 링크","evidence":"file:///test"})["ok"])
        self.assertTrue(self.send("timeline",values={"title":"기억"})["ok"])
        rows=engine_journal.records(self.s,self.day,"timeline")
        honor=next(r for r in rows if r["key"].startswith("honor:"))
        self.assertIsNone(engine_life.form(self.s,self.day,"timeline",honor["key"]))
        self.assertFalse(self.send("timeline","delete",honor["key"])["ok"])
        event=next(r for r in rows if r["key"].startswith("event:"))
        self.assertTrue(self.send("timeline","edit",event["key"],{"title":"기억 수정"})["ok"])
        self.assertTrue(self.send("philosophy",values={"title":"배움","body":"처음"})["ok"])
        key=self.query("philosophy")["detail"]["key"]
        self.assertTrue(self.send("philosophy","edit",key,{"body":"변화"})["ok"])
        self.assertEqual(life_story.load(self.s)["philosophies"][0]["history"][0]["body"],"처음")
        self.assertTrue(self.send("journey",values={"title":"목표","progress":"100"})["ok"])
        self.assertEqual(life_story.load(self.s)["goals"][0]["completed"],self.day)
        self.assertTrue(self.send("skills",values={"name":"Python","keyword":"python"})["ok"])
        life.put_activity(self.s,self.day,"공부","Python",60,0,"",self.day)
        self.assertIn("60 / 600",self.query("skills")["detail"]["body"])
        for section in ("honor","timeline","philosophy","journey","skills"):
            rows=engine_journal.records(self.s,self.day,section)
            key=next(r["key"] for r in rows if engine_life.form(self.s,self.day,section,r["key"]))
            self.assertTrue(self.send(section,"delete",key)["ok"])
    def test_profile_birth_and_sync_preserve_existing(self):
        decor.set_gender(self.s,"female");festivals.set_birthday(self.s,"02-07")
        life.put_activity(self.s,self.day,"운동","러닝",60,10,"",self.day)
        before=self.s.stats();old=character.calculate(self.s,self.day)
        self.assertEqual(self.query("profile")["cards"][1]["status"],"2월 7일생 · 출생연도 미설정")
        self.assertFalse(self.send("profile","edit","name",{"nickname":""})["ok"])
        self.assertTrue(self.send("profile","edit","name",{"nickname":"웅이"})["ok"])
        self.assertTrue(self.send("profile","edit","birthday",{"birth":"1998-02-07"})["ok"])
        self.assertFalse(self.send("profile","edit","birthday",{"birth":"2030-01-01"})["ok"])
        self.assertTrue(self.send("profile","edit","bio",{"intro":"안녕하세요"})["ok"])
        self.assertFalse(self.send("profile","delete","bio")["ok"])
        self.assertFalse(self.send("profile","edit","bio",{"intro":"날짜 오류"},day="2026-12-29")["ok"])
        self.assertIsNone(self.send("profile","edit","name",{"nickname":"차단"},nonce="no"))
        self.assertEqual(self.s.get("nickname"),"웅이")
        self.assertEqual(self.s.stats(),before);self.assertEqual(character.calculate(self.s,self.day),old)
        other=core.Store(self.dir/"other")
        try:
            cloud_state.restore(other,cloud_state.snapshot(self.s))
            self.assertEqual(life.load(other),life.load(self.s))
            self.assertEqual(festivals.load(other),festivals.load(self.s))
            self.assertEqual(decor.load(other)["gender"],"female")
        finally:other.close()

    def test_transient_read_lock_does_not_drop_request(self):
        file=self.dir/"journal_life.json"
        q=dict(protocol=1,nonce="test",section="notes",day=self.day,serial=1,operation="create",key="",revision="",values={"body":"유실 방지"})
        engine_bridge.atomic_json(file,q)
        with patch.object(Path,"read_text",side_effect=PermissionError("temporary lock")):
            self.assertIsNone(engine_life.consume(self.dir,self.s,self.day,"test"))
        self.assertTrue(file.is_file())
        self.assertTrue(engine_life.consume(self.dir,self.s,self.day,"test")["ok"])
        self.assertFalse(file.exists())
        self.assertEqual(self.s.stats()[4],5)
