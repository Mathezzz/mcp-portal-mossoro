"""Configuração de logging local (pasta logs/ + stderr) e Cloud Logging (JSON)."""

import json
import logging
import os
import sys
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

from mcp_mossoro.config import TZ_SAO_PAULO, get_settings

_RESERVED_RECORD_KEYS = {
    "name",
    "msg",
    "args",
    "levelname",
    "levelno",
    "pathname",
    "filename",
    "module",
    "exc_info",
    "exc_text",
    "stack_info",
    "lineno",
    "funcName",
    "created",
    "msecs",
    "relativeCreated",
    "thread",
    "threadName",
    "processName",
    "process",
    "message",
    "taskName",
}


class CloudLoggingJsonFormatter(logging.Formatter):
    """Formata logs como JSON estruturado compatível com Google Cloud Logging."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(TZ_SAO_PAULO).isoformat(),
            "severity": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key, value in record.__dict__.items():
            if key not in _RESERVED_RECORD_KEYS and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def _use_json_format(log_format: str) -> bool:
    fmt = log_format.strip().lower()
    if fmt == "json":
        return True
    if fmt == "text":
        return False
    return bool(os.getenv("K_SERVICE") or os.getenv("CLOUD_RUN_JOB"))


def setup_logging(force: bool = False) -> logging.Logger:
    """Configura o logger raiz da aplicação exclusivamente em stderr (e arquivo local)."""
    settings = get_settings()
    logger = logging.getLogger("mcp_mossoro")
    if logger.handlers and not force:
        return logger

    logger.handlers.clear()
    level = getattr(logging, settings.log_level.upper(), logging.INFO)
    logger.setLevel(level)
    logger.propagate = False

    is_json = _use_json_format(settings.log_format)

    stderr_handler = logging.StreamHandler(sys.stderr)
    stderr_handler.setLevel(level)
    if is_json:
        stderr_handler.setFormatter(CloudLoggingJsonFormatter())
    else:
        stderr_handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
    logger.addHandler(stderr_handler)

    if not is_json:
        log_dir = Path(settings.log_dir)
        log_dir.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            log_dir / "mcp_mossoro.log",
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(
            logging.Formatter(
                fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        logger.addHandler(file_handler)

    return logger


def get_logger(name: str = "mcp_mossoro") -> logging.Logger:
    """Obtém logger filho já configurado."""
    setup_logging()
    return logging.getLogger(name)
