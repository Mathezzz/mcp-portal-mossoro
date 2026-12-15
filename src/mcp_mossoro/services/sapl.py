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


# --- Sessões Plenárias (Pautas e Atas) ---

def _limpar_html(texto: str) -> str:
    """Remove tags HTML e normaliza espaços."""
    import re
    sem_tags = re.sub(r"<[^>]+>", " ", texto)
    return re.sub(r"\s+", " ", sem_tags).strip()


def parse_sessoes_plenarias(
    html: str,
    data_inicio: str | None = None,
    data_fim: str | None = None,
) -> list[dict[str, Any]]:
    """Extrai sessões plenárias (cod_sessao_plen, título, data) do HTML do SAPL."""
    from datetime import datetime
    import re

    dt_inicio = datetime.strptime(data_inicio, "%d/%m/%Y").date() if data_inicio else None
    dt_fim = datetime.strptime(data_fim, "%d/%m/%Y").date() if data_fim else None

    padrao = re.compile(
        r'href=["\'][^"\']*cod_sessao_plen=(\d+)[^"\']*["\'][^>]*>(.*?)</a>',
        re.IGNORECASE | re.DOTALL,
    )
    sessoes: list[dict[str, Any]] = []
    vistos: set[str] = set()

    for cod, texto_raw in padrao.findall(html):
        if cod in vistos:
            continue
        vistos.add(cod)
        titulo = _limpar_html(texto_raw)
        m_data = re.search(r"(\d{2}/\d{2}/\d{4})", titulo)
        data_str = m_data.group(1) if m_data else None

        if data_str and (dt_inicio or dt_fim):
            try:
                dt_sessao = datetime.strptime(data_str, "%d/%m/%Y").date()
            except ValueError:
                dt_sessao = None
            if dt_sessao:
                if dt_inicio and dt_sessao < dt_inicio:
                    continue
                if dt_fim and dt_sessao > dt_fim:
                    continue

        sessoes.append(
            {
                "cod_sessao_plen": cod,
                "titulo": titulo,
                "data": data_str,
                "url": f"https://sistema.mossoro.rn.leg.br/consultas/sessao_plenaria/sessao_plenaria_mostrar_proc?cod_sessao_plen={cod}",
            }
        )

    return sessoes


def parse_detalhes_sessao(html: str) -> str:
    """Extrai resumo textual limpo da pauta/ata de uma sessão plenária."""
    import re

    sem_scripts = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.IGNORECASE | re.DOTALL)
    texto = _limpar_html(sem_scripts)
    return texto[:1500] + ("..." if len(texto) > 1500 else "")


async def fetch_sessoes_plenarias(
    client: Any,
    data_inicio: str | None = None,
    data_fim: str | None = None,
    incluir_detalhes: bool = True,
    limite: int = 10,
) -> tuple[list[dict[str, Any]], str, bool]:
    """Busca sessões plenárias no SAPL e opcionalmente seus detalhes."""
    from mcp_mossoro.config import SAPL_SESSAO_DETALHE_URL, SAPL_SESSOES_URL

    html, cache_hit = await client.get_text(SAPL_SESSOES_URL)
    sessoes = parse_sessoes_plenarias(html, data_inicio=data_inicio, data_fim=data_fim)[:limite]

    if incluir_detalhes:
        for sessao in sessoes:
            detalhe_url = f"{SAPL_SESSAO_DETALHE_URL}?cod_sessao_plen={sessao['cod_sessao_plen']}"
            try:
                det_html, _ = await client.get_text(detalhe_url)
                sessao["resumo_pauta_ata"] = parse_detalhes_sessao(det_html)
            except Exception:
                sessao["resumo_pauta_ata"] = None

    return sessoes, SAPL_SESSOES_URL, cache_hit
