"""Consolidação de Despesa Orçamentária (API e-Publica /despesaOrcamentaria)."""

from collections import defaultdict
from typing import Any

from mcp_mossoro.http_client import PortalHttpClient


async def fetch_despesa_orcamentaria_completa(
    client: PortalHttpClient,
    periodo_inicial: str,
    periodo_final: str,
    codigo_unidade: str | None = None,
) -> tuple[list[dict[str, Any]], str, bool]:
    """Pagina /despesaOrcamentaria em lotes de 500 até esgotar registros."""
    passo = 500
    inicio = 0
    todos: list[dict[str, Any]] = []
    ultima_url = ""
    todos_cache = True

    while True:
        payload, url, cache_hit = await client.fetch_epublica(
            "despesaOrcamentaria",
            {
                "periodo_inicial": periodo_inicial,
                "periodo_final": periodo_final,
                "codigo_unidade": codigo_unidade,
                "inicio_registro": inicio,
                "quantidade_registro": passo,
            },
        )
        ultima_url = url
        todos_cache = todos_cache and cache_hit
        regs = payload.get("registros") or []
        todos.extend(regs)
        if len(regs) < passo:
            break
        inicio += passo

    return todos, ultima_url, todos_cache


def aggregate_orcamento(registros_raw: list[dict[str, Any]]) -> dict[str, Any]:
    """Agrega movimentos orçamentários por função e por programa."""
    por_funcao: dict[str, dict[str, float]] = defaultdict(
        lambda: {"empenhado": 0.0, "liquidado": 0.0, "pago": 0.0, "restos_a_pagar": 0.0}
    )
    por_programa: dict[str, dict[str, float]] = defaultdict(
        lambda: {"empenhado": 0.0, "liquidado": 0.0, "pago": 0.0, "restos_a_pagar": 0.0}
    )

    for item in registros_raw:
        reg = item.get("registro") if isinstance(item, dict) else None
        if not isinstance(reg, dict):
            continue
        despesa = reg.get("despesa") or {}
        func_nome = str((despesa.get("funcao") or {}).get("denominacao") or "Não informado").strip()
        prog_nome = str((despesa.get("programa") or {}).get("denominacao") or "Não informado").strip()

        empenhado = float(reg.get("valorEmpenhado") or reg.get("empenhado") or 0.0)
        liquidado = float(reg.get("valorLiquidado") or reg.get("liquidado") or 0.0)
        pago = float(reg.get("valorPago") or reg.get("pago") or 0.0)
        restos = float(reg.get("valorRestosAPagar") or reg.get("restosAPagar") or 0.0)

        for bucket, chave in ((por_funcao, func_nome), (por_programa, prog_nome)):
            bucket[chave]["empenhado"] += empenhado
            bucket[chave]["liquidado"] += liquidado
            bucket[chave]["pago"] += pago
            bucket[chave]["restos_a_pagar"] += restos

    def _formatar(mapa: dict[str, dict[str, float]]) -> list[dict[str, Any]]:
        lista = [
            {
                "nome": nome,
                "empenhado": round(vals["empenhado"], 2),
                "liquidado": round(vals["liquidado"], 2),
                "pago": round(vals["pago"], 2),
                "restos_a_pagar": round(vals["restos_a_pagar"], 2),
            }
            for nome, vals in mapa.items()
        ]
        lista.sort(key=lambda x: x["pago"], reverse=True)
        return lista

    return {
        "total_registros": len(registros_raw),
        "por_funcao": _formatar(por_funcao),
        "por_programa": _formatar(por_programa),
    }
