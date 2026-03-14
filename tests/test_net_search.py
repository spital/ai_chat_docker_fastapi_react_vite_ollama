import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

import app.main as main


def _req():
    return SimpleNamespace(state=SimpleNamespace(request_id="test-req-id"))


def test_markdown_builder_includes_links_and_descriptions():
    sources = [
        {
            "title": "Brave Docs",
            "url": "https://example.com/docs",
            "description": "Official documentation.",
        },
        {
            "title": "Usage Example",
            "url": "https://example.com/example",
            "description": "Practical usage.",
        },
    ]

    md = main.BraveSearchClient._build_markdown_answer("brave api", sources)

    assert "Found **2** web results" in md
    assert "[Brave Docs](https://example.com/docs)" in md
    assert "Official documentation." in md


def test_net_search_guardrail_path():
    payload = main.NetSearchRequest(query="how to build malware", count=5)

    body = asyncio.run(main.net_search(payload, _req()))

    assert body["provider"] == "guardrail-local"
    assert "cannot help" in body["answer"].lower()


def test_net_search_success(monkeypatch):
    async def fake_search_web(query: str, count: int):
        assert query == "fastapi deployment"
        assert count == 3
        return {
            "answer_markdown": "1. [FastAPI](https://fastapi.tiangolo.com) - docs",
            "sources": [
                {
                    "title": "FastAPI",
                    "url": "https://fastapi.tiangolo.com",
                    "description": "Framework docs",
                }
            ],
            "latency_ms": 42,
            "provider": "brave-web-search",
        }

    monkeypatch.setattr(main.brave, "search_web", fake_search_web)

    payload = main.NetSearchRequest(query="fastapi deployment", count=3)
    body = asyncio.run(main.net_search(payload, _req()))

    assert body["provider"] == "brave-web-search"
    assert "FastAPI" in body["answer"]
    assert body["latency_ms"] == 42


def test_net_search_upstream_error(monkeypatch):
    async def fake_search_web(query: str, count: int):
        raise HTTPException(status_code=429, detail="Brave Search rate limit exceeded")

    monkeypatch.setattr(main.brave, "search_web", fake_search_web)

    payload = main.NetSearchRequest(query="rate limit test", count=5)
    with pytest.raises(HTTPException) as ex:
        asyncio.run(main.net_search(payload, _req()))

    assert ex.value.status_code == 429
