function formatLog(level, message, meta) {
  const entry = {
    timestamp: new Date().toISOString(),
    level,
    message,
    ...(meta ? { meta } : {}),
  };
  return JSON.stringify(entry);
}

const logger = {
  info(message, meta) {
    process.stdout.write(`${formatLog('INFO', message, meta)}\n`);
  },
  warn(message, meta) {
    process.stdout.write(`${formatLog('WARN', message, meta)}\n`);
  },
  error(message, meta) {
    process.stderr.write(`${formatLog('ERROR', message, meta)}\n`);
  },
};

module.exports = logger;
