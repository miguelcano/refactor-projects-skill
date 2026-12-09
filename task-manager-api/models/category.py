from database import db
from models.task import Task
from utils.clock import utcnow

DEFAULT_COLOR = '#000000'


class Category(db.Model):
    __tablename__ = 'categories'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(300), nullable=True)
    color = db.Column(db.String(7), default=DEFAULT_COLOR)
    created_at = db.Column(db.DateTime, default=utcnow)

    # Ao excluir a categoria, o ORM desassocia as tasks (category_id = NULL) na mesma transação.
    tasks = db.relationship('Task', back_populates='category')

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'color': self.color,
            'created_at': str(self.created_at),
        }

    def apply(self, fields):
        for name, value in fields.items():
            setattr(self, name, value)

    @classmethod
    def get_by_id(cls, category_id):
        return db.session.get(cls, category_id)

    @classmethod
    def count(cls):
        return db.session.scalar(db.select(db.func.count(cls.id)))

    @classmethod
    def list_with_task_counts(cls):
        query = (db.select(cls, db.func.count(Task.id))
                 .outerjoin(Task, Task.category_id == cls.id)
                 .group_by(cls.id)
                 .order_by(cls.id))
        return db.session.execute(query).all()
