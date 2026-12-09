from database import commit, db
from errors import NotFoundError
from models.category import Category
from utils.validators import validate_category_create, validate_category_update


class CategoryController:
    @staticmethod
    def _get_or_404(category_id):
        category = Category.get_by_id(category_id)
        if category is None:
            raise NotFoundError('Categoria não encontrada')
        return category

    def list_categories(self):
        return [{**category.to_dict(), 'task_count': task_count}
                for category, task_count in Category.list_with_task_counts()]

    def create_category(self, data):
        category = Category()
        category.apply(validate_category_create(data))
        db.session.add(category)
        commit('Erro ao criar categoria')
        return category.to_dict()

    def update_category(self, category_id, data):
        category = self._get_or_404(category_id)
        category.apply(validate_category_update(data))
        commit('Erro ao atualizar')
        return category.to_dict()

    def delete_category(self, category_id):
        category = self._get_or_404(category_id)
        db.session.delete(category)  # tasks associadas ficam com category_id = NULL
        commit('Erro ao deletar')
