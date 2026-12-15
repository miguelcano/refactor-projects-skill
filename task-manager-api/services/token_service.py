from itsdangerous import URLSafeTimedSerializer


class TokenService:
    """Emite tokens de sessão assinados com a SECRET_KEY (não previsíveis nem forjáveis)."""

    SALT = 'auth-token'

    def __init__(self, secret_key):
        self._serializer = URLSafeTimedSerializer(secret_key, salt=self.SALT)

    def issue(self, user):
        return self._serializer.dumps({'user_id': user.id})
