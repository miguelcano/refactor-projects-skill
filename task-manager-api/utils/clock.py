from datetime import datetime, timezone


def utcnow():
    """Data/hora atual em UTC, sem tzinfo (compatível com as colunas DateTime existentes)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
