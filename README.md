# P12 · Governed Customer Support Chatbot for the Executive Team

> A governed analytics chatbot for bank executives: relationship-based authorization decides which regions and documents each leader can see, enforced inside the tools.

![Python](https://img.shields.io/badge/python-3.11-blue)
![Tests](https://img.shields.io/badge/tests-offline%20%E2%9C%93-brightgreen)
![Status](https://img.shields.io/badge/status-portfolio%20project-informational)

## Overview

Executives want to ask questions such as "How are P1 escalations trending in the south?" without seeing data they are not entitled to. Keycloak identifies the user, and OpenFGA relationship-based authorization decides which regions' data and which documents they may see: the CEO and COO see board memos, while a regional head sees only their region. These checks run inside the tools, at row and document level. Guardrails block individual customer data, LiteLLM fronts the models, memory is PII-redacted with TTL, export and erase, and a compliance report summarises the hash-chained audit log.

## Architecture

```mermaid
flowchart LR
    EXE["Executive"] --> KC["Keycloak identity"] --> BOT["Chatbot"] --> GR["Guardrails<br/>no customer-level data"]
    BOT --> TL["Tools: metrics + documents"] --> FGA{"OpenFGA check<br/>row + document level"}
    FGA --> DATA[("Support metrics<br/>policies, memos")]
    BOT --> LL["LiteLLM gateway"]
    BOT --> MEM["Governed memory<br/>PII-redacted, TTL, erase"]
    BOT -.-> AUD["Audit + compliance report"]
```

## Highlights

- OpenFGA relationship-based access control enforced inside tools (row-level and document-level)
- Keycloak authentication with region-scoped executive roles
- Governed memory: PII redaction, TTL, user export and erase endpoints
- LiteLLM model gateway with fallback, and guardrails against customer-level data
- Hash-chained audit log with a compliance report endpoint

## Tech stack

| Area | Tools |
|---|---|
| Authorization | OpenFGA |
| Identity | Keycloak |
| LLM gateway | LiteLLM |
| Serving | FastAPI, Docker Compose |
| Governance | Guardrails, audit log, memory controls |

## Repository layout

| Path | Purpose |
|---|---|
| `app/authz.py` | OpenFGA checks |
| `app/tools.py` | Metrics and document tools with authorization inside |
| `app/chatbot.py` | Chat orchestration and guardrails |
| `app/memory.py` | Governed memory |
| `app/api.py` | Chat, memory and compliance endpoints |
| `authz/` | FGA model, tuples, setup script, Keycloak realm, LiteLLM config |
| `libs/aicommon/` | Shared library (see below) |
| `tests/` | Offline tests |

## Quick start

Requires Python 3.11+. Copy `.env.example` to `.env` and fill in the provider keys you use.

```bash
cp .env.example .env
docker compose up --build
bash authz/fga_setup.sh          # store, model, tuples
TOKEN=$(curl -s -d client_id=exec-bot -d username=head_south -d password=south-dev -d grant_type=password \
  http://localhost:8081/realms/bank/protocol/openid-connect/token | jq -r .access_token)
curl -X POST localhost:8080/chat -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"question":"How many P1 escalations did we have and what does the playbook say?"}'
curl localhost:8080/me/memory -H "Authorization: Bearer $TOKEN"; curl -X DELETE localhost:8080/me/memory -H "Authorization: Bearer $TOKEN"
curl localhost:8080/compliance/report -H "Authorization: Bearer $CEO_TOKEN"
AUTH_MODE=dev uvicorn app.api:app --port 8080     # local, X-Dev-User: ceo | head_south
PYTHONPATH=. pytest -q tests
```

## Tests

The test suite runs fully offline with fake LLMs and in-memory stores, so no API keys or cloud resources are needed.

```bash
make install && make test
```

## Shared library

`libs/aicommon/` is a small shared package used across the series: typed settings, an LLM factory (`LLM_PROVIDER` = `openai`, `vertex`, `databricks` or `litellm`), guardrails, a hash-chained audit log, chunking helpers and Qdrant utilities.

## About

Part of a 13-project series of end-to-end GenAI systems built by [@rsreddy-chereddy](https://github.com/rsreddy-chereddy), following Krish Naik Academy course outlines. All sample data is synthetic.
