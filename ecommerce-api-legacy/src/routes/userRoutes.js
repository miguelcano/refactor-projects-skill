const express = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

// Mensagem mantida idêntica à original para preservar o contrato HTTP.
const DELETE_USER_MESSAGE = 'Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.';

module.exports = (userController, adminOnly) => {
    const router = express.Router();
    router.delete('/api/users/:id', adminOnly, asyncHandler(async (req, res) => {
        await userController.remove(req.params.id);
        res.send(DELETE_USER_MESSAGE);
    }));
    return router;
};
