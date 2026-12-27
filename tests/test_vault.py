import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from omni import vault, chatgpt

class VaultTests(unittest.TestCase):
    def test_record_storage_and_atomic_failure(self):
        # Test file handling independently of platform cipher; real DPAPI below.
        record={"client_id":"a","subject":"user","access_token":"a"*12000}
        with tempfile.TemporaryDirectory() as root,patch("omni.vault.protect",side_effect=lambda b:b[::-1]),patch("omni.vault.unprotect",side_effect=lambda b:b[::-1]):
            self.assertIsNone(vault.read("account-a",root))
            vault.write("account-a",record,root)
            self.assertEqual(vault.read("account-a",root),record)
            self.assertIsNone(vault.read("account-b",root))
            with patch("omni.vault.os.replace",side_effect=PermissionError()):
                with self.assertRaises(PermissionError):vault.write("account-a",{"new":"value"},root)
            self.assertEqual(vault.read("account-a",root),record)
            self.assertEqual(len(list(Path(root).iterdir())),1)

    @unittest.skipUnless(os.name=="nt","Actual DPAPI requires Windows")
    def test_windows_dpapi_long_record(self):
        record={"access_token":"long-access-"*1400,"refresh_token":"long-refresh-"*1300,"id_token":"long-id-"*1000}
        with tempfile.TemporaryDirectory() as root:
            vault.write("account",record,root)
            self.assertEqual(vault.read("account",root),record)
            stored=vault.record_path("account",root).read_bytes()
            self.assertNotIn(b"long-access-",stored)
            self.assertNotIn(b"long-refresh-",stored)
            vault.write("account",{"subject":"signed-out"},root)
            self.assertEqual(vault.read("account",root),{"subject":"signed-out"})

    def test_safe_storage_diagnostic(self):
        with patch("omni.chatgpt._save",side_effect=OSError("secret credential")):
            self.assertFalse(chatgpt.save({"subject":"user"}))
            self.assertIn("OSError",chatgpt.storage_error())
            self.assertNotIn("secret",chatgpt.storage_error())
