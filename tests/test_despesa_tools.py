"""Testes para as 7 tools de despesa e orçamento."""

import json
from pathlib import Path

import httpx
import pytest
import respx
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from mcp_mossoro.config import EPUBLICA_BASE_URL
from mcp_mossoro.http_client import get_http_client
from mcp_mossoro.tools.despesa import register_despesa_tools

FIXTURE_DESPESA = Path(__file__).parent / "fixtures" / "despesa_06_2024.json"


@pytest.fixture
def mcp_despesa():
    get_http_client().clear_cache()
    mcp = FastMCP("test-despesa")
    register_despesa_tools(mcp)
    return mcp


@pytest.fixture
def payload_despesa():
    return json.loads(FIXTURE_DESPESA.read_text(encoding="utf-8"))


async def test_buscar_empenhos_despesa_retorna_agregado(mcp_despesa, payload_despesa):
    with respx.mock:
        respx.get(f"{EPUBLICA_BASE_URL}/despesa").mock(
            return_value=httpx.Response(200, json=payload_despesa)
        )
        tool = await mcp_despesa.get_tool("buscar_empenhos_despesa")
        res = await tool.fn(periodo_inicial="06/2024", periodo_final="06/2024", limite=5)

    assert res["quantidade_registros"] <= 5
    assert "agregado_filtrado" in res
    assert res["agregado_filtrado"]["empenhado"] >= 0
    assert "consultado_em" in res
    assert "tempo_resposta_ms" in res


async def test_get_despesa_analise_e_auditoria(mcp_despesa, payload_despesa):
    with respx.mock:
        respx.get(f"{EPUBLICA_BASE_URL}/despesa").mock(
            return_value=httpx.Response(200, json=payload_despesa)
        )
        analise_tool = await mcp_despesa.get_tool("get_despesa_analise")
        analise = await analise_tool.fn(periodo_inicial="06/2024", periodo_final="06/2024")
        auditoria_tool = await mcp_despesa.get_tool("get_despesa_auditoria")
        auditoria = await auditoria_tool.fn(periodo_inicial="06/2024", periodo_final="06/2024")

    assert analise["expense_summary"]["pago"] > 0
    assert len(analise["by_function"]) > 0
    assert len(analise["by_secretaria"]) > 0
    assert "anomalias" in auditoria
    assert auditoria["cache_hit"] is True


async def test_get_maiores_credores_funcao_e_secretaria(mcp_despesa, payload_despesa):
    with respx.mock:
        respx.get(f"{EPUBLICA_BASE_URL}/despesa").mock(
            return_value=httpx.Response(200, json=payload_despesa)
        )
        credores_t = await mcp_despesa.get_tool("get_maiores_credores")
        credores = await credores_t.fn(periodo_inicial="06/2024", periodo_final="06/2024", quantidade=3)
        func_t = await mcp_despesa.get_tool("get_despesa_por_funcao")
        func = await func_t.fn(periodo_inicial="06/2024", periodo_final="06/2024")
        sec_t = await mcp_despesa.get_tool("get_despesa_por_secretaria")
        sec = await sec_t.fn(periodo_inicial="06/2024", periodo_final="06/2024")

    assert len(credores["maiores_credores"]) <= 3
    assert len(func["por_funcao"]) > 0
    assert len(sec["por_secretaria"]) > 0


async def test_get_despesa_orcamentaria_analise(mcp_despesa):
    mock_orc = {
        "totalRegistros": 1,
        "registros": [
            {
                "registro": {
                    "despesa": {
                        "funcao": {"denominacao": "Saúde"},
                        "programa": {"denominacao": "Atenção Básica"},
                    },
                    "valorEmpenhado": 1000.0,
                    "valorLiquidado": 800.0,
                    "valorPago": 500.0,
                    "valorRestosAPagar": 0.0,
                }
            }
        ],
    }
    with respx.mock:
        respx.get(f"{EPUBLICA_BASE_URL}/despesaOrcamentaria").mock(
            return_value=httpx.Response(200, json=mock_orc)
        )
        tool = await mcp_despesa.get_tool("get_despesa_orcamentaria_analise")
        res = await tool.fn(periodo_inicial="01/2025", periodo_final="01/2025")

    assert res["total_registros"] == 1
    assert res["por_funcao"][0]["nome"] == "Saúde"
    assert res["por_programa"][0]["pago"] == 500.0


async def test_buscar_empenhos_validacao_erro(mcp_despesa):
    tool = await mcp_despesa.get_tool("buscar_empenhos_despesa")
    with pytest.raises(ToolError, match="negativo"):
        await tool.fn(periodo_inicial="01/2025", periodo_final="01/2025", valor_minimo=-10.0)
