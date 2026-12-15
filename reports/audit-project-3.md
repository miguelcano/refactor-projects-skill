================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python (versão não declarada; .venv com 3.13) + Flask 3.0.0 (SQLite via Flask-SQLAlchemy 3.1.1 / SQLAlchemy 2.x)
Files:   15 analyzed | ~1158 lines of code
Profile: Camadas parciais
Date:    2026-12-15

## Summary
CRITICAL: 3 | HIGH: 3 | MEDIUM: 5 | LOW: 6

## Findings

### F-01 [CRITICAL] Exposição de dados sensíveis (AP-05)
File: models/user.py:16-25
File: routes/user_routes.py:33, 85-86, 129, 207-211
Evidence: `'password': self.password,` / `'token': 'fake-jwt-token-' + str(user.id)`
Description: `User.to_dict()` inclui o hash da senha, e esse dicionário é devolvido por `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `POST /login`. O login devolve um "token" previsível (`fake-jwt-token-<id>`) que qualquer cliente consegue forjar sem credenciais.
Impact: Qualquer cliente obtém o hash MD5 (sem salt) da senha de qualquer usuário e pode quebrá-lo offline; o token não autentica nada e pode ser montado para qualquer id.
Recommendation: Remover `password` da serialização pública e substituir o token previsível por um token aleatório (`secrets.token_urlsafe`), mantendo a chave `token` na resposta (PB-10)

### F-02 [CRITICAL] Armazenamento inseguro de senha (AP-06)
File: models/user.py:3, 27-32
Evidence: `self.password = hashlib.md5(pwd.encode()).hexdigest()`
Description: Senhas são gravadas como MD5 puro, sem salt, e comparadas com `==` (não constante).
Impact: MD5 sem salt é quebrado por rainbow tables em segundos; um vazamento do banco expõe todas as senhas.
Recommendation: `werkzeug.security.generate_password_hash` / `check_password_hash` (scrypt/pbkdf2 com salt), com verificação de compatibilidade para hashes MD5 legados já gravados (PB-10)

### F-03 [CRITICAL] Credenciais / segredos hardcoded (AP-01)
File: app.py:11-13
File: services/notification_service.py:7-10
Evidence: `app.config['SECRET_KEY'] = 'super-secret-key-123'` / `self.email_password = 'senha123'`
Description: `SECRET_KEY`, URI do banco e credenciais SMTP (host, porta, usuário e senha) estão fixos no código-fonte e versionados.
Impact: Quem lê o repositório tem a chave de assinatura do Flask e a senha da conta de e-mail; não há como trocar segredos por ambiente sem editar código.
Recommendation: Módulo `config` lendo variáveis de ambiente (`SECRET_KEY`, `DATABASE_URL`, `SMTP_*`), com `.env.example` sem valores reais (PB-01)

### F-04 [HIGH] Rota sensível sem autenticação/autorização (AP-24)
File: routes/user_routes.py:10, 27, 42, 92, 134
File: routes/report_routes.py:12, 103, 211
Routes: GET /users (routes/user_routes.py:10)
Routes: GET /users/<int:user_id> (routes/user_routes.py:27)
Routes: POST /users (routes/user_routes.py:42)
Routes: PUT /users/<int:user_id> (routes/user_routes.py:92)
Routes: DELETE /users/<int:user_id> (routes/user_routes.py:134)
Routes: GET /reports/summary (routes/report_routes.py:12)
Routes: GET /reports/user/<int:user_id> (routes/report_routes.py:103)
Routes: DELETE /categories/<int:cat_id> (routes/report_routes.py:211)
Evidence: `role = data.get('role', 'user')` (routes/user_routes.py:52) / `user.role = data['role']` (routes/user_routes.py:122)
Description: O projeto não tem nenhum mecanismo de autenticação (nenhum decorator, middleware ou checagem de token). Qualquer cliente anônimo pode: listar todos os usuários com e-mail e papel (`GET /users`) e ver os dados pessoais de qualquer um (`GET /users/<id>`); criar um usuário já com `role: "admin"` vindo do payload (`POST /users`); promover qualquer conta a admin, trocar e-mail/senha ou desativar outro usuário (`PUT /users/<id>`); apagar qualquer usuário junto com todas as suas tasks (`DELETE /users/<id>`); ler relatórios de produtividade de todos os usuários (`GET /reports/summary`) e o relatório individual com e-mail (`GET /reports/user/<id>`); apagar categorias compartilhadas por todas as tasks (`DELETE /categories/<id>`).
Impact: Escalada de privilégio trivial (auto-cadastro como admin, promoção de qualquer conta), sequestro de contas via troca de senha/e-mail, exclusão em massa de dados e vazamento de dados pessoais e de produtividade.
Recommendation: Guard por token (`ADMIN_TOKEN` + header `X-Admin-Token`, fechado por padrão) em todas as rotas listadas (PB-09). Rotas deixadas públicas de propósito: `POST /login`, `GET /health`, `GET /` (públicas por natureza); CRUD/consulta de tasks (`/tasks*`), `GET /users/<id>/tasks`, `GET /categories`, `POST /categories`, `PUT /categories/<id>` (dados colaborativos do domínio, sem dados pessoais nem campo privilegiado e sem efeito destrutivo em cascata).

### F-05 [HIGH] Regra de negócio e acesso a dados na camada de rota (AP-07)
File: routes/task_routes.py:11-63, 85-154, 156-223, 240-271, 273-299
File: routes/user_routes.py:42-90, 92-132, 134-151, 153-183, 185-211
File: routes/report_routes.py:12-101, 103-155, 157-165
Evidence: `tasks = Task.query.all()` ... `if t.due_date < datetime.utcnow():` (routes/task_routes.py:14, 31)
Description: Os handlers fazem tudo: parse do JSON, validação, queries ORM (50 chamadas `.query.` nos arquivos de rota), cálculo de atraso, estatísticas, taxa de conclusão, serialização campo a campo e commit/rollback. `summary_report` tem 90 linhas; `create_task` 70; `update_task` 68. Não existe camada de controller/serviço.
Impact: Regras não são reutilizáveis nem testáveis sem HTTP; qualquer mudança de regra exige editar vários handlers.
Recommendation: Introduzir controllers com o fluxo e as regras, models com as consultas, e deixar nas rotas só o mapeamento HTTP → controller (PB-04)

### F-06 [HIGH] Configuração insegura de execução (AP-11)
File: app.py:11, 15, 34
Evidence: `app.run(debug=True, host='0.0.0.0', port=5000)`
Description: O servidor sobe com o debugger do Werkzeug ativo e escutando em todas as interfaces; CORS liberado para qualquer origem; URI do banco, host e porta fixos no código.
Impact: Com `debug=True` exposto na rede, o console do Werkzeug permite execução remota de código; CORS aberto deixa qualquer site chamar a API a partir do navegador da vítima.
Recommendation: `DEBUG`, `APP_HOST`, `PORT`, `CORS_ORIGINS` e `DATABASE_URL` vindos do ambiente, com debug desligado e host `127.0.0.1` por padrão (PB-01)

### F-07 [MEDIUM] Queries N+1 (AP-12)
File: routes/task_routes.py:16, 41-57
File: routes/user_routes.py:14-22
File: routes/report_routes.py:15-28, 53-56, 160-163
Evidence: `user = User.query.get(t.user_id)` (routes/task_routes.py:42) / `cat_data['task_count'] = Task.query.filter_by(category_id=c.id).count()` (routes/report_routes.py:163)
Description: `GET /tasks` faz até 2 queries por task (usuário e categoria); `GET /users` dispara o lazy-load de `u.tasks` por usuário; o resumo faz 1 query de tasks por usuário, mais 12 `count()` separados para status e prioridade; `GET /categories` faz um `count()` por categoria.
Impact: O número de queries cresce linearmente com o volume de dados; latência e carga no banco aumentam a cada registro.
Recommendation: Eager loading (`joinedload`) e agregações com `GROUP BY` em métodos do model (PB-06)

### F-08 [MEDIUM] Validação de entrada ausente ou inconsistente (AP-14)
File: routes/task_routes.py:96-100, 113, 166-169, 182, 260-264
File: routes/user_routes.py:102-103, 114-115, 124-125
File: routes/report_routes.py:180, 196-202
Evidence: `if priority < 1 or priority > 5:` (routes/task_routes.py:113) / `data = request.get_json()` seguido de `if 'name' in data:` (routes/report_routes.py:196-197)
Description: `priority` não tem o tipo checado (string → `TypeError` → 500); `title` com tipo diferente de string quebra o `len`; `?priority=abc`/`?user_id=abc` na busca geram `ValueError` → 500; `PUT /categories/<id>` não trata corpo vazio (`None` → 500); `name` aceita vazio no update de usuário e `active` aceita qualquer tipo; `color` não é validada apesar de existir `is_valid_color`. Create e update de task validam de formas diferentes (mensagens e formatos de data distintos).
Impact: Entradas inválidas viram 500 em vez de 400, e dados inconsistentes entram no banco.
Recommendation: Validadores centralizados reutilizados por create e update, com checagem de tipo e retorno 400 (PB-07)

### F-09 [MEDIUM] Código duplicado (AP-13)
File: routes/task_routes.py:17-28, 30-39, 71-80, 110, 177, 284-287, 296
File: routes/user_routes.py:15-23, 61, 71, 106, 120, 162-180
File: routes/report_routes.py:33-36, 67, 132-135, 151
File: models/task.py:38-60
File: utils/helpers.py:57-110
Evidence: `if t.status != 'done' and t.status != 'cancelled':` (repetido em 6 handlers)
Description: A regra de "task atrasada" é reescrita inline em 6 lugares, enquanto `Task.is_overdue()` existe e não é usado; a lista de status está repetida em 4 lugares, a de roles em 3; a regex de e-mail em 3; a serialização de task é montada campo a campo em vez de usar `to_dict()`; o cálculo de `completion_rate` aparece 3 vezes ao lado de um `calculate_percentage` não usado; `process_task_data` reimplementa a validação das rotas sem ser chamado.
Impact: Corrigir uma regra exige achar todas as cópias; as cópias já divergem (mensagens de erro diferentes entre create e update).
Recommendation: Uma única fonte para regras (`Task.is_overdue`, constantes de domínio, validadores) e serialização via `to_dict` (PB-07)

### F-10 [MEDIUM] Tratamento de erros descentralizado (AP-15)
File: routes/task_routes.py:62, 137, 151, 204, 221, 236
File: routes/user_routes.py:87, 130, 149
File: routes/report_routes.py:186, 207, 221
File: utils/helpers.py:46, 49, 88
File: services/notification_service.py:23
Evidence: `except:` / `return jsonify({'error': 'Erro interno'}), 500` (routes/task_routes.py:62-63)
Description: Cada handler tem seu próprio `try/except` (vários `except:` nus que engolem até `KeyboardInterrupt`), sem log do erro; não há error handler global, então erros fora desses blocos (ex.: `TypeError` de validação) devolvem a página HTML padrão do Flask.
Impact: Falhas são silenciadas, o formato do erro varia por rota e o diagnóstico em produção fica impossível.
Recommendation: Error handler centralizado (`errorhandler`) com exceções de domínio mapeadas para status e logging (PB-08)

### F-11 [MEDIUM] Uso de APIs deprecated (AP-16)
File: routes/task_routes.py:31, 42, 51, 67, 72, 117, 122, 158, 188, 195, 215, 227, 285
File: routes/user_routes.py:29, 94, 136, 155, 172
File: routes/report_routes.py:35, 42, 45, 71, 105, 133, 192, 213
File: models/task.py:15-16, 52
File: models/category.py:11
File: utils/helpers.py:38
File: services/notification_service.py:35
File: seed.py:66-74
Evidence: `task = Task.query.get(task_id)` / `if t.due_date < datetime.utcnow():`
Description: `Model.query.get()` é legado no SQLAlchemy 2.x (LegacyAPIWarning) e `datetime.utcnow()` é deprecated desde o Python 3.12 (o `.venv` usa 3.13). Todo o acesso usa a API `Model.query` legada (1.x).
Impact: Warnings em runtime hoje e quebra em versões futuras do SQLAlchemy/Python.
Recommendation: `db.session.get(Model, id)`, `db.select(...)` e um helper de relógio UTC naive com `datetime.now(timezone.utc)` (PB-12)

### F-12 [LOW] Imports não usados / código morto (AP-21)
File: app.py:7
File: routes/task_routes.py:7
File: routes/user_routes.py:6
File: routes/report_routes.py:7-8
File: models/task.py:3, 38-60
File: models/user.py:34-38
File: utils/helpers.py:3-7, 9-116
File: services/notification_service.py:1-48
Evidence: `import json, os, sys, time` (routes/task_routes.py:7)
Description: `os, sys, json` (app.py), `json, os, sys, time` (task_routes), `hashlib, json` (user_routes), `format_date, calculate_percentage, json` (report_routes) e `json` (models/task.py) não são usados. Em `utils/helpers.py`, nenhuma função nem constante é usada pelo resto do projeto; `Task.validate_status/validate_priority/is_overdue` e `User.is_admin` nunca são chamados; `NotificationService` nunca é instanciado.
Impact: Ruído na leitura, falsa impressão de que há validação centralizada e superfície maior para manutenção.
Recommendation: Remover imports mortos e passar a usar (ou remover) os helpers e o serviço (PB-07)

### F-13 [LOW] `print` como mecanismo de log (AP-22)
File: routes/task_routes.py:149, 153, 219, 234
File: routes/user_routes.py:83, 89, 147
File: services/notification_service.py:21, 24
File: utils/helpers.py:39, 41
Evidence: `print(f"ERRO: {str(e)}")` (routes/user_routes.py:89)
Description: Eventos e erros são registrados com `print`, sem nível, timestamp padronizado ou destino configurável.
Impact: Logs não filtráveis nem coletáveis; erros se perdem no stdout.
Recommendation: `logging` configurado no composition root (PB-08)

### F-14 [LOW] Magic numbers / magic strings (AP-19)
File: routes/task_routes.py:96, 99, 103-104, 113, 167, 169, 182
File: routes/user_routes.py:52, 64, 115
File: routes/report_routes.py:45, 129, 180
File: app.py:34
Evidence: `if len(password) < 4:` (routes/user_routes.py:64) / `seven_days_ago = datetime.utcnow() - timedelta(days=7)` (routes/report_routes.py:45)
Description: Limites de título (3/200), faixa de prioridade (1..5), prioridade padrão (3), tamanho mínimo de senha (4), janela de atividade (7 dias), corte de "alta prioridade" (≤ 2), cor padrão e porta aparecem como literais, embora `utils/helpers.py:110-116` defina constantes para vários deles.
Impact: Regras de negócio espalhadas e fáceis de divergir.
Recommendation: Constantes nomeadas em um único módulo de domínio (PB-07)

### F-15 [LOW] Condicionais profundamente aninhadas (AP-23)
File: models/task.py:38-60
File: models/user.py:34-38
File: routes/task_routes.py:30-57
File: utils/helpers.py:21-23, 53-55
Evidence: `if self.due_date:` → `if self.due_date < datetime.utcnow():` → `if self.status != 'done' ...: return True else: return False`
Description: Arrow code de 3 níveis com `else: return False` e funções booleanas no formato `if x: return True else: return False`.
Impact: Leitura difícil e mais pontos para erro de lógica.
Recommendation: Guard clauses e expressões booleanas diretas (PB-07)

### F-16 [LOW] Nomenclatura ruim (AP-20)
File: routes/report_routes.py:24-28
File: routes/task_routes.py:16, 51, 122, 195
File: models/category.py:14
Evidence: `p1 = Task.query.filter_by(priority=1).count()`
Description: Variáveis `p1..p5`, `t`, `u`, `c`, `cat`, `d` que não revelam intenção fora de laços curtos.
Impact: Leitura mais lenta e propensa a erro.
Recommendation: Nomes descritivos em variáveis internas, sem alterar as chaves do JSON (PB-07)

### F-17 [LOW] Estado mutável acumulado em instância de serviço (AP-08)
File: services/notification_service.py:6, 31-36
Evidence: `self.notifications.append({`
Description: `NotificationService` acumula notificações numa lista em memória da instância, sem limite e sem persistência.
Impact: Se a instância for compartilhada entre requisições, a lista cresce indefinidamente e é perdida no restart; hoje é código morto (F-12).
Recommendation: Serviço sem estado acumulado, com configuração injetada (PB-05)

## Deprecated APIs
| API | Location | Modern replacement |
|-----|----------|--------------------|
| `datetime.utcnow()` | routes/task_routes.py:31, 72, 215, 285; routes/user_routes.py:172; routes/report_routes.py:35, 42, 45, 71, 133; models/task.py:15-16, 52; models/category.py:11; utils/helpers.py:38; services/notification_service.py:35; seed.py:66-74 | `datetime.now(timezone.utc)` |
| `Model.query.get(id)` | routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213 | `db.session.get(Model, id)` |
| `Model.query.filter_by(...)` / `Model.query.all()` (API legada 1.x) | routes/task_routes.py:14, 247, 275-281; routes/user_routes.py:12, 35, 67, 109, 140, 159, 197; routes/report_routes.py:15-30, 46-53, 56, 109, 159, 163 | `db.session.execute(db.select(Model).filter_by(...)).scalars()` |
| `hashlib.md5` para senha | models/user.py:29, 32 | `werkzeug.security.generate_password_hash` (ver F-02) |

## Architecture Overview
- Current: Camadas parciais — `models/` só com entidades, `routes/` com Blueprints que concentram validação, queries, regras e serialização; `utils/helpers.py` e `services/notification_service.py` existem mas não são usados; configuração e segredos fixos em `app.py`; sem error handler nem autenticação.
- Target:  `config/` (env) → `models/` (entidades + consultas) → `controllers/` (fluxo, validação, regras) → `routes/` (Blueprints finos) + `middlewares/` (error handler e guard `X-Admin-Token`), montados por `create_app()` em `app.py`.

================================
Total: 17 findings
================================
