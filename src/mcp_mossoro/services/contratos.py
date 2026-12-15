"""Agregação e resumo de Contratos (API e-Publica /contrato)."""

from collections import Counter
from typing import Any


def summarize_contratos(payload: dict[str, Any]) -> dict[str, Any]:
    """Resume contratos calculando valor total dos itens (evita confundir parcela mensal com total)."""
    contratos_resumidos: list[dict[str, Any]] = []
    por_situacao: Counter[str] = Counter()
    valor_total_somado = 0.0

    for item in payload.get("registros") or []:
        reg = item.get("registro") if isinstance(item, dict) else None
        if not isinstance(reg, dict):
            continue
        contrato = reg.get("contrato") if isinstance(reg.get("contrato"), dict) else reg
        situacao = str(contrato.get("situacao") or reg.get("situacao") or "Não informada").strip()
        por_situacao[situacao] += 1

        fornecedor = contrato.get("fornecedor") or reg.get("fornecedor") or {}
        pessoa = fornecedor.get("pessoa") or {}
        contratado = str(pessoa.get("nome") or contrato.get("nomeContratado") or "Não informado").strip()
        cnpj_cpf = str(pessoa.get("cnpjCpf") or pessoa.get("cpfCnpj") or "").strip()

        list_itens = reg.get("listItens") or contrato.get("listItens") or []
        valor_itens = sum(
            float(it.get("valorTotal") or 0.0)
            for it in list_itens
            if isinstance(it, dict)
        )
        valor_parcela = float(contrato.get("valorTotal") or 0.0)
        valor_efetivo = valor_itens if valor_itens > 0 else valor_parcela
        valor_total_somado += valor_efetivo

        objeto = str(contrato.get("objeto") or "").strip()
        if len(objeto) > 220:
            objeto = objeto[:217] + "..."

        contratos_resumidos.append(
            {
                "numero": contrato.get("numero"),
                "situacao": situacao,
                "contratado": contratado,
                "cnpj_cpf": cnpj_cpf,
                "data_inicio": str(contrato.get("dataInicioVigencia") or contrato.get("dataAssinatura") or "").strip(),
                "data_fim": str(contrato.get("dataFimVigencia") or "").strip(),
                "objeto_resumido": objeto,
                "valor_parcela": round(valor_parcela, 2),
                "valor_total_itens": round(valor_itens, 2),
                "qtd_itens": len(list_itens),
            }
        )

    return {
        "total_disponivel": payload.get("totalRegistros", len(contratos_resumidos)),
        "resumo": {
            "por_situacao": dict(por_situacao),
            "valor_total_somado": round(valor_total_somado, 2),
        },
        "contratos": contratos_resumidos,
    }
