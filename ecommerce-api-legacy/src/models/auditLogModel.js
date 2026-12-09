module.exports = (db) => ({
    record: (action, conn = db) =>
        conn.run("INSERT INTO audit_logs (action, created_at) VALUES (?, datetime('now'))", [action]),
});
