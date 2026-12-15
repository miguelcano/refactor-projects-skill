from flask import Blueprint, jsonify, request

from middlewares.auth import require_admin_token


def create_category_blueprint(controller):
    bp = Blueprint('categories', __name__)

    @bp.route('/categories', methods=['GET'])
    def get_categories():
        return jsonify([
            {**category.to_dict(), 'task_count': task_count}
            for category, task_count in controller.list_categories()
        ]), 200

    @bp.route('/categories', methods=['POST'])
    def create_category():
        return jsonify(controller.create_category(request.get_json()).to_dict()), 201

    @bp.route('/categories/<int:cat_id>', methods=['PUT'])
    def update_category(cat_id):
        return jsonify(controller.update_category(cat_id, request.get_json()).to_dict()), 200

    @bp.route('/categories/<int:cat_id>', methods=['DELETE'])
    @require_admin_token
    def delete_category(cat_id):
        controller.delete_category(cat_id)
        return jsonify({'message': 'Categoria deletada'}), 200

    return bp
