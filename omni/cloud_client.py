"""Supabase HTTPS client for OMNI accounts. Only publishable client keys accepted."""
from dataclasses import dataclass
import json
import re
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, parse_qs
from uuid import UUID, uuid4
import time
from . import cloud_state, vault

class CloudError(RuntimeError):pass

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

@dataclass(frozen=True)
class Config:
    url:str
    key:str
    def __post_init__(self):
        u=urlsplit(self.url)
        if (u.scheme!="https" or not re.fullmatch(r"[a-z0-9-]+\.supabase\.co",u.netloc) or u.path not in ("","/") or u.query or u.fragment):
            raise ValueError("HTTPS Supabase 프로젝트 URL을 확인하세요.")
        # Never accept an administrative secret or service-role JWT.
        if self.key.startswith("sb_publishable_"):
            if len(self.key)<24:raise ValueError("Publishable 키를 확인하세요.")
        else:
            try:
                import base64
                part=self.key.split(".")[1]
                payload=json.loads(base64.urlsafe_b64decode(part+"="*(-len(part)%4)))
                if payload.get("role")!="anon" or payload.get("ref")!=u.hostname.split(".")[0]:raise ValueError()
            except Exception:raise ValueError("Publishable 또는 프로젝트의 anon 키만 사용할 수 있습니다.") from None
        object.__setattr__(self,"url",self.url.rstrip("/"))

class Client:
    def __init__(self,config,transport=None):
        self.config=config;self.transport=transport or self._request
        self.session={};self.writer=str(uuid4())
    def _request(self,method,path,body,token):
        headers={"apikey":self.config.key,"Accept":"application/json","Content-Type":"application/json"}
        if token:headers["Authorization"]="Bearer "+token
        data=json.dumps(body,ensure_ascii=False,allow_nan=False).encode() if body is not None else None
        req=Request(self.config.url+path,data=data,headers=headers,method=method)
        try:
            with build_opener(NoRedirect()).open(req,timeout=12) as response:
                raw=response.read(cloud_state.MAX_BYTES+65536)
                if not raw:return None
                return json.loads(raw)
        except HTTPError as exc:
            # Do not expose response payloads (they may include sensitive identifiers).
            msg={400:"요청을 확인하세요. 이메일 인증 또는 비밀번호 입력을 확인하세요.",401:"인증이 만료되었거나 로그인 정보가 올바르지 않습니다.",403:"계정 또는 서버 권한을 확인하세요.",429:"요청이 너무 많습니다. 잠시 후 다시 시도하세요."}.get(exc.code,"클라우드 요청에 실패했습니다.")
            raise CloudError(f"{msg} (HTTP {exc.code})") from None
        except (URLError,TimeoutError,OSError,ValueError):
            raise CloudError("클라우드 서버에 연결할 수 없습니다. 로컬 기록은 유지됩니다.") from None
    def call(self,method,path,body=None,token=None):
        return self.transport(method,path,body,token)
    @property
    def user_id(self):
        return self.session.get("user_id","")
    def _apply(self,result,expected=None):
        if not isinstance(result,dict):raise CloudError("로그인 응답을 확인할 수 없습니다.")
        user=result.get("user") or {}
        try:uid=str(UUID(user["id"]))
        except (ValueError,KeyError,TypeError):raise CloudError("계정 ID를 확인할 수 없습니다.") from None
        if expected and uid!=expected:raise CloudError("다른 계정의 인증 응답입니다.")
        if not result.get("access_token") or not result.get("refresh_token"):raise CloudError("이메일 인증을 완료한 후 로그인하세요.")
        ttl=int(result.get("expires_in") or 3600)
        self.session={"user_id":uid,"email":str(user.get("email","")),"access_token":result["access_token"],
            "refresh_token":result["refresh_token"],"expires_at":time.time()+ttl}
        return uid
    def signup(self,email,password):
        # Signup email verification is required on the service.
        self.call("POST","/auth/v1/signup",{"email":email.strip(),"password":password})
    def login(self,email,password):
        return self._apply(self.call("POST","/auth/v1/token?grant_type=password",{"email":email.strip(),"password":password}))
    def send_recovery(self,email):
        self.call("POST","/auth/v1/recover",{"email":email.strip()})
    def recover(self,email,code,password):
        value=code.strip()
        if value.startswith("https://"):
            u=urlsplit(value);q=parse_qs(u.query)
            if (u.scheme+"://"+u.netloc != self.config.url or u.path!="/auth/v1/verify"
                    or q.get("type")!=["recovery"] or len(q.get("token",[]))!=1):
                raise CloudError("OMNI에서 보낸 원본 비밀번호 재설정 링크를 복사해 주세요.")
            payload={"token_hash":q["token"][0],"type":"recovery"}
        else:
            payload={"email":email.strip(),"token":value,"type":"recovery"}
        result=self.call("POST","/auth/v1/verify",payload)
        actual=str((result.get("user") or {}).get("email","")) if isinstance(result,dict) else ""
        if actual.casefold()!=email.strip().casefold():raise CloudError("메일 주소가 일치하지 않습니다.")
        self._apply(result)
        try:self.call("PUT","/auth/v1/user",{"password":password},self.session["access_token"])
        except Exception:
            self.session={}
            raise

    def refresh(self,record=None):
        old=record or self.session
        if not old.get("refresh_token"):raise CloudError("OMNI 로그인이 필요합니다.")
        return self._apply(self.call("POST","/auth/v1/token?grant_type=refresh_token",{"refresh_token":old["refresh_token"]}),old.get("user_id"))
    def token(self):
        if not self.session:raise CloudError("OMNI 로그인이 필요합니다.")
        if self.session["expires_at"]<time.time()+60:
            self.refresh()
            self.persist()
        return self.session["access_token"]
    def _vault_key(self):
        return "omni-cloud:"+self.config.url
    def persist(self):
        try:vault.write(self._vault_key(),self.session)
        except (OSError,ValueError):return False
        return True
    def resume(self):
        try:record=vault.read(self._vault_key())
        except (OSError,ValueError):return False
        if not record or not record.get("refresh_token"):return False
        self.refresh(record);self.persist();return True
    def forget(self):
        # Local sign-out does not revoke another PC's session.
        vault.record_path(self._vault_key()).unlink(missing_ok=True)
        self.session={}
    def rpc(self,name,params):
        return self.call("POST","/rest/v1/rpc/"+name,params,self.token())
    def read(self):return self.rpc("omni_read",{})
    def acquire(self):return self.rpc("omni_acquire",{"p_writer":self.writer})
    def heartbeat(self,revision):
        return self.rpc("omni_heartbeat",{"p_writer":self.writer,"p_revision":revision})
    def save(self,revision,snapshot,finish=False):
        cloud_state.encoded(snapshot)
        return self.rpc("omni_save",{"p_writer":self.writer,"p_revision":revision,"p_snapshot":snapshot,"p_finish_generation":finish})
    def begin_generation(self,revision):
        return self.rpc("omni_begin_generation",{"p_writer":self.writer,"p_revision":revision})
    def end_generation(self):return self.rpc("omni_end_generation",{"p_writer":self.writer})
    def release(self):return self.rpc("omni_release",{"p_writer":self.writer})
