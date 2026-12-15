"""Testes unitários offline para a tool get_sessoes_plenarias."""

from mcp_mossoro.services.sapl import parse_detalhes_sessao, parse_sessoes_plenarias

HTML_LISTAGEM_MOCK = """
<html><body>
  <a href="sessao_plenaria_mostrar_proc?cod_sessao_plen=1322">10ª Sessão Ordinária - 15/12/2026</a>
  <a href="sessao_plenaria_mostrar_proc?cod_sessao_plen=1321">9ª Sessão Ordinária - 08/12/2026</a>
  <a href="sessao_plenaria_mostrar_proc?cod_sessao_plen=1320">8ª Sessão Extraordinária - 01/12/2026</a>
</body></html>
"""


def test_parse_sessoes_plenarias_filtra_por_data() -> None:
    sessoes = parse_sessoes_plenarias(
        HTML_LISTAGEM_MOCK,
        data_inicio="05/12/2026",
        data_fim="15/12/2026",
    )
    assert len(sessoes) == 2
    assert sessoes[0]["cod_sessao_plen"] == "1322"
    assert sessoes[1]["cod_sessao_plen"] == "1321"


def test_parse_detalhes_sessao_remove_scripts_e_tags() -> None:
    html = "<html><script>alert(1)</script><body><h1>Ordem do Dia</h1><p>PL 10/2026 aprovado.</p></body></html>"
    texto = parse_detalhes_sessao(html)
    assert "alert(1)" not in texto
    assert "Ordem do Dia" in texto
    assert "PL 10/2026 aprovado." in texto
