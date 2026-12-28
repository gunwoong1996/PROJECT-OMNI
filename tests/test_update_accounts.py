import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from omni import chatgpt, updater

class AccountTests(unittest.TestCase):
    def test_migrate_and_switch_separately(self):
        a=dict(client_id="a",subject="alice",email="a@test",access_token="a-token")
        b=dict(client_id="b",subject="bob",email="b@test",access_token="b-token")
        vault={chatgpt.LOGIN_ACCOUNT:a}
        def write(key,value):vault[key]=value;return True
        with patch("omni.chatgpt._read",side_effect=lambda k:vault.get(k,{})),patch("omni.chatgpt._write",side_effect=write):
            self.assertEqual(chatgpt.load(),a)
            self.assertTrue(chatgpt.save(b))
            self.assertEqual(chatgpt.load(),b)
            self.assertEqual({x["subject"] for x in chatgpt.saved_accounts()},{"alice","bob"})
            self.assertFalse(chatgpt.save(dict(b,subject="other")))
            self.assertFalse(chatgpt.save({"client_id":"pending"}))
            self.assertTrue(chatgpt.save(a))
            self.assertEqual(chatgpt.load(),a)

class UpdateTests(unittest.TestCase):
    def release(self,tag=None):
        if tag is None:
            major,minor,patch_version=updater.version(updater.__version__)
            tag=f"v{major}.{minor}.{patch_version+1}"
        return dict(tag_name=tag,assets=[dict(name=updater.ASSET, size=123,digest="sha256:"+"a"*64,browser_download_url=f"https://github.com/{updater.REPO}/releases/download/{tag}/{updater.ASSET}")])
    def test_only_new_valid_release(self):
        self.assertEqual(updater.parse_release(self.release())["tag"],self.release()["tag_name"])
        with patch("omni.updater.__version__","6.5.0"):
            self.assertEqual(updater.parse_release(self.release("v7.0.0"))["tag"],"v7.0.0")
        self.assertIsNone(updater.parse_release(self.release("v4.0.0")))
        self.assertIsNone(updater.parse_release(self.release("v"+updater.__version__)))
        with patch("omni.updater.__version__","4.5.0"):
            self.assertEqual(updater.parse_release(self.release("v5.0.0"))["tag"],"v5.0.0")
        bad=self.release();bad["assets"][0]["browser_download_url"]="https://example.com/test.exe"
        self.assertIsNone(updater.parse_release(bad))
        bad=self.release();bad["assets"][0]["digest"]=None
        self.assertIsNone(updater.parse_release(bad))
    def test_verify(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"test.exe";data=b"MZtest";p.write_bytes(data)
            updater.verify(p,hashlib.sha256(data).hexdigest(),len(data))
            with self.assertRaises(ValueError):updater.verify(p,"0"*64,len(data))
            with self.assertRaises(ValueError):updater.verify(p,hashlib.sha256(data).hexdigest(),len(data)+1)
