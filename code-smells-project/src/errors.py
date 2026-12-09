"""Erros de domínio convertidos em JSON pelo error handler central."""


class AppError(Exception):
    status_code = 400

    def __init__(self, message, status_code=None, include_sucesso=False):
        super().__init__(message)
        self.message = message
        if status_code:
            self.status_code = status_code
        # Algumas rotas originais devolvem "sucesso": false junto com "erro"; preserva o contrato.
        self.include_sucesso = include_sucesso


class ValidationError(AppError):
    status_code = 400


class UnauthorizedError(AppError):
    status_code = 401


class ForbiddenError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404


class ConflictError(AppError):
    status_code = 409
