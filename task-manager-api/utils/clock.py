from datetime import datetime, timezone


def utcnow():
    """Data/hora atual em UTC, sem tzinfo (formato já gravado no banco)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
