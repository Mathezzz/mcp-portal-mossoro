"""Testes de validação de parâmetros, envelope de resposta e configuração de logger."""

import json
import logging
import time
from datetime import date

import pytest
from fastmcp.exceptions import ToolError

from mcp_mossoro.logging_config import CloudLoggingJsonFormatter, setup_logging
from mcp_mossoro.models import (
    envelopar_resposta,
    validar_data_br,
    validar_intervalo_datas,
    validar_intervalo_mes_ano,
    validar_limite,
    validar_mes_ano,
    validar_nao_negativo,
)


def test_validar_mes_ano_sucesso():
    assert validar_mes_ano("01/2025") == (2025, 1)
    assert validar_mes_ano(" 12/2026 ") == (2026, 12)


@pytest.mark.parametrize("valor", ["", "2025-01", "1/2025", "13/2025", "00/2025", "ab/cdef"])
def test_validar_mes_ano_invalido_gera_mensagem_clara(valor: str):
    with pytest.raises(ToolError) as exc:
        validar_mes_ano(valor, "periodo_inicial")
    msg = str(exc.value)
    assert "periodo_inicial" in msg
    assert "MM/AAAA" in msg or "Mês inválido" in msg


def test_validar_intervalo_mes_ano_invertido():
    with pytest.raises(ToolError, match="posterior"):
        validar_intervalo_mes_ano("06/2025", "01/2025")


def test_validar_data_br_sucesso_e_erro():
    assert validar_data_br("01/07/2026") == date(2026, 7, 1)
    with pytest.raises(ToolError, match="DD/MM/AAAA"):
        validar_data_br("2026-07-01", "periodo_inicial")
    with pytest.raises(ToolError, match="inexistente"):
        validar_data_br("31/02/2026", "periodo_inicial")


def test_validar_intervalo_datas_mesmo_mes():
    ini, fim = validar_intervalo_datas("01/07/2026", "31/07/2026", mesmo_mes=True)
    assert ini < fim
    with pytest.raises(ToolError, match="mesmo mês calendário"):
        validar_intervalo_datas("01/07/2026", "05/08/2026", mesmo_mes=True)


def test_validar_limite_e_nao_negativo():
    assert validar_limite(50, 200) == 50
    assert validar_limite(999, 200) == 200
    with pytest.raises(ToolError, match="maior ou igual a 1"):
        validar_limite(0, 200)
    assert validar_nao_negativo(10.5, "valor_minimo") == 10.5
    with pytest.raises(ToolError, match="negativo"):
        validar_nao_negativo(-1, "valor_minimo")


def test_envelopar_resposta_inclui_metadados():
    t0 = time.perf_counter()
    resp = envelopar_resposta(
        {"receitas": [{"codigo": 1}]},
        quantidade_registros=1,
        tempo_resposta_ms=(time.perf_counter() - t0) * 1000,
        cache_hit=True,
        url="https://exemplo",
    )
    assert "consultado_em" in resp
    assert resp["consultado_em"].endswith("-03:00")
    assert isinstance(resp["tempo_resposta_ms"], float)
    assert resp["quantidade_registros"] == 1
    assert resp["cache_hit"] is True
    assert resp["url"] == "https://exemplo"


def test_cloud_logging_formatter_produz_json_estruturado():
    formatter = CloudLoggingJsonFormatter()
    record = logging.LogRecord(
        name="mcp_mossoro.test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="Teste estruturado",
        args=(),
        exc_info=None,
    )
    record.tool = "get_receita_analise"
    record.duration_ms = 12.5
    parsed = json.loads(formatter.format(record))
    assert parsed["severity"] == "INFO"
    assert parsed["message"] == "Teste estruturado"
    assert parsed["tool"] == "get_receita_analise"
    assert parsed["duration_ms"] == 12.5


def test_setup_logging_local_cria_pasta_logs(tmp_path, monkeypatch):
    monkeypatch.setenv("LOG_FORMAT", "text")
    monkeypatch.setenv("LOG_DIR", str(tmp_path / "logs_teste"))
    from mcp_mossoro.config import get_settings

    get_settings.cache_clear()
    logger = setup_logging(force=True)
    logger.info("Teste arquivo local")
    assert (tmp_path / "logs_teste" / "mcp_mossoro.log").is_file()
    for h in list(logger.handlers):
        h.close()
        logger.removeHandler(h)
    get_settings.cache_clear()
