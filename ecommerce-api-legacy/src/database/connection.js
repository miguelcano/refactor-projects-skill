const sqlite3 = require('sqlite3');

// Expõe a API callback do sqlite3 como Promises e serializa transações
// (a conexão é única, então duas transações não podem se intercalar).
function wrap(raw) {
    let transactionQueue = Promise.resolve();

    const db = {
        get: (sql, params = []) => new Promise((resolve, reject) =>
            raw.get(sql, params, (err, row) => (err ? reject(err) : resolve(row)))),
        all: (sql, params = []) => new Promise((resolve, reject) =>
            raw.all(sql, params, (err, rows) => (err ? reject(err) : resolve(rows)))),
        run: (sql, params = []) => new Promise((resolve, reject) =>
            raw.run(sql, params, function onRun(err) {
                if (err) return reject(err);
                resolve({ lastID: this.lastID, changes: this.changes });
            })),
        exec: (sql) => new Promise((resolve, reject) =>
            raw.exec(sql, (err) => (err ? reject(err) : resolve()))),
        close: () => new Promise((resolve, reject) =>
            raw.close((err) => (err ? reject(err) : resolve()))),
    };

    db.transaction = (work) => {
        const result = transactionQueue.then(async () => {
            await db.exec('BEGIN');
            try {
                const value = await work(db);
                await db.exec('COMMIT');
                return value;
            } catch (err) {
                await db.exec('ROLLBACK');
                throw err;
            }
        });
        transactionQueue = result.catch(() => {});
        return result;
    };

    return db;
}

function openDatabase(path) {
    return new Promise((resolve, reject) => {
        const raw = new sqlite3.Database(path, (err) => (err ? reject(err) : resolve(wrap(raw))));
    });
}

module.exports = { openDatabase };
