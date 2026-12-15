import logging

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import SQLAlchemyError

from errors import PersistenceError

logger = logging.getLogger(__name__)

db = SQLAlchemy()


def commit(error_message):
    """Confirma a transação da sessão atual; em falha, desfaz e lança PersistenceError."""
    try:
        db.session.commit()
    except SQLAlchemyError as exc:
        db.session.rollback()
        logger.exception('Falha ao persistir: %s', error_message)
        raise PersistenceError(error_message) from exc


class PersistenceMixin:
    def save(self, error_message):
        db.session.add(self)
        commit(error_message)
        return self

    def remove(self, error_message):
        db.session.delete(self)
        commit(error_message)
