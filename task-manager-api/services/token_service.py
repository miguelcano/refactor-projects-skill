from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from errors import UnauthorizedError


class TokenService:
    """Tokens de acesso assinados (HMAC) e com expiração, derivados da SECRET_KEY."""

    _SALT = 'task-manager-auth'

    def __init__(self, secret_key, max_age_seconds):
        self._serializer = URLSafeTimedSerializer(secret_key, salt=self._SALT)
        self._max_age = max_age_seconds

    def generate(self, user_id):
        return self._serializer.dumps({'user_id': user_id})

    def verify(self, token):
        try:
            return self._serializer.loads(token, max_age=self._max_age)['user_id']
        except (BadSignature, SignatureExpired, KeyError, TypeError):
            raise UnauthorizedError('Token inválido ou expirado') from None
