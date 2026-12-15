"""Scraper HTML de Obras Públicas da Prefeitura de Mossoró e análise determinística de atrasos."""

import html
import re
from collections import Counter
from datetime import datetime
from typing import Any

from mcp_mossoro.config import OBRAS_URL, TZ_SAO_PAULO
from mcp_mossoro.http_client import PortalHttpClient
from mcp_mossoro.services.common import parse_moeda_br

_OBRAS_REFERER = "https://prefeiturademossoro.com.br/transparencia"
_TBODY_RE = re.compile(r"<tbody[^>]*>(.*?)</tbody>", re.DOTALL | re.IGNORECASE)
_TR_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
_TD_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.DOTALL | re.IGNORECASE)
_TAG_RE = re.compile(r"<[^>]+>")
_HREF_RE = re.compile(r'\bhref="([^"]*/transparencia/obras/\d+/[^"]*)"', re.IGNORECASE)
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_NA_VALUES = {"", "N/A", "–", "-", "--"}


def _limpar_celula(raw: str) -> str:
    sem_tags = _TAG_RE.sub(" ", raw)
    return re.sub(r"\s+", " ", html.unescape(sem_tags)).strip()


def _limpar_opcional(raw: str) -> str | None:
    val = _limpar_celula(raw)
    return None if val in _NA_VALUES else val


def _parse_numero(raw: str) -> int | None:
    val = _limpar_celula(raw)
    if not val:
        return None
    try:
        return int(float(val.replace(",", ".")))
    except ValueError:
        return None


def _normalizar_data_iso(raw: str | None) -> str | None:
    if not raw:
        return None
    texto = raw.strip()
    if _ISO_DATE_RE.match(texto):
        return texto
    m = re.match(r"^(\d{2})/(\d{2})/(\d{4})$", texto)
    if m:
        return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
    return None


def parse_obras_html(html_text: str) -> list[dict[str, Any]]:
    """Extrai a listagem de obras da tabela HTML do portal da Prefeitura."""
    tbody_match = _TBODY_RE.search(html_text)
    alvo = tbody_match.group(1) if tbody_match else html_text

    obras: list[dict[str, Any]] = []
    for row_html in _TR_RE.findall(alvo):
        cells = _TD_RE.findall(row_html)
        if len(cells) < 15:
            continue
        href_match = _HREF_RE.search(cells[14])
        url_docs = html.unescape(href_match.group(1)) if href_match else None

        obras.append(
            {
                "numero": _parse_numero(cells[0]),
                "objeto": _limpar_celula(cells[1]),
                "contratada": _limpar_celula(cells[2]),
                "numero_contrato": _limpar_celula(cells[3]),
                "status": _limpar_celula(cells[4]),
                "data_inicio_os": _limpar_opcional(cells[5]),
                "data_fim_vigencia": _limpar_opcional(cells[6]),
                "valor_total_contratado": parse_moeda_br(_limpar_celula(cells[7])),
                "valor_executado_pago": parse_moeda_br(_limpar_celula(cells[8])),
                "percentual_executado": parse_moeda_br(_limpar_celula(cells[9])),
                "motivo_paralisacao": _limpar_opcional(cells[10]),
                "responsavel_inexecucao": _limpar_opcional(cells[11]),
                "data_reinicio_prevista": _limpar_opcional(cells[12]),
                "disponibilizacao": _limpar_celula(cells[13]),
                "url_documentos": url_docs,
            }
        )
    return obras


def check_obra_delay_deterministic(
    obra: dict[str, Any],
    reference_date: str | None = None,
) -> dict[str, str] | None:
    """Avalia de forma determinística se há paralisação sem previsão ou possível atraso."""
    status_raw = str(obra.get("status") or "").strip()
    status_low = status_raw.lower()
    fim_iso = _normalizar_data_iso(obra.get("data_fim_vigencia"))
    reinicio_iso = _normalizar_data_iso(obra.get("data_reinicio_prevista"))

    if not fim_iso and not status_raw:
        return None
    if reinicio_iso:
        return None
    if status_low in {"concluída", "concluida", "concluído", "concluido"}:
        return None

    if status_low in {"paralisada", "paralisado"}:
        motivo = obra.get("motivo_paralisacao")
        detalhe = f" Motivo informado: {motivo}." if motivo and motivo not in _NA_VALUES else ""
        return {
            "severity": "warning",
            "title": "Obra paralisada sem previsão",
            "message": f"A obra consta como '{status_raw}' sem data prevista de reinício.{detalhe}",
        }

    ref_iso = reference_date or datetime.now(TZ_SAO_PAULO).date().isoformat()
    if fim_iso and fim_iso < ref_iso and status_low in {
        "em execução",
        "em execucao",
        "execução",
        "execucao",
        "",
    }:
        return {
            "severity": "warning",
            "title": "Possível atraso na obra",
            "message": (
                f"Vigência encerrada em {obra.get('data_fim_vigencia')} "
                f"(referência {ref_iso}) com status '{status_raw or 'não informado'}'."
            ),
        }
    return None


async def fetch_obras(client: PortalHttpClient) -> tuple[list[dict[str, Any]], str, bool]:
    """Busca e faz parsing da página de obras da Prefeitura."""
    html_text, final_url, cache_hit = await client.fetch_html(
        "GET",
        OBRAS_URL,
        referer=_OBRAS_REFERER,
    )
    return parse_obras_html(html_text), final_url, cache_hit


def filter_and_summarize_obras(
    obras: list[dict[str, Any]],
    *,
    status: str | None = None,
    disponibilizacao: str | None = None,
    termo: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Aplica filtros client-side e gera resumo agregado."""
    st_norm = status.strip().lower() if status else None
    disp_norm = disponibilizacao.strip().lower() if disponibilizacao else None
    termo_norm = termo.strip().lower() if termo else None

    filtradas: list[dict[str, Any]] = []
    por_status: Counter[str] = Counter()
    por_disp: Counter[str] = Counter()
    total_contratado = 0.0
    total_pago = 0.0
    qtd_alertas = 0

    for obra in obras:
        if st_norm and obra["status"].strip().lower() != st_norm:
            continue
        if disp_norm and obra["disponibilizacao"].strip().lower() != disp_norm:
            continue
        if termo_norm and (
            termo_norm not in obra["objeto"].lower()
            and termo_norm not in obra["contratada"].lower()
        ):
            continue

        alerta = check_obra_delay_deterministic(obra)
        item = dict(obra)
        if alerta:
            item["alerta_atraso"] = alerta
            qtd_alertas += 1

        filtradas.append(item)
        por_status[obra["status"] or "Não informado"] += 1
        por_disp[obra["disponibilizacao"] or "Não informado"] += 1
        total_contratado += obra["valor_total_contratado"] or 0.0
        total_pago += obra["valor_executado_pago"] or 0.0

    resumo = {
        "por_status": dict(por_status),
        "por_disponibilizacao": dict(por_disp),
        "valor_total_contratado": round(total_contratado, 2),
        "valor_total_pago": round(total_pago, 2),
        "qtd_alertas_atraso_ou_paralisacao": qtd_alertas,
    }
    return filtradas, resumo
