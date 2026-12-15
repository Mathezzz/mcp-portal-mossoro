"""MCP Tools de Receita Pública de Mossoró/RN."""

import time
from typing import Annotated, Any

from fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from mcp_mossoro.config import LIMITE_MAX_RECEITAS
from mcp_mossoro.http_client import get_http_client
from mcp_mossoro.models import envelopar_resposta, validar_intervalo_mes_ano
from mcp_mossoro.services.common import injetar_mensagem_vazio, limita_lista
from mcp_mossoro.services.receita import analyze_revenue, list_revenue_details

_READ_ONLY = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=True,
)


def register_receita_tools(mcp: FastMCP) -> None:
    """Registra as tools de receita no servidor FastMCP."""

    @mcp.tool(annotations=_READ_ONLY)
    async def get_receita_detalhada(
        periodo_inicial: Annotated[
            str,
            Field(description="Mês/ano inicial no formato MM/AAAA (ex.: '01/2025')."),
        ],
        periodo_final: Annotated[
            str,
            Field(description="Mês/ano final no formato MM/AAAA (ex.: '03/2025')."),
        ],
        codigo_unidade: Annotated[
            str | None,
            Field(description="Código opcional do órgão/unidade gestora (None para todas)."),
        ] = None,
    ) -> dict[str, Any]:
        """Retorna lista consolidada de receitas por código (IPTU, ISS, ICMS, FUNDEB etc.) com quebra mensal."""
        validar_intervalo_mes_ano(periodo_inicial, periodo_final)
        t0 = time.perf_counter()

        client = get_http_client()
        payload, url, cache_hit = await client.fetch_epublica(
            "receita",
            {
                "periodo_inicial": periodo_inicial.strip(),
                "periodo_final": periodo_final.strip(),
                "codigo_unidade": codigo_unidade,
            },
        )
        todas = list_revenue_details(payload)
        receitas, truncado = limita_lista(todas, LIMITE_MAX_RECEITAS, LIMITE_MAX_RECEITAS)

        dados = {
            "periodo": {"inicial": periodo_inicial.strip(), "final": periodo_final.strip()},
            "total_receitas": len(todas),
            "resultados_truncados": truncado,
            "receitas": receitas,
        }
        injetar_mensagem_vazio(dados, payload)
        return envelopar_resposta(
            dados,
            quantidade_registros=len(receitas),
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=cache_hit,
            url=url,
        )

    @mcp.tool(annotations=_READ_ONLY)
    async def get_receita_analise(
        periodo_inicial: Annotated[
            str,
            Field(description="Mês/ano inicial no formato MM/AAAA (ex.: '01/2025')."),
        ],
        periodo_final: Annotated[
            str,
            Field(description="Mês/ano final no formato MM/AAAA (ex.: '03/2025')."),
        ],
        codigo_unidade: Annotated[
            str | None,
            Field(description="Código opcional do órgão/unidade gestora (None para todas)."),
        ] = None,
    ) -> dict[str, Any]:
        """Retorna análise financeira de receita (bruta, deduções como FUNDEB, líquida) e agrupamento por código."""
        _, (ano_fim, _) = validar_intervalo_mes_ano(periodo_inicial, periodo_final)
        t0 = time.perf_counter()

        client = get_http_client()
        payload, url, cache_hit = await client.fetch_epublica(
            "receita",
            {
                "periodo_inicial": periodo_inicial.strip(),
                "periodo_final": periodo_final.strip(),
                "codigo_unidade": codigo_unidade,
            },
        )
        analise = analyze_revenue(payload, expected_year=ano_fim)
        by_code, truncado = limita_lista(
            analise["revenue_by_code"], LIMITE_MAX_RECEITAS, LIMITE_MAX_RECEITAS
        )
        analise["revenue_by_code"] = by_code
        analise["resultados_truncados"] = truncado
        injetar_mensagem_vazio(analise, payload)

        return envelopar_resposta(
            analise,
            quantidade_registros=len(by_code),
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=cache_hit,
            url=url,
        )
