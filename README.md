# P12 · Governed Customer Support Chatbot for the Executive Team

Executives ask about support performance ("How are P1 escalations trending in the south?") and
internal policies. Governance layers: **Keycloak** (who you are) → **OpenFGA** relationship-based
authorization (which regions' data and which documents you may see; the CEO/COO see board memos,
a regional head sees only their region) enforced **inside the tools** (row-level and document-level)
→ guardrails (no individual customer data) → **LiteLLM** model gateway → governed memory (PII
redacted, TTL, export and erase) → hash-chained audit and a compliance report endpoint.

```bash
cp .env.example .env
docker compose -f projects/p12-governed-exec-chatbot/docker-compose.yml up --build     # repo root
bash projects/p12-governed-exec-chatbot/authz/fga_setup.sh                              # store, model, tuples
TOKEN=$(curl -s -d client_id=exec-bot -d username=head_south -d password=south-dev -d grant_type=password \
  http://localhost:8081/realms/bank/protocol/openid-connect/token | jq -r .access_token)
curl -X POST localhost:8080/chat -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"question":"How many P1 escalations did we have and what does the playbook say?"}'
curl localhost:8080/me/memory -H "Authorization: Bearer $TOKEN"; curl -X DELETE localhost:8080/me/memory -H "Authorization: Bearer $TOKEN"
curl localhost:8080/compliance/report -H "Authorization: Bearer $CEO_TOKEN"
AUTH_MODE=dev uvicorn app.api:app --port 8080     # local, X-Dev-User: ceo | head_south
PYTHONPATH=. pytest -q tests
```
