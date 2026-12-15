"""Scraper HTML ao vivo do SAPL da Câmara Municipal de Mossoró."""

import html
import re
from collections import Counter
from typing import Any

from mcp_mossoro.config import SAPL_URL
from mcp_mossoro.http_client import PortalHttpClient

TIPO_MATERIA_LABEL: dict[str, str] = {
    "IND": "indicações",
    "REQ": "requerimentos",
    "PDL": "projeto de decreto legislativo",
    "PLOL": "projeto de lei ordinária legislativa",
    "EMP": "emendas",
    "EALDO": "emenda à LDO",
    "EA": "emenda de apropriação",
    "EIMP": "emenda impositiva",
    "PLOE": "projeto de lei ordinária executivo",
    "ESP": "emenda ao substitutivo",
    "PRE": "projeto de resolução",
    "EMLDO": "emenda à LDO",
    "PLCE": "projeto de lei complementar executivo",
    "ESSLD": "emenda ao substitutivo à LDO",
    "PLCL": "projeto de lei complementar legislativo",
    "SUBEM": "subemenda",
    "REN": "renúncia",
    "VETO": "veto",
    "DESCONHECIDO": "outros",
}

_TR_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.DOTALL | re.IGNORECASE)
_TD_RE = re.compile(r'<td\s+class=["\']?form-list["\']?[^>]*>(.*?)</td>', re.DOTALL | re.IGNORECASE)
_BR_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)
_TAG_RE = re.compile(r"<[^>]+>")
_MATERIA_RE = re.compile(r"([A-Z]+)\s+(\d+)\s*/\s*(\d+)")


def _limpar_html(texto: str) -> str:
    sem_br = _BR_RE.sub(" ", texto)
    sem_tags = _TAG_RE.sub("", sem_br)
    return html.unescape(sem_tags).strip()


def parse_sapl_html(html_text: str) -> list[dict[str, str]]:
    """Extrai registros de matérias legislativas do HTML do relatório SAPL."""
    materias: list[dict[str, str]] = []
    for row_html in _TR_RE.findall(html_text):
        cells = _TD_RE.findall(row_html)
        if len(cells) != 5:
            continue
        protocolo, data, autor, materia_raw, assunto = (_limpar_html(c) for c in cells)
        match = _MATERIA_RE.search(materia_raw)
        if match:
            tipo, numero, ano = match.group(1), match.group(2), match.group(3)
        else:
            tipo, numero, ano = materia_raw, "", ""
        materias.append(
            {
                "protocolo": protocolo,
                "data": data,
                "autor": autor,
                "tipo": tipo,
                "numero": numero,
                "ano": ano,
                "assunto": assunto,
            }
        )
    return materias


async def fetch_relatorio_sapl(
    client: PortalHttpClient,
    periodo_inicial: str,
    periodo_final: str,
) -> tuple[list[dict[str, str]], str, bool]:
    """Consulta o relatório do SAPL para um único mês calendário."""
    html_text, final_url, cache_hit = await client.fetch_html(
        "POST",
        SAPL_URL,
        referer=SAPL_URL,
        data={"dt_apres": periodo_inicial, "dt_apres2": periodo_final},
    )
    return parse_sapl_html(html_text), final_url, cache_hit


def summarize_sapl_materias(
    materias: list[dict[str, str]],
    *,
    tipo_materia: str = "TODOS",
    vereador: str | None = None,
) -> tuple[list[dict[str, str]], dict[str, int], dict[str, int]]:
    """Filtra por tipo/vereador e agrega contagens por vereador e por tipo."""
    tipo_norm = tipo_materia.strip().upper()
    vereador_norm = vereador.strip().lower() if vereador else None

    filtradas = []
    for m in materias:
        if tipo_norm != "TODOS" and m["tipo"].upper() != tipo_norm:
            continue
        if vereador_norm and vereador_norm not in m["autor"].lower():
            continue
        filtradas.append(m)

    por_vereador = dict(Counter(m["autor"] for m in filtradas).most_common())
    por_tipo = dict(Counter(m["tipo"] for m in filtradas).most_common())
    return filtradas, por_vereador, por_tipo
