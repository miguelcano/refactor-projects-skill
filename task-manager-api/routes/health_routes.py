from datetime import datetime

from flask import Blueprint, jsonify

API_NAME = 'Task Manager API'
API_VERSION = '1.0'


def create_health_blueprint():
    bp = Blueprint('health', __name__)

    @bp.route('/health', methods=['GET'])
    def health():
        return jsonify({'status': 'ok', 'timestamp': str(datetime.now())})

    @bp.route('/', methods=['GET'])
    def index():
        return jsonify({'message': API_NAME, 'version': API_VERSION})

    return bp
