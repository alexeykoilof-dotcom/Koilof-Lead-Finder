from __future__ import annotations

import logging

import structlog


SECRET_HINTS = ("key", "token", "password", "secret")


def _redact_secrets(_, __, event_dict):
    for key in list(event_dict):
        if any(hint in key.lower() for hint in SECRET_HINTS):
            event_dict[key] = "[redacted]"
    return event_dict


def configure_logging() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    structlog.configure(
        processors=[
            _redact_secrets,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        cache_logger_on_first_use=True,
    )

