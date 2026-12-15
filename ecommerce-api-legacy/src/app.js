// Composition root: cria config, banco, serviços, models, controllers, rotas e middlewares.
const express = require('express');
const { readConfig } = require('./config');
const { openDatabase } = require('./database/connection');
const { initSchema } = require('./database/schema');
const { createLogger } = require('./services/logger');
const passwordHasher = require('./services/passwordHasher');
const { createPaymentGateway } = require('./services/paymentGateway');
const createUserModel = require('./models/userModel');
const createCourseModel = require('./models/courseModel');
const createEnrollmentModel = require('./models/enrollmentModel');
const createPaymentModel = require('./models/paymentModel');
const createAuditLogModel = require('./models/auditLogModel');
const createReportModel = require('./models/reportModel');
const { createCheckoutController } = require('./controllers/checkoutController');
const { createReportController } = require('./controllers/reportController');
const { createUserController } = require('./controllers/userController');
const checkoutRoutes = require('./routes/checkoutRoutes');
const reportRoutes = require('./routes/reportRoutes');
const userRoutes = require('./routes/userRoutes');
const { requireAdminToken } = require('./middlewares/requireAdminToken');
const { createErrorHandler } = require('./middlewares/errorHandler');

async function createApp({ config, db, logger }) {
    await initSchema(db, passwordHasher);

    const userModel = createUserModel(db);
    const paymentGateway = createPaymentGateway({ apiKey: config.paymentGatewayKey, logger });

    const checkoutController = createCheckoutController({
        db,
        courseModel: createCourseModel(db),
        userModel,
        enrollmentModel: createEnrollmentModel(db),
        paymentModel: createPaymentModel(db),
        auditLogModel: createAuditLogModel(db),
        paymentGateway,
        passwordHasher,
        logger,
    });
    const reportController = createReportController({ reportModel: createReportModel(db) });
    const userController = createUserController({ userModel, logger });
    const adminOnly = requireAdminToken(config);

    const app = express();
    app.use(express.json());
    app.use(checkoutRoutes(checkoutController));
    app.use(reportRoutes(reportController, adminOnly));
    app.use(userRoutes(userController, adminOnly));
    app.use(createErrorHandler(logger));
    return app;
}

async function main() {
    const config = readConfig();
    const logger = createLogger();
    if (!config.adminToken) logger.warn('ADMIN_TOKEN não definido: rotas administrativas responderão 403');
    if (!config.paymentGatewayKey) logger.warn('PAYMENT_GATEWAY_KEY não definida');

    const db = await openDatabase(config.dbPath);
    const app = await createApp({ config, db, logger });
    app.listen(config.port, config.appHost, () => {
        logger.info(`LMS API rodando na porta ${config.port}`);
    });
}

if (require.main === module) {
    main().catch((err) => {
        console.error('Falha ao iniciar a aplicação:', err);
        process.exit(1);
    });
}

module.exports = { createApp };
