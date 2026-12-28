import json
import queue
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from io import BytesIO
from omni import ai, chatgpt, provider, core
from app import Omni

class AutoTests(unittest.TestCase):
    def fake_app(self):
        return SimpleNamespace(profile={"scopes":[chatgpt.DIRECT]},plan_enabled=False,local_enabled=False,
            plan_paused=False,store=Mock(),attempted=set(),day="2026-12-27",busy=False,
            login_busy=False,update_busy=False,status=Mock(),show=Mock(),manual=Mock(),
            model="auto",local_model="qwen2.5:3b",results=queue.Queue(),cloud_begin=Mock(return_value=True))
    def test_activation_requires_confirmation(self):
        fake=self.fake_app()
        with patch("app.messagebox.askyesno",return_value=False):
            self.assertFalse(Omni.confirm_plan_usage(fake))
        self.assertFalse(fake.plan_enabled);fake.store.set.assert_not_called()
        with patch("app.messagebox.askyesno",return_value=True):
            self.assertTrue(Omni.confirm_plan_usage(fake))
        self.assertTrue(fake.plan_enabled)
        fake.store.set.assert_called_once_with("plan_enabled","1")
    def test_missing_scope_never_calls_generation(self):
        fake=self.fake_app();fake.profile={};fake.spec=Mock(return_value=(object(),3,True))
        Omni.start(fake,"daily",fake.day)
        fake.show.assert_called_once_with("settings");fake.manual.assert_not_called()
        self.assertTrue(fake.results.empty())
    def test_confirmed_start_is_automatic(self):
        fake=self.fake_app();fake.spec=Mock(return_value=(object(),3,True))
        fake.confirm_plan_usage=lambda:Omni.confirm_plan_usage(fake)
        with patch("app.messagebox.askyesno",return_value=True),patch("omni.provider.run",return_value=provider.GenerationResult(backend="ChatGPT 구독")) as run:
            Omni.start(fake,"daily",fake.day)
            result=fake.results.get(timeout=3)
            self.assertEqual(result[0],"generated");self.assertTrue(run.call_args.args[4])
        fake.manual.assert_not_called()
    def test_new_pc_does_not_auto_generate_before_mode_selection(self):
        fake=self.fake_app();fake.cloud_pending=False;fake.cloud_busy=False;fake.cloud_mode_unconfirmed=True;fake.cloud_sync=None;fake.plan_enabled=True;fake.start=Mock()
        Omni.auto(fake);fake.start.assert_not_called();self.assertEqual(fake.attempted,set())
    def test_cloud_lock_stops_ai(self):
        fake=self.fake_app();fake.plan_enabled=True;fake.spec=Mock(return_value=(object(),3,True));fake.cloud_begin.return_value=False
        with patch("omni.provider.run") as run:
            Omni.start(fake,"daily",fake.day);run.assert_not_called()
        self.assertFalse(fake.busy)
    def test_supported_request_and_fenced_json(self):
        events=[b'data: {"type":"response.output_text.delta","delta":"```json\\n{\\"ok\\":true}\\n```"}',b'data: {"type":"response.completed"}']
        from contextlib import nullcontext
        with patch("omni.chatgpt.access",return_value="fake-token"),patch("omni.chatgpt.models",return_value=["gpt-instant"]),patch("omni.chatgpt.urlopen",return_value=nullcontext(events)) as open_mock:
            self.assertEqual(chatgpt.generate({},"auto","prompt",{}),{"ok":True})
        req=open_mock.call_args.args[0];body=json.loads(req.data)
        self.assertEqual(set(body),{"model","input","store","stream"})
        self.assertFalse(body["store"]);self.assertTrue(body["stream"])
    def test_diagnostic_specific_error(self):
        error=HTTPError("https://api.openai.com/v1/responses",403,"Forbidden",{"x-request-id":"req_test"},BytesIO(b'{"error":{"code":"subscription_sharing_user_not_eligible"}}'))
        result=chatgpt.http_error(error,"ChatGPT 콘텐츠 생성")
        self.assertIsInstance(result,chatgpt.PlanUnavailable)
        self.assertIn("req_test",str(result))
    def test_3_knowledge_and_gift_generated_together(self):
        spec=ai.prepare(3,True,([],[]),"2026-12-27")
        categories=spec[2]
        data={"knowledge":[dict(title="지식"+str(i),category=c,subcategory="학문",body="설명",source="참고") for i,c in enumerate(categories)],
              "gift":dict(title="실제 물품",category=spec[3],body="역사",source="제조사")}
        result=provider.run(spec,3,True,{"scopes":[chatgpt.DIRECT]},True,False,"auto","qwen2.5:3b",False,plan_generate=lambda *a:data)
        self.assertEqual(result.backend,"ChatGPT 구독");self.assertEqual(len(result.content[0]),3)
        self.assertEqual(result.content[1]["title"],"실제 물품")
