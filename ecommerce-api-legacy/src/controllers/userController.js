const { NotFoundError, ValidationError } = require('../middlewares/errorHandler');
const logger = require('../utils/logger');

function createUserController({ userModel }) {
  return {
    async deleteUser(req, res) {
      const userId = Number(req.params.id);
      if (!Number.isInteger(userId) || userId <= 0) {
        throw new ValidationError('ID do usuário inválido');
      }

      const deleted = await userModel.deleteById(userId);
      if (!deleted) {
        throw new NotFoundError('Usuário não encontrado');
      }

      logger.info('User deleted with cascaded records', { userId });
      return res.status(200).json({
        msg: 'Usuário e registros relacionados deletados com sucesso.',
      });
    },
  };
}

module.exports = { createUserController };
