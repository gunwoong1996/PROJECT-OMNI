"""Plan-first, local-only fallback; never use a paid API key."""
from dataclasses import dataclass
from . import ai, chatgpt, local_ai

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
    def validate(raw):return ai.validate_response(raw,count,gift,categories,gift_category)
    if plan_enabled and not paused and chatgpt.DIRECT in profile.get("scopes",[]):
        try:
            result.content=validate(plan_generate(profile,model,prompt,schema));result.backend="ChatGPT 구독";return result
        except chatgpt.PlanLimit as e:
            result.paused=True;result.warning=str(e)+" · 구독 호출 일시 중지"
        except Exception:
            result.warning="ChatGPT 연결/응답 오류"
    if local_enabled:
        try:
            result.content=validate(local_generate(local_model,prompt,schema));result.backend="무료 로컬 AI";return result
        except Exception:
            result.error="무료 로컬 AI를 사용할 수 없습니다. Ollama 설치 또는 수동 가져오기를 이용하세요."
    else:result.error="무료 로컬 AI를 설정하거나 수동 가져오기를 사용하세요."
    return result
