"""MCP Tools Transversais: Comparativo Receita vs Despesa, Licitações e Contratos."""

import asyncio
import time
from typing import Annotated, Any

from fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from mcp_mossoro.config import LIMITE_MAX_LISTAGEM
from mcp_mossoro.http_client import get_http_client
from mcp_mossoro.models import (
    envelopar_resposta,
    validar_intervalo_datas,
    validar_intervalo_mes_ano,
    validar_limite,
    validar_nao_negativo,
)
from mcp_mossoro.services.common import injetar_mensagem_vazio, payload_esta_vazio
from mcp_mossoro.services.contratos import summarize_contratos
from mcp_mossoro.services.despesa import calculate_expense_summary
from mcp_mossoro.services.licitacoes import summarize_licitacoes
from mcp_mossoro.services.receita import calculate_revenue_summary

_READ_ONLY = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=True,
)


def register_transversais_tools(mcp: FastMCP) -> None:
    """Registra as 3 tools transversais no servidor FastMCP."""

    @mcp.tool(annotations=_READ_ONLY)
    async def get_comparativo_receita_despesa(
        periodo_inicial: Annotated[str, Field(description="Mês/ano inicial (MM/AAAA).")],
        periodo_final: Annotated[str, Field(description="Mês/ano final (MM/AAAA).")],
        codigo_unidade: Annotated[str | None, Field(description="Código opcional do órgão.")] = None,
    ) -> dict[str, Any]:
        """Compara receita arrecadada vs despesa paga em paralelo e calcula saldo (superavit/deficit)."""
        validar_intervalo_mes_ano(periodo_inicial, periodo_final)
        t0 = time.perf_counter()
        client = get_http_client()
        params = {
            "periodo_inicial": periodo_inicial.strip(),
            "periodo_final": periodo_final.strip(),
            "codigo_unidade": codigo_unidade,
        }
        (rec_payload, rec_url, rec_cache), (desp_payload, desp_url, desp_cache) = (
            await asyncio.gather(
                client.fetch_epublica("receita", params),
                client.fetch_epublica("despesa", params),
            )
        )

        receita = calculate_revenue_summary(rec_payload)
        despesa = calculate_expense_summary(desp_payload)
        saldo = round(receita["receita_liquida_total"] - despesa["pago"], 2)
        situacao = "superavit" if saldo >= 0 else "deficit"

        dados: dict[str, Any] = {
            "periodo": {"inicial": periodo_inicial.strip(), "final": periodo_final.strip()},
            "receita": receita,
            "despesa": despesa,
            "saldo_do_periodo": saldo,
            "situacao": situacao,
            "url": [rec_url, desp_url],
        }
        if payload_esta_vazio(rec_payload) and payload_esta_vazio(desp_payload):
            injetar_mensagem_vazio(dados, rec_payload)

        return envelopar_resposta(
            dados,
            quantidade_registros=2,
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=rec_cache and desp_cache,
            url=[rec_url, desp_url],
        )

    @mcp.tool(annotations=_READ_ONLY)
    async def get_licitacoes(
        periodo_inicial: Annotated[str, Field(description="Data inicial no formato DD/MM/AAAA.")],
        periodo_final: Annotated[str, Field(description="Data final no formato DD/MM/AAAA.")],
        codigo_unidade: Annotated[str | None, Field(description="Código opcional do órgão.")] = None,
        inicio_registro: Annotated[int, Field(description="Offset inicial (>= 0).")] = 0,
        quantidade_registro: Annotated[int, Field(description="Quantidade por página (1 a 200).")] = 50,
    ) -> dict[str, Any]:
        """Lista processos licitatórios resumidos com modalidade, situação, valor estimado e vencedores."""
        validar_intervalo_datas(periodo_inicial, periodo_final)
        validar_nao_negativo(inicio_registro, "inicio_registro")
        qtd_ok = validar_limite(quantidade_registro, LIMITE_MAX_LISTAGEM, "quantidade_registro")

        t0 = time.perf_counter()
        client = get_http_client()
        payload, url, cache_hit = await client.fetch_epublica(
            "licitacao",
            {
                "periodo_inicial": periodo_inicial.strip(),
                "periodo_final": periodo_final.strip(),
                "codigo_unidade": codigo_unidade,
                "inicio_registro": inicio_registro,
                "quantidade_registro": qtd_ok,
            },
        )
        resumo = summarize_licitacoes(payload)
        dados = {
            "periodo": {"inicial": periodo_inicial.strip(), "final": periodo_final.strip()},
            **resumo,
        }
        injetar_mensagem_vazio(dados, payload)
        return envelopar_resposta(
            dados,
            quantidade_registros=len(resumo["licitacoes"]),
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=cache_hit,
            url=url,
        )

    @mcp.tool(annotations=_READ_ONLY)
    async def get_contratos(
        periodo_inicial: Annotated[str, Field(description="Data inicial no formato DD/MM/AAAA.")],
        periodo_final: Annotated[str, Field(description="Data final no formato DD/MM/AAAA.")],
        codigo_unidade: Annotated[str | None, Field(description="Código opcional do órgão.")] = None,
        inicio_registro: Annotated[int, Field(description="Offset inicial (>= 0).")] = 0,
        quantidade_registro: Annotated[int, Field(description="Quantidade por página (1 a 200).")] = 50,
    ) -> dict[str, Any]:
        """Lista contratos firmados resumidos, distinguindo valor da parcela e valor total dos itens."""
        validar_intervalo_datas(periodo_inicial, periodo_final)
        validar_nao_negativo(inicio_registro, "inicio_registro")
        qtd_ok = validar_limite(quantidade_registro, LIMITE_MAX_LISTAGEM, "quantidade_registro")

        t0 = time.perf_counter()
        client = get_http_client()
        payload, url, cache_hit = await client.fetch_epublica(
            "contrato",
            {
                "periodo_inicial": periodo_inicial.strip(),
                "periodo_final": periodo_final.strip(),
                "codigo_unidade": codigo_unidade,
                "inicio_registro": inicio_registro,
                "quantidade_registro": qtd_ok,
            },
        )
        resumo = summarize_contratos(payload)
        dados = {
            "periodo": {"inicial": periodo_inicial.strip(), "final": periodo_final.strip()},
            **resumo,
        }
        injetar_mensagem_vazio(dados, payload)
        return envelopar_resposta(
            dados,
            quantidade_registros=len(resumo["contratos"]),
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=cache_hit,
            url=url,
        )
