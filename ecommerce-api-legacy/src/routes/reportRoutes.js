const express = require('express');
const asyncHandler = require('../middlewares/asyncHandler');

module.exports = (reportController, adminOnly) => {
    const router = express.Router();
    router.get('/api/admin/financial-report', adminOnly, asyncHandler(async (req, res) => {
        res.json(await reportController.financialReport());
    }));
    return router;
};
