module.exports = (db) => ({
    findByEmail: (email, conn = db) => conn.get('SELECT id FROM users WHERE email = ?', [email]),

    async create({ name, email, passwordHash }, conn = db) {
        const { lastID } = await conn.run('INSERT INTO users (name, email, pass) VALUES (?, ?, ?)',
            [name, email, passwordHash]);
        return lastID;
    },

    // Remove o usuário e os registros dependentes (pagamentos → matrículas → usuário) na mesma transação.
    removeWithDependents: (id) => db.transaction(async (tx) => {
        await tx.run('DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)', [id]);
        await tx.run('DELETE FROM enrollments WHERE user_id = ?', [id]);
        await tx.run('DELETE FROM users WHERE id = ?', [id]);
    }),
});
