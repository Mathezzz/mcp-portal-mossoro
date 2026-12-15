"""Testes para as tools de receita com fixtures reais e mocks HTTP."""

import json
from pathlib import Path

import httpx
import pytest
import respx
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from mcp_mossoro.config import EPUBLICA_BASE_URL
from mcp_mossoro.http_client import get_http_client
from mcp_mossoro.tools.receita import register_receita_tools

FIXTURE_RECEITA = Path(__file__).parent / "fixtures" / "receita_01_2025.json"


@pytest.fixture
def mcp_receita():
    get_http_client().clear_cache()
    mcp = FastMCP("test-receita")
    register_receita_tools(mcp)
    return mcp


async def test_get_receita_detalhada_com_fixture(mcp_receita):
    payload = json.loads(FIXTURE_RECEITA.read_text(encoding="utf-8"))
    with respx.mock:
        respx.get(f"{EPUBLICA_BASE_URL}/receita").mock(
            return_value=httpx.Response(200, json=payload)
        )
        tool = await mcp_receita.get_tool("get_receita_detalhada")
        res = await tool.fn(periodo_inicial="01/2025", periodo_final="01/2025")

    assert res["total_receitas"] > 0
    assert res["quantidade_registros"] == len(res["receitas"])
    assert "consultado_em" in res
    assert "tempo_resposta_ms" in res
    assert res["receitas"][0]["valores_por_mes"]


async def test_get_receita_analise_com_fixture(mcp_receita):
    payload = json.loads(FIXTURE_RECEITA.read_text(encoding="utf-8"))
    with respx.mock:
        respx.get(f"{EPUBLICA_BASE_URL}/receita").mock(
            return_value=httpx.Response(200, json=payload)
        )
        tool = await mcp_receita.get_tool("get_receita_analise")
        res = await tool.fn(periodo_inicial="01/2025", periodo_final="01/2025")

    summary = res["financial_summary"]
    assert summary["receita_bruta_total"] > 0
    assert summary["deducoes_total"] <= 0
    assert summary["receita_liquida_total"] == round(
        summary["receita_bruta_total"] + summary["deducoes_total"], 2
    )
    assert res["integrity_check"]["status"] == "OK"
    assert res["quantidade_registros"] == len(res["revenue_by_code"])


async def test_get_receita_analise_parametro_invalido(mcp_receita):
    tool = await mcp_receita.get_tool("get_receita_analise")
    with pytest.raises(ToolError, match="MM/AAAA"):
        await tool.fn(periodo_inicial="2025-01", periodo_final="01/2025")
