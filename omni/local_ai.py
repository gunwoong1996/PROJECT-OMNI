"""Explicitly local-only fallback. No remote provider, no API key, no auto-pull."""
import json
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler
from urllib.error import HTTPError

DEFAULT_MODEL="qwen2.5:3b"
LOCAL_MODELS=("qwen2.5:3b","qwen2.5:7b","qwen3:4b","gemma3:4b")
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def request(path, payload=None, timeout=25):
    opener=build_opener(ProxyHandler({}),NoRedirect())
    req=Request("http://127.0.0.1:11434"+path,
                data=json.dumps(payload,ensure_ascii=False).encode() if payload is not None else None,
                headers={"Content-Type":"application/json"})
    try:
        with opener.open(req,timeout=timeout) as response:return json.load(response)
    except (OSError,ValueError):
        raise RuntimeError("무료 로컬 AI를 사용할 수 없습니다. Ollama 실행 및 로컬 모델 설치를 확인하세요.") from None

def generate(model,prompt,schema):
    if model not in LOCAL_MODELS:raise ValueError("지원되는 로컬 모델만 선택하세요.")
    listing=request("/api/tags")
    match=next((m for m in listing.get("models",[]) if m.get("name")==model or m.get("model")==model),None)
    if not match or match.get("remote_host") or match.get("remote_model"):
        raise RuntimeError("로컬 모델이 설치되지 않았습니다. 설정 안내를 확인하세요.")
    info=request("/api/show",{"model":model})
    if info.get("remote_host") or info.get("remote_model") or "remote" in str(info.get("capabilities",[])).lower():
        raise RuntimeError("클라우드 모델은 사용할 수 없습니다.")
    result=request("/api/chat",{"model":model,"messages":[{"role":"user","content":prompt+"\nJSON만 출력하세요."}],
        "format":schema,"stream":False,"options":{"temperature":0.4,"num_ctx":8192}},timeout=300)
    if result.get("done") is not True:raise RuntimeError("로컬 AI 응답이 완료되지 않았습니다.")
    return json.loads(result["message"]["content"])
