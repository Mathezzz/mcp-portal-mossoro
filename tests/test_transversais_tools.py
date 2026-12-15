"""Testes para as tools transversais: comparativo, licitações e contratos."""

import json
from pathlib import Path

import httpx
import pytest
import respx
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from mcp_mossoro.config import EPUBLICA_BASE_URL
from mcp_mossoro.http_client import get_http_client
from mcp_mossoro.tools.transversais import register_transversais_tools

FIXTURE_RECEITA = Path(__file__).parent / "fixtures" / "receita_01_2025.json"
FIXTURE_DESPESA = Path(__file__).parent / "fixtures" / "despesa_06_2024.json"


@pytest.fixture
def mcp_transversais():
    get_http_client().clear_cache()
    mcp = FastMCP("test-transversais")
    register_transversais_tools(mcp)
    return mcp


async def test_get_comparativo_receita_despesa(mcp_transversais):
    rec = json.loads(FIXTURE_RECEITA.read_text(encoding="utf-8"))
    desp = json.loads(FIXTURE_DESPESA.read_text(encoding="utf-8"))
    with respx.mock:
        respx.get(f"{EPUBLICA_BASE_URL}/receita").mock(return_value=httpx.Response(200, json=rec))
        respx.get(f"{EPUBLICA_BASE_URL}/despesa").mock(return_value=httpx.Response(200, json=desp))
        tool = await mcp_transversais.get_tool("get_comparativo_receita_despesa")
        res = await tool.fn(periodo_inicial="01/2025", periodo_final="01/2025")

    assert res["situacao"] in {"superavit", "deficit"}
    assert res["saldo_do_periodo"] == round(
        res["receita"]["receita_liquida_total"] - res["despesa"]["pago"], 2
    )
    assert len(res["url"]) == 2
    assert res["quantidade_registros"] == 2


async def test_get_licitacoes_agregado(mcp_transversais):
    mock_lic = {
        "totalRegistros": 1,
        "registros": [
            {
                "registro": {
                    "licitacao": {
                        "numero": "PE 01/2026",
                        "situacao": "Homologada",
                        "objeto": "Aquisição de medicamentos",
                        "valorEstimado": 50000.0,
                    },
                    "listItens": [
                        {
                            "listVencedores": [
                                {
                                    "situacao": "Vencedor",
                                    "fornecedor": {"pessoa": {"nome": "Farmácia Potiguar LTDA"}},
                                    "valorTotal": 48000.0,
                                }
                            ]
                        }
                    ],
                }
            }
        ],
    }
    with respx.mock:
        respx.get(f"{EPUBLICA_BASE_URL}/licitacao").mock(
            return_value=httpx.Response(200, json=mock_lic)
        )
        tool = await mcp_transversais.get_tool("get_licitacoes")
        res = await tool.fn(periodo_inicial="01/01/2026", periodo_final="31/01/2026")

    assert res["quantidade_registros"] == 1
    assert res["licitacoes"][0]["vencedores"][0]["nome"] == "Farmácia Potiguar LTDA"
    assert res["resumo"]["valor_estimado_total"] == 50000.0


async def test_get_contratos_agregado_e_validacao(mcp_transversais):
    mock_con = {
        "totalRegistros": 1,
        "registros": [
            {
                "registro": {
                    "contrato": {
                        "numero": "10/2026",
                        "situacao": "Vigente",
                        "objeto": "Locação de ambulâncias",
                        "valorTotal": 10000.0,
                        "fornecedor": {"pessoa": {"nome": "Locadora Oeste", "cnpjCpf": "12.345.678/0001-90"}},
                    },
                    "listItens": [{"valorTotal": 120000.0}],
                }
            }
        ],
    }
    with respx.mock:
        respx.get(f"{EPUBLICA_BASE_URL}/contrato").mock(
            return_value=httpx.Response(200, json=mock_con)
        )
        tool = await mcp_transversais.get_tool("get_contratos")
        res = await tool.fn(periodo_inicial="01/01/2026", periodo_final="31/01/2026")

    assert res["quantidade_registros"] == 1
    assert res["contratos"][0]["valor_parcela"] == 10000.0
    assert res["contratos"][0]["valor_total_itens"] == 120000.0

    with pytest.raises(ToolError, match="DD/MM/AAAA"):
        await tool.fn(periodo_inicial="01/2026", periodo_final="31/01/2026")
