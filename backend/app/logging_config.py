"""
Structured logging yapılandırması.
"""

import logging
import structlog

def setup_logging(env: str = "development") -> None:
    """Logging'i yapılandır — development: console, production: JSON."""

    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
    ]

    if env == "production":
        processors = shared_processors + [
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer(),
        ]
    else:
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer(colors=True),
        ]

    structlog.configure(
        processors=processors,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Python stdlib logging'i de structlog'a yönlendir
    logging.basicConfig(
        format="%(message)s",
        level=logging.INFO,
    )


def get_logger(name: str = __name__):
    """Modül-level logger oluştur."""
    return structlog.get_logger(name)
