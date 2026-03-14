# Demo Runbook (Interview)

## 60-second intro
I build AI systems end-to-end, not just prompt wrappers. This demo shows a production-shaped vertical slice: React frontend experience, local GPU model inference, API orchestration with guardrails and observability basics, and trusted HTTPS ingress on a real domain.

## 3-5 minute live flow
1. Open UI:
   ```bash
   xdg-open https://CHAT.YOUR_DOMAIN.TLD
   ```
2. Show health badge and switch between `Chat Mode`, `Ask Docs`, and `Net Search`.
3. Submit one chat prompt and highlight latency/model metadata in response cards.
4. Submit one docs-mode prompt and call out retrieval-assisted behavior.
5. Submit one net-search prompt and point to markdown links from Brave results.
6. Close with roadmap: richer evals, auth, and deployment automation.

## Fallback if live UI fails
1. Verify stack:
   ```bash
   docker compose ps
   ```
2. Verify API directly via ingress:
   ```bash
   curl -sk https://CHAT.YOUR_DOMAIN.TLD/api/health
   ```
3. Run internal smoke:
   ```bash
   ./scripts/smoke_test_internal.sh
   ```

## 3 tradeoff answers to be ready for
1. Why local model: privacy, deterministic cost, and predictable latency envelope.
2. Why separate ingress/API/inference: clean scaling boundaries and easier provider swapping.
3. Why React + single-origin `/api`: better UX with simpler security and networking posture.
