// Composition root: monta config, banco, models, serviços, controllers, rotas e middlewares.
const express = require('express');
const config = require('./config');
const logger = require('./services/logger');
const passwordHasher = require('./services/passwordHasher');
const createPaymentGateway = require('./services/paymentGateway');
const { openDatabase } = require('./database/connection');
const { initializeSchema } = require('./database/schema');
const createUserModel = require('./models/userModel');
const createCourseModel = require('./models/courseModel');
const createEnrollmentModel = require('./models/enrollmentModel');
const createPaymentModel = require('./models/paymentModel');
const createAuditLogModel = require('./models/auditLogModel');
const createReportModel = require('./models/reportModel');
const createCheckoutController = require('./controllers/checkoutController');
const createReportController = require('./controllers/reportController');
const createUserController = require('./controllers/userController');
const checkoutRoutes = require('./routes/checkoutRoutes');
const reportRoutes = require('./routes/reportRoutes');
const userRoutes = require('./routes/userRoutes');
const errorHandler = require('./middlewares/errorHandler');

function createApp(db) {
    const models = {
        userModel: createUserModel(db),
        courseModel: createCourseModel(db),
        enrollmentModel: createEnrollmentModel(db),
        paymentModel: createPaymentModel(db),
        auditLogModel: createAuditLogModel(db),
        reportModel: createReportModel(db),
    };
    const paymentGateway = createPaymentGateway({ apiKey: config.paymentGatewayKey, logger });

    const app = express();
    app.use(express.json());
    app.use(checkoutRoutes(createCheckoutController({ db, ...models, paymentGateway, passwordHasher, logger })));
    app.use(reportRoutes(createReportController(models)));
    app.use(userRoutes(createUserController(models)));
    app.use(errorHandler(logger));
    return app;
}

async function start() {
    const db = await openDatabase(config.databasePath);
    await initializeSchema(db, { passwordHasher });
    const app = createApp(db);
    app.listen(config.port, () => logger.info(`LMS API rodando na porta ${config.port}...`));
}

if (require.main === module) {
    start().catch((err) => {
        logger.error('Falha ao iniciar a aplicação', err);
        process.exit(1);
    });
}

module.exports = { createApp, start };
