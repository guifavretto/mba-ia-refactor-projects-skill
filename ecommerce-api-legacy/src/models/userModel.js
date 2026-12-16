function createUserModel(db) {
  return {
    async findByEmail(email) {
      return db.get(
        'SELECT id, name, email FROM users WHERE email = ?',
        [email]
      );
    },

    async deleteById(userId) {
      return db.withTransaction(async () => {
        const result = await db.run('DELETE FROM users WHERE id = ?', [userId]);
        return result.changes > 0;
      });
    },
  };
}

module.exports = { createUserModel };
