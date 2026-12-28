import tempfile
import unittest
from pathlib import Path
from omni import cloud_state, core
from omni.cloud_ui import account_input_error

class ReleaseSafetyTests(unittest.TestCase):
    def test_empty_placeholders_not_history_but_nickname_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            s=core.Store(Path(tmp)/"local.db")
            try:
                s.sync("2026-12-28")
                self.assertFalse(cloud_state.has_personal_data(cloud_state.snapshot(s)))
                s.set("nickname","탐구자")
                self.assertTrue(cloud_state.has_personal_data(cloud_state.snapshot(s)))
                s.note("기존 기록")
                original=cloud_state.digest(cloud_state.snapshot(s))
                b=cloud_state.backup(s,Path(tmp)/"backup.db")
                copy=core.Store(b)
                try:
                    self.assertEqual(original,cloud_state.digest(cloud_state.snapshot(copy)))
                    self.assertEqual(original,cloud_state.digest(cloud_state.snapshot(s)))
                finally:copy.close()
                # Windows cannot remove an SQLite backup while its connection is open.
                b.unlink()
                self.assertFalse(b.exists())
            finally:s.close()
    def test_input_errors_distinct(self):
        self.assertEqual(account_input_error("signup","a@example.test","12345678",""),"")
        self.assertIn("8자",account_input_error("signup","a@example.test","123",""))
        self.assertIn("이메일",account_input_error("login","bad","12345678",""))
        self.assertIn("비밀번호",account_input_error("login","a@example.test","",""))
        self.assertIn("재설정",account_input_error("recover","a@example.test","12345678",""))
        self.assertEqual(account_input_error("send_recovery","a@example.test","",""),"")
