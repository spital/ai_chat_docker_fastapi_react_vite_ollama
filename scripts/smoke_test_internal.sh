#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "[1/4] Health via ingress->api"
docker compose exec -T nginx wget -qO- http://api:8000/health

echo

echo "[2/4] Chat via ingress->api"
docker compose exec -T nginx sh -lc \
  "wget -qO- --header='Content-Type: application/json' --post-data='{\"prompt\":\"Summarize this service in one sentence.\",\"max_tokens\":120}' http://api:8000/chat"

echo

echo "[3/4] Ask-docs via ingress->api"
docker compose exec -T nginx sh -lc \
  "wget -qO- --header='Content-Type: application/json' --post-data='{\"question\":\"What is the interview objective?\",\"max_tokens\":120}' http://api:8000/ask-docs"

echo

echo "[4/4] Net-search via ingress->api"
NET_RESULT="$(docker compose exec -T nginx sh -lc \
  'payload="{\"query\":\"Brave Search API docs\",\"count\":2}"; wget -qO- --header="Content-Type: application/json" --post-data "$payload" http://api:8000/net-search' || true)"
echo "$NET_RESULT"

if echo "$NET_RESULT" | grep -q "BRAVE_SEARCH_API_KEY is missing"; then
  echo "Net-search skipped: BRAVE_SEARCH_API_KEY not configured."
fi

echo

echo "OK"
