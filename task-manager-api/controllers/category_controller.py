from errors import NotFoundError, ValidationError
from models.category import DEFAULT_COLOR
from utils.validators import require_json_object

EDITABLE_FIELDS = ('name', 'description', 'color')


class CategoryController:
    def __init__(self, category_model, task_model):
        self.categories = category_model
        self.tasks = task_model

    def list_categories(self):
        """Lista de (categoria, quantidade de tasks)."""
        task_counts = self.tasks.count_by_category()
        return [(category, task_counts.get(category.id, 0)) for category in self.categories.list_all()]

    def get_category(self, category_id):
        category = self.categories.find(category_id)
        if category is None:
            raise NotFoundError('Categoria não encontrada')
        return category

    def create_category(self, data):
        data = require_json_object(data)
        name = data.get('name')
        if not name:
            raise ValidationError('Nome é obrigatório')
        category = self.categories(
            name=name,
            description=data.get('description', ''),
            color=data.get('color', DEFAULT_COLOR),
        )
        return category.save('Erro ao criar categoria')

    def update_category(self, category_id, data):
        category = self.get_category(category_id)
        data = require_json_object(data, allow_empty=True)
        for field in EDITABLE_FIELDS:
            if field in data:
                setattr(category, field, data[field])
        return category.save('Erro ao atualizar')

    def delete_category(self, category_id):
        category = self.get_category(category_id)
        # As tasks da categoria ficam com category_id nulo (comportamento do relacionamento ORM).
        category.remove('Erro ao deletar')
