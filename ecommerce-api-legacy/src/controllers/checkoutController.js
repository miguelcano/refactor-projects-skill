const { ValidationError, NotFoundError } = require('../errors');
const { PAYMENT_STATUS } = require('../models/paymentModel');

const isNonEmptyString = (value) => typeof value === 'string' && value.trim() !== '';

// Campos do contrato HTTP mantidos (usr, eml, pwd, c_id, card); nomes internos descritivos.
function parseCheckoutInput(body) {
    const { usr: name, eml: email, pwd: password, c_id: courseId, card: cardNumber } = body || {};
    const validCourseId = Number.isInteger(courseId) || (isNonEmptyString(courseId) && /^\d+$/.test(courseId));
    if (!isNonEmptyString(name) || !isNonEmptyString(email) || !validCourseId || !isNonEmptyString(cardNumber)) {
        throw new ValidationError('Bad Request');
    }
    if (password !== undefined && password !== null && typeof password !== 'string') {
        throw new ValidationError('Bad Request');
    }
    return { name, email, password: password || null, courseId: Number(courseId), cardNumber };
}

function createCheckoutController({ db, courseModel, userModel, enrollmentModel, paymentModel, auditLogModel,
    paymentGateway, passwordHasher, logger }) {
    return {
        async checkout(body) {
            const { name, email, password, courseId, cardNumber } = parseCheckoutInput(body);

            const course = await courseModel.findActiveById(courseId);
            if (!course) throw new NotFoundError('Curso não encontrado');

            const status = paymentGateway.charge(cardNumber);
            if (status === PAYMENT_STATUS.DENIED) throw new ValidationError('Pagamento recusado');

            const { userId, enrollmentId } = await db.transaction(async (tx) => {
                const existing = await userModel.findByEmail(email, tx);
                const id = existing ? existing.id : await userModel.create({
                    name,
                    email,
                    passwordHash: password ? passwordHasher.hash(password) : null,
                }, tx);
                const newEnrollmentId = await enrollmentModel.create({ userId: id, courseId }, tx);
                await paymentModel.create({ enrollmentId: newEnrollmentId, amount: course.price, status }, tx);
                await auditLogModel.record(`Checkout curso ${courseId} por ${id}`, tx);
                return { userId: id, enrollmentId: newEnrollmentId };
            });

            logger.info(`Checkout concluído: curso ${courseId}, usuário ${userId}, matrícula ${enrollmentId}`);
            return { enrollmentId };
        },
    };
}

module.exports = { createCheckoutController, parseCheckoutInput };
