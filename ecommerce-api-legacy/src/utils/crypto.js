const crypto = require('crypto');

const SCRYPT_KEY_LENGTH = 64;
const SALT_BYTES = 16;

function hashPassword(plainPassword) {
  const salt = crypto.randomBytes(SALT_BYTES).toString('hex');
  const derivedKey = crypto
    .scryptSync(plainPassword, salt, SCRYPT_KEY_LENGTH)
    .toString('hex');
  return `${salt}:${derivedKey}`;
}

function verifyPassword(plainPassword, storedHash) {
  const parts = String(storedHash).split(':');
  if (parts.length !== 2) return false;
  const [salt, keyHex] = parts;
  const derivedBuffer = crypto.scryptSync(plainPassword, salt, SCRYPT_KEY_LENGTH);
  const storedBuffer = Buffer.from(keyHex, 'hex');
  if (derivedBuffer.length !== storedBuffer.length) return false;
  return crypto.timingSafeEqual(derivedBuffer, storedBuffer);
}

function maskCardNumber(cardNumber) {
  const digits = String(cardNumber).replace(/\s+/g, '');
  if (digits.length <= 4) return '****';
  return `****${digits.slice(-4)}`;
}

module.exports = {
  hashPassword,
  verifyPassword,
  maskCardNumber,
};
