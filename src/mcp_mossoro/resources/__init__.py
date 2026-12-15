"""Registro central dos MCP Resources."""

from fastmcp import FastMCP

from mcp_mossoro.resources.cidade import register_cidade_resources
from mcp_mossoro.resources.transparencia import register_transparencia_resources


def register_all_resources(mcp: FastMCP) -> None:
    """Registra todos os 8 resources no servidor FastMCP."""
    register_transparencia_resources(mcp)
    register_cidade_resources(mcp)
