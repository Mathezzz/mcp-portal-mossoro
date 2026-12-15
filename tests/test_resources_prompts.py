"""Testes para os 8 MCP Resources e MCP Prompt."""

import json

import pytest
from fastmcp import FastMCP

from mcp_mossoro.prompts import register_all_prompts
from mcp_mossoro.resources import register_all_resources


@pytest.fixture
def mcp_res():
    mcp = FastMCP("test-resources")
    register_all_resources(mcp)
    register_all_prompts(mcp)
    return mcp


@pytest.mark.parametrize(
    "uri,expected_key",
    [
        ("mossoro://transparencia/escopo-e-limitacoes", "limitacoes"),
        ("mossoro://camara/vereadores", "instrucoes_consulta"),
        ("mossoro://camara/tipos-materia", "tipos"),
        ("mossoro://cidade/pracas", "pracas"),
        ("mossoro://cidade/pontos-turisticos", "pontos_turisticos"),
        ("mossoro://cidade/populacao", "populacao_censo_2022_ibge"),
        ("mossoro://cidade/empreendimentos", "segmentos_populares"),
        ("mossoro://cidade/industrias", "principais_industrias"),
    ],
)
async def test_resources_retornam_json_valido(mcp_res, uri: str, expected_key: str):
    resource = await mcp_res.get_resource(uri)
    content = await resource.read()
    data = json.loads(content)
    assert expected_key in data


async def test_prompt_assistente_portal_transparencia(mcp_res):
    prompt = await mcp_res.get_prompt("assistente_portal_transparencia")
    messages = await prompt.render()
    texto = str(messages)
    assert "LGPD" in texto
    assert "pt-BR" in texto or "português brasileiro" in texto
