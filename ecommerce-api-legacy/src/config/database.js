const sqlite3 = require('sqlite3');
const { hashPassword } = require('../utils/crypto');

function createDatabase(databasePath = ':memory:') {
  const rawDb = new sqlite3.Database(databasePath);

  const run = (sql, params = []) =>
    new Promise((resolve, reject) => {
      rawDb.run(sql, params, function onRun(err) {
        if (err) return reject(err);
        return resolve({ lastID: this.lastID, changes: this.changes });
      });
    });

  const get = (sql, params = []) =>
    new Promise((resolve, reject) => {
      rawDb.get(sql, params, (err, row) => {
        if (err) return reject(err);
        return resolve(row || null);
      });
    });

  const all = (sql, params = []) =>
    new Promise((resolve, reject) => {
      rawDb.all(sql, params, (err, rows) => {
        if (err) return reject(err);
        return resolve(rows);
      });
    });

  const exec = (sql) =>
    new Promise((resolve, reject) => {
      rawDb.exec(sql, (err) => {
        if (err) return reject(err);
        return resolve();
      });
    });

  const close = () =>
    new Promise((resolve, reject) => {
      rawDb.close((err) => {
        if (err) return reject(err);
        return resolve();
      });
    });

  let transactionQueue = Promise.resolve();

  const withTransaction = (workFn) => {
    const execution = transactionQueue.then(async () => {
      await run('BEGIN TRANSACTION');
      try {
        const result = await workFn();
        await run('COMMIT');
        return result;
      } catch (err) {
        await run('ROLLBACK').catch(() => {});
        throw err;
      }
    });
    transactionQueue = execution.catch(() => {});
    return execution;
  };

  const init = async ({ seed = true } = {}) => {
    await run('PRAGMA foreign_keys = ON');
    await exec(`
      CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        pass TEXT NOT NULL
      );

      CREATE TABLE IF NOT EXISTS courses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        price REAL NOT NULL CHECK (price >= 0),
        active INTEGER NOT NULL DEFAULT 1
      );

      CREATE TABLE IF NOT EXISTS enrollments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        course_id INTEGER NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
      );

      CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        enrollment_id INTEGER NOT NULL,
        amount REAL NOT NULL CHECK (amount >= 0),
        status TEXT NOT NULL,
        FOREIGN KEY (enrollment_id) REFERENCES enrollments(id) ON DELETE CASCADE
      );

      CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        action TEXT NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
      );
    `);

    if (seed) {
      const existingUsers = await get('SELECT COUNT(*) AS count FROM users');
      if (existingUsers.count === 0) {
        const seededPasswordHash = hashPassword('123456');
        const userResult = await run(
          'INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
          ['Leonan', 'leonan@fullcycle.com.br', seededPasswordHash]
        );
        const course1 = await run(
          'INSERT INTO courses (title, price, active) VALUES (?, ?, ?)',
          ['Clean Architecture', 997.0, 1]
        );
        await run(
          'INSERT INTO courses (title, price, active) VALUES (?, ?, ?)',
          ['Docker', 497.0, 1]
        );
        const enrollmentResult = await run(
          'INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)',
          [userResult.lastID, course1.lastID]
        );
        await run(
          'INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
          [enrollmentResult.lastID, 997.0, 'PAID']
        );
      }
    }
  };

  return { run, get, all, exec, close, withTransaction, init };
}

module.exports = { createDatabase };
