# Análise de Projeto — Heurísticas (Fase 1)

Objetivo: descobrir, **somente lendo arquivos**, o que é o projeto, como roda e como está organizado.

## 1. Inventário de arquivos

```bash
# arquivos-fonte (ajuste as extensões à linguagem detectada)
find . -type f \( -name '*.py' -o -name '*.js' -o -name '*.ts' -o -name '*.mjs' -o -name '*.cjs' \
  -o -name '*.java' -o -name '*.go' -o -name '*.rb' -o -name '*.php' -o -name '*.cs' \) \
  -not -path '*/node_modules/*' -not -path '*/.venv/*' -not -path '*/venv/*' \
  -not -path '*/__pycache__/*' -not -path '*/.git/*' -not -path '*/.claude/*' -not -path '*/dist/*' -not -path '*/build/*'
# linhas por arquivo
... | xargs wc -l
```

Conte como "source files" apenas código da aplicação (inclui scripts como `seed.py`; exclui testes de terceiros, lockfiles, `.http`, `.md`, `.db`).

## 2. Linguagem e framework

| Manifesto / sinal | Linguagem | Como achar o framework |
|---|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py` | Python | `flask`, `fastapi`, `django`, `sqlalchemy`, `flask-sqlalchemy` nas deps; `from flask import Flask`, `FastAPI()` no código |
| `package.json` | JavaScript/TypeScript (`tsconfig.json` → TS) | `dependencies`: `express`, `fastify`, `koa`, `@nestjs/*`, `sqlite3`, `pg`, `mongoose`, `sequelize`, `prisma` |
| `pom.xml`, `build.gradle` | Java/Kotlin | `spring-boot-starter-*` |
| `go.mod` | Go | `gin-gonic`, `echo`, `chi`, `net/http` |
| `Gemfile` | Ruby | `rails`, `sinatra` |
| `composer.json` | PHP | `laravel/framework`, `symfony/*` |

- Reporte a **versão declarada** no manifesto (`flask==3.1.1`, `"express": "^4.18.2"`). Se só houver range, reporte o range.
- Versão da linguagem: `python_requires`, `engines.node`, `.nvmrc`, `.python-version`; se nada declarado, diga "não declarada".

## 3. Banco de dados e persistência

| Sinal | Conclusão |
|---|---|
| `import sqlite3`, `sqlite3.connect(` | SQLite via driver nativo, SQL manual |
| `SQLAlchemy()`, `db.Model`, `SQLALCHEMY_DATABASE_URI` | ORM SQLAlchemy (ver URI para o banco) |
| `require('sqlite3')`, `new sqlite3.Database(':memory:')` | SQLite (em memória ⇒ dados se perdem no restart) |
| `mongoose.connect`, `pg.Pool`, `mysql.createConnection`, `PrismaClient` | MongoDB / PostgreSQL / MySQL / Prisma |

Tabelas/entidades: procure `CREATE TABLE`, `__tablename__`, `class X(db.Model)`, `mongoose.model(`, `@Entity`.

## 4. Domínio

Deduza o domínio pelos nomes de tabelas, rotas e entidades (ex.: `produtos`, `pedidos` ⇒ e-commerce; `courses`, `enrollments`, `payments` ⇒ LMS com checkout; `tasks`, `categories` ⇒ task manager). Leia o README do projeto, se houver. Descreva em uma linha: tipo de sistema + entidades principais.

## 5. Entry point e comando de execução

- Python: arquivo com `if __name__ == '__main__':` / `app.run(`; README "Como rodar".
- Node: `scripts.start` e `main` do `package.json`; arquivo com `app.listen(`.
- Registre também passos de setup obrigatórios (ex.: `python seed.py`).

## 6. Inventário de endpoints

```bash
grep -rnE "@\w+\.route\(|add_url_rule\(|Blueprint\(" --include='*.py' .
grep -rnE "(app|router)\.(get|post|put|patch|delete|use)\(" --include='*.js' --include='*.ts' .
```

Para cada rota: método, caminho completo (considere `url_prefix` de blueprints / prefixo de `app.use('/x', router)`), handler e `arquivo:linha`.

## 7. Mapeamento da arquitetura atual

Classifique o projeto em um destes perfis — ele determina a estratégia da Fase 3:

| Perfil | Sinais | Estratégia na Fase 3 |
|---|---|---|
| **Monolito desestruturado** | ≤ 5 arquivos; um arquivo mistura rotas + SQL + regras; classe "Manager"/"App" com tudo; config hardcoded | Decompor por completo na estrutura-alvo |
| **Camadas parciais** | Já existem pastas `models/`, `routes/`, `services/`, `utils/`, mas rotas contêm regras de negócio/queries, serviços não são usados, helpers duplicam lógica | Preservar o que está correto; introduzir controllers, config e error handler; mover lógica das rotas; eliminar duplicação |
| **MVC adequado** | Rotas finas, controllers, models, config externa | Apenas corrigir findings pontuais |

Para descrever a arquitetura atual, responda: onde ficam (a) definição de rotas, (b) regras de negócio, (c) acesso a dados, (d) configuração, (e) tratamento de erros? Se a resposta para três ou mais for "o mesmo arquivo", é monolito.

## 8. Saída

Preencha o bloco `PHASE 1: PROJECT ANALYSIS` definido no `SKILL.md` e a tabela de endpoints:

```
| # | Method | Path | Handler | Location |
|---|--------|------|---------|----------|
| 1 | GET | /produtos | listar_produtos | controllers.py:5 |
```
