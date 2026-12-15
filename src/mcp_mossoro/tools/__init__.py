"""Registro central de todas as MCP Tools do Portal da Transparência de Mossoró."""

from fastmcp import FastMCP

from mcp_mossoro.tools.despesa import register_despesa_tools
from mcp_mossoro.tools.obras import register_obras_tools
from mcp_mossoro.tools.receita import register_receita_tools
from mcp_mossoro.tools.transversais import register_transversais_tools
from mcp_mossoro.tools.vereadores import register_vereadores_tools


def register_all_tools(mcp: FastMCP) -> None:
    """Registra todas as 15 tools no servidor FastMCP."""
    register_receita_tools(mcp)
    register_despesa_tools(mcp)
    register_transversais_tools(mcp)
    register_vereadores_tools(mcp)
    register_obras_tools(mcp)
