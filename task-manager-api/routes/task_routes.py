from flask import Blueprint, jsonify, request


def create_task_blueprint(controller):
    bp = Blueprint('tasks', __name__)

    @bp.route('/tasks', methods=['GET'])
    def get_tasks():
        return jsonify([task.to_list_dict() for task in controller.list_tasks()]), 200

    @bp.route('/tasks/<int:task_id>', methods=['GET'])
    def get_task(task_id):
        return jsonify(controller.get_task(task_id).to_detail_dict()), 200

    @bp.route('/tasks', methods=['POST'])
    def create_task():
        return jsonify(controller.create_task(request.get_json()).to_dict()), 201

    @bp.route('/tasks/<int:task_id>', methods=['PUT'])
    def update_task(task_id):
        return jsonify(controller.update_task(task_id, request.get_json()).to_dict()), 200

    @bp.route('/tasks/<int:task_id>', methods=['DELETE'])
    def delete_task(task_id):
        controller.delete_task(task_id)
        return jsonify({'message': 'Task deletada com sucesso'}), 200

    @bp.route('/tasks/search', methods=['GET'])
    def search_tasks():
        tasks = controller.search_tasks(
            text=request.args.get('q', ''),
            status=request.args.get('status', ''),
            priority=request.args.get('priority', ''),
            user_id=request.args.get('user_id', ''),
        )
        return jsonify([task.to_dict() for task in tasks]), 200

    @bp.route('/tasks/stats', methods=['GET'])
    def task_stats():
        return jsonify(controller.stats()), 200

    return bp
