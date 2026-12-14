#!/usr/bin/env bash
# Create the OpenFGA store, write the model and tuples. Needs the `fga` CLI (brew install openfga/tap/fga).
set -euo pipefail
cd "$(dirname "$0")"
export FGA_API_URL=${FGA_API_URL:-http://localhost:8082}
STORE=$(fga store create --name exec-bot | jq -r .store.id)
MODEL=$(fga model write --store-id "$STORE" --file model.fga | jq -r .authorization_model_id)
jq -c '.[]' tuples.json | while read -r t; do
  fga tuple write --store-id "$STORE" --model-id "$MODEL" \
    "$(echo "$t" | jq -r .user)" "$(echo "$t" | jq -r .relation)" "$(echo "$t" | jq -r .object)"
done
fga query check --store-id "$STORE" --model-id "$MODEL" user:head_south reader document:board_memo_q4.md
echo "Add to .env:  FGA_STORE_ID=$STORE  FGA_MODEL_ID=$MODEL   then: docker compose restart exec-bot"
