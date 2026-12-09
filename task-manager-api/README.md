# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`, organizada em camadas MVC.

## Como rodar

```bash
pip install -r requirements.txt
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

## Configuração

Toda configuração vem de variáveis de ambiente (ou de um arquivo `.env`); veja `.env.example`. Os padrões permitem rodar localmente sem `.env`: `APP_HOST=127.0.0.1`, `PORT=5000`, `FLASK_DEBUG=false`, `DATABASE_URL=sqlite:///tasks.db`. Defina `SECRET_KEY` fora do desenvolvimento (sem ela, uma chave efêmera é gerada a cada boot e os tokens emitidos deixam de valer após reiniciar).

## Estrutura

```
app.py            # entry point + composition root (create_app)
config/           # settings lidas do ambiente
database.py       # instância do SQLAlchemy + helper de commit transacional
errors.py         # erros de domínio (ValidationError, NotFoundError, ...)
models/           # entidades, regras da entidade e consultas
controllers/      # casos de uso (validação, orquestração, regras)
routes/           # blueprints: HTTP -> controller -> JSON
middlewares/      # error handler central
services/         # e-mail (SMTP injetado) e tokens assinados
utils/            # validadores, relógio UTC, utilitários numéricos
seed.py           # dados de exemplo
```
