module.exports = ({ userModel }) => ({
    // Exclusão idempotente: ids inexistentes ou inválidos não removem nada.
    async deleteUser(idParam) {
        const id = Number(idParam);
        if (!Number.isInteger(id) || id <= 0) return false;
        return userModel.deleteWithDependents(id);
    },
});
