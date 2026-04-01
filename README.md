# bighub_demo

<img width="934" height="936" alt="image" src="https://github.com/user-attachments/assets/78c91699-aba3-44b6-9c6f-5ae3f9ca7cdb" />

<img width="901" height="892" alt="image" src="https://github.com/user-attachments/assets/179a1daa-6737-4bf6-b780-153275742d56" />

<img width="900" height="914" alt="image" src="https://github.com/user-attachments/assets/5726f14a-4e7d-4fcf-a337-35345e168cf9" />


Production-shaped GenAI demo service for interview prep:
- Vite + React frontend with animated visual effects
- FastAPI API with `/health`, `/chat`, `/ask-docs`, and `/net-search`
- Local LLM backend via Ollama (GPU capable)
- Brave Search internet lookup (backend-only API key)
- Nginx TLS termination for `https://CHAT.YOUR_DOMAIN.TLD` on host port `8443`

## Architecture
- `frontend` service: React UI (Vite build served by Nginx runtime).
- `api` service: request validation, structured logs, timeout/error handling.
- `ollama` service: local LLM runtime (OpenAI-compatible API at `/v1`).
- `nginx` service: HTTPS entrypoint, certificate handling, reverse proxy to frontend and API.

## Prerequisites
- Docker + Docker Compose plugin
- NVIDIA GPU runtime configured for Docker
- Existing cert/key files one directory above project root:
  - `../CHAT.YOUR_DOMAIN.TLD.fullchain.cer`
  - `../CHAT.YOUR_DOMAIN.TLD.key`

## Quick Start
1. Create env file:
   ```bash
   cp .env.example .env
   ```
2. Set secrets in `.env`:
   - `BRAVE_SEARCH_API_KEY=<your_real_key>`
2. Start services:
   ```bash
   docker compose up -d --build
   ```
3. Pull Qwen model into Ollama (fast starter model):
   ```bash
   docker compose exec ollama ollama pull qwen2.5:0.5b
   ```
4. Test health:
   ```bash
   curl -k https://localhost:8443/api/health
   ```
5. Test chat:
   ```bash
   curl -k https://localhost:8443/api/chat \
     -H 'content-type: application/json' \
     -d '{"prompt":"Give me a 2-sentence summary of this demo."}'
   ```
6. Open UI:
   ```bash
   xdg-open https://CHAT.YOUR_DOMAIN.TLD
   ```

## Endpoints
- `GET /` -> React UI.
- `GET /api/health` -> liveness probe.
- `POST /api/chat` -> direct chat completion.
- `POST /api/ask-docs` -> lightweight retrieval from `docs/company_context.md`.
- `POST /api/net-search` -> internet search via Brave API with markdown links.

## Safety Controls
- Input length validation (Pydantic bounds).
- Timeout for model backend calls.
- Minimal keyword guardrail for harmful request classes.

## Deployment Notes
- Router/NAT should forward public `443` to this host's `8443`.
- Nginx inside compose handles TLS using provided certificate files.
- This layout keeps all app services private while exposing only TLS ingress.
- After first validation, you can switch to a stronger model (for example `qwen2.5:7b-instruct`) by changing `LLM_MODEL` in `.env`.

## Troubleshooting
- Check container status:
  ```bash
  docker compose ps
  ```
- Check logs:
  ```bash
  docker compose logs -f api nginx ollama
  ```
- Verify cert/key mounts:
  ```bash
  docker compose exec nginx ls -l /etc/nginx/certs
  ```

## Interview Assets
- Architecture notes: `docs/architecture.md`
- Demo flow + fallback: `docs/demo_runbook.md`
- Eval prompts: `docs/eval_prompts.md`
- Internal smoke fallback:
  ```bash
  ./scripts/smoke_test_internal.sh
  ```

## Demo Script (3-5 min)
1. Explain 3-layer architecture: inference, API, ingress/TLS.
2. Show UI at `/` and health status badge.
3. Show `/api/chat` response with latency and model metadata.
4. Show `/api/ask-docs` to demonstrate retrieval-assisted response path.
5. Close with next-step roadmap: CI/CD, evaluation harness, guardrails.
6. Test net search:
   ```bash
   curl -k https://localhost:8443/api/net-search \
     -H 'content-type: application/json' \
     -d '{"query":"Brave Search API docs","count":3}'
   ```
