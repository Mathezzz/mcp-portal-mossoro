"""Consolidação e análise de Receitas (API e-Publica /receita)."""

from collections import defaultdict
from typing import Any

from mcp_mossoro.services.common import validate_payload_integrity

_NATUREZA_NIVEIS = (
    "subdetalhamento3",
    "subdetalhamento2",
    "subdetalhamento1",
    "subalinea",
    "alinea",
    "rubrica",
    "especie",
    "origem",
)


def _extrair_descricao(receita: dict[str, Any]) -> str:
    natureza = receita.get("naturezaReceita") or {}
    if isinstance(natureza, dict):
        for nivel in _NATUREZA_NIVEIS:
            bloco = natureza.get(nivel)
            if isinstance(bloco, dict):
                denom = str(bloco.get("denominacao") or "").strip()
                if denom:
                    return denom
    return str(receita.get("descricao") or receita.get("codigo") or "Sem descrição").strip()


def _iter_arrecadacoes(payload: dict[str, Any]):
    for item in payload.get("registros") or []:
        if not isinstance(item, dict):
            continue
        reg = item.get("registro")
        if not isinstance(reg, dict):
            continue
        receita = reg.get("receita") or {}
        if not isinstance(receita, dict):
            continue
        codigo = receita.get("codigo")
        descricao = _extrair_descricao(receita)
        tipo_raw = str(receita.get("tipoReceita") or "").strip()
        eh_redutora = tipo_raw.startswith("Redutora")
        tipo_label = tipo_raw or ("Redutora" if eh_redutora else "Bruta")

        for mov in reg.get("listMovimentos") or []:
            if not isinstance(mov, dict):
                continue
            if mov.get("tipoMovimento") != "Arrecadação de receita":
                continue
            valor = float(mov.get("valorMovimento") or 0.0)
            data_mov = str(mov.get("dataMovimento") or "").strip()
            mes_ano = ""
            if len(data_mov) >= 7 and data_mov[4] == "-":
                mes_ano = f"{data_mov[5:7]}/{data_mov[:4]}"
            yield codigo, descricao, tipo_label, eh_redutora, valor, mes_ano


def calculate_revenue_summary(payload: dict[str, Any]) -> dict[str, float]:
    """Calcula receita bruta, deduções e receita líquida."""
    bruta = 0.0
    deducoes = 0.0
    for _, _, _, eh_redutora, valor, _ in _iter_arrecadacoes(payload):
        if eh_redutora:
            deducoes += valor
        else:
            bruta += valor
    return {
        "receita_bruta_total": round(bruta, 2),
        "deducoes_total": round(deducoes, 2),
        "receita_liquida_total": round(bruta + deducoes, 2),
    }


def group_revenue_by_code(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Agrupa receitas por código e ordena por valor absoluto decrescente."""
    grupos: dict[tuple[Any, str, str], float] = defaultdict(float)
    for codigo, descricao, tipo_label, _, valor, _ in _iter_arrecadacoes(payload):
        grupos[(codigo, descricao, tipo_label)] += valor

    itens = [
        {
            "codigo": codigo,
            "descricao": descricao,
            "tipo_receita": tipo_label,
            "valor_total": round(total, 2),
        }
        for (codigo, descricao, tipo_label), total in grupos.items()
    ]
    itens.sort(key=lambda x: abs(x["valor_total"]), reverse=True)
    return itens


def list_revenue_details(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Consolida receitas por código com quebra mensal."""
    grupos: dict[tuple[Any, str, str], dict[str, Any]] = {}
    for codigo, descricao, tipo_label, _, valor, mes_ano in _iter_arrecadacoes(payload):
        chave = (codigo, descricao, tipo_label)
        if chave not in grupos:
            grupos[chave] = {
                "codigo": codigo,
                "descricao": descricao,
                "tipo_receita": tipo_label,
                "valor_total": 0.0,
                "valores_por_mes": defaultdict(float),
            }
        grupos[chave]["valor_total"] += valor
        if mes_ano:
            grupos[chave]["valores_por_mes"][mes_ano] += valor

    resultado = []
    for item in grupos.values():
        resultado.append(
            {
                "codigo": item["codigo"],
                "descricao": item["descricao"],
                "tipo_receita": item["tipo_receita"],
                "valor_total": round(item["valor_total"], 2),
                "valores_por_mes": {
                    k: round(v, 2) for k, v in sorted(item["valores_por_mes"].items())
                },
            }
        )
    resultado.sort(key=lambda x: abs(x["valor_total"]), reverse=True)
    return resultado


def analyze_revenue(payload: dict[str, Any], expected_year: int | None = None) -> dict[str, Any]:
    """Executa análise completa de receita."""
    return {
        "integrity_check": validate_payload_integrity(payload, expected_year=expected_year),
        "financial_summary": calculate_revenue_summary(payload),
        "revenue_by_code": group_revenue_by_code(payload),
    }
