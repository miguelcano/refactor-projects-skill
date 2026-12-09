const logger = require('../services/logger');

const paymentGatewayKey = process.env.PAYMENT_GATEWAY_KEY || '';
if (!paymentGatewayKey) {
    logger.warn('PAYMENT_GATEWAY_KEY não definida; gateway de pagamento rodando em modo de desenvolvimento');
}

module.exports = Object.freeze({
    port: Number(process.env.PORT || 3000),
    databasePath: process.env.DATABASE_PATH || ':memory:',
    paymentGatewayKey,
});
