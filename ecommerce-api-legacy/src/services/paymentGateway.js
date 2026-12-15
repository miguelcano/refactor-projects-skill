const { PAYMENT_STATUS } = require('../models/paymentModel');

// Gateway simulado: cartões que começam com este prefixo são aprovados.
const APPROVED_CARD_PREFIX = '4';

function createPaymentGateway({ apiKey, logger }) {
    return {
        apiKey,
        charge(cardNumber) {
            logger.info(`Processando pagamento do cartão final ${cardNumber.slice(-4)}`);
            return cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
        },
    };
}

module.exports = { createPaymentGateway, APPROVED_CARD_PREFIX };
