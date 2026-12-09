"""Structured logging that never records request bodies or sensitive fields."""
import json
import logging
import re
import sys

SENSITIVE_KEYS = re.compile(r"(password|token|secret|body|content|note|journal|message|answer|response)", re.I)


class RedactingJsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        data = {"level": record.levelname, "logger": record.name, "msg": record.getMessage(), "time": self.formatTime(record)}
        extra = getattr(record, "extra_fields", None)
        if isinstance(extra, dict):
            for k, v in extra.items():
                data[k] = "[redacted]" if SENSITIVE_KEYS.search(k) else v
        if record.exc_info:
            data["exc_type"] = record.exc_info[0].__name__ if record.exc_info[0] else None
        return json.dumps(data, default=str)


def setup_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(RedactingJsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)
    # Uvicorn access logs include query strings; keep them but they never contain bodies.
    logging.getLogger("uvicorn.access").handlers = [handler]


def log_event(logger: logging.Logger, msg: str, **fields) -> None:
    logger.info(msg, extra={"extra_fields": fields})
