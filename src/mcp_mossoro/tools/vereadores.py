"""MCP Tools da Câmara Municipal de Mossoró (SAPL ao vivo)."""

import time
from typing import Annotated, Any

from fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from mcp_mossoro.config import LIMITE_MAX_LISTAGEM, MENSAGEM_SEM_MATERIAS_SAPL
from mcp_mossoro.http_client import get_http_client
from mcp_mossoro.models import envelopar_resposta, validar_intervalo_datas
from mcp_mossoro.services.common import limita_lista
from mcp_mossoro.services.sapl import (
    fetch_relatorio_sapl,
    fetch_sessoes_plenarias,
    summarize_sapl_materias,
)

_READ_ONLY = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=True,
)


def register_vereadores_tools(mcp: FastMCP) -> None:
    """Registra as tools de vereadores (SAPL) no servidor FastMCP."""

    @mcp.tool(annotations=_READ_ONLY)
    async def get_indicacoes_vereadores(
        periodo_inicial: Annotated[
            str,
            Field(description="Data inicial no formato DD/MM/AAAA (mesmo mês de periodo_final)."),
        ],
        periodo_final: Annotated[
            str,
            Field(description="Data final no formato DD/MM/AAAA (mesmo mês de periodo_inicial)."),
        ],
        tipo_materia: Annotated[
            str,
            Field(description="Código do tipo de matéria (ex.: 'IND', 'REQ', 'PDL') ou 'TODOS'."),
        ] = "TODOS",
        vereador: Annotated[
            str | None,
            Field(
                description=(
                    "Filtro opcional por identificador/nome do vereador (ex.: 'alex.frango'). "
                    "Consulte o resource mossoro://camara/vereadores para ver os formatos válidos."
                )
            ),
        ] = None,
    ) -> dict[str, Any]:
        """Consulta indicações, requerimentos e matérias protocoladas pelos vereadores no SAPL (1 mês por chamada)."""
        validar_intervalo_datas(periodo_inicial, periodo_final, mesmo_mes=True)
        t0 = time.perf_counter()

        client = get_http_client()
        materias_raw, url, cache_hit = await fetch_relatorio_sapl(
            client,
            periodo_inicial.strip(),
            periodo_final.strip(),
        )
        filtradas, por_vereador, por_tipo = summarize_sapl_materias(
            materias_raw,
            tipo_materia=tipo_materia,
            vereador=vereador,
        )
        materias_limitadas, truncado = limita_lista(
            filtradas, LIMITE_MAX_LISTAGEM, LIMITE_MAX_LISTAGEM
        )

        dados: dict[str, Any] = {
            "periodo_inicial": periodo_inicial.strip(),
            "periodo_final": periodo_final.strip(),
            "tipo_materia": tipo_materia.strip().upper(),
            "vereador": vereador,
            "total": len(filtradas),
            "resultados_truncados": truncado,
            "por_vereador": por_vereador,
            "por_tipo": por_tipo,
            "materias": materias_limitadas,
        }
        if not filtradas:
            dados["mensagem"] = MENSAGEM_SEM_MATERIAS_SAPL

        return envelopar_resposta(
            dados,
            quantidade_registros=len(materias_limitadas),
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=cache_hit,
            url=url,
        )

    @mcp.tool(annotations=_READ_ONLY)
    async def get_sessoes_plenarias(
        data_inicio: Annotated[
            str | None,
            Field(description="Data inicial opcional no formato DD/MM/AAAA."),
        ] = None,
        data_fim: Annotated[
            str | None,
            Field(description="Data final opcional no formato DD/MM/AAAA."),
        ] = None,
        incluir_detalhes: Annotated[
            bool,
            Field(description="Se True, busca resumo da pauta/ata de cada sessão listada."),
        ] = True,
        limite: Annotated[
            int,
            Field(ge=1, le=20, description="Quantidade máxima de sessões retornadas (1 a 20)."),
        ] = 10,
    ) -> dict[str, Any]:
        """Consulta pautas e atas das sessões plenárias ordinárias/extraordinárias no SAPL da Câmara de Mossoró."""
        if data_inicio and data_fim:
            validar_intervalo_datas(data_inicio, data_fim)

        t0 = time.perf_counter()
        client = get_http_client()
        sessoes, url, cache_hit = await fetch_sessoes_plenarias(
            client,
            data_inicio=data_inicio.strip() if data_inicio else None,
            data_fim=data_fim.strip() if data_fim else None,
            incluir_detalhes=incluir_detalhes,
            limite=limite,
        )

        dados: dict[str, Any] = {
            "data_inicio": data_inicio,
            "data_fim": data_fim,
            "total": len(sessoes),
            "sessoes": sessoes,
        }
        if not sessoes:
            dados["mensagem"] = "Nenhuma sessão plenária encontrada para o período informado no SAPL."

        return envelopar_resposta(
            dados,
            quantidade_registros=len(sessoes),
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=cache_hit,
            url=url,
        )
