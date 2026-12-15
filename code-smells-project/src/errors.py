"""Erros de domínio convertidos em JSON pelo error handler central."""


class AppError(Exception):
    status_code = 400

    def __init__(self, message, status_code=None, with_sucesso=False):
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code
        # algumas respostas originais trazem "sucesso": false junto do erro
        self.with_sucesso = with_sucesso


class ValidationError(AppError):
    status_code = 400


class UnauthorizedError(AppError):
    status_code = 401


class ForbiddenError(AppError):
    status_code = 403


class NotFoundError(AppError):
    status_code = 404
