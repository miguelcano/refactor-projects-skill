function createUserController({ userModel, logger }) {
    return {
        async remove(rawId) {
            const id = Number(rawId);
            // Id inválido não corresponde a nenhum usuário: nada a apagar (mesma resposta de antes).
            if (!Number.isInteger(id) || id <= 0) return;
            await userModel.removeWithDependents(id);
            logger.info(`Usuário ${id} removido com matrículas e pagamentos`);
        },
    };
}

module.exports = { createUserController };
