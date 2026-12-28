import time
import unittest
from unittest.mock import patch
from omni.cloud_client import Client,Config,CloudError

UID="ab12cd34-1234-4123-8123-abcdefabcdef"
KEY="sb_publishable_test_key_not_real"
URL="https://test-project.supabase.co"
def response(uid=UID,access="fake-access",refresh="fake-refresh"):
    return {"user":{"id":uid,"email":"user@example.invalid"},"access_token":access,"refresh_token":refresh,"expires_in":3600}

class CloudClientTests(unittest.TestCase):
    def test_only_public_keys_and_https(self):
        for url,key in (("http://test-project.supabase.co",KEY),("https://evil.invalid",KEY),(URL,"sb_secret_test_key")):
            with self.assertRaises(ValueError):Config(url,key)
    def test_login_refresh_and_rpc(self):
        calls=[]
        def transport(method,path,body,token):
            calls.append((method,path,body,token))
            if path.startswith("/auth/"):return response()
            return {"ok":True,"revision":1}
        c=Client(Config(URL,KEY),transport)
        self.assertEqual(c.login("user@example.invalid","not-real"),UID)
        self.assertEqual(c.acquire()["revision"],1)
        self.assertEqual(calls[-1][3],"fake-access")
        c.session["expires_at"]=time.time()-1
        with patch("omni.cloud_client.vault.write") as save:
            c.read()
            self.assertTrue(save.called)
        self.assertTrue(any("refresh_token" in x[1] for x in calls))
        self.assertNotIn("password",c.session)
    def test_refresh_rejects_other_account(self):
        c=Client(Config(URL,KEY),lambda *a:response())
        c.login("user@example.invalid","not-real")
        c.transport=lambda *a:response("00000000-0000-4000-8000-000000000000")
        with self.assertRaises(CloudError):c.refresh()
        self.assertEqual(c.user_id,UID)

    def test_recovery_with_default_link(self):
        calls=[]
        def transport(method,path,body,token):
            calls.append((method,path,body,token))
            return response()
        c=Client(Config(URL,KEY),transport)
        c.recover("user@example.invalid",URL+"/auth/v1/verify?token=mock_hash&type=recovery","new-password")
        self.assertEqual(calls[0][2],{"token_hash":"mock_hash","type":"recovery"})
        self.assertEqual(calls[1][3],"fake-access")
        with self.assertRaises(CloudError):
            c.recover("user@example.invalid","https://evil.invalid/auth/v1/verify?token=mock_hash&type=recovery","new-password")
        self.assertEqual(len(calls),2)
        with self.assertRaises(CloudError):
            c.recover("other@example.invalid",URL+"/auth/v1/verify?token=mock_hash&type=recovery","new-password")
        self.assertEqual(len(calls),3)
