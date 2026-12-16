const express = require('express');
const { settings } = require('./config/settings');
const { createDatabase } = require('./config/database');
const { createCourseModel } = require('./models/courseModel');
const { createUserModel } = require('./models/userModel');
const { createCheckoutModel } = require('./models/checkoutModel');
const { createReportModel } = require('./models/reportModel');
const { createCheckoutController } = require('./controllers/checkoutController');
const { createReportController } = require('./controllers/reportController');
const { createUserController } = require('./controllers/userController');
const { createHealthController } = require('./controllers/healthController');
const { createCheckoutRoutes } = require('./routes/checkoutRoutes');
const { createReportRoutes } = require('./routes/reportRoutes');
const { createUserRoutes } = require('./routes/userRoutes');
const { createSystemRoutes } = require('./routes/systemRoutes');
const { notFoundHandler, errorHandler } = require('./middlewares/errorHandler');
const logger = require('./utils/logger');

function createApp(database) {
  const app = express();
  app.use(express.json());

  const courseModel = createCourseModel(database);
  const userModel = createUserModel(database);
  const checkoutModel = createCheckoutModel(database);
  const reportModel = createReportModel(database);

  const checkoutController = createCheckoutController({
    courseModel,
    userModel,
    checkoutModel,
  });
  const reportController = createReportController({ reportModel });
  const userController = createUserController({ userModel });
  const healthController = createHealthController({ reportModel });

  app.use('/', createSystemRoutes(healthController));
  app.use('/api', createCheckoutRoutes(checkoutController));
  app.use('/api', createReportRoutes(reportController));
  app.use('/api', createUserRoutes(userController));

  app.use(notFoundHandler);
  app.use(errorHandler);

  return app;
}

async function startServer() {
  const database = createDatabase(settings.databasePath);
  await database.init({ seed: true });
  const app = createApp(database);

  const server = app.listen(settings.port, () => {
    logger.info('LMS API started', {
      port: settings.port,
      env: settings.nodeEnv,
    });
  });

  return { app, server, database };
}

if (require.main === module) {
  startServer().catch((err) => {
    logger.error('Failed to start server', { message: err.message });
    process.exit(1);
  });
}

module.exports = { createApp, startServer };
