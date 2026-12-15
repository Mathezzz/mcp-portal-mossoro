"""Agregação e resumo de Licitações (API e-Publica /licitacao)."""

from collections import Counter
from typing import Any


def summarize_licitacoes(payload: dict[str, Any]) -> dict[str, Any]:
    """Resume registros de licitação extraindo vencedores sem despejar JSON bruto."""
    itens_resumidos: list[dict[str, Any]] = []
    por_situacao: Counter[str] = Counter()
    valor_estimado_total = 0.0

    for item in payload.get("registros") or []:
        reg = item.get("registro") if isinstance(item, dict) else None
        if not isinstance(reg, dict):
            continue
        lic = reg.get("licitacao") if isinstance(reg.get("licitacao"), dict) else reg
        situacao = str(lic.get("situacao") or reg.get("situacao") or "Não informada").strip()
        por_situacao[situacao] += 1

        valor_est = float(lic.get("valorEstimado") or lic.get("valorTotal") or 0.0)
        valor_estimado_total += valor_est

        vencedores_map: dict[str, float] = {}
        for item_lic in reg.get("listItens") or lic.get("listItens") or []:
            if not isinstance(item_lic, dict):
                continue
            for venc in item_lic.get("listVencedores") or []:
                if not isinstance(venc, dict):
                    continue
                if str(venc.get("situacao") or "").strip().lower() != "vencedor":
                    continue
                fornecedor = venc.get("fornecedor") or {}
                pessoa = fornecedor.get("pessoa") or {}
                nome = str(pessoa.get("nome") or venc.get("nomeFornecedor") or "Não informado").strip()
                val_venc = float(venc.get("valorTotal") or venc.get("valor") or 0.0)
                vencedores_map[nome] = round(vencedores_map.get(nome, 0.0) + val_venc, 2)

        objeto = str(lic.get("objeto") or "").strip()
        if len(objeto) > 220:
            objeto = objeto[:217] + "..."

        itens_resumidos.append(
            {
                "numero": lic.get("numero") or lic.get("numeroProcesso"),
                "modalidade": str((lic.get("modalidade") or {}).get("denominacao") or lic.get("modalidade") or "").strip(),
                "situacao": situacao,
                "data_abertura": str(lic.get("dataAbertura") or lic.get("dataPublicacao") or "").strip(),
                "objeto_resumido": objeto,
                "valor_estimado": round(valor_est, 2),
                "vencedores": [
                    {"nome": nome, "valor_total": val}
                    for nome, val in sorted(vencedores_map.items(), key=lambda x: x[1], reverse=True)
                ],
            }
        )

    return {
        "total_disponivel": payload.get("totalRegistros", len(itens_resumidos)),
        "resumo": {
            "por_situacao": dict(por_situacao),
            "valor_estimado_total": round(valor_estimado_total, 2),
        },
        "licitacoes": itens_resumidos,
    }
