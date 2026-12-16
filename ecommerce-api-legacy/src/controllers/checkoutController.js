const { APPROVED_CARD_PREFIX, PAYMENT_STATUS } = require('../config/settings');
const { NotFoundError, ValidationError } = require('../middlewares/errorHandler');
const { maskCardNumber } = require('../utils/crypto');
const logger = require('../utils/logger');

const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function createCheckoutController({ courseModel, userModel, checkoutModel }) {
  return {
    async processCheckout(req, res) {
      const body = req.body || {};
      const userName = body.usr ?? body.name;
      const email = body.eml ?? body.email;
      const password = body.pwd ?? body.password;
      const rawCourseId = body.c_id ?? body.course_id;
      const cardNumber = body.card;

      if (!userName || !email || rawCourseId === undefined || rawCourseId === null || !cardNumber) {
        throw new ValidationError('Campos obrigatórios ausentes: usr, eml, c_id e card');
      }

      if (typeof userName !== 'string' || !userName.trim()) {
        throw new ValidationError('Nome do usuário inválido');
      }

      if (typeof email !== 'string' || !EMAIL_REGEX.test(email.trim())) {
        throw new ValidationError('Email inválido');
      }

      const courseId = Number(rawCourseId);
      if (!Number.isInteger(courseId) || courseId <= 0) {
        throw new ValidationError('ID do curso inválido');
      }

      if (typeof cardNumber !== 'string' || cardNumber.trim().length < 4) {
        throw new ValidationError('Número de cartão inválido');
      }

      const normalizedEmail = email.trim().toLowerCase();
      const normalizedCard = cardNumber.trim();

      const course = await courseModel.findActiveById(courseId);
      if (!course) {
        throw new NotFoundError('Curso não encontrado');
      }

      const existingUser = await userModel.findByEmail(normalizedEmail);
      if (!existingUser && (typeof password !== 'string' || password.length < 3)) {
        throw new ValidationError('Senha é obrigatória para novos usuários (mínimo 3 caracteres)');
      }

      logger.info('Processing payment', {
        card: maskCardNumber(normalizedCard),
        courseId,
      });

      const paymentStatus = normalizedCard.startsWith(APPROVED_CARD_PREFIX)
        ? PAYMENT_STATUS.PAID
        : PAYMENT_STATUS.DENIED;

      if (paymentStatus === PAYMENT_STATUS.DENIED) {
        throw new ValidationError('Pagamento recusado');
      }

      const { userId, enrollmentId } = await checkoutModel.executeCheckout({
        userName: userName.trim(),
        email: normalizedEmail,
        password,
        courseId,
        amount: course.price,
        paymentStatus,
      });

      logger.info('Checkout completed', {
        userId,
        courseId,
        enrollmentId,
      });

      return res.status(200).json({
        msg: 'Sucesso',
        enrollment_id: enrollmentId,
      });
    },
  };
}

module.exports = { createCheckoutController };
