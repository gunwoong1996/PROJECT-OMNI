import json,tempfile,unittest
from pathlib import Path
from omni import core,engine_extra,engine_journal,engine_system,cloud_state,knowledge_links,companion,festivals

class NativeWorld(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.s=core.Store(self.root/"local.sqlite3");self.day="2026-12-30";self.s.sync(self.day);self.nonce="test-session"
        for cat in ("자연과학","역사·지리"):
            self.s.save(self.day,[dict(title=cat+" 예제",category=cat,subcategory="연구",body="설명",source="예시")],daily=False)
        for i in (1,2):self.s.learn(i,self.day)
    def tearDown(self):self.s.close();self.tmp.cleanup()
    def post(self,name,**values):
        (self.root/name).write_text(json.dumps(dict(protocol=1,nonce=self.nonce,**values)),encoding="utf-8")
    def test_all_projections_and_art_are_read_only(self):
        before=cloud_state.snapshot(self.s)
        for i,sec in enumerate(engine_extra.SECTIONS,1):
            self.post("journal_query.json",section=sec,search="",page=0,selected="",serial=i)
            self.assertTrue(engine_journal.serve_query(self.root,self.s,self.day,self.nonce),sec)
            result=json.loads((self.root/"journal_result.json").read_text(encoding="utf-8"))
            self.assertEqual(result["section"],sec)
        self.assertEqual(before,cloud_state.snapshot(self.s))
    def test_link_edit_and_delete(self):
        form=engine_extra.form(self.s,self.day,"connections","")
        values=form["values"]|{"name":"교차 발견","body":"공통점"}
        engine_extra.mutate_form(self.s,self.day,"connections","create","","",values)
        row=knowledge_links.load(self.s)["rows"][0]
        self.assertEqual(sum(knowledge_links.edges(self.s).values()),1)
        engine_extra.mutate_form(self.s,self.day,"connections","delete",row["id"],engine_extra.form(self.s,self.day,"connections",row["id"])["revision"],{})
        self.assertEqual(self.s.stats()[0],2)
        self.assertFalse(knowledge_links.load(self.s)["rows"])
    def test_world_replay(self):
        q=dict(section="companion",key="pet",day=self.day,action="companion",serial=1)
        self.post("world_action.json",**q);self.assertTrue(engine_extra.consume(self.root,self.s,self.day,self.nonce)["ok"])
        self.post("world_action.json",**q);self.assertIsNone(engine_extra.consume(self.root,self.s,self.day,self.nonce))
        self.assertEqual(companion.load(self.s)["days"],[self.day])
    def test_update_validation(self):
        self.post("system_request.json",serial=1,command="install_update",values={})
        self.assertIsNone(engine_system.read(self.root,self.nonce))
        self.post("system_request.json",serial=2,command="install_update",values={"confirmed":True})
        self.assertEqual(engine_system.read(self.root,self.nonce)["command"],"install_update")
        with self.assertRaises(ValueError):engine_system.save_ai(self.s,dict(plan_enabled=True,local_enabled=False,local_model="qwen2.5:3b",consent=True),False)
        self.assertEqual(self.s.get("plan_enabled","0"),"0")

if __name__=="__main__":unittest.main()
