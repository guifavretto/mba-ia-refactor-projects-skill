function createReportController({ reportModel }) {
  return {
    async getFinancialReport(req, res) {
      const report = await reportModel.getFinancialReport();
      return res.status(200).json(report);
    },
  };
}

module.exports = { createReportController };
