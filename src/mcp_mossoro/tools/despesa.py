"""MCP Tools de Despesa Pública e Orçamento de Mossoró/RN."""

import time
from typing import Annotated, Any

from fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pydantic import Field

from mcp_mossoro.config import LIMITE_MAX_LISTAGEM, MENSAGEM_SEM_REGISTROS
from mcp_mossoro.http_client import get_http_client
from mcp_mossoro.models import (
    envelopar_resposta,
    validar_intervalo_mes_ano,
    validar_limite,
    validar_nao_negativo,
)
from mcp_mossoro.services.common import injetar_mensagem_vazio, limita_lista
from mcp_mossoro.services.despesa import (
    analyze_expense,
    audit_expense_anomalies,
    calculate_expense_summary,
    group_expense_by_function,
    group_expense_by_natureza,
    group_expense_by_secretaria,
    list_empenhos_detalhados,
    rank_maiores_credores,
)
from mcp_mossoro.services.orcamento import (
    aggregate_orcamento,
    fetch_despesa_orcamentaria_completa,
)

_READ_ONLY = ToolAnnotations(
    readOnlyHint=True,
    destructiveHint=False,
    idempotentHint=True,
    openWorldHint=True,
)


def register_despesa_tools(mcp: FastMCP) -> None:
    """Registra as 7 tools de despesa e orçamento no servidor FastMCP."""

    @mcp.tool(annotations=_READ_ONLY)
    async def buscar_empenhos_despesa(
        periodo_inicial: Annotated[
            str,
            Field(description="Mês/ano inicial no formato MM/AAAA (ex.: '01/2025')."),
        ],
        periodo_final: Annotated[
            str,
            Field(description="Mês/ano final no formato MM/AAAA (ex.: '01/2025')."),
        ],
        codigo_unidade: Annotated[str | None, Field(description="Código opcional do órgão.")] = None,
        credor_nome: Annotated[str | None, Field(description="Filtro parcial case-insensitive por nome do credor.")] = None,
        funcao: Annotated[str | None, Field(description="Filtro parcial case-insensitive por função (ex.: 'Educação').")] = None,
        secretaria: Annotated[str | None, Field(description="Filtro parcial case-insensitive por secretaria/unidade gestora.")] = None,
        natureza: Annotated[str | None, Field(description="Filtro parcial case-insensitive por natureza da despesa.")] = None,
        valor_minimo: Annotated[float | None, Field(description="Valor mínimo pago (em reais).")] = None,
        limite: Annotated[int, Field(description="Quantidade máxima de empenhos retornados (1 a 200).")] = 50,
    ) -> dict[str, Any]:
        """Busca empenhos filtrados por credor, função, secretaria, natureza ou valor, já com totais agregados."""
        validar_intervalo_mes_ano(periodo_inicial, periodo_final)
        limite_ok = validar_limite(limite, LIMITE_MAX_LISTAGEM, "limite")
        if valor_minimo is not None:
            validar_nao_negativo(valor_minimo, "valor_minimo")

        t0 = time.perf_counter()
        client = get_http_client()
        payload, url, cache_hit = await client.fetch_epublica(
            "despesa",
            {
                "periodo_inicial": periodo_inicial.strip(),
                "periodo_final": periodo_final.strip(),
                "codigo_unidade": codigo_unidade,
            },
        )
        todos, total_periodo, agregado = list_empenhos_detalhados(
            payload,
            credor_nome=credor_nome,
            funcao=funcao,
            secretaria=secretaria,
            natureza=natureza,
            valor_minimo=valor_minimo,
        )
        empenhos, truncado = limita_lista(todos, limite_ok, LIMITE_MAX_LISTAGEM)
        dados = {
            "periodo": {"inicial": periodo_inicial.strip(), "final": periodo_final.strip()},
            "total_empenhos": len(todos),
            "total_registros_periodo": total_periodo,
            "resultados_truncados": truncado,
            "agregado_filtrado": agregado,
            "empenhos": empenhos,
        }
        injetar_mensagem_vazio(dados, payload)
        return envelopar_resposta(
            dados,
            quantidade_registros=len(empenhos),
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=cache_hit,
            url=url,
        )

    @mcp.tool(annotations=_READ_ONLY)
    async def get_despesa_analise(
        periodo_inicial: Annotated[str, Field(description="Mês/ano inicial (MM/AAAA).")],
        periodo_final: Annotated[str, Field(description="Mês/ano final (MM/AAAA).")],
        codigo_unidade: Annotated[str | None, Field(description="Código opcional do órgão.")] = None,
    ) -> dict[str, Any]:
        """Retorna resumo geral da despesa (empenhado, liquidado, pago, restos, anulado) por função e secretaria."""
        _, (ano_fim, _) = validar_intervalo_mes_ano(periodo_inicial, periodo_final)
        t0 = time.perf_counter()
        client = get_http_client()
        payload, url, cache_hit = await client.fetch_epublica(
            "despesa",
            {
                "periodo_inicial": periodo_inicial.strip(),
                "periodo_final": periodo_final.strip(),
                "codigo_unidade": codigo_unidade,
            },
        )
        analise = analyze_expense(payload, expected_year=ano_fim)
        injetar_mensagem_vazio(analise, payload)
        return envelopar_resposta(
            analise,
            quantidade_registros=len(analise["by_secretaria"]),
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=cache_hit,
            url=url,
        )

    @mcp.tool(annotations=_READ_ONLY)
    async def get_despesa_auditoria(
        periodo_inicial: Annotated[str, Field(description="Mês/ano inicial (MM/AAAA).")],
        periodo_final: Annotated[str, Field(description="Mês/ano final (MM/AAAA).")],
        codigo_unidade: Annotated[str | None, Field(description="Código opcional do órgão.")] = None,
    ) -> dict[str, Any]:
        """Executa auditoria determinística de despesas: duplicidades, pagamentos sem liquidação, anulações e top credores."""
        _, (ano_fim, _) = validar_intervalo_mes_ano(periodo_inicial, periodo_final)
        t0 = time.perf_counter()
        client = get_http_client()
        payload, url, cache_hit = await client.fetch_epublica(
            "despesa",
            {
                "periodo_inicial": periodo_inicial.strip(),
                "periodo_final": periodo_final.strip(),
                "codigo_unidade": codigo_unidade,
            },
        )
        analise = analyze_expense(payload, expected_year=ano_fim)
        anomalias = audit_expense_anomalies(payload)
        credores, _ = rank_maiores_credores(payload)
        dados = {
            "periodo": {"inicial": periodo_inicial.strip(), "final": periodo_final.strip()},
            "integrity_check": analise["integrity_check"],
            "expense_summary": analise["expense_summary"],
            "anomalias": anomalias,
            "by_function": analise["by_function"],
            "by_secretaria": analise["by_secretaria"],
            "by_natureza": group_expense_by_natureza(payload),
            "maiores_credores": credores[:10],
        }
        injetar_mensagem_vazio(dados, payload)
        return envelopar_resposta(
            dados,
            quantidade_registros=anomalias["qtd_anomalias"],
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=cache_hit,
            url=url,
        )

    @mcp.tool(annotations=_READ_ONLY)
    async def get_maiores_credores(
        periodo_inicial: Annotated[str, Field(description="Mês/ano inicial (MM/AAAA).")],
        periodo_final: Annotated[str, Field(description="Mês/ano final (MM/AAAA).")],
        codigo_unidade: Annotated[str | None, Field(description="Código opcional do órgão.")] = None,
        quantidade: Annotated[int, Field(description="Quantidade de credores no ranking (1 a 200).")] = 10,
    ) -> dict[str, Any]:
        """Retorna ranking dos maiores credores/fornecedores por valor pago no período."""
        validar_intervalo_mes_ano(periodo_inicial, periodo_final)
        qtd_ok = validar_limite(quantidade, LIMITE_MAX_LISTAGEM, "quantidade")
        t0 = time.perf_counter()
        client = get_http_client()
        payload, url, cache_hit = await client.fetch_epublica(
            "despesa",
            {
                "periodo_inicial": periodo_inicial.strip(),
                "periodo_final": periodo_final.strip(),
                "codigo_unidade": codigo_unidade,
            },
        )
        credores, total_empenhos = rank_maiores_credores(payload)
        top, truncado = limita_lista(credores, qtd_ok, LIMITE_MAX_LISTAGEM)
        dados = {
            "periodo": {"inicial": periodo_inicial.strip(), "final": periodo_final.strip()},
            "total_empenhos": total_empenhos,
            "total_credores": len(credores),
            "resultados_truncados": truncado,
            "maiores_credores": top,
        }
        injetar_mensagem_vazio(dados, payload)
        return envelopar_resposta(
            dados,
            quantidade_registros=len(top),
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=cache_hit,
            url=url,
        )

    @mcp.tool(annotations=_READ_ONLY)
    async def get_despesa_por_funcao(
        periodo_inicial: Annotated[str, Field(description="Mês/ano inicial (MM/AAAA).")],
        periodo_final: Annotated[str, Field(description="Mês/ano final (MM/AAAA).")],
        codigo_unidade: Annotated[str | None, Field(description="Código opcional do órgão.")] = None,
    ) -> dict[str, Any]:
        """Retorna gastos agregados por função orçamentária (Saúde, Educação etc.), ordenados por pago."""
        validar_intervalo_mes_ano(periodo_inicial, periodo_final)
        t0 = time.perf_counter()
        client = get_http_client()
        payload, url, cache_hit = await client.fetch_epublica(
            "despesa",
            {
                "periodo_inicial": periodo_inicial.strip(),
                "periodo_final": periodo_final.strip(),
                "codigo_unidade": codigo_unidade,
            },
        )
        por_funcao = group_expense_by_function(payload)
        dados = {
            "periodo": {"inicial": periodo_inicial.strip(), "final": periodo_final.strip()},
            "resumo": calculate_expense_summary(payload),
            "por_funcao": por_funcao,
        }
        injetar_mensagem_vazio(dados, payload)
        return envelopar_resposta(
            dados,
            quantidade_registros=len(por_funcao),
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=cache_hit,
            url=url,
        )

    @mcp.tool(annotations=_READ_ONLY)
    async def get_despesa_por_secretaria(
        periodo_inicial: Annotated[str, Field(description="Mês/ano inicial (MM/AAAA).")],
        periodo_final: Annotated[str, Field(description="Mês/ano final (MM/AAAA).")],
        codigo_unidade: Annotated[str | None, Field(description="Código opcional do órgão.")] = None,
    ) -> dict[str, Any]:
        """Retorna gastos agregados por secretaria/unidade gestora, ordenados por valor pago."""
        validar_intervalo_mes_ano(periodo_inicial, periodo_final)
        t0 = time.perf_counter()
        client = get_http_client()
        payload, url, cache_hit = await client.fetch_epublica(
            "despesa",
            {
                "periodo_inicial": periodo_inicial.strip(),
                "periodo_final": periodo_final.strip(),
                "codigo_unidade": codigo_unidade,
            },
        )
        por_sec = group_expense_by_secretaria(payload)
        dados = {
            "periodo": {"inicial": periodo_inicial.strip(), "final": periodo_final.strip()},
            "resumo": calculate_expense_summary(payload),
            "por_secretaria": por_sec,
        }
        injetar_mensagem_vazio(dados, payload)
        return envelopar_resposta(
            dados,
            quantidade_registros=len(por_sec),
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=cache_hit,
            url=url,
        )

    @mcp.tool(annotations=_READ_ONLY)
    async def get_despesa_orcamentaria_analise(
        periodo_inicial: Annotated[str, Field(description="Mês/ano inicial (MM/AAAA).")],
        periodo_final: Annotated[str, Field(description="Mês/ano final (MM/AAAA).")],
        codigo_unidade: Annotated[str | None, Field(description="Código opcional do órgão.")] = None,
    ) -> dict[str, Any]:
        """Visão macro do orçamento por função e por programa (paginação completa automática)."""
        validar_intervalo_mes_ano(periodo_inicial, periodo_final)
        t0 = time.perf_counter()
        client = get_http_client()
        regs, url, cache_hit = await fetch_despesa_orcamentaria_completa(
            client,
            periodo_inicial.strip(),
            periodo_final.strip(),
            codigo_unidade,
        )
        agregado = aggregate_orcamento(regs)
        dados = {
            "periodo": {"inicial": periodo_inicial.strip(), "final": periodo_final.strip()},
            **agregado,
        }
        if not regs:
            dados["mensagem"] = MENSAGEM_SEM_REGISTROS
        return envelopar_resposta(
            dados,
            quantidade_registros=agregado["total_registros"],
            tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
            cache_hit=cache_hit,
            url=url,
        )
