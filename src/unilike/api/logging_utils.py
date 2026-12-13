"""Request logging that never stores sensitive payloads."""

from __future__ import annotations

import logging
import re

_SENSITIVE = re.compile(
    r"(token|secret|password|authorization|reason|url|query|cookie)=?\S*",
    re.I,
)


class RedactingFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = _SENSITIVE.sub("[redacted]", record.msg)
        if record.args:
            record.args = tuple(
                _SENSITIVE.sub("[redacted]", a) if isinstance(a, str) else a
                for a in (record.args if isinstance(record.args, tuple) else (record.args,))
            )
        return True


def configure_api_logging() -> logging.Logger:
    logger = logging.getLogger("unilike.api")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))

        handler.addFilter(RedactingFilter())
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger
