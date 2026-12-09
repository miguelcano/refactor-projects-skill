const express = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

module.exports = (userController) => {
    const router = express.Router();

    router.delete('/api/users/:id', asyncHandler(async (req, res) => {
        await userController.deleteUser(req.params.id);
        res.send('Usuário deletado, junto com suas matrículas e pagamentos.');
    }));

    return router;
};
