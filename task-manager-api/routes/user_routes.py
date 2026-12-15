from flask import Blueprint, jsonify, request

from middlewares.auth import require_admin_token


def create_user_blueprint(controller):
    bp = Blueprint('users', __name__)

    @bp.route('/users', methods=['GET'])
    @require_admin_token
    def get_users():
        return jsonify([
            {**user.to_dict(), 'task_count': task_count}
            for user, task_count in controller.list_users()
        ]), 200

    @bp.route('/users/<int:user_id>', methods=['GET'])
    @require_admin_token
    def get_user(user_id):
        user, tasks = controller.get_user_with_tasks(user_id)
        return jsonify({**user.to_dict(), 'tasks': [task.to_dict() for task in tasks]}), 200

    @bp.route('/users', methods=['POST'])
    @require_admin_token
    def create_user():
        return jsonify(controller.create_user(request.get_json()).to_dict()), 201

    @bp.route('/users/<int:user_id>', methods=['PUT'])
    @require_admin_token
    def update_user(user_id):
        return jsonify(controller.update_user(user_id, request.get_json()).to_dict()), 200

    @bp.route('/users/<int:user_id>', methods=['DELETE'])
    @require_admin_token
    def delete_user(user_id):
        controller.delete_user(user_id)
        return jsonify({'message': 'Usuário deletado com sucesso'}), 200

    @bp.route('/users/<int:user_id>/tasks', methods=['GET'])
    def get_user_tasks(user_id):
        return jsonify([task.to_user_summary_dict() for task in controller.list_user_tasks(user_id)]), 200

    @bp.route('/login', methods=['POST'])
    def login():
        user, token = controller.login(request.get_json())
        return jsonify({
            'message': 'Login realizado com sucesso',
            'user': user.to_dict(),
            'token': token,
        }), 200

    return bp
