import unittest
from omni import chatgpt

class CallbackTests(unittest.TestCase):
    def test_valid_callback(self):
        self.assertEqual(chatgpt.callback_fields("/auth/callback?state=test&code=example&client_id=app&ignored=secret","test"),(200,{"code":"example","client_id":"app"}))
    def test_callback_wrong_state(self):
        self.assertEqual(chatgpt.callback_fields("/auth/callback?state=wrong&code=example","test"),(400,{}))
    def test_callback_wrong_path(self):
        self.assertEqual(chatgpt.callback_fields("/favicon.ico?state=test","test"),(404,{}))
    def test_callback_error(self):
        self.assertEqual(chatgpt.callback_fields("/auth/callback?state=test&error=access_denied","test"),(200,{"error":"access_denied"}))
    def test_diagnostics(self):
        self.assertIn("access_denied",chatgpt.login_message(chatgpt.AuthError("권한 오류","access_denied")))
        self.assertNotIn("example.com",chatgpt.login_message(chatgpt.AuthError("권한 오류","https://example.com?token=secret")))
        self.assertNotIn("secret",chatgpt.login_message(RuntimeError("secret")))

if __name__=="__main__":unittest.main()
