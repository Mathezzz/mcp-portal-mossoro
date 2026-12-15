"""Registro central dos MCP Prompts."""

from fastmcp import FastMCP

from mcp_mossoro.prompts.transparencia import register_all_prompts

__all__ = ["register_all_prompts"]
