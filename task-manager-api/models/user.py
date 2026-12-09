import hashlib
import hmac

from werkzeug.security import check_password_hash, generate_password_hash

from database import db
from models.task import Task
from utils.clock import utcnow

USER_ROLES = ('user', 'admin', 'manager')
DEFAULT_ROLE = 'user'
PASSWORD_MIN_LENGTH = 4
_LEGACY_MD5_HEX_LENGTH = 32


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), default=DEFAULT_ROLE)
    active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)

    tasks = db.relationship('Task', back_populates='user', cascade='save-update, merge, delete',
                            order_by='Task.id')

    def to_dict(self):
        """Representação pública: nunca inclui o hash de senha."""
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

    def check_password(self, raw_password):
        """Valida a senha; hashes MD5 legados são aceitos uma vez e migrados (needs_rehash)."""
        if self._has_legacy_hash():
            legacy = hashlib.md5(raw_password.encode()).hexdigest()  # somente para migração
            return hmac.compare_digest(self.password, legacy)
        return check_password_hash(self.password, raw_password)

    def needs_rehash(self):
        return self._has_legacy_hash()

    def _has_legacy_hash(self):
        return len(self.password or '') == _LEGACY_MD5_HEX_LENGTH and '$' not in self.password

    # ------------------------------------------------------------ acesso a dados
    @classmethod
    def get_by_id(cls, user_id):
        return db.session.get(cls, user_id)

    @classmethod
    def get_by_email(cls, email):
        return db.session.execute(db.select(cls).filter_by(email=email)).scalar_one_or_none()

    @classmethod
    def count(cls):
        return db.session.scalar(db.select(db.func.count(cls.id)))

    @classmethod
    def list_with_task_stats(cls):
        """[(user, total_tasks, completed_tasks)] em uma única query."""
        done = db.func.coalesce(db.func.sum(db.case((Task.status == 'done', 1), else_=0)), 0)
        query = (db.select(cls, db.func.count(Task.id), done)
                 .outerjoin(Task, Task.user_id == cls.id)
                 .group_by(cls.id)
                 .order_by(cls.id))
        return db.session.execute(query).all()
