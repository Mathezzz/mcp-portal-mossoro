"""Testes de integração do servidor FastMCP, /ok e rate limiting."""

import httpx
import pytest

from mcp_mossoro.config import get_settings
from mcp_mossoro.server import create_http_app, create_mcp_server


async def test_servidor_registra_todas_tools_resources_e_prompts():
    mcp = create_mcp_server()
    tools = await mcp.list_tools()
    resources = await mcp.list_resources()
    prompts = await mcp.list_prompts()

    assert len(tools) == 18
    assert len(resources) == 8
    assert len(prompts) == 1


async def test_http_healthcheck_e_rate_limit(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "2")
    get_settings.cache_clear()

    app = create_http_app()
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        ok_resp = await client.get("/ok")
        assert ok_resp.status_code == 200
        assert ok_resp.json()["status"] == "ok"

        # Primeiras 2 requisições passam pelo rate limit; a 3ª retorna 429
        r1 = await client.get("/mcp")
        r2 = await client.get("/mcp")
        r3 = await client.get("/mcp")
        assert r1.status_code != 429
        assert r2.status_code != 429
        assert r3.status_code == 429
        assert r3.json()["error"] == "rate_limit_exceeded"

    get_settings.cache_clear()
