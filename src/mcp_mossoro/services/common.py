"""Utilitários compartilhados de validação de payload, truncamento e conversão monetária."""

import re
from typing import Any

from mcp_mossoro.config import MENSAGEM_SEM_REGISTROS


def limita_lista(itens: list[Any], limite: int, maximo: int) -> tuple[list[Any], bool]:
    """Trunca lista ao limite clampado em [1, maximo] e indica se houve truncamento."""
    alvo = max(1, min(int(limite or 0), maximo))
    return itens[:alvo], len(itens) > alvo


def parse_moeda_br(valor: Any) -> float | None:
    """Converte string monetária pt-BR ('R$ 1.234,56') ou número para float."""
    if valor is None:
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).strip()
    if not texto or texto in {"N/A", "–", "-", "--"}:
        return None
    limpo = re.sub(r"[R$\s%]", "", texto)
    if "," in limpo:
        limpo = limpo.replace(".", "").replace(",", ".")
    try:
        return float(limpo)
    except ValueError:
        return None


def payload_esta_vazio(payload: dict[str, Any]) -> bool:
    """Verifica se o payload e-Publica não contém registros."""
    return payload.get("totalRegistros", 0) == 0 or not payload.get("registros")


def injetar_mensagem_vazio(resultado: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    """Injeta MENSAGEM_SEM_REGISTROS quando o payload vier vazio."""
    if payload_esta_vazio(payload) and "mensagem" not in resultado:
        resultado["mensagem"] = MENSAGEM_SEM_REGISTROS
    return resultado


def validate_payload_integrity(
    payload: dict[str, Any],
    expected_year: int | None = None,
) -> dict[str, Any]:
    """Verifica integridade de contagem e exercício fiscal do payload e-Publica."""
    raw_items = payload.get("registros") or []
    registros = [
        item["registro"]
        for item in raw_items
        if isinstance(item, dict) and isinstance(item.get("registro"), dict)
    ]
    received = len(registros)
    expected = payload.get("totalRegistros")

    is_truncated = False
    if expected is None:
        status = "WARNING_MISSING_TOTAL_REGISTROS"
    elif isinstance(expected, int) and received < expected:
        is_truncated = True
        status = "WARNING_TRUNCATED_PAYLOAD"
    else:
        status = "OK"

    anos_exercicio: set[int] = set()
    anos_data: set[int] = set()

    for reg in registros:
        ex_obj = reg.get("exercicio") or {}
        ex_val = str(ex_obj.get("exercicio") or "").strip()
        if len(ex_val) >= 4 and ex_val[:4].isdigit():
            anos_exercicio.add(int(ex_val[:4]))

        for mov in reg.get("listMovimentos") or []:
            if not isinstance(mov, dict):
                continue
            dt = str(mov.get("dataMovimento") or "").strip()
            if len(dt) >= 4 and dt[:4].isdigit():
                anos_data.add(int(dt[:4]))

    year_mismatch = False
    if anos_exercicio and anos_data and anos_exercicio != anos_data:
        year_mismatch = True
    if expected_year is not None and anos_exercicio and expected_year not in anos_exercicio:
        year_mismatch = True

    if year_mismatch:
        status = "WARNING_YEAR_MISMATCH" if status == "OK" else f"{status}_YEAR_MISMATCH"

    return {
        "status": status,
        "expected_registros": expected,
        "received_registros": received,
        "is_truncated": is_truncated,
        "year_mismatch": year_mismatch,
        "anos_exercicio": sorted(anos_exercicio),
        "anos_movimentos": sorted(anos_data),
    }
