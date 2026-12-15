const sqlite3 = require('sqlite3');
const { promisify } = require('util');

// Envolve a API só-callback do sqlite3 em Promises.
function wrap(raw) {
    const db = {
        get: promisify(raw.get.bind(raw)),
        all: promisify(raw.all.bind(raw)),
        exec: promisify(raw.exec.bind(raw)),
        run: (sql, params = []) => new Promise((resolve, reject) => {
            raw.run(sql, params, function onRun(err) {
                if (err) return reject(err);
                return resolve({ lastID: this.lastID, changes: this.changes });
            });
        }),
        close: promisify(raw.close.bind(raw)),
    };

    // A conexão é única: transações são enfileiradas para que um BEGIN nunca
    // comece enquanto outra transação ainda está aberta.
    let queue = Promise.resolve();
    db.transaction = (work) => {
        const result = queue.then(async () => {
            await db.run('BEGIN');
            try {
                const value = await work(db);
                await db.run('COMMIT');
                return value;
            } catch (err) {
                await db.run('ROLLBACK').catch(() => {});
                throw err;
            }
        });
        queue = result.catch(() => {});
        return result;
    };

    return db;
}

function openDatabase(dbPath) {
    return new Promise((resolve, reject) => {
        const raw = new sqlite3.Database(dbPath, (err) => (err ? reject(err) : resolve(wrap(raw))));
    });
}

module.exports = { openDatabase };
