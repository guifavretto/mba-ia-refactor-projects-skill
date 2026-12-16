const APPROVED_CARD_PREFIX = '4';

const PAYMENT_STATUS = Object.freeze({
  PAID: 'PAID',
  DENIED: 'DENIED',
});

const DEFAULT_PORT = 3000;

const settings = Object.freeze({
  port: Number(process.env.PORT) || DEFAULT_PORT,
  nodeEnv: process.env.NODE_ENV || 'development',
  databasePath: process.env.DATABASE_PATH || ':memory:',
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
  adminApiToken: process.env.ADMIN_API_TOKEN || '',
});

module.exports = {
  settings,
  APPROVED_CARD_PREFIX,
  PAYMENT_STATUS,
  DEFAULT_PORT,
};
