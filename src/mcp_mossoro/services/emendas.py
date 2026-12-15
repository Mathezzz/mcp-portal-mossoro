"""Extração, filtragem e agregação de Emendas Parlamentares da Prefeitura de Mossoró."""

from collections import defaultdict
import re
from typing import Any

from mcp_mossoro.config import EMENDAS_URL


def _limpar_html(texto: str) -> str:
    sem_tags = re.sub(r"<[^>]+>", " ", texto)
    return re.sub(r"\s+", " ", sem_tags).strip()


def _parse_brl(valor_str: str) -> float:
    limpo = re.sub(r"[^\d,]", "", valor_str)
    if not limpo:
        return 0.0
    return float(limpo.replace(".", "").replace(",", ".")) if "," in limpo else float(limpo)


def parse_emendas_listagem(html: str) -> list[dict[str, Any]]:
    """Extrai linhas da tabela de emendas parlamentares."""
    tbody_match = re.search(r"<tbody[^>]*>(.*?)</tbody>", html, re.IGNORECASE | re.DOTALL)
    bloco = tbody_match.group(1) if tbody_match else html

    linhas = re.findall(r"<tr[^>]*>(.*?)</tr>", bloco, re.IGNORECASE | re.DOTALL)
    emendas: list[dict[str, Any]] = []

    for linha in linhas:
        colunas = re.findall(r"<td[^>]*>(.*?)</td>", linha, re.IGNORECASE | re.DOTALL)
        if len(colunas) < 7:
            continue

        link_match = re.search(r"/emendas/([A-Za-z0-9_=]+)", linha)
        id_emenda = link_match.group(1) if link_match else ""

        numero = _limpar_html(colunas[0])
        ano = _limpar_html(colunas[1])
        origem = _limpar_html(colunas[2])
        parlamentar = _limpar_html(colunas[3])
        funcao = _limpar_html(colunas[4])
        valor_previsto = _parse_brl(_limpar_html(colunas[5]))
        valor_realizado = _parse_brl(_limpar_html(colunas[6]))

        emendas.append(
            {
                "id_emenda": id_emenda,
                "numero": numero,
                "ano": ano,
                "origem": origem,
                "parlamentar": parlamentar,
                "funcao": funcao,
                "valor_previsto": valor_previsto,
                "valor_realizado": valor_realizado,
                "url_detalhe": f"{EMENDAS_URL}/{id_emenda}" if id_emenda else None,
            }
        )

    return emendas


def filtrar_e_agregar_emendas(
    emendas: list[dict[str, Any]],
    *,
    ano: str | None = None,
    origem: str | None = None,
    parlamentar: str | None = None,
    palavra_chave: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Filtra emendas e retorna agregações por origem e parlamentar."""
    filtradas: list[dict[str, Any]] = []
    for item in emendas:
        if ano and item["ano"] != str(ano).strip():
            continue
        if origem and origem.strip().lower() not in item["origem"].lower():
            continue
        if parlamentar and parlamentar.strip().lower() not in item["parlamentar"].lower():
            continue
        if palavra_chave:
            termo = palavra_chave.strip().lower()
            texto_busca = f"{item['numero']} {item['parlamentar']} {item['funcao']} {item['origem']}".lower()
            if termo not in texto_busca:
                continue
        filtradas.append(item)

    total_previsto = round(sum(e["valor_previsto"] for e in filtradas), 2)
    total_realizado = round(sum(e["valor_realizado"] for e in filtradas), 2)

    por_origem: dict[str, dict[str, Any]] = defaultdict(lambda: {"quantidade": 0, "valor_previsto": 0.0, "valor_realizado": 0.0})
    por_parlamentar: dict[str, dict[str, Any]] = defaultdict(lambda: {"quantidade": 0, "valor_previsto": 0.0, "valor_realizado": 0.0})

    for e in filtradas:
        orig = e["origem"] or "Não informado"
        por_origem[orig]["quantidade"] += 1
        por_origem[orig]["valor_previsto"] = round(por_origem[orig]["valor_previsto"] + e["valor_previsto"], 2)
        por_origem[orig]["valor_realizado"] = round(por_origem[orig]["valor_realizado"] + e["valor_realizado"], 2)

        parl = e["parlamentar"] or "Bancada/Comissão"
        por_parlamentar[parl]["quantidade"] += 1
        por_parlamentar[parl]["valor_previsto"] = round(por_parlamentar[parl]["valor_previsto"] + e["valor_previsto"], 2)
        por_parlamentar[parl]["valor_realizado"] = round(por_parlamentar[parl]["valor_realizado"] + e["valor_realizado"], 2)

    resumo = {
        "total_previsto": total_previsto,
        "total_realizado": total_realizado,
        "por_origem": dict(por_origem),
        "por_parlamentar": dict(por_parlamentar),
    }
    return filtradas, resumo


def parse_emenda_detalhe(html: str) -> dict[str, Any]:
    """Extrai campos principais do detalhamento de uma emenda parlamentar."""
    sem_scripts = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.IGNORECASE | re.DOTALL)
    texto = _limpar_html(sem_scripts)

    def _extrair_campo(rotulo: str, proximo: str | None = None) -> str | None:
        if proximo:
            m = re.search(rf"{rotulo}\s*:?\s*(.*?)\s*{proximo}", texto, re.IGNORECASE)
        else:
            m = re.search(rf"{rotulo}\s*:?\s*([^\n]+)", texto, re.IGNORECASE)
        return m.group(1).strip() if m else None

    objeto = _extrair_campo("Objeto", "Descrição") or _extrair_campo("Objeto")
    descricao = _extrair_campo("Descrição", "Tipo")
    modalidade = _extrair_campo("Modalidade de Repasse", "Fundamento")
    beneficiario = _extrair_campo("Beneficiário Efetivo", "Plano de trabalho")

    return {
        "objeto": objeto,
        "descricao": descricao,
        "modalidade_repasse": modalidade,
        "beneficiario_efetivo": beneficiario,
        "conteudo_resumido": texto[:2000] + ("..." if len(texto) > 2000 else ""),
    }


async def fetch_emendas_listagem(client: Any) -> tuple[list[dict[str, Any]], str, bool]:
    """Busca a listagem de emendas parlamentares no portal da Prefeitura."""
    html, cache_hit = await client.get_text(EMENDAS_URL)
    return parse_emendas_listagem(html), EMENDAS_URL, cache_hit


async def fetch_emenda_detalhe(client: Any, id_emenda: str) -> tuple[dict[str, Any], str, bool]:
    """Busca o detalhamento de uma emenda específica pelo id_emenda."""
    url = f"{EMENDAS_URL}/{id_emenda.strip()}"
    html, cache_hit = await client.get_text(url)
    return parse_emenda_detalhe(html), url, cache_hit
