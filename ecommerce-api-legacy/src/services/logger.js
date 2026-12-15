// Logger mínimo com níveis; nunca recebe dados de cartão, senhas ou chaves.
function createLogger(output = console) {
    const write = (level, method) => (message) => output[method](`${new Date().toISOString()} [${level}] ${message}`);
    return {
        info: write('INFO', 'info'),
        warn: write('WARN', 'warn'),
        error: write('ERROR', 'error'),
    };
}

module.exports = { createLogger };
