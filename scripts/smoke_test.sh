#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${BASE_URL:-https://localhost:8443}"

echo "[1/3] Health"
curl -sk "$BASE_URL/api/health" | jq .

echo "[2/3] Chat"
curl -sk "$BASE_URL/api/chat" \
  -H 'content-type: application/json' \
  -d '{"prompt":"What is this service for?","max_tokens":128}' | jq .

echo "[3/3] Ask Docs"
curl -sk "$BASE_URL/api/ask-docs" \
  -H 'content-type: application/json' \
  -d '{"question":"What is the interview objective?","max_tokens":128}' | jq .
