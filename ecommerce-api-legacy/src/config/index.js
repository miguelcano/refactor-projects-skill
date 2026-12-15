// Configuração lida exclusivamente de variáveis de ambiente (sem segredos no código).
function readConfig(env = process.env) {
    return Object.freeze({
        port: Number(env.PORT || 3000),
        // Sem APP_HOST, escuta em todas as interfaces (comportamento original do app.listen(port)).
        appHost: env.APP_HOST || undefined,
        // Padrão ':memory:' preserva o comportamento original (seed recriado a cada boot).
        dbPath: env.DB_PATH || ':memory:',
        paymentGatewayKey: env.PAYMENT_GATEWAY_KEY || '',
        // Guard das rotas administrativas: vazio => rotas protegidas respondem 403 (fechado por padrão).
        adminToken: env.ADMIN_TOKEN || '',
    });
}

module.exports = { readConfig };
