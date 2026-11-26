"""REST API of LinguaBot AI (Table 3.2). Start with:  uvicorn api:app --port 8000

Interactive documentation is generated automatically at http://127.0.0.1:8000/docs
"""
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import nlp_core
from service import LinguaBotService

_service = None


def get_service():
    global _service
    if _service is None:
        _service = LinguaBotService()  # loads the ChromaDB collections once
    return _service


@asynccontextmanager
async def lifespan(_app):
    get_service()
    yield


app = FastAPI(title="LinguaBot AI API", version="0.2", lifespan=lifespan)


class StartRequest(BaseModel):
    learner_id: Optional[str] = None
    start_level: str = "A1"


class MessageRequest(BaseModel):
    session_id: str
    text: str
    mode: str = "translate"        # translate | conversation | answer
    use_rag: bool = True
    explain_lang: str = "English"


def _call(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except ValueError as e:        # unknown session / learner, empty message, bad mode
        raise HTTPException(status_code=404 if "Unknown" in str(e) else 422, detail=str(e))
    except Exception as e:         # LLM / network / quota problems
        raise HTTPException(status_code=502, detail=f"{type(e).__name__}: {e}")


@app.get("/health")
def health():
    return {"status": "ok", "provider": nlp_core.PROVIDER, "model": nlp_core.MODEL,
            "api_key_set": nlp_core.has_api_key()}


@app.get("/llm-check")
def llm_check():
    """Diagnostic: send a tiny request to the language model and report the response time."""
    import time
    t0 = time.time()
    try:
        out = nlp_core._complete("Reply with the single word OK.", [{"role": "user", "content": "ping"}],
                                 max_tokens=20)
        return {"ok": True, "seconds": round(time.time() - t0, 2), "model_used": nlp_core.last_model_used(),
                "reply": out[:60]}
    except Exception as e:
        return {"ok": False, "seconds": round(time.time() - t0, 2), "error": f"{type(e).__name__}: {e}"}


@app.get("/models")
def models():
    """Diagnostic: list the model names available with your key (use them for LLM_MODEL / LLM_FALLBACK_MODELS)."""
    try:
        return {"models": nlp_core.list_models()}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}


@app.post("/session/start")
def session_start(req: StartRequest):
    """Initialise a learner session and return the current knowledge-state estimate."""
    return _call(get_service().start_session, req.learner_id, req.start_level)


@app.post("/session/end")
def session_end(session_id: str):
    """Close the lesson and write the session summary."""
    return _call(get_service().end_session, session_id)


@app.post("/chat/message")
def chat_message(req: MessageRequest):
    """Submit a learner utterance and return the NLP core's grounded response."""
    return _call(get_service().handle_message, req.session_id, req.text, req.mode,
                 req.use_rag, req.explain_lang)


@app.get("/profile/history")
def profile_history(learner_id: str, limit: int = 50):
    """Return a learner's session history and performance data."""
    return _call(get_service().history, learner_id, limit)


@app.get("/adaptive/next-item")
def adaptive_next_item(session_id: str, allow_ai: bool = True):
    """Return the next exercise selected by the dialogue manager and the adaptive engine.
    With allow_ai=false, only exercises that do not need the language model are proposed."""
    return _call(get_service().next_item, session_id, allow_ai)


@app.get("/admin/analytics")
def admin_analytics():
    """Return aggregated usage and performance analytics for instructors."""
    return _call(get_service().analytics)
