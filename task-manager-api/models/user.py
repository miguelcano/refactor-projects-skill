import hashlib
import hmac
import re

from werkzeug.security import check_password_hash, generate_password_hash

from database import PersistenceMixin, commit, db
from utils.clock import utcnow

ROLES = ('user', 'admin', 'manager')
DEFAULT_ROLE = 'user'
MIN_PASSWORD_LENGTH = 4
# Hashes gravados pela versão anterior (MD5 hexadecimal, sem salt).
LEGACY_HASH_PATTERN = re.compile(r'^[0-9a-f]{32}$')


class User(PersistenceMixin, db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'role': self.role,
            'active': self.active,
            'created_at': str(self.created_at),
        }

    def set_password(self, raw_password):
        self.password = generate_password_hash(raw_password)

    def has_legacy_password_hash(self):
        return bool(self.password) and LEGACY_HASH_PATTERN.match(self.password) is not None

    def check_password(self, raw_password):
        if self.has_legacy_password_hash():
            # Só verifica hashes antigos; o controller regrava com o hash seguro após o login.
            legacy = hashlib.md5(raw_password.encode(), usedforsecurity=False).hexdigest()
            return hmac.compare_digest(self.password, legacy)
        return check_password_hash(self.password, raw_password)

    @classmethod
    def find(cls, user_id):
        return db.session.get(cls, user_id)

    @classmethod
    def find_by_email(cls, email):
        return db.session.execute(db.select(cls).filter_by(email=email)).scalar_one_or_none()

    @classmethod
    def list_all(cls):
        return db.session.execute(db.select(cls).order_by(cls.id)).scalars().all()

    @classmethod
    def count(cls):
        return db.session.execute(db.select(db.func.count(cls.id))).scalar_one()

    def remove_with_tasks(self, task_model, error_message):
        """Apaga o usuário e as tasks dele na mesma transação."""
        task_model.delete_for_user(self.id)
        db.session.delete(self)
        commit(error_message)
