from sqlalchemy import case, func
from sqlalchemy.orm import joinedload

from database import PersistenceMixin, db
from utils.clock import utcnow

TASK_STATUSES = ('pending', 'in_progress', 'done', 'cancelled')
CLOSED_STATUSES = ('done', 'cancelled')
DONE_STATUS = 'done'
DEFAULT_STATUS = 'pending'
PRIORITY_MIN = 1
PRIORITY_MAX = 5
DEFAULT_PRIORITY = 3
HIGH_PRIORITY_MAX = 2
PRIORITY_LABELS = {1: 'critical', 2: 'high', 3: 'medium', 4: 'low', 5: 'minimal'}
TITLE_MIN_LENGTH = 3
TITLE_MAX_LENGTH = 200
TAG_SEPARATOR = ','


def _optional_str(value):
    return str(value) if value else None


class Task(PersistenceMixin, db.Model):
    __tablename__ = 'tasks'

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(TITLE_MAX_LENGTH), nullable=False)
    description = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(50), default=DEFAULT_STATUS)
    priority = db.Column(db.Integer, default=DEFAULT_PRIORITY)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)
    due_date = db.Column(db.DateTime, nullable=True)
    tags = db.Column(db.String(500), nullable=True)

    user = db.relationship('User', backref='tasks')
    category = db.relationship('Category', backref='tasks')

    # --- regras da entidade -------------------------------------------------

    def is_overdue(self, now=None):
        now = now or utcnow()
        return self.due_date is not None and self.due_date < now and self.status not in CLOSED_STATUSES

    @staticmethod
    def join_tags(tags):
        return TAG_SEPARATOR.join(tags) if isinstance(tags, list) else tags

    # --- serialização -------------------------------------------------------

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'user_id': self.user_id,
            'category_id': self.category_id,
            'created_at': str(self.created_at),
            'updated_at': str(self.updated_at),
            'due_date': _optional_str(self.due_date),
            'tags': self.tags.split(TAG_SEPARATOR) if self.tags else [],
        }

    def to_detail_dict(self):
        return {**self.to_dict(), 'overdue': self.is_overdue()}

    def to_list_dict(self):
        return {
            **self.to_detail_dict(),
            'user_name': self.user.name if self.user else None,
            'category_name': self.category.name if self.category else None,
        }

    def to_user_summary_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'created_at': str(self.created_at),
            'due_date': _optional_str(self.due_date),
            'overdue': self.is_overdue(),
        }

    # --- consultas ----------------------------------------------------------

    @classmethod
    def find(cls, task_id):
        return db.session.get(cls, task_id)

    @classmethod
    def _all(cls, statement):
        return db.session.execute(statement.order_by(cls.id)).scalars().all()

    @classmethod
    def list_with_relations(cls):
        return cls._all(db.select(cls).options(joinedload(cls.user), joinedload(cls.category)))

    @classmethod
    def list_for_user(cls, user_id):
        return cls._all(db.select(cls).where(cls.user_id == user_id))

    @classmethod
    def search(cls, text=None, status=None, priority=None, user_id=None):
        statement = db.select(cls)
        if text:
            pattern = f'%{text}%'
            statement = statement.where(db.or_(cls.title.like(pattern), cls.description.like(pattern)))
        if status:
            statement = statement.where(cls.status == status)
        if priority is not None:
            statement = statement.where(cls.priority == priority)
        if user_id is not None:
            statement = statement.where(cls.user_id == user_id)
        return cls._all(statement)

    @classmethod
    def _overdue_clause(cls, now):
        return db.and_(cls.due_date.is_not(None), cls.due_date < now, cls.status.not_in(CLOSED_STATUSES))

    @classmethod
    def list_overdue(cls, now):
        return cls._all(db.select(cls).where(cls._overdue_clause(now)))

    @classmethod
    def count(cls, *conditions):
        statement = db.select(func.count(cls.id))
        if conditions:
            statement = statement.where(*conditions)
        return db.session.execute(statement).scalar_one()

    @classmethod
    def count_overdue(cls, now):
        return cls.count(cls._overdue_clause(now))

    @classmethod
    def count_created_since(cls, since):
        return cls.count(cls.created_at >= since)

    @classmethod
    def count_completed_since(cls, since):
        return cls.count(cls.status == DONE_STATUS, cls.updated_at >= since)

    @classmethod
    def _count_grouped_by(cls, column):
        rows = db.session.execute(db.select(column, func.count(cls.id)).group_by(column)).all()
        return {key: total for key, total in rows}

    @classmethod
    def count_by_status(cls):
        return cls._count_grouped_by(cls.status)

    @classmethod
    def count_by_priority(cls):
        return cls._count_grouped_by(cls.priority)

    @classmethod
    def count_by_user(cls):
        return cls._count_grouped_by(cls.user_id)

    @classmethod
    def count_by_category(cls):
        return cls._count_grouped_by(cls.category_id)

    @classmethod
    def completion_by_user(cls):
        """{user_id: (total, concluídas)} em uma única query."""
        done = func.sum(case((cls.status == DONE_STATUS, 1), else_=0))
        rows = db.session.execute(
            db.select(cls.user_id, func.count(cls.id), done).group_by(cls.user_id)
        ).all()
        return {user_id: (total, completed or 0) for user_id, total, completed in rows}

    @classmethod
    def delete_for_user(cls, user_id):
        db.session.execute(db.delete(cls).where(cls.user_id == user_id))
