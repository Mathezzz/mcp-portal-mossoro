"""MCP Tools de Obras Públicas de Mossoró/RN."""

import time
from typing import Annotated, Any

from fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from mcp_mossoro.config import LIMITE_MAX_LISTAGEM
from mcp_mossoro.http_client import get_http_client
from mcp_mossoro.models import envelopar_resposta
from mcp_mossoro.services.common import limita_lista
from mcp_mossoro.services.obras import (
    check_obra_delay_deterministic,
    fetch_obras,
    filter_and_summarize_obras,
)

_READ_ONLY = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=True,
)


def register_obras_tools(mcp: FastMCP) -> None:
    """Registra as tools de obras públicas no servidor FastMCP."""

    @mcp.tool(annotations=_READ_ONLY)
    async def get_obras(
        status: Annotated[
            str | None,
            Field(description="Filtro exato case-insensitive por status (ex.: 'Em execução', 'Concluída')."),
        ] = None,
        disponibilizacao: Annotated[
            str | None,
            Field(description="Filtro exato case-insensitive por disponibilização (ex.: 'ATIVO')."),
        ] = None,
        termo: Annotated[
            str | None,
            Field(description="Busca parcial case-insensitive em objeto ou empresa contratada."),
        ] = None,
    ) -> dict[str, Any]:
        """Lista obras públicas da Prefeitura de Mossoró com resumo financeiro e sinalização determinística de atraso."""
        t0 = time.perf_counter()
        client = get_http_client()
        todas, url, cache_hit = await fetch_obras(client)
        filtradas, resumo = filter_and_summarize_obras(
            todas,
            status=status,
            disponibilizacao=disponibilizacao,
            termo=termo,
        )
        obras_limitadas, truncado = limita_lista(
            filtradas, LIMITE_MAX_LISTAGEM, LIMITE_MAX_LISTAGEM
        )
        dados = {
            "total_obras": len(filtradas),
            "total_disponivel_na_pagina": len(todas),
            "resultados_truncados": truncado,
            "resumo": resumo,
            "obras": obras_limitadas,
        }
        return envelopar_resposta(
            dados,
            quantidade_registros=len(obras_limitadas),
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=cache_hit,
            url=url,
        )

    @mcp.tool(annotations=_READ_ONLY)
    async def check_obra_delay(
        status: Annotated[str, Field(description="Status da obra (ex.: 'Em execução', 'Paralisada', 'Concluída').")],
        data_fim_vigencia: Annotated[
            str | None,
            Field(description="Data de fim da vigência (DD/MM/AAAA ou YYYY-MM-DD)."),
        ] = None,
        data_reinicio_prevista: Annotated[
            str | None,
            Field(description="Data prevista de reinício, se houver (DD/MM/AAAA ou YYYY-MM-DD)."),
        ] = None,
        motivo_paralisacao: Annotated[
            str | None,
            Field(description="Motivo de paralisação informado na tabela de obras."),
        ] = None,
        reference_date: Annotated[
            str | None,
            Field(description="Data de referência opcional em YYYY-MM-DD (padrão: hoje em São Paulo)."),
        ] = None,
    ) -> dict[str, Any]:
        """Avalia deterministicamente se uma obra apresenta paralisação sem previsão ou possível atraso."""
        t0 = time.perf_counter()
        alerta = check_obra_delay_deterministic(
            {
                "status": status,
                "data_fim_vigencia": data_fim_vigencia,
                "data_reinicio_prevista": data_reinicio_prevista,
                "motivo_paralisacao": motivo_paralisacao,
            },
            reference_date=reference_date,
        )
        return envelopar_resposta(
            {"possui_alerta": alerta is not None, "alerta": alerta},
            quantidade_registros=1 if alerta else 0,
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
        )
