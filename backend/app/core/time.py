"""Fechas siempre en UTC y sin zona (asi las guarda MariaDB)."""

from datetime import UTC, datetime


def utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def to_epoch(value: datetime) -> float:
    return value.replace(tzinfo=UTC).timestamp()
