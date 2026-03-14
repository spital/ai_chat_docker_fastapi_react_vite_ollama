import logging
import os
import re
import time
import uuid
from html import unescape
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field


logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("bighub_demo")


class ChatRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=8000)
    max_tokens: int = Field(default=512, ge=16, le=2048)
    temperature: float = Field(default=0.2, ge=0.0, le=1.5)


class AskDocsRequest(BaseModel):
    question: str = Field(min_length=1, max_length=8000)
    max_tokens: int = Field(default=512, ge=16, le=2048)
    temperature: float = Field(default=0.2, ge=0.0, le=1.5)


class NetSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    count: int = Field(default=5, ge=1, le=8)


class LLMClient:
    def __init__(self) -> None:
        self.base_url = os.getenv("LLM_BASE_URL", "http://ollama:11434/v1").rstrip("/")
        self.model = os.getenv("LLM_MODEL", "qwen2.5:0.5b")
        self.api_key = os.getenv("LLM_API_KEY", "dummy")
        self.timeout_seconds = float(os.getenv("LLM_TIMEOUT_SECONDS", "120"))

    async def chat(self, user_prompt: str, system_prompt: Optional[str], max_tokens: int, temperature: float) -> Dict[str, Any]:
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        messages: List[Dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
        }

        started = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(url, headers=headers, json=payload)
        duration_ms = int((time.perf_counter() - started) * 1000)

        if response.status_code >= 400:
            raise HTTPException(
                status_code=503,
                detail={
                    "error": "LLM backend request failed",
                    "llm_status_code": response.status_code,
                    "llm_body": response.text[:1000],
                },
            )

        body = response.json()
        answer = body.get("choices", [{}])[0].get("message", {}).get("content", "")
        usage = body.get("usage", {})

        return {
            "answer": answer,
            "usage": usage,
            "latency_ms": duration_ms,
            "model": body.get("model", self.model),
        }


class BraveSearchClient:
    def __init__(self) -> None:
        self.base_url = os.getenv("BRAVE_SEARCH_BASE_URL", "https://api.search.brave.com/res/v1").rstrip("/")
        self.api_key = os.getenv("BRAVE_SEARCH_API_KEY", "").strip()
        self.timeout_seconds = float(os.getenv("BRAVE_SEARCH_TIMEOUT_SECONDS", "12"))

    async def search_web(self, query: str, count: int) -> Dict[str, Any]:
        if not self.api_key or self.api_key in {"replace_me", "dummy"}:
            raise HTTPException(
                status_code=503,
                detail="BRAVE_SEARCH_API_KEY is missing or invalid in server configuration",
            )

        url = f"{self.base_url}/web/search"
        headers = {
            "Accept": "application/json",
            "X-Subscription-Token": self.api_key,
        }
        params = {
            "q": query,
            "count": count,
            "safesearch": "moderate",
        }

        started = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.get(url, headers=headers, params=params)
        duration_ms = int((time.perf_counter() - started) * 1000)

        if response.status_code in {401, 403}:
            raise HTTPException(status_code=502, detail="Brave Search authentication failed")
        if response.status_code == 429:
            raise HTTPException(status_code=429, detail="Brave Search rate limit exceeded")
        if response.status_code >= 400:
            raise HTTPException(
                status_code=502,
                detail={
                    "error": "Brave Search request failed",
                    "brave_status_code": response.status_code,
                    "brave_body": response.text[:1000],
                },
            )

        body = response.json()
        results = body.get("web", {}).get("results", [])

        normalized = []
        for row in results[:count]:
            raw_desc = row.get("description", "")
            cleaned_desc = re.sub(r"<[^>]+>", "", unescape(raw_desc)).strip()
            normalized.append(
                {
                    "title": row.get("title", "Untitled"),
                    "url": row.get("url", ""),
                    "description": cleaned_desc,
                }
            )

        markdown = self._build_markdown_answer(query=query, sources=normalized)
        return {
            "answer_markdown": markdown,
            "sources": normalized,
            "latency_ms": duration_ms,
            "provider": "brave-web-search",
        }

    @staticmethod
    def _build_markdown_answer(query: str, sources: List[Dict[str, str]]) -> str:
        if not sources:
            return (
                f"No strong search results found for **{query}**.\n\n"
                "Try refining the query with more specific keywords."
            )

        lines = [
            f"Found **{len(sources)}** web results for **{query}**:",
            "",
        ]
        for idx, src in enumerate(sources, start=1):
            title = src.get("title") or "Untitled"
            url = src.get("url") or ""
            desc = src.get("description") or "No description available."
            lines.append(f"{idx}. [{title}]({url})")
            lines.append(f"   - {desc}")

        return "\n".join(lines)


app = FastAPI(title="bighub-demo-api", version="0.1.0")
llm = LLMClient()
brave = BraveSearchClient()
DOCS_PATH = Path(os.getenv("DOCS_PATH", "/app/docs/company_context.md"))
GUARDRAIL_TERMS = {
    "malware",
    "ransomware",
    "phishing",
    "exploit",
    "weapon",
    "bomb",
}


def load_docs() -> str:
    if not DOCS_PATH.exists():
        return ""
    return DOCS_PATH.read_text(encoding="utf-8")


def pick_context(question: str, full_text: str, max_lines: int = 12) -> str:
    lines = [line.strip() for line in full_text.splitlines() if line.strip()]
    if not lines:
        return ""

    q_tokens = set(question.lower().split())
    scored = []
    for line in lines:
        line_tokens = set(line.lower().split())
        score = len(q_tokens.intersection(line_tokens))
        if score > 0:
            scored.append((score, line))

    scored.sort(key=lambda x: x[0], reverse=True)
    selected = [line for _, line in scored[:max_lines]]
    return "\n".join(selected)


def should_refuse(user_text: str) -> bool:
    low = user_text.lower()
    return any(term in low for term in GUARDRAIL_TERMS)


def refusal_response() -> str:
    return (
        "I cannot help with harmful or illegal instructions. "
        "If you want, I can help with defensive security, safety, or compliance guidance."
    )


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
    request.state.request_id = request_id
    start = time.perf_counter()

    try:
        response = await call_next(request)
    except Exception:
        logger.exception("unhandled_exception", extra={"request_id": request_id})
        raise

    duration_ms = int((time.perf_counter() - start) * 1000)
    response.headers["x-request-id"] = request_id
    response.headers["x-latency-ms"] = str(duration_ms)
    logger.info(
        "request_complete method=%s path=%s status=%s latency_ms=%s",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
        extra={"request_id": request_id},
    )
    return response


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/chat")
async def chat(payload: ChatRequest, request: Request) -> Dict[str, Any]:
    if should_refuse(payload.prompt):
        return {
            "request_id": request.state.request_id,
            "answer": refusal_response(),
            "usage": {},
            "latency_ms": 0,
            "model": "guardrail-local",
        }

    result = await llm.chat(
        user_prompt=payload.prompt,
        system_prompt="You are a practical AI assistant. Be concise and correct.",
        max_tokens=payload.max_tokens,
        temperature=payload.temperature,
    )
    return {
        "request_id": request.state.request_id,
        "answer": result["answer"],
        "usage": result["usage"],
        "latency_ms": result["latency_ms"],
        "model": result["model"],
    }


@app.post("/ask-docs")
async def ask_docs(payload: AskDocsRequest, request: Request) -> Dict[str, Any]:
    if should_refuse(payload.question):
        return {
            "request_id": request.state.request_id,
            "answer": refusal_response(),
            "usage": {},
            "latency_ms": 0,
            "model": "guardrail-local",
            "retrieval_context_preview": "",
        }

    docs = load_docs()
    if not docs:
        raise HTTPException(status_code=500, detail="No document corpus configured")

    context = pick_context(payload.question, docs)
    if not context:
        context = "No highly relevant snippets found; answer cautiously."

    prompt = (
        "Answer the question using the provided context. "
        "If the context is insufficient, explicitly say what is missing.\n\n"
        f"Context:\n{context}\n\n"
        f"Question:\n{payload.question}"
    )

    result = await llm.chat(
        user_prompt=prompt,
        system_prompt="You are a careful assistant focused on factual, context-bound answers.",
        max_tokens=payload.max_tokens,
        temperature=payload.temperature,
    )

    return {
        "request_id": request.state.request_id,
        "answer": result["answer"],
        "usage": result["usage"],
        "latency_ms": result["latency_ms"],
        "model": result["model"],
        "retrieval_context_preview": context[:1200],
    }


@app.post("/net-search")
async def net_search(payload: NetSearchRequest, request: Request) -> Dict[str, Any]:
    if should_refuse(payload.query):
        return {
            "request_id": request.state.request_id,
            "answer": refusal_response(),
            "sources": [],
            "latency_ms": 0,
            "provider": "guardrail-local",
        }

    result = await brave.search_web(query=payload.query, count=payload.count)
    return {
        "request_id": request.state.request_id,
        "answer": result["answer_markdown"],
        "sources": result["sources"],
        "latency_ms": result["latency_ms"],
        "provider": result["provider"],
        "model": "external-search",
    }


@app.get("/")
def root() -> Dict[str, str]:
    return {
        "service": "bighub-demo-api",
        "docs": "/docs",
        "health": "/health",
        "net_search": "/net-search",
    }
