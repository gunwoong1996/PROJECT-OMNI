import tempfile
import unittest
from pathlib import Path
from omni.core import Store
from omni import cloud_state as cs

class CloudStateTests(unittest.TestCase):
    def test_export_import_and_local_settings_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=Store(Path(tmp)/"a.db");b=Store(Path(tmp)/"b.db")
            try:
                a.sync("2026-12-28");a.note("기록");a.set("nickname","건웅");a.set("chatgpt_host_id","private");a.set("plan_enabled","1")
                a.save("2026-12-28",[dict(title="테스트 지식",category="자연과학",subcategory="학문",body="본문",source="자료")],daily=False)
                a.learn(1,"2026-12-28");a.delete_record("knowledge",1)
                b.set("chatgpt_host_id","other-device");b.set("plan_enabled","0")
                state=cs.snapshot(a)
                self.assertNotIn("private",cs.encoded(state).decode())
                self.assertNotIn("plan_enabled",state["settings"])
                cs.restore(b,state)
                self.assertEqual(cs.digest(cs.snapshot(b)),cs.digest(state))
                self.assertEqual(a.stats(),b.stats())
                self.assertEqual(b.get("chatgpt_host_id"),"other-device")
                self.assertEqual(b.get("plan_enabled"),"0")
                self.assertEqual(b.get("nickname"),"건웅")
                # Invalid restore must roll back, including deletions.
                bad=cs.snapshot(a);bad["tables"]["knowledge"][0]["day"]="1900-01-01"
                with self.assertRaises(Exception):cs.restore(b,bad)
                self.assertEqual(cs.digest(cs.snapshot(b)),cs.digest(state))
                self.assertNotEqual(cs.account_db(tmp,"project","alice"),cs.account_db(tmp,"project","bob"))
            finally:a.close();b.close()
    def test_nickname(self):
        self.assertEqual(cs.nickname("  탐구자  "),"탐구자")
        for bad in ("","a"*25,"a\nb"):
            with self.assertRaises(ValueError):cs.nickname(bad)

if __name__=="__main__":unittest.main()
