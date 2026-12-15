"""Testes unitários offline para as tools de Emendas Parlamentares."""

from mcp_mossoro.services.emendas import (
    filtrar_e_agregar_emendas,
    parse_emenda_detalhe,
    parse_emendas_listagem,
)

HTML_LISTAGEM_MOCK = """
<html><body><table><tbody>
  <tr>
    <td>40910002</td><td>2026</td><td>Federal</td><td>Zenaide Maia</td><td></td>
    <td>R$ 1.816.488,00</td><td>R$ 0,00</td>
    <td><a href="/transparencia/receitas/emendas/MTIx">Visualizar</a></td>
  </tr>
  <tr>
    <td>A1</td><td>2026</td><td>Municipal</td><td>Vereador Teste</td><td></td>
    <td>R$ 100.000,00</td><td>R$ 100.000,00</td>
    <td><a href="/transparencia/receitas/emendas/Nzc=">Visualizar</a></td>
  </tr>
</tbody></tbody></table></body></html>
"""


def test_parse_e_agregacao_emendas() -> None:
    emendas = parse_emendas_listagem(HTML_LISTAGEM_MOCK)
    assert len(emendas) == 2
    assert emendas[0]["id_emenda"] == "MTIx"
    assert emendas[1]["id_emenda"] == "Nzc="

    filtradas, resumo = filtrar_e_agregar_emendas(emendas, origem="Municipal")
    assert len(filtradas) == 1
    assert resumo["total_previsto"] == 100000.0
    assert resumo["total_realizado"] == 100000.0
    assert "Municipal" in resumo["por_origem"]


def test_parse_emenda_detalhe() -> None:
    html = (
        "<html><body>"
        "Objeto: Construção de UBS no bairro Belo Horizonte "
        "Descrição: Estruturação da atenção primária "
        "Tipo da emenda: Individual "
        "Modalidade de Repasse: Especial (PIX) "
        "Fundamento: LOA 2026 "
        "Beneficiário Efetivo: FUNDO MUNICIPAL DE SAUDE "
        "Plano de trabalho: Aprovado"
        "</body></html>"
    )
    detalhe = parse_emenda_detalhe(html)
    assert "Construção de UBS" in (detalhe["objeto"] or "")
    assert "Especial (PIX)" in (detalhe["modalidade_repasse"] or "")
    assert "FUNDO MUNICIPAL DE SAUDE" in (detalhe["beneficiario_efetivo"] or "")
