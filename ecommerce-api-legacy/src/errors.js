class AppError extends Error {
    constructor(message, statusCode = 400) {
        super(message);
        this.name = this.constructor.name;
        this.statusCode = statusCode;
    }
}

class ValidationError extends AppError {
    constructor(message = 'Bad Request') { super(message, 400); }
}

class UnauthorizedError extends AppError {
    constructor(message = 'Unauthorized') { super(message, 401); }
}

class ForbiddenError extends AppError {
    constructor(message = 'Forbidden') { super(message, 403); }
}

class NotFoundError extends AppError {
    constructor(message = 'Not Found') { super(message, 404); }
}

module.exports = { AppError, ValidationError, UnauthorizedError, ForbiddenError, NotFoundError };
