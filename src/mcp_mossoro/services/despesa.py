"""Consolidação, agregação e auditoria de Despesas (API e-Publica /despesa)."""

from collections import defaultdict
from typing import Any

import pandas as pd

from mcp_mossoro.services.common import validate_payload_integrity

TIPOS_EMPENHO = {"Emissão de empenho", "Empenho em liquidação"}
TIPO_LIQUIDACAO = "Liquidação de empenho"
TIPOS_PAGAMENTO = {"Pagamento de empenho", "Pagamento de restos a pagar"}
TIPOS_RESTOS = {
    "Inscrição de restos a pagar",
    "Inscrição de restos a pagar Em Liquidação",
    "Inscrição de restos a pagar Processados",
    "Restos a pagar em liquidação",
}
TIPOS_ANULACAO = {
    "Anulação de empenho",
    "Estorno de empenho em liquidação",
    "Estorno de liquidação de empenho",
    "Cancelamento de restos a pagar (Não processado)",
    "Cancelamento de restos a pagar (Processado)",
}


def _classificar_movimentos(movimentos: list[dict[str, Any]]) -> dict[str, float]:
    totais = {
        "empenhado": 0.0,
        "liquidado": 0.0,
        "pago": 0.0,
        "pagamento_empenho": 0.0,
        "pagamento_restos": 0.0,
        "restos_a_pagar": 0.0,
        "anulado": 0.0,
    }
    for mov in movimentos:
        if not isinstance(mov, dict):
            continue
        tipo = str(mov.get("tipoMovimento") or "").strip()
        valor = float(mov.get("valorMovimento") or 0.0)
        if tipo in TIPOS_EMPENHO:
            totais["empenhado"] += valor
        elif tipo == TIPO_LIQUIDACAO:
            totais["liquidado"] += valor
        elif tipo in TIPOS_PAGAMENTO:
            totais["pago"] += valor
            if tipo == "Pagamento de empenho":
                totais["pagamento_empenho"] += valor
            else:
                totais["pagamento_restos"] += valor
        elif tipo in TIPOS_RESTOS:
            totais["restos_a_pagar"] += valor
        elif tipo in TIPOS_ANULACAO:
            totais["anulado"] += valor
    return {k: round(v, 2) for k, v in totais.items()}


def _extrair_campos_registro(reg: dict[str, Any]) -> dict[str, Any]:
    empenho = reg.get("empenho") or {}
    fornecedor = reg.get("fornecedor") or {}
    pessoa = fornecedor.get("pessoa") or {}
    despesa = reg.get("despesa") or {}
    funcao = despesa.get("funcao") or {}
    uo = reg.get("unidadeOrcamentaria") or {}
    ug = uo.get("unidadeGestora") or {}
    natureza = reg.get("naturezaDespesa") or {}
    grupo = natureza.get("grupo") or {}

    credor = str(pessoa.get("nome") or "").strip() or "(não informado)"
    cnpj_cpf = str(pessoa.get("cnpjCpf") or pessoa.get("cpfCnpj") or "").strip()
    unidade_gestora = (
        str(ug.get("denominacao") or "").strip()
        or str(uo.get("denominacao") or "").strip()
        or "Não informado"
    )
    funcao_codigo = funcao.get("codigo")
    funcao_nome = str(funcao.get("denominacao") or "").strip() or "Não informado"
    natureza_nome = str(grupo.get("denominacao") or "").strip() or "Não informado"

    objeto = str(empenho.get("especificacao") or empenho.get("historico") or "").strip()
    if len(objeto) > 200:
        objeto = objeto[:197] + "..."

    movs = _classificar_movimentos(reg.get("listMovimentos") or [])

    return {
        "numero": empenho.get("numero"),
        "data_emissao": str(empenho.get("dataEmissao") or "").strip(),
        "objeto_resumido": objeto,
        "credor": credor,
        "cnpj_cpf": cnpj_cpf,
        "funcao_codigo": funcao_codigo,
        "funcao": funcao_nome,
        "unidade_gestora": unidade_gestora,
        "natureza": natureza_nome,
        "valores": {
            "empenhado": movs["empenhado"],
            "liquidado": movs["liquidado"],
            "pago": movs["pago"],
            "restos_a_pagar": movs["restos_a_pagar"],
            "anulado": movs["anulado"],
        },
        "_pagamento_empenho": movs["pagamento_empenho"],
        "_pagamento_restos": movs["pagamento_restos"],
    }


def _iter_registros(payload: dict[str, Any]):
    for item in payload.get("registros") or []:
        if isinstance(item, dict) and isinstance(item.get("registro"), dict):
            yield item["registro"]


def _build_dataframe(payload: dict[str, Any]) -> pd.DataFrame:
    rows = [_extrair_campos_registro(reg) for reg in _iter_registros(payload)]
    if not rows:
        return pd.DataFrame(
            columns=[
                "numero",
                "data_emissao",
                "objeto_resumido",
                "credor",
                "cnpj_cpf",
                "funcao_codigo",
                "funcao",
                "unidade_gestora",
                "natureza",
                "empenhado",
                "liquidado",
                "pago",
                "restos_a_pagar",
                "anulado",
                "_pagamento_empenho",
                "_pagamento_restos",
            ]
        )
    flat = []
    for r in rows:
        v = r["valores"]
        flat.append(
            {
                "numero": r["numero"],
                "data_emissao": r["data_emissao"],
                "objeto_resumido": r["objeto_resumido"],
                "credor": r["credor"],
                "cnpj_cpf": r["cnpj_cpf"],
                "funcao_codigo": r["funcao_codigo"],
                "funcao": r["funcao"],
                "unidade_gestora": r["unidade_gestora"],
                "natureza": r["natureza"],
                "empenhado": v["empenhado"],
                "liquidado": v["liquidado"],
                "pago": v["pago"],
                "restos_a_pagar": v["restos_a_pagar"],
                "anulado": v["anulado"],
                "_pagamento_empenho": r["_pagamento_empenho"],
                "_pagamento_restos": r["_pagamento_restos"],
            }
        )
    return pd.DataFrame(flat)


def calculate_expense_summary(payload: dict[str, Any]) -> dict[str, float]:
    """Calcula resumo geral da despesa sem dupla contagem."""
    df = _build_dataframe(payload)
    if df.empty:
        return {
            "empenhado": 0.0,
            "liquidado": 0.0,
            "pago": 0.0,
            "restos_a_pagar": 0.0,
            "anulado": 0.0,
        }
    return {
        col: round(float(df[col].sum()), 2)
        for col in ("empenhado", "liquidado", "pago", "restos_a_pagar", "anulado")
    }


def group_expense_by_function(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Agrupa gastos por função orçamentária ordenados por pago decrescente."""
    df = _build_dataframe(payload)
    if df.empty:
        return []
    grouped = (
        df.groupby(["funcao_codigo", "funcao"], dropna=False)[["empenhado", "pago"]]
        .sum()
        .reset_index()
        .sort_values("pago", ascending=False)
    )
    return [
        {
            "codigo": None if pd.isna(row["funcao_codigo"]) else row["funcao_codigo"],
            "denominacao": str(row["funcao"]),
            "empenhado": round(float(row["empenhado"]), 2),
            "pago": round(float(row["pago"]), 2),
        }
        for _, row in grouped.iterrows()
    ]


def group_expense_by_secretaria(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Agrupa gastos por secretaria/unidade gestora ordenados por pago decrescente."""
    df = _build_dataframe(payload)
    if df.empty:
        return []
    grouped = (
        df.groupby("unidade_gestora", dropna=False)[["empenhado", "pago"]]
        .sum()
        .reset_index()
        .sort_values("pago", ascending=False)
    )
    return [
        {
            "unidade_gestora": str(row["unidade_gestora"]),
            "empenhado": round(float(row["empenhado"]), 2),
            "pago": round(float(row["pago"]), 2),
        }
        for _, row in grouped.iterrows()
    ]


def group_expense_by_natureza(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Agrupa gastos por grupo da natureza da despesa."""
    df = _build_dataframe(payload)
    if df.empty:
        return []
    grouped = (
        df.groupby("natureza", dropna=False)[["empenhado", "pago"]]
        .sum()
        .reset_index()
        .sort_values("pago", ascending=False)
    )
    return [
        {
            "grupo": str(row["natureza"]),
            "empenhado": round(float(row["empenhado"]), 2),
            "pago": round(float(row["pago"]), 2),
        }
        for _, row in grouped.iterrows()
    ]


def rank_maiores_credores(payload: dict[str, Any]) -> tuple[list[dict[str, Any]], int]:
    """Ranqueia maiores credores por valor pago decrescente."""
    df = _build_dataframe(payload)
    if df.empty:
        return [], 0
    grouped = (
        df.groupby(["credor", "cnpj_cpf"], dropna=False)
        .agg(valor_pago=("pago", "sum"), qtd_empenhos=("numero", "count"))
        .reset_index()
        .sort_values("valor_pago", ascending=False)
    )
    lista = [
        {
            "nome": str(row["credor"]),
            "cnpj_cpf": str(row["cnpj_cpf"]),
            "valor_pago": round(float(row["valor_pago"]), 2),
            "qtd_empenhos": int(row["qtd_empenhos"]),
        }
        for _, row in grouped.iterrows()
    ]
    return lista, len(df)


def list_empenhos_detalhados(
    payload: dict[str, Any],
    *,
    credor_nome: str | None = None,
    funcao: str | None = None,
    secretaria: str | None = None,
    natureza: str | None = None,
    valor_minimo: float | None = None,
) -> tuple[list[dict[str, Any]], int, dict[str, float]]:
    """Filtra e ordena empenhos por valor pago desc, retornando também o agregado filtrado."""
    todos = [_extrair_campos_registro(reg) for reg in _iter_registros(payload)]
    total_periodo = len(todos)

    def _match(item: dict[str, Any]) -> bool:
        if credor_nome and credor_nome.lower() not in item["credor"].lower():
            return False
        if funcao and funcao.lower() not in item["funcao"].lower():
            return False
        if secretaria and secretaria.lower() not in item["unidade_gestora"].lower():
            return False
        if natureza and natureza.lower() not in item["natureza"].lower():
            return False
        if valor_minimo is not None and item["valores"]["pago"] < valor_minimo:
            return False
        return True

    filtrados = [item for item in todos if _match(item)]
    filtrados.sort(key=lambda x: x["valores"]["pago"], reverse=True)

    agregado = {
        "empenhado": round(sum(x["valores"]["empenhado"] for x in filtrados), 2),
        "liquidado": round(sum(x["valores"]["liquidado"] for x in filtrados), 2),
        "pago": round(sum(x["valores"]["pago"] for x in filtrados), 2),
        "restos_a_pagar": round(sum(x["valores"]["restos_a_pagar"] for x in filtrados), 2),
        "anulado": round(sum(x["valores"]["anulado"] for x in filtrados), 2),
    }

    limpos = [
        {
            "numero": x["numero"],
            "data_emissao": x["data_emissao"],
            "objeto_resumido": x["objeto_resumido"],
            "credor": x["credor"],
            "cnpj_cpf": x["cnpj_cpf"],
            "funcao": x["funcao"],
            "unidade_gestora": x["unidade_gestora"],
            "natureza": x["natureza"],
            "valores": x["valores"],
        }
        for x in filtrados
    ]
    return limpos, total_periodo, agregado


def audit_expense_anomalies(payload: dict[str, Any]) -> dict[str, Any]:
    """Executa auditoria determinística de 6 categorias de anomalias em despesas."""
    registros = list(_iter_registros(payload))
    por_numero: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    anulacoes: list[dict[str, Any]] = []

    pagamento_sem_liquidacao: list[dict[str, Any]] = []
    empenhos_sem_pagamento: list[dict[str, Any]] = []
    pagamento_acima_do_empenho: list[dict[str, Any]] = []
    restos_inscritos_sem_pagamento: list[dict[str, Any]] = []

    for reg in registros:
        flat = _extrair_campos_registro(reg)
        num = flat["numero"]
        por_numero[num].append(flat)

        emp_val = flat["valores"]["empenhado"]
        liq_val = flat["valores"]["liquidado"]
        pag_emp = flat["_pagamento_empenho"]
        pag_res = flat["_pagamento_restos"]
        restos_val = flat["valores"]["restos_a_pagar"]

        if pag_emp > 0 and liq_val == 0:
            pagamento_sem_liquidacao.append(
                {"numero": num, "credor": flat["credor"], "valor_pago": pag_emp}
            )
        if emp_val > 0 and pag_emp == 0 and pag_res == 0 and restos_val == 0:
            empenhos_sem_pagamento.append(
                {"numero": num, "credor": flat["credor"], "valor_empenhado": emp_val}
            )
        if emp_val > 0 and pag_emp > emp_val:
            pagamento_acima_do_empenho.append(
                {
                    "numero": num,
                    "credor": flat["credor"],
                    "empenhado": emp_val,
                    "pago": pag_emp,
                }
            )
        if restos_val > 0 and pag_res == 0:
            restos_inscritos_sem_pagamento.append(
                {"numero": num, "credor": flat["credor"], "valor_restos": restos_val}
            )

        for mov in reg.get("listMovimentos") or []:
            if isinstance(mov, dict) and mov.get("tipoMovimento") in TIPOS_ANULACAO:
                anulacoes.append(
                    {
                        "numero": num,
                        "tipo": mov.get("tipoMovimento"),
                        "valor": round(float(mov.get("valorMovimento") or 0.0), 2),
                    }
                )

    empenhos_duplicados = [
        {
            "numero": num,
            "qtd_registros": len(itens),
            "credores": sorted({x["credor"] for x in itens}),
        }
        for num, itens in por_numero.items()
        if num is not None and len(itens) > 1
    ]

    qtd = (
        len(empenhos_duplicados)
        + len(pagamento_sem_liquidacao)
        + len(empenhos_sem_pagamento)
        + len(pagamento_acima_do_empenho)
        + len(restos_inscritos_sem_pagamento)
        + len(anulacoes)
    )

    return {
        "total_empenhos": len(registros),
        "empenhos_duplicados": empenhos_duplicados[:50],
        "pagamento_sem_liquidacao": pagamento_sem_liquidacao[:50],
        "empenhos_sem_pagamento": empenhos_sem_pagamento[:50],
        "pagamento_acima_do_empenho": pagamento_acima_do_empenho[:50],
        "restos_inscritos_sem_pagamento": restos_inscritos_sem_pagamento[:50],
        "anulacoes": anulacoes[:50],
        "qtd_anomalias": qtd,
    }


def analyze_expense(payload: dict[str, Any], expected_year: int | None = None) -> dict[str, Any]:
    """Análise geral da despesa."""
    return {
        "integrity_check": validate_payload_integrity(payload, expected_year=expected_year),
        "expense_summary": calculate_expense_summary(payload),
        "by_function": group_expense_by_function(payload),
        "by_secretaria": group_expense_by_secretaria(payload),
    }
