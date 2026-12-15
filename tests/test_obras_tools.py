"""Testes para as tools de obras públicas com fixture HTML real."""

from pathlib import Path

import httpx
import pytest
import respx
from fastmcp import FastMCP

from mcp_mossoro.config import OBRAS_URL
from mcp_mossoro.http_client import get_http_client
from mcp_mossoro.tools.obras import register_obras_tools

FIXTURE_OBRAS = Path(__file__).parent / "fixtures" / "obras.html"


@pytest.fixture
def mcp_obras():
    get_http_client().clear_cache()
    mcp = FastMCP("test-obras")
    register_obras_tools(mcp)
    return mcp


async def test_get_obras_com_fixture(mcp_obras):
    html_text = FIXTURE_OBRAS.read_text(encoding="utf-8")
    with respx.mock:
        respx.get(OBRAS_URL).mock(return_value=httpx.Response(200, text=html_text))
        tool = await mcp_obras.get_tool("get_obras")
        res = await tool.fn()

    assert res["total_disponivel_na_pagina"] > 0
    assert res["quantidade_registros"] == len(res["obras"])
    assert "resumo" in res
    assert "valor_total_contratado" in res["resumo"]
    assert "consultado_em" in res


async def test_check_obra_delay_deterministico(mcp_obras):
    tool = await mcp_obras.get_tool("check_obra_delay")
    atrasada = await tool.fn(
        status="Em execução",
        data_fim_vigencia="2025-01-10",
        reference_date="2026-01-01",
    )
    assert atrasada["possui_alerta"] is True
    assert atrasada["alerta"]["title"] == "Possível atraso na obra"

    concluida = await tool.fn(
        status="Concluída",
        data_fim_vigencia="2025-01-10",
        reference_date="2026-01-01",
    )
    assert concluida["possui_alerta"] is False
