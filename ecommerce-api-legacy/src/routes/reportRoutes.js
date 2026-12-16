const express = require('express');
const { asyncHandler, requireAdminToken } = require('../middlewares/errorHandler');

function createReportRoutes(reportController) {
  const router = express.Router();
  router.get(
    '/admin/financial-report',
    requireAdminToken,
    asyncHandler(reportController.getFinancialReport)
  );
  return router;
}

module.exports = { createReportRoutes };
