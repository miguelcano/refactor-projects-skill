# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`, já refatorada para MVC: `config/` (variáveis de ambiente), `models/` (entidades e consultas), `controllers/` (fluxo, validação e regras), `routes/` (Blueprints finos), `middlewares/` (error handler central e guard administrativo) e `app.py` como composition root.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # opcional: ajuste ADMIN_TOKEN, SECRET_KEY etc.
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

## Configuração

| Variável | Padrão | Uso |
|---|---|---|
| `ADMIN_TOKEN` | (vazio) | Token exigido no header `X-Admin-Token` pelas rotas administrativas. Sem valor, elas respondem **403**. |
| `SECRET_KEY` | gerada a cada boot | Assinatura do Flask e dos tokens devolvidos pelo `/login`. |
| `DATABASE_URL` | `sqlite:///tasks.db` | URI do SQLAlchemy. |
| `APP_HOST` / `PORT` | `127.0.0.1` / `5000` | Endereço do servidor. |
| `FLASK_DEBUG` | `false` | Liga o modo debug (nunca em rede aberta). |
| `CORS_ORIGINS` | `*` | Origens permitidas, separadas por vírgula. |
| `LOG_LEVEL` | `INFO` | Nível do logging. |

## Rotas administrativas

Exigem o header `X-Admin-Token: <ADMIN_TOKEN>`; sem o header ou com valor errado → **401**; sem `ADMIN_TOKEN` configurado no servidor → **403**.

- `GET /users`, `GET /users/<id>`, `POST /users`, `PUT /users/<id>`, `DELETE /users/<id>`
- `GET /reports/summary`, `GET /reports/user/<id>`
- `DELETE /categories/<id>`

```bash
curl -H "X-Admin-Token: $ADMIN_TOKEN" http://localhost:5000/reports/summary
```

As demais rotas (`/`, `/health`, `/login`, `/tasks*`, `GET /users/<id>/tasks`, `GET/POST /categories`, `PUT /categories/<id>`) continuam públicas.
