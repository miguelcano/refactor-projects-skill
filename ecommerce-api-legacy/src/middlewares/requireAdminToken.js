const crypto = require('crypto');
const { ForbiddenError, UnauthorizedError } = require('../errors');

// Guard das rotas administrativas: header X-Admin-Token comparado com ADMIN_TOKEN em tempo constante.
// Fechado por padrão: sem ADMIN_TOKEN configurado a rota responde 403.
function requireAdminToken(config) {
    return (req, res, next) => {
        const expected = config.adminToken;
        if (!expected) return next(new ForbiddenError('Rota administrativa desabilitada (defina ADMIN_TOKEN)'));
        const provided = Buffer.from(req.get('X-Admin-Token') || '');
        const expectedBuffer = Buffer.from(expected);
        const valid = provided.length === expectedBuffer.length && crypto.timingSafeEqual(provided, expectedBuffer);
        return valid ? next() : next(new UnauthorizedError('Token administrativo ausente ou inválido'));
    };
}

module.exports = { requireAdminToken };
