# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`, refatorada para MVC.

## Como rodar

```bash
pip install -r requirements.txt
ADMIN_TOKEN=troque-este-token python app.py
```

A aplicação sobe em `http://127.0.0.1:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo (senhas gravadas como hash; senhas legadas em texto puro de um `loja.db` antigo são convertidas no boot).

## Configuração

Todas as opções vêm de variáveis de ambiente (veja `.env.example`): `SECRET_KEY`, `ADMIN_TOKEN`, `APP_HOST`, `PORT`, `FLASK_DEBUG`, `DATABASE_PATH`, `CORS_ORIGINS`. Os defaults permitem subir sem nenhuma variável, mas com as rotas protegidas desabilitadas.

## Rotas protegidas

As rotas abaixo exigem o header `X-Admin-Token` com o valor de `ADMIN_TOKEN`:

| Método | Rota |
|---|---|
| POST | `/admin/reset-db` |
| POST | `/admin/query` (somente `SELECT`, em conexão somente leitura) |
| GET | `/usuarios` |
| GET | `/usuarios/<id>` |
| GET | `/pedidos` |
| GET | `/pedidos/usuario/<usuario_id>` |
| PUT | `/pedidos/<pedido_id>/status` |
| GET | `/relatorios/vendas` |
| POST | `/produtos` |
| PUT | `/produtos/<id>` |
| DELETE | `/produtos/<id>` |

- Sem `ADMIN_TOKEN` configurado no servidor → `403`.
- Header ausente ou com valor errado → `401`.

```bash
curl -H "X-Admin-Token: $ADMIN_TOKEN" http://127.0.0.1:5000/relatorios/vendas
```

## Estrutura

```
app.py                  # entry point (python app.py)
src/
├── app.py              # composition root: create_app()
├── config/settings.py  # variáveis de ambiente
├── database.py         # conexão por requisição, schema, seed
├── errors.py           # erros de domínio
├── validators.py       # validação e constantes de domínio
├── models/             # acesso a dados (SQL parametrizado)
├── controllers/        # casos de uso e regras de negócio
├── views/              # blueprints: rotas + serialização
├── services/           # notificações
└── middlewares/        # guard de token e error handler
```
