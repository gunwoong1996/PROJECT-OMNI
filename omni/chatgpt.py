"""Official Sign in with ChatGPT OAuth for a personal, local desktop app."""
import base64
import hashlib
import hmac
import json
import secrets
import time
import uuid
import re
import ssl
import socket
import webbrowser
import os
from . import vault
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlencode, urlsplit, parse_qs
from urllib.request import Request, urlopen
from urllib.error import HTTPError

AUTH = "https://auth.openai.com"
RESOURCE = "https://api.openai.com/v1"
SCOPE = "openid profile email offline_access resource.invoke chatgpt.tokens.use.direct"
DIRECT = "chatgpt.tokens.use.direct"
CLOCK_SKEW_SECONDS = 60
USAGE_URL = "https://chatgpt.com/settings/usage"
SERVICE = "PROJECT-OMNI"
LOGIN_ACCOUNT = "chatgpt-oauth-profile"
class AuthError(RuntimeError): pass
class PlanLimit(AuthError): pass
class PlanUnavailable(PlanLimit): pass

def safe_code(value):
    """Never include auth URLs, credentials, raw response bodies or email addresses."""
    return value if isinstance(value,str) and re.fullmatch(r"[a-zA-Z0-9_\-]{1,100}",value) else ""

def login_message(exc):
    if isinstance(exc,AuthError):
        msg=str(exc.args[0])
        code=safe_code(exc.args[1]) if len(exc.args)>1 else ""
        return msg+("  [오류 코드: "+code+"]" if code else "")
    if isinstance(exc,ModuleNotFoundError):
        return "로그인 구성 요소 누락: PyJWT/cryptography를 포함하여 최신 EXE를 다시 빌드하세요."
    if isinstance(exc,ssl.SSLError):
        return "TLS 인증서 검증 실패. Windows 시간·인증서·네트워크를 확인하세요."
    if isinstance(exc,OSError):
        return "로컬 인증 연결 또는 브라우저 실행 실패. 기본 브라우저 및 로컬 연결을 확인하세요."
    return "인증 처리 오류 ("+type(exc).__name__+"). 이 오류 문구를 전달해 주세요."


def _form(url, data):
    try:
        with urlopen(Request(url, data=urlencode(data).encode(),headers={"Content-Type":"application/x-www-form-urlencoded"}),timeout=30) as r:
            raw=r.read()
            return json.loads(raw) if raw else {}
    except HTTPError as e:
        try:code=json.loads(e.read()).get("error","")
        except Exception:code=""
        if isinstance(code,dict):code=code.get("code","")
        raise AuthError("토큰 교환 실패 (HTTP "+str(e.code)+"). 다시 로그인하거나 브라우저의 권한 승인을 확인하세요.", safe_code(code)) from None
    except ssl.SSLError:raise AuthError("토큰 교환 TLS 인증서 검증 실패. Windows 시간과 네트워크를 확인하세요.") from None
    except (OSError,ValueError):raise AuthError("토큰 교환 서버 연결 실패. 인터넷과 시스템 시간을 확인하세요.") from None

def callback_fields(path, state):
    """Accept only the expected loopback callback with matching state."""
    parsed=urlsplit(path)
    args=parse_qs(parsed.query)
    if parsed.path!="/auth/callback":return 404,{}
    if not hmac.compare_digest(args.get("state",[""])[0],state):return 400,{}
    return 200,{k:v[0] for k,v in args.items() if k in ("code","error","client_id")}

INDEX_ACCOUNT = "chatgpt-account-index-v4"

_storage_diagnostic=""

def storage_error():return _storage_diagnostic

def _remember_storage_error(exc):
    global _storage_diagnostic
    code=getattr(exc,"winerror",None)
    _storage_diagnostic="자격 증명 보호 저장 오류 ("+type(exc).__name__+(f", Windows 코드 {code}" if isinstance(code,int) else "")+")"

def _read(account):
    if os.name=="nt":
        # Never fall back to stale legacy data if an encrypted file exists but cannot decrypt.
        value=vault.read(account)
        if value is not None:return value
    try:
        import keyring
        value=keyring.get_password(SERVICE,account)
        return json.loads(value) if value else {}
    except Exception:return {}

def _write(account,value):
    try:
        if os.name=="nt":
            vault.write(account,value)
            if vault.read(account)!=value:raise ValueError("Protected storage verification failed")
        else:
            import keyring
            keyring.set_password(SERVICE,account,json.dumps(value))
        return True
    except Exception as exc:
        _remember_storage_error(exc)
        return False

def _key(client):
    return "chatgpt-registration-"+hashlib.sha256(client.encode()).hexdigest()

def _saved_accounts():
    index=_read(INDEX_ACCOUNT)
    records=[]
    for client in index.get("clients",[]):
        record=_read(_key(client))
        if record.get("client_id")==client and record.get("subject"):records.append(record)
    legacy=_read(LOGIN_ACCOUNT)
    if legacy.get("subject") and legacy.get("client_id") and not any(r["client_id"]==legacy["client_id"] for r in records):
        records.append(legacy)
    return records

def _load():
    index=_read(INDEX_ACCOUNT)
    if index.get("active"):
        record=_read(_key(index["active"]))
        if record.get("subject"):return record
    return _read(LOGIN_ACCOUNT)

def _save(profile, activate=True):
    # Store only verified account registrations, never a pending OAuth attempt.
    client=profile.get("client_id")
    if not client or not profile.get("subject"):return False
    existing=_read(_key(client))
    if existing.get("subject") and existing["subject"]!=profile["subject"]:return False
    if not _write(_key(client),profile):return False
    index=_read(INDEX_ACCOUNT)
    clients=list(dict.fromkeys(index.get("clients",[])+[client]))
    legacy=_read(LOGIN_ACCOUNT)
    if legacy.get("subject") and legacy.get("client_id") and legacy["client_id"] not in clients:
        if not _write(_key(legacy["client_id"]),legacy):return False
        clients.append(legacy["client_id"])
    index={"clients":clients,"active":client if activate else index.get("active")}
    if not _write(INDEX_ACCOUNT,index):return False
    # Avoid retaining stale tokens in the legacy credential record.
    if legacy:
        try:
            import keyring
            keyring.delete_password(SERVICE,LOGIN_ACCOUNT)
        except Exception:pass
    return True

def saved_accounts():
    try:return _saved_accounts()
    except Exception as exc:_remember_storage_error(exc);return []

def load():
    try:return _load()
    except Exception as exc:_remember_storage_error(exc);return {}

def save(profile,activate=True):
    global _storage_diagnostic
    _storage_diagnostic=""
    try:
        result=_save(profile,activate)
        if not result and not _storage_diagnostic:_storage_diagnostic="계정 자격 증명 저장 또는 검증 실패"
        return result
    except Exception as exc:
        _remember_storage_error(exc);return False

def new_host():return "urn:uuid:"+str(uuid.uuid4())

def validate_id_token(id_token, client, nonce, signing_key=None):
    """Verify signed identity, with bounded skew for not-before/issued-at."""
    try:
        import jwt
    except ImportError:
        raise AuthError("JWT 인증 구성 요소가 누락되었습니다. 최신 EXE를 다시 빌드하세요.") from None
    try:
        if signing_key is None:
            jwks=jwt.PyJWKClient(AUTH+"/.well-known/jwks.json",timeout=15)
            signing_key=jwks.get_signing_key_from_jwt(id_token).key
        claims=jwt.decode(id_token,signing_key,algorithms=["RS256","ES256"],
                          audience=client,issuer=AUTH,leeway=CLOCK_SKEW_SECONDS,
                          options={"require":["exp","iss","aud","sub","nonce"]})
        # PyJWT leeway affects every temporal claim. Keep expiration strict.
        if int(claims["exp"])<=time.time():
            raise jwt.ExpiredSignatureError("Token expired")
    except jwt.ImmatureSignatureError:
        raise AuthError("PC 시간 검증 실패: 토큰 발급 시각과 60초 이상 차이 납니다. Windows 날짜 및 시간에서 지금 동기화한 뒤 다시 로그인하세요.","ImmatureSignatureError") from None
    except jwt.ExpiredSignatureError:
        raise AuthError("ID 토큰이 만료되었습니다. Windows 시간을 동기화하고 다시 로그인하세요.","ExpiredSignatureError") from None
    except Exception as exc:
        raise AuthError("ID 토큰 서명 검증 실패 ("+type(exc).__name__+"). Windows 시간·네트워크를 확인하세요.") from None
    if not isinstance(claims["nonce"],str) or not hmac.compare_digest(claims["nonce"].encode(),nonce.encode()):
        raise AuthError("ID 토큰 nonce가 일치하지 않습니다. 안전을 위해 인증을 종료했습니다.")
    return claims

def login(host_id, previous=None, registration=None, open_browser=None):
    """Browser-managed authentication, exact loopback callback, PKCE and signed ID validation."""
    previous=previous or {}
    client=previous.get("client_id") or "dynamic_agent_client"
    nonce=secrets.token_urlsafe(32);state=secrets.token_urlsafe(32)
    verifier=secrets.token_urlsafe(64)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    result={}
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            status, fields=callback_fields(self.path,state)
            if status!=200:
                self.send_error(status,"Invalid callback");return
            result.update(fields or {"error":"missing_auth_response"})
            self.send_response(200);self.send_header("Content-Type","text/plain; charset=utf-8");self.send_header("Cache-Control","no-store");self.end_headers()
            msg=("인증 오류 응답을 받았습니다. OMNI 설정에서 오류 내용을 확인하세요."
                 if result.get("error") or not result.get("code")
                 else "인증 응답 도착. PROJECT : OMNI 앱으로 돌아가 연결 처리 결과를 확인하세요.")
            self.wfile.write(msg.encode("utf-8"))
    with HTTPServer(("127.0.0.1",0),Handler) as server:
        server.timeout=1
        uri=f"http://127.0.0.1:{server.server_port}/auth/callback"
        params=dict(client_id=client,ext_agent_host_id=host_id,response_type="code",redirect_uri=uri,
                    scope=SCOPE,resource=RESOURCE,state=state,nonce=nonce,code_challenge_method="S256",code_challenge=challenge)
        if client=="dynamic_agent_client":params["agent_name_hint"]="PROJECT : OMNI"
        else:
            if previous.get("id_token"):params["id_token_hint"]=previous["id_token"]
            if previous.get("email") and previous.get("subject"):params["login_hint"]=previous["email"]
        if client!="dynamic_agent_client" and DIRECT not in previous.get("scopes",[]):params["prompt"]="consent"
        if not (open_browser or webbrowser.open)(AUTH+"/api/accounts/authorize?"+urlencode(params)):
            raise AuthError("시스템 브라우저를 열 수 없습니다.")
        end=time.monotonic()+600
        while not result and time.monotonic()<end:server.handle_request()
    if not result:raise AuthError("브라우저 인증 응답을 받지 못했습니다 (10분 초과). 승인 후 브라우저가 127.0.0.1로 돌아오는지 확인하세요.")
    if result.get("error"):raise AuthError("브라우저 인증에서 권한이 거절되었거나 로그인에 실패했습니다.",safe_code(result["error"]))
    if not result.get("code"):raise AuthError("인증 응답에 코드가 없습니다.")
    returned=result.get("client_id")
    if client=="dynamic_agent_client":
        if not returned or returned==client:raise AuthError("앱 등록 실패: 인증 응답에 발급된 client_id가 없습니다. 구독 연동 지원 여부를 확인하세요.")
        client=returned
        if registration:registration(client)
    elif returned and returned!=client:raise AuthError("클라이언트 ID 불일치")
    tokens=_form(AUTH+"/api/accounts/oauth/token",dict(grant_type="authorization_code",client_id=client,
        code=result["code"],code_verifier=verifier,redirect_uri=uri,resource=RESOURCE))
    if not tokens.get("id_token"):raise AuthError("토큰 교환 응답에 ID 토큰이 없습니다.")
    id_token=tokens["id_token"]
    claims=validate_id_token(id_token,client,nonce)
    if previous.get("subject") and previous["subject"]!=claims["sub"]:raise AuthError("기존 연결과 다른 계정입니다. 설정에서 다른 계정 추가를 선택하거나 올바른 계정으로 다시 로그인하세요.")
    profile=dict(client_id=client,subject=claims["sub"],email=claims.get("email","ChatGPT"),
        ext_agent_host_id=host_id,id_token=id_token,scopes=tokens.get("scope","").split(),
        access_token=tokens.get("access_token",""),refresh_token=tokens.get("refresh_token",""),
        expires_at=time.time()+int(tokens.get("expires_in",0)))
    return profile

def access(profile):
    if DIRECT not in profile.get("scopes",[]):raise AuthError("ChatGPT 구독 사용 권한이 없습니다.")
    if profile.get("access_token") and profile.get("expires_at",0)>time.time()+90:return profile["access_token"]
    if not profile.get("refresh_token"):raise AuthError("ChatGPT에 다시 로그인해 주세요.")
    try:
        tokens=_form(AUTH+"/api/accounts/oauth/token",dict(grant_type="refresh_token",client_id=profile["client_id"],
          refresh_token=profile["refresh_token"],resource=RESOURCE))
    except AuthError as exc:
        if len(exc.args)>1 and exc.args[1] in ("invalid_grant","invalid_refresh_token","token_expired","refresh_token_expired","refresh_token_invalidated","refresh_token_reused"):
            for field in ("access_token","refresh_token","id_token"):profile.pop(field,None)
            save(profile)
            raise AuthError("ChatGPT 연결이 만료되었습니다. 다시 로그인해 주세요.") from None
        raise
    update=dict(profile)
    update.update(access_token=tokens["access_token"],refresh_token=tokens.get("refresh_token",profile["refresh_token"]),
                  expires_at=time.time()+int(tokens.get("expires_in",0)),scopes=tokens.get("scope"," ".join(profile["scopes"])).split())
    if DIRECT not in update["scopes"]:raise AuthError("ChatGPT 구독 사용 권한이 해제되었습니다.")
    save(update)
    profile.update(update)
    return profile["access_token"]

def signout(profile):
    confirmed=False
    if profile.get("refresh_token"):
        try:
            with urlopen(AUTH+"/.well-known/openid-configuration",timeout=15) as r:cfg=json.load(r)
            endpoint=cfg.get("revocation_endpoint","")
            if urlsplit(endpoint).scheme=="https" and urlsplit(endpoint).netloc=="auth.openai.com":
                _form(endpoint,dict(token=profile["refresh_token"],token_type_hint="refresh_token",client_id=profile["client_id"]))
                confirmed=True
        except Exception:pass
    for k in ("access_token","refresh_token","id_token","expires_at","scopes"):profile.pop(k,None)
    save(profile)
    return confirmed

def _error(code,status=0,param="",request_id="",stage="ChatGPT 요청"):
    code=safe_code(code);param=safe_code(param);request_id=safe_code(request_id)
    suffix=" · ".join(x for x in (f"HTTP {status}" if status else "",code,f"필드 {param}" if param else "",f"요청 ID {request_id}" if request_id else "") if x)
    detail=f" ({suffix})" if suffix else ""
    if code=="subscription_sharing_user_not_eligible":return PlanUnavailable("ChatGPT 구독 사용 자격 없음"+detail)
    if code=="subscription_sharing_usage_limit_exceeded" or status==429:return PlanLimit("ChatGPT 구독 사용 한도 도달"+detail)
    if status==401:return AuthError(stage+" 권한 인증 실패"+detail+". 계정 및 구독 권한을 확인하세요.")
    if status==403:return AuthError(stage+" 권한 또는 서비스 정책 제한"+detail+". ChatGPT 사용량과 연결 권한을 확인하세요.")
    if status==503:return AuthError(stage+" 일시적 서비스 오류"+detail+". 잠시 후 다시 시도하세요.")
    return AuthError(stage+" 실패"+detail)

def http_error(exc,stage):
    try:
        raw=json.loads(exc.read(65536))
        error=raw.get("error",{}) if isinstance(raw,dict) else {}
        if not isinstance(error,dict):error={}
    except Exception:error={}
    request_id=exc.headers.get("x-request-id","") if exc.headers else ""
    return _error(error.get("code",""),exc.code,error.get("param",""),request_id,stage)

def models(token):
    try:
        with urlopen(Request(RESOURCE+"/models",headers={"Authorization":"Bearer "+token}),timeout=25) as r:result=json.load(r)
        return [x["slug"] for x in result.get("models",[]) if x.get("visibility")=="list" and x.get("slug")]
    except HTTPError as e:raise http_error(e,"ChatGPT 모델 목록") from None
    except (OSError,ValueError):raise AuthError("ChatGPT 제공 모델을 확인할 수 없습니다.") from None

def parse_stream(lines):
    chunks=[];completed=False
    for raw in lines:
        line=raw.decode("utf-8") if isinstance(raw,bytes) else raw
        if not line.startswith("data:"):continue
        data=line[5:].strip()
        if not data or data=="[DONE]":continue
        ev=json.loads(data);typ=ev.get("type","")
        if typ=="response.output_text.delta":chunks.append(ev.get("delta",""))
        elif typ in ("response.failed","response.incomplete","error"):
            response=ev.get("response") or {}
            error=response.get("error") or ev.get("error") or ev
            raise _error(error.get("code",""),param=error.get("param",""),stage="ChatGPT 응답")
        elif typ=="response.completed":completed=True;break
    if not completed:raise AuthError("ChatGPT 응답이 완료되지 않았습니다.")
    value="".join(chunks).strip()
    if value.startswith("```") and value.endswith("```") and "\n" in value:
        value=value.split("\n",1)[1].rsplit("```",1)[0].strip()
    try:return json.loads(value)
    except ValueError:raise AuthError("ChatGPT 응답이 JSON 형식이 아닙니다. 다시 생성해 주세요.") from None

def generate(profile,model,prompt,schema):
    token=access(profile)
    allowed=models(token)
    if not allowed:raise AuthError("이 계정에서 사용할 수 있는 모델이 없습니다.")
    model=model if model in allowed else next((x for x in allowed if "instant" in x.lower()),allowed[0])
    # Keep the request to documented ChatGPT-plan fields, then locally validate JSON.
    payload={"model":model,"input":[{"role":"user","content":prompt+"\n\n다른 설명 없이 JSON 객체만 출력하세요. 스키마: "+json.dumps(schema,ensure_ascii=False)}],
       "store":False,"stream":True}
    req=Request(RESOURCE+"/responses",data=json.dumps(payload).encode(),headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
    try:
        with urlopen(req,timeout=120) as r:return parse_stream(r)
    except HTTPError as e:raise http_error(e,"ChatGPT 콘텐츠 생성") from None
    except (OSError,ValueError):raise AuthError("ChatGPT 응답을 완료하지 못했습니다. 네트워크를 확인하고 다시 시도하세요.") from None
