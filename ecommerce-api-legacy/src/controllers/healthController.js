function createHealthController({ reportModel }) {
  return {
    async getHealth(req, res) {
      await reportModel.checkConnection();
      return res.status(200).json({
        status: 'ok',
        database: 'connected',
      });
    },
  };
}

module.exports = { createHealthController };
