module.exports = (db) => ({
    // Uma única query (sem N+1): cada linha é um curso com uma de suas matrículas (ou nenhuma).
    findCourseEnrollmentPayments: () => db.all(`
        SELECT c.id AS course_id, c.title, e.id AS enrollment_id,
               u.name AS student_name, p.amount, p.status
        FROM courses c
        LEFT JOIN enrollments e ON e.course_id = c.id
        LEFT JOIN users u ON u.id = e.user_id
        LEFT JOIN payments p ON p.id = (
            SELECT MIN(id) FROM payments WHERE enrollment_id = e.id
        )
        ORDER BY c.id, e.id`),
});
