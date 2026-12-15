from datetime import timedelta

from errors import NotFoundError
from models.task import HIGH_PRIORITY_MAX, PRIORITY_LABELS, TASK_STATUSES
from utils.clock import utcnow
from utils.numbers import percentage

RECENT_ACTIVITY_DAYS = 7


class ReportController:
    def __init__(self, task_model, user_model, category_model):
        self.tasks = task_model
        self.users = user_model
        self.categories = category_model

    def summary(self):
        now = utcnow()
        since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
        by_status = self.tasks.count_by_status()
        by_priority = self.tasks.count_by_priority()
        overdue_tasks = self.tasks.list_overdue(now)
        completion = self.tasks.completion_by_user()

        return {
            'generated_at': str(now),
            'overview': {
                'total_tasks': self.tasks.count(),
                'total_users': self.users.count(),
                'total_categories': self.categories.count(),
            },
            'tasks_by_status': {status: by_status.get(status, 0) for status in TASK_STATUSES},
            'tasks_by_priority': {label: by_priority.get(priority, 0)
                                  for priority, label in PRIORITY_LABELS.items()},
            'overdue': {
                'count': len(overdue_tasks),
                'tasks': [
                    {
                        'id': task.id,
                        'title': task.title,
                        'due_date': str(task.due_date),
                        'days_overdue': (now - task.due_date).days,
                    }
                    for task in overdue_tasks
                ],
            },
            'recent_activity': {
                'tasks_created_last_7_days': self.tasks.count_created_since(since),
                'tasks_completed_last_7_days': self.tasks.count_completed_since(since),
            },
            'user_productivity': [
                self._productivity(user, *completion.get(user.id, (0, 0)))
                for user in self.users.list_all()
            ],
        }

    def user_report(self, user_id):
        user = self.users.find(user_id)
        if user is None:
            raise NotFoundError('Usuário não encontrado')

        tasks = self.tasks.list_for_user(user_id)
        now = utcnow()
        counts = {status: 0 for status in TASK_STATUSES}
        for task in tasks:
            if task.status in counts:
                counts[task.status] += 1
        total = len(tasks)

        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': {
                'total_tasks': total,
                **counts,
                'overdue': sum(1 for task in tasks if task.is_overdue(now)),
                'high_priority': sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_MAX),
                'completion_rate': percentage(counts['done'], total),
            },
        }

    @staticmethod
    def _productivity(user, total, completed):
        return {
            'user_id': user.id,
            'user_name': user.name,
            'total_tasks': total,
            'completed_tasks': completed,
            'completion_rate': percentage(completed, total),
        }
