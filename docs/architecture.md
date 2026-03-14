# Architecture

```text
Internet Client
   |
   | HTTPS (443 on public -> 8443 on host)
   v
[Nginx TLS Ingress]
   |\
   | \-- / -> [React Frontend]
   |
   \---- /api/* -> [FastAPI Service]
                    |\
                    | \-- /ask-docs -> lightweight retrieval from local context file
                    | \-- /net-search -> Brave Search API (outbound HTTP)
                    |
                    \---- /chat -> OpenAI-compatible request
                                   |
                                   v
                               [Ollama + Qwen]
                                   |
                                   v
                                NVIDIA GPU
```

## Why this design
- Keeps TLS concerns out of both frontend and API containers.
- Keeps model runtime swappable without changing frontend contract.
- Uses single-origin UI+API routing to avoid CORS complexity.

## Current operational controls
- Request validation and bounded generation parameters.
- Timeout behavior for backend model calls.
- Request IDs and latency headers.
- Health endpoint for liveness checks.
- Minimal input guardrails for harmful prompt classes.

## Next expansion path
- Add tracing + metrics sink.
- Add evaluation dataset gate in CI.
- Add richer retrieval index and document refresh pipeline.
