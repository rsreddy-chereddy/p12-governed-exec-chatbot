"""API with Keycloak auth (reuses p11's JWT approach), governed chat, memory controls and a compliance view."""
from __future__ import annotations

import json
import os
from collections import Counter
from functools import lru_cache

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from aicommon import AuditLogger, get_chat_model, get_settings

from .authz import Authz
from .chatbot import ExecChatbot
from .memory import GovernedMemory
from .tools import GovernedTools

app = FastAPI(title="Governed Executive Support Chatbot")


def current_user(authorization: str | None = Header(default=None), x_dev_user: str | None = Header(default=None)) -> str:
    if os.getenv("AUTH_MODE") == "dev":
        return x_dev_user or "ceo"
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401)
    import jwt
    jwks = jwt.PyJWKClient(f"{os.environ['KEYCLOAK_URL']}/realms/{os.getenv('KEYCLOAK_REALM', 'bank')}"
                           "/protocol/openid-connect/certs")
    tok = authorization[7:]
    claims = jwt.decode(tok, jwks.get_signing_key_from_jwt(tok).key, algorithms=["RS256"],
                        audience=os.getenv("KEYCLOAK_AUDIENCE", "exec-bot"))
    return claims["preferred_username"]


@lru_cache
def bot() -> ExecChatbot:
    return ExecChatbot(get_chat_model(), GovernedTools(Authz()), GovernedMemory(),
                       AuditLogger(get_settings().audit_log_path))


class Q(BaseModel):
    question: str = Field(min_length=2, max_length=2000)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat")
def chat(q: Q, user: str = Depends(current_user)):
    return bot().ask(user, q.question)


@app.get("/me/memory")
def my_memory(user: str = Depends(current_user)):
    return {"user": user, "items": bot().memory.export(user)}


@app.delete("/me/memory")
def erase_memory(user: str = Depends(current_user)):
    n = bot().memory.erase(user)
    bot().audit.log(user, "erase_memory", decision="done", details={"items": n})
    return {"erased": n}


@app.get("/compliance/report")
def compliance(user: str = Depends(current_user)):
    if not Authz().check(user, "member", "group:exec_committee"):
        raise HTTPException(403)
    entries = [json.loads(line) for line in open(bot().audit.path)] if bot().audit.path.exists() else []
    return {"audit_chain_intact": bot().audit.verify(), "events": len(entries),
            "decisions": Counter(e["decision"] for e in entries),
            "by_user": Counter(e["actor"] for e in entries),
            "blocked_or_refused": sum(e["decision"] in ("blocked", "refused_by_router") for e in entries)}
