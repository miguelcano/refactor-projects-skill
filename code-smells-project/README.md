# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo.

## Configuração

A configuração vem de variáveis de ambiente (veja `.env.example`). Sem nenhuma variável, a aplicação sobe em `127.0.0.1:5000` com debug desligado.

- `SEED_ADMIN_PASSWORD`: senha do `admin@loja.com` criada no primeiro boot. Sem ela, o admin recebe uma senha aleatória que não é divulgada.
- `ADMIN_TOKEN`: habilita `/admin/query` (somente `SELECT`) e `/admin/reset-db`, que passam a exigir o header `X-Admin-Token`. Sem ele, esses endpoints respondem 403.

## Estrutura

```
app.py              # entry point (python app.py)
src/app.py          # composition root (create_app)
src/config/         # settings lidos do ambiente
src/database.py     # conexão por request, schema e seed
src/models/         # persistência (SQL parametrizado)
src/controllers/    # casos de uso e regras de negócio
src/views/          # blueprints: rotas + serialização JSON
src/services/       # notificações
src/middlewares/    # error handler central e guard de admin
src/validators.py   # validação de entrada e constantes de domínio
```
