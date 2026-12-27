import unittest
import json
from unittest.mock import patch
from omni import ai, chatgpt, core, local_ai, provider

class ProviderTests(unittest.TestCase):
    def setUp(self):
        with patch("omni.ai.random.sample",return_value=list(core.CATEGORIES[:3])),patch("omni.ai.random.choice",return_value=core.GIFT_CATEGORIES[0]):
            self.spec=ai.prepare(3,True,([],[]),"2026-12-27")
        self.raw={"knowledge":[dict(title="지식"+str(i),category=c,subcategory="학문",body="설명",source="참고") for i,c in enumerate(core.CATEGORIES[:3])],
                  "gift":dict(title="실제 물품",category=core.GIFT_CATEGORIES[0],body="역사",source="제조사")}
        self.profile={"scopes":[chatgpt.DIRECT]}
    def test_plan_limit_falls_back_and_pauses(self):
        def limit(*args):raise chatgpt.PlanLimit("limit")
        out=provider.run(self.spec,3,True,self.profile,True,False,"auto","qwen2.5:3b",plan_generate=limit,local_generate=lambda *a:self.raw)
        self.assertTrue(out.paused);self.assertEqual(out.backend,"무료 로컬 AI");self.assertEqual(len(out.content[0]),3)
    def test_paused_skips_plan(self):
        def forbidden(*args):self.fail("한도 도달 후 ChatGPT 요청을 재시도하면 안 됨")
        result=provider.run(self.spec,3,True,self.profile,True,True,"auto","qwen2.5:3b",plan_generate=forbidden,local_generate=lambda *a:self.raw)
        self.assertTrue(result.paused);self.assertEqual(result.backend,"무료 로컬 AI")
    def test_no_subscription_local_only(self):
        result=provider.run(self.spec,3,True,{},False,False,"auto","qwen2.5:3b",local_generate=lambda *a:self.raw)
        self.assertEqual(result.backend,"무료 로컬 AI")
    def test_plan_not_authorized(self):
        def forbidden(*args):self.fail("동의 없는 구독 호출")
        result=provider.run(self.spec,3,True,self.profile,False,False,"auto","qwen2.5:3b",plan_generate=forbidden,local_enabled=False)
        self.assertFalse(result.content);self.assertTrue(result.error)
    def test_stream_limit(self):
        event={"type":"response.failed","response":{"error":{"code":"subscription_sharing_usage_limit_exceeded"}}}
        with self.assertRaises(chatgpt.PlanLimit):
            chatgpt.parse_stream(["data: "+json.dumps(event)])
    def test_stream_complete(self):
        self.assertEqual(chatgpt.parse_stream(['data: '+json.dumps({"type":"response.output_text.delta","delta":'{"ok":true}'}),'data: {"type":"response.completed"}']),{"ok":True})
    def test_manual_import(self):
        k,g=ai.manual_import(json.dumps(self.raw),self.spec,3,True)
        self.assertEqual(len(k),3);self.assertEqual(g["title"],"실제 물품")
    def test_no_remote_model(self):
        with self.assertRaises(ValueError):local_ai.generate("some:cloud","prompt",{})
        with patch("omni.local_ai.request",return_value={"models":[{"name":"qwen2.5:3b","remote_host":"cloud"}]}):
            with self.assertRaises(RuntimeError):local_ai.generate("qwen2.5:3b","prompt",{})
if __name__=="__main__":unittest.main()
