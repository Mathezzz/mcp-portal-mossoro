"""Testes para a tool de vereadores (SAPL) com fixture HTML real."""

from pathlib import Path

import httpx
import pytest
import respx
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from mcp_mossoro.config import SAPL_URL
from mcp_mossoro.http_client import get_http_client
from mcp_mossoro.tools.vereadores import register_vereadores_tools

FIXTURE_SAPL = Path(__file__).parent / "fixtures" / "sapl_indicacoes.html"


@pytest.fixture
def mcp_vereadores():
    get_http_client().clear_cache()
    mcp = FastMCP("test-vereadores")
    register_vereadores_tools(mcp)
    return mcp


async def test_get_indicacoes_vereadores_com_fixture(mcp_vereadores):
    html_text = FIXTURE_SAPL.read_text(encoding="utf-8")
    with respx.mock:
        respx.post(SAPL_URL).mock(return_value=httpx.Response(200, text=html_text))
        tool = await mcp_vereadores.get_tool("get_indicacoes_vereadores")
        res = await tool.fn(periodo_inicial="01/07/2026", periodo_final="31/07/2026")

    assert res["total"] > 0
    assert res["quantidade_registros"] == len(res["materias"])
    assert res["por_vereador"]
    assert "consultado_em" in res
    assert "tempo_resposta_ms" in res


async def test_get_indicacoes_vereadores_valida_mesmo_mes(mcp_vereadores):
    tool = await mcp_vereadores.get_tool("get_indicacoes_vereadores")
    with pytest.raises(ToolError, match="mesmo mês calendário"):
        await tool.fn(periodo_inicial="01/07/2026", periodo_final="10/08/2026")
