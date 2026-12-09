from datetime import timedelta

from errors import NotFoundError
from models.category import Category
from models.task import HIGH_PRIORITY_MAX, TASK_STATUSES, Task
from models.user import User
from utils.clock import utcnow
from utils.numbers import calculate_percentage

RECENT_ACTIVITY_DAYS = 7


class ReportController:
    def summary(self):
        now = utcnow()
        since = now - timedelta(days=RECENT_ACTIVITY_DAYS)
        overdue_tasks = Task.list_overdue(now)
        return {
            'generated_at': str(now),
            'overview': {
                'total_tasks': Task.count(),
                'total_users': User.count(),
                'total_categories': Category.count(),
            },
            'tasks_by_status': Task.count_by_status(),
            'tasks_by_priority': Task.count_by_priority(),
            'overdue': {
                'count': len(overdue_tasks),
                'tasks': [{
                    'id': task.id,
                    'title': task.title,
                    'due_date': str(task.due_date),
                    'days_overdue': (now - task.due_date).days,
                } for task in overdue_tasks],
            },
            'recent_activity': {
                'tasks_created_last_7_days': Task.count(Task.created_at >= since),
                'tasks_completed_last_7_days': Task.count(Task.status == 'done', Task.updated_at >= since),
            },
            'user_productivity': [{
                'user_id': user.id,
                'user_name': user.name,
                'total_tasks': total,
                'completed_tasks': completed,
                'completion_rate': calculate_percentage(completed, total),
            } for user, total, completed in User.list_with_task_stats()],
        }

    def user_report(self, user_id):
        user = User.get_by_id(user_id)
        if user is None:
            raise NotFoundError('Usuário não encontrado')
        tasks = Task.list_by_user(user_id)
        now = utcnow()
        by_status = {status: sum(1 for task in tasks if task.status == status) for status in TASK_STATUSES}
        return {
            'user': {'id': user.id, 'name': user.name, 'email': user.email},
            'statistics': {
                'total_tasks': len(tasks),
                'done': by_status['done'],
                'pending': by_status['pending'],
                'in_progress': by_status['in_progress'],
                'cancelled': by_status['cancelled'],
                'overdue': sum(1 for task in tasks if task.is_overdue(now)),
                'high_priority': sum(1 for task in tasks if task.priority <= HIGH_PRIORITY_MAX),
                'completion_rate': calculate_percentage(by_status['done'], len(tasks)),
            },
        }
