import time
import unittest
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from omni import chatgpt

class TokenTimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        cls.other=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    def token(self,**overrides):
        now=int(time.time())
        claims=dict(iss=chatgpt.AUTH,aud="app",sub="user",nonce="expected",iat=now,nbf=now,exp=now+300)
        claims.update(overrides)
        return jwt.encode(claims,self.key,algorithm="RS256")
    def verify(self,token,key=None):
        return chatgpt.validate_id_token(token,"app","expected",signing_key=key or self.key.public_key())
    def test_small_clock_skew(self):
        now=int(time.time())
        self.assertEqual(self.verify(self.token(iat=now+30,nbf=now+30))["sub"],"user")
    def test_excessive_clock_skew(self):
        now=int(time.time())
        with self.assertRaisesRegex(chatgpt.AuthError,"시간 검증 실패"):self.verify(self.token(iat=now+120))
        with self.assertRaisesRegex(chatgpt.AuthError,"시간 검증 실패"):self.verify(self.token(nbf=now+120))
    def test_expired_even_with_allowance(self):
        with self.assertRaisesRegex(chatgpt.AuthError,"만료"):self.verify(self.token(exp=int(time.time())-1))
    def test_wrong_signature_audience_issuer_nonce(self):
        for token,key in [(self.token(),self.other.public_key()),(self.token(aud="wrong"),None),(self.token(iss="https://example.com"),None),(self.token(nonce="wrong"),None)]:
            with self.subTest():
                with self.assertRaises(chatgpt.AuthError):self.verify(token,key)

if __name__=="__main__":unittest.main()
