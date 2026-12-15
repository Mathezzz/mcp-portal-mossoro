"""Validação estrita de entradas (com ToolError claro) e envelope padrão de resposta."""

import re
from datetime import date, datetime
from typing import Any

from fastmcp.exceptions import ToolError

from mcp_mossoro.config import TZ_SAO_PAULO

_MES_ANO_RE = re.compile(r"^(\d{2})/(\d{4})$")
_DATA_BR_RE = re.compile(r"^(\d{2})/(\d{2})/(\d{4})$")


def validar_mes_ano(valor: str, campo: str = "periodo") -> tuple[int, int]:
    """Valida string no formato MM/AAAA e retorna (ano, mes)."""
    if not isinstance(valor, str) or not valor.strip():
        raise ToolError(
            f"Parâmetro '{campo}' obrigatório e não pode ser vazio. "
            "Use o formato MM/AAAA (ex.: '01/2025')."
        )
    texto = valor.strip()
    match = _MES_ANO_RE.match(texto)
    if not match:
        raise ToolError(
            f"Parâmetro '{campo}' inválido: '{valor}'. "
            "Use exatamente o formato MM/AAAA com dois dígitos para o mês e quatro para o ano "
            "(ex.: '01/2025')."
        )
    mes = int(match.group(1))
    ano = int(match.group(2))
    if not (1 <= mes <= 12):
        raise ToolError(
            f"Mês inválido em '{campo}': '{valor}'. O mês deve estar entre 01 e 12 "
            "(ex.: '03/2025')."
        )
    if not (1900 <= ano <= 2100):
        raise ToolError(
            f"Ano inválido em '{campo}': '{valor}'. Informe um ano com 4 dígitos entre 1900 e 2100."
        )
    return ano, mes


def validar_intervalo_mes_ano(periodo_inicial: str, periodo_final: str) -> tuple[tuple[int, int], tuple[int, int]]:
    """Valida dois parâmetros MM/AAAA e garante periodo_inicial <= periodo_final."""
    ini = validar_mes_ano(periodo_inicial, "periodo_inicial")
    fim = validar_mes_ano(periodo_final, "periodo_final")
    if ini > fim:
        raise ToolError(
            f"Intervalo inválido: 'periodo_inicial' ({periodo_inicial}) é posterior a "
            f"'periodo_final' ({periodo_final}). Ajuste para que periodo_inicial <= periodo_final."
        )
    return ini, fim


def validar_data_br(valor: str, campo: str = "data") -> date:
    """Valida string no formato DD/MM/AAAA e retorna objeto date."""
    if not isinstance(valor, str) or not valor.strip():
        raise ToolError(
            f"Parâmetro '{campo}' obrigatório e não pode ser vazio. "
            "Use o formato DD/MM/AAAA (ex.: '01/07/2026')."
        )
    texto = valor.strip()
    match = _DATA_BR_RE.match(texto)
    if not match:
        raise ToolError(
            f"Parâmetro '{campo}' inválido: '{valor}'. "
            "Use o formato DD/MM/AAAA (ex.: '01/07/2026')."
        )
    dia, mes, ano = int(match.group(1)), int(match.group(2)), int(match.group(3))
    try:
        return date(ano, mes, dia)
    except ValueError as exc:
        raise ToolError(
            f"Data inexistente em '{campo}': '{valor}' ({exc}). "
            "Verifique o dia e o mês no formato DD/MM/AAAA."
        ) from exc


def validar_intervalo_datas(
    periodo_inicial: str,
    periodo_final: str,
    *,
    mesmo_mes: bool = False,
) -> tuple[date, date]:
    """Valida intervalo DD/MM/AAAA e opcionalmente exige mesmo mês calendário."""
    ini = validar_data_br(periodo_inicial, "periodo_inicial")
    fim = validar_data_br(periodo_final, "periodo_final")
    if ini > fim:
        raise ToolError(
            f"Intervalo inválido: 'periodo_inicial' ({periodo_inicial}) é posterior a "
            f"'periodo_final' ({periodo_final}). Ajuste para que periodo_inicial <= periodo_final."
        )
    if mesmo_mes and (ini.year, ini.month) != (fim.year, fim.month):
        raise ToolError(
            f"Período inválido para consulta no SAPL: 'periodo_inicial' ({periodo_inicial}) e "
            f"'periodo_final' ({periodo_final}) devem estar no mesmo mês calendário "
            "(ex.: '01/07/2026' a '31/07/2026'). Para consultar vários meses, faça uma chamada por mês."
        )
    return ini, fim


def validar_limite(limite: int, maximo: int = 200, campo: str = "limite") -> int:
    """Valida limite positivo e aplica teto máximo."""
    if not isinstance(limite, int) or isinstance(limite, bool):
        raise ToolError(
            f"Parâmetro '{campo}' inválido: esperado um número inteiro entre 1 e {maximo}."
        )
    if limite < 1:
        raise ToolError(
            f"Parâmetro '{campo}' deve ser maior ou igual a 1 (recebido: {limite})."
        )
    return min(limite, maximo)


def validar_nao_negativo(valor: int | float, campo: str) -> int | float:
    """Valida que um parâmetro numérico não é negativo."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise ToolError(f"Parâmetro '{campo}' deve ser numérico.")
    if valor < 0:
        raise ToolError(
            f"Parâmetro '{campo}' não pode ser negativo (recebido: {valor})."
        )
    return valor


def envelopar_resposta(
    dados: dict[str, Any],
    *,
    quantidade_registros: int,
    tempo_resposta_ms: float,
    cache_hit: bool = False,
    url: str | list[str] | None = None,
) -> dict[str, Any]:
    """Adiciona metadados padronizados (timestamp, tempo de resposta, contagem) à resposta."""
    resultado = dict(dados)
    resultado["consultado_em"] = datetime.now(TZ_SAO_PAULO).isoformat()
    resultado["tempo_resposta_ms"] = round(tempo_resposta_ms, 2)
    resultado["quantidade_registros"] = quantidade_registros
    resultado["cache_hit"] = cache_hit
    if url is not None and "url" not in resultado:
        resultado["url"] = url
    return resultado
