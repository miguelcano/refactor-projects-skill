const PAYMENT_STATUS = Object.freeze({ PAID: 'PAID', DENIED: 'DENIED' });

module.exports = (db) => ({
    async create({ enrollmentId, amount, status }, conn = db) {
        const { lastID } = await conn.run('INSERT INTO payments (enrollment_id, amount, status) VALUES (?, ?, ?)',
            [enrollmentId, amount, status]);
        return lastID;
    },
});

module.exports.PAYMENT_STATUS = PAYMENT_STATUS;
