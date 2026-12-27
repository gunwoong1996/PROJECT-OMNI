"""Plan-first, local-only fallback; never use a paid API key."""
from dataclasses import dataclass
from . import ai, chatgpt, local_ai
from .core import GROWTH_KINDS

@dataclass
class GenerationResult:
    content: object = None
    backend: str = ""
    paused: bool = False
    warning: str = ""
    error: str = ""

def run(spec,count,gift,profile,plan_enabled,paused,model,local_model,local_enabled=True,
        plan_generate=chatgpt.generate,local_generate=local_ai.generate):
    result=GenerationResult(paused=paused)
    prompt,schema,categories,gift_category=spec
    def validate(raw):return ai.validate_response(raw,count,gift,categories,gift_category,tuple(k for k in GROWTH_KINDS if k in schema["properties"]))
    if plan_enabled and not paused and chatgpt.DIRECT in profile.get("scopes",[]):
        try:
            result.content=validate(plan_generate(profile,model,prompt,schema));result.backend="ChatGPT 구독";return result
        except chatgpt.PlanLimit as e:
            result.paused=True;result.warning=str(e)+" · 구독 호출 일시 중지"
        except chatgpt.AuthError as e:
            result.warning=chatgpt.login_message(e)
        except ValueError as e:
            result.warning="ChatGPT 콘텐츠 형식 오류: "+str(e)
        except Exception as e:
            result.warning="ChatGPT 연결/응답 오류 ("+type(e).__name__+")"
    elif paused:
        result.warning="ChatGPT 구독 사용이 일시 중지되어 있습니다. 설정에서 사용량을 확인하세요."
    elif chatgpt.DIRECT not in profile.get("scopes",[]):
        result.warning="ChatGPT 구독 사용 권한이 없습니다. 설정에서 계정 연결 및 권한을 확인하세요."
    else:
        result.warning="ChatGPT 자동 생성이 비활성화되어 있습니다. 설정에서 구독 사용을 허용하세요."
    if local_enabled:
        try:
            result.content=validate(local_generate(local_model,prompt,schema));result.backend="무료 로컬 AI";return result
        except Exception:
            result.error="무료 로컬 AI를 사용할 수 없습니다. Ollama 설치 및 실행 상태를 확인하세요."
    else:result.error="자동 생성이 완료되지 않았습니다. 설정을 확인한 뒤 다시 시도하세요."
    return result
