const { ValidationError, NotFoundError, PaymentDeclinedError } = require('../errors');
const { PAYMENT_STATUS } = require('../models/paymentModel');

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const CARD_PATTERN = /^\d{12,19}$/;

const isNonEmptyString = (value) => typeof value === 'string' && value.trim() !== '';

// Valida o payload mantendo os nomes de campo do contrato HTTP (usr, eml, pwd, c_id, card).
function validateCheckoutInput(body) {
    const { usr: name, eml: email, pwd: password, c_id: courseIdRaw, card } = body || {};

    if (!isNonEmptyString(name) || !isNonEmptyString(email) || !courseIdRaw || !isNonEmptyString(card)) {
        throw new ValidationError();
    }
    if (password !== undefined && password !== null && typeof password !== 'string') {
        throw new ValidationError();
    }

    const cardNumber = card.replace(/[\s-]/g, '');
    if (!EMAIL_PATTERN.test(email) || !CARD_PATTERN.test(cardNumber)) {
        throw new ValidationError();
    }

    const courseId = Number(courseIdRaw);
    if (!Number.isInteger(courseId) || courseId <= 0) {
        throw new NotFoundError('Curso não encontrado');
    }

    return { name, email, password: password || null, courseId, cardNumber };
}

module.exports = ({ db, courseModel, userModel, enrollmentModel, paymentModel, auditLogModel, paymentGateway, passwordHasher, logger }) => ({
    async checkout(body) {
        const { name, email, password, courseId, cardNumber } = validateCheckoutInput(body);

        const course = await courseModel.findActiveById(courseId);
        if (!course) throw new NotFoundError('Curso não encontrado');

        // O pagamento é decidido antes de qualquer escrita: recusa não deixa registros parciais.
        const status = paymentGateway.charge({ cardNumber, amount: course.price });
        if (status !== PAYMENT_STATUS.PAID) throw new PaymentDeclinedError();

        const passwordHash = password ? passwordHasher.hash(password) : null;

        const { userId, enrollmentId } = await db.transaction(async (tx) => {
            const existing = await userModel.findByEmail(email, tx);
            const buyerId = existing ? existing.id : await userModel.create({ name, email, passwordHash }, tx);
            const newEnrollmentId = await enrollmentModel.create({ userId: buyerId, courseId }, tx);
            await paymentModel.create({ enrollmentId: newEnrollmentId, amount: course.price, status }, tx);
            await auditLogModel.record(`Checkout curso ${courseId} por ${buyerId}`, tx);
            return { userId: buyerId, enrollmentId: newEnrollmentId };
        });

        logger.info(`Checkout concluído: curso "${course.title}" para usuário ${userId} (matrícula ${enrollmentId})`);
        return { enrollmentId };
    },
});
