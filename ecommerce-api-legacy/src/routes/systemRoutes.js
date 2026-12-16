const express = require('express');
const { asyncHandler } = require('../middlewares/errorHandler');

function createSystemRoutes(healthController) {
  const router = express.Router();
  router.get('/health', asyncHandler(healthController.getHealth));
  return router;
}

module.exports = { createSystemRoutes };
