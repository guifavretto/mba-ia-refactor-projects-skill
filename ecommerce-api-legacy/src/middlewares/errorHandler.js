const crypto = require('crypto');
const logger = require('../utils/logger');
const { settings } = require('../config/settings');

class AppError extends Error {
  constructor(message, statusCode = 400) {
    super(message);
    this.statusCode = statusCode;
    this.isOperational = true;
  }
}

class ValidationError extends AppError {
  constructor(message) {
    super(message, 400);
  }
}

class UnauthorizedError extends AppError {
  constructor(message) {
    super(message, 401);
  }
}

class ForbiddenError extends AppError {
  constructor(message) {
    super(message, 403);
  }
}

class NotFoundError extends AppError {
  constructor(message) {
    super(message, 404);
  }
}

function asyncHandler(handler) {
  return (req, res, next) => {
    Promise.resolve(handler(req, res, next)).catch(next);
  };
}

function requireAdminToken(req, res, next) {
  const configuredToken = settings.adminApiToken;
  if (!configuredToken) {
    return next();
  }
  const provided = req.headers['x-admin-token'] || '';
  const expectedBuf = Buffer.from(configuredToken);
  const providedBuf = Buffer.from(String(provided));
  if (
    expectedBuf.length !== providedBuf.length ||
    !crypto.timingSafeEqual(expectedBuf, providedBuf)
  ) {
    return next(new ForbiddenError('Acesso administrativo não autorizado'));
  }
  return next();
}

function notFoundHandler(req, res, next) {
  next(new NotFoundError('Rota não encontrada'));
}

function errorHandler(err, req, res, next) { // eslint-disable-line no-unused-vars
  if (err instanceof SyntaxError && err.status === 400 && 'body' in err) {
    return res.status(400).json({ error: 'JSON inválido' });
  }

  if (err instanceof AppError) {
    return res.status(err.statusCode).json({ error: err.message });
  }

  logger.error('Unhandled application error', {
    message: err.message,
    path: req.originalUrl,
    method: req.method,
  });
  return res.status(500).json({ error: 'Erro interno do servidor' });
}

module.exports = {
  AppError,
  ValidationError,
  UnauthorizedError,
  ForbiddenError,
  NotFoundError,
  asyncHandler,
  requireAdminToken,
  notFoundHandler,
  errorHandler,
};
