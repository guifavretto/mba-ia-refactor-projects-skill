const { PAYMENT_STATUS } = require('../config/settings');

function createReportModel(db) {
  return {
    async getFinancialReport() {
      const rows = await db.all(
        `
        SELECT
          c.id AS course_id,
          c.title AS course_title,
          e.id AS enrollment_id,
          u.name AS student_name,
          p.amount AS payment_amount,
          p.status AS payment_status
        FROM courses c
        LEFT JOIN enrollments e ON e.course_id = c.id
        LEFT JOIN users u ON u.id = e.user_id
        LEFT JOIN payments p ON p.enrollment_id = e.id
        ORDER BY c.id, e.id
        `
      );

      const coursesMap = new Map();

      for (const row of rows) {
        if (!coursesMap.has(row.course_id)) {
          coursesMap.set(row.course_id, {
            course: row.course_title,
            revenue: 0,
            students: [],
          });
        }

        if (row.enrollment_id !== null) {
          const courseReport = coursesMap.get(row.course_id);
          const paidAmount = row.payment_amount !== null ? Number(row.payment_amount) : 0;

          if (row.payment_status === PAYMENT_STATUS.PAID) {
            courseReport.revenue += paidAmount;
          }

          courseReport.students.push({
            student: row.student_name || 'Unknown',
            paid: paidAmount,
          });
        }
      }

      return Array.from(coursesMap.values());
    },

    async checkConnection() {
      await db.get('SELECT 1 AS ok');
      return true;
    },
  };
}

module.exports = { createReportModel };
