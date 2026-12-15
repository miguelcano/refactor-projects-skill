# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
ADMIN_TOKEN=troque-este-token npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória por padrão e já carrega seeds automaticamente no boot.

Exemplos de requisições estão em `api.http`.

## Configuração

Todas as configurações vêm de variáveis de ambiente (veja `.env.example`; o projeto não carrega `.env` automaticamente, exporte as variáveis no shell):

| Variável | Padrão | Uso |
|---|---|---|
| `PORT` | `3000` | Porta HTTP |
| `APP_HOST` | (todas as interfaces) | Interface de escuta |
| `DB_PATH` | `:memory:` | Arquivo do banco SQLite |
| `PAYMENT_GATEWAY_KEY` | vazio | Chave do gateway de pagamento |
| `ADMIN_TOKEN` | vazio | Token das rotas administrativas |

## Rotas administrativas

`GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem o header `X-Admin-Token` com o valor de `ADMIN_TOKEN`:

- header ausente ou token errado → `401`
- `ADMIN_TOKEN` não configurado → `403` (rotas desabilitadas)

```bash
curl -H "X-Admin-Token: $ADMIN_TOKEN" http://localhost:3000/api/admin/financial-report
```

## Estrutura

```
src/
├── app.js            # composition root + listen
├── config/           # variáveis de ambiente
├── database/         # conexão promisificada, transações, schema e seed
├── models/           # SQL parametrizado por entidade
├── controllers/      # checkout, relatório financeiro, usuários
├── routes/           # mapeamento HTTP → controller (guard nas rotas administrativas)
├── services/         # logger, hash de senha, gateway de pagamento
└── middlewares/      # asyncHandler, error handler, requireAdminToken
```
