function write(stream, level, message) {
    stream.write(`${new Date().toISOString()} [${level}] ${message}\n`);
}

module.exports = {
    info: (message) => write(process.stdout, 'INFO', message),
    warn: (message) => write(process.stderr, 'WARN', message),
    error: (message, err) => write(process.stderr, 'ERROR', err ? `${message}: ${err.stack || err}` : message),
};
