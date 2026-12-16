const { hashPassword } = require('../utils/crypto');

function createCheckoutModel(db) {
  return {
    async executeCheckout({ userName, email, password, courseId, amount, paymentStatus }) {
      return db.withTransaction(async () => {
        let user = await db.get('SELECT id FROM users WHERE email = ?', [email]);
        let userId;

        if (!user) {
          const passwordHash = hashPassword(password);
          const createdUser = await db.run(
            'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
            [userName, email, passwordHash]
          );
          userId = createdUser.lastID;
        } else {
          userId = user.id;
        }

        const enrollment = await db.run(
          'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
          [userId, courseId]
        );
        const enrollmentId = enrollment.lastID;

        await db.run(
          'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
          [enrollmentId, amount, paymentStatus]
        );

        await db.run(
          "INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))",
          [`Checkout curso ${courseId} por ${userId}`]
        );

        return { userId, enrollmentId };
      });
    },
  };
}

module.exports = { createCheckoutModel };
