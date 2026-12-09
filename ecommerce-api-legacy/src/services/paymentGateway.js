const { PAYMENT_STATUS } = require('../models/paymentModel');

// Regra do gateway simulado: apenas cartões com este prefixo são aprovados.
const APPROVED_CARD_PREFIX = '4';

function maskCard(cardNumber) {
    return `**** ${cardNumber.slice(-4)}`;
}

module.exports = ({ apiKey, logger }) => ({
    charge({ cardNumber, amount }) {
        logger.info(`Processando pagamento de ${amount} no cartão ${maskCard(cardNumber)}${apiKey ? '' : ' (gateway em modo desenvolvimento)'}`);
        return cardNumber.startsWith(APPROVED_CARD_PREFIX) ? PAYMENT_STATUS.PAID : PAYMENT_STATUS.DENIED;
    },
});
