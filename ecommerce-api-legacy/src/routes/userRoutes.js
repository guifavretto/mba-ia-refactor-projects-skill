const express = require('express');
const { asyncHandler, requireAdminToken } = require('../middlewares/errorHandler');

function createUserRoutes(userController) {
  const router = express.Router();
  router.delete(
    '/users/:id',
    requireAdminToken,
    asyncHandler(userController.deleteUser)
  );
  return router;
}

module.exports = { createUserRoutes };
