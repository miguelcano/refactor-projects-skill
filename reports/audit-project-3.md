================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (SQLite via Flask-SQLAlchemy 3.1.1 / SQLAlchemy 2.x)
Files:   15 analyzed | ~1158 lines of code
Profile: Camadas parciais
Date:    2026-12-09

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 5 | LOW: 5

## Findings

### F-01 [CRITICAL] Exposição de dados sensíveis — hash de senha na resposta (AP-05)
File: models/user.py:16-25
File: routes/user_routes.py:33, 85-86, 129, 209
Evidence: `'password': self.password,`
Description: `User.to_dict()` serializa o campo `password` (hash MD5). Esse dicionário é devolvido em `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e dentro de `user` no `POST /login`.
Impact: Qualquer cliente obtém o hash de senha de qualquer usuário; como é MD5 sem salt (F-02), o hash é revertido por rainbow table em segundos.
Recommendation: Remover `password` da serialização pública (`to_dict`) e nunca devolver hash/segredo em respostas (PB-10). Mudança intencional de contrato: a chave `password` deixa de aparecer.

### F-02 [CRITICAL] Armazenamento inseguro de senha — MD5 sem salt (AP-06)
File: models/user.py:3, 29, 32
File: routes/user_routes.py:64, 115
Evidence: `self.password = hashlib.md5(pwd.encode()).hexdigest()`
Description: Senhas são "hasheadas" com MD5 puro, sem salt nem custo, e a comparação é feita por igualdade de string. A política aceita senhas de apenas 4 caracteres (`len(password) < 4`).
Impact: Hashes MD5 são quebrados trivialmente (rainbow tables / GPU); senhas iguais geram hashes iguais; combinado com F-01, todas as contas ficam comprometidas.
Recommendation: Usar `werkzeug.security.generate_password_hash` / `check_password_hash` (scrypt/pbkdf2 com salt) e centralizar a política mínima de senha em constante (PB-10).

### F-03 [CRITICAL] Credenciais / segredos hardcoded (AP-01)
File: app.py:11-13
File: services/notification_service.py:7-10
Evidence: `app.config['SECRET_KEY'] = 'super-secret-key-123'` / `self.email_password = 'senha123'`
Description: `SECRET_KEY`, URI do banco e credenciais SMTP (host, usuário e senha do Gmail) estão fixos no código-fonte versionado.
Impact: Quem tem acesso ao repositório tem os segredos; impossível rotacionar ou ter valores diferentes por ambiente sem alterar código.
Recommendation: Criar módulo `config` lendo variáveis de ambiente (`python-dotenv` já está no requirements) com `.env.example` (PB-01).

### F-04 [CRITICAL] Token de autenticação falso e previsível (AP-05)
File: routes/user_routes.py:207-211
Evidence: `'token': 'fake-jwt-token-' + str(user.id)`
Description: O login devolve um "token" que é apenas o prefixo fixo concatenado ao id do usuário; não há assinatura, expiração nem verificação em nenhuma rota.
Impact: Qualquer pessoa forja o token de qualquer usuário (basta saber o id); dá falsa sensação de autenticação a clientes.
Recommendation: Gerar token assinado e com expiração (ex.: `itsdangerous.URLSafeTimedSerializer` com `SECRET_KEY` da config) e validá-lo no guard de autenticação (PB-10, PB-09). Mantém a chave `token` na resposta.

### F-05 [HIGH] Endpoints sem autenticação/autorização e escalonamento de privilégio (AP-11)
File: routes/user_routes.py:42-90, 92-132, 134-151
File: routes/report_routes.py:12-101, 103-155, 167-223
File: routes/task_routes.py:85-238
Evidence: `role = data.get('role', 'user')` (user_routes.py:52) / `user.role = data['role']` (user_routes.py:122)
Description: Nenhuma rota exige autenticação. Qualquer cliente anônimo cria usuários com `role: "admin"`, promove qualquer usuário via `PUT /users/<id>`, apaga usuários (com todas as suas tasks), apaga categorias e lê relatórios de produtividade de todos os usuários.
Impact: Escalonamento de privilégio trivial e destruição de dados sem rastreabilidade.
Recommendation: Introduzir guard de autenticação (decorator/middleware) que valida o token de F-04 e checagem de papel (`User.is_admin`) para operações administrativas (DELETE de usuário/categoria, atribuição de `role`, relatórios) (PB-09). Aplicar de forma que o contrato atual dos clientes seja preservado (ex.: guard habilitável por config) e documentar como mudança intencional se ativado.

### F-06 [HIGH] Configuração insegura de execução (AP-11)
File: app.py:15, 34
Evidence: `app.run(debug=True, host='0.0.0.0', port=5000)` / `CORS(app)`
Description: O servidor sobe com o debugger do Werkzeug ativo e escutando em todas as interfaces; CORS libera qualquer origem sem configuração.
Impact: O debugger interativo exposto na rede permite execução de código remoto (protegido apenas por PIN); stack traces vazam detalhes internos; qualquer site pode chamar a API a partir do navegador da vítima.
Recommendation: Ler `DEBUG`, `HOST`, `PORT` e origens CORS da config/variáveis de ambiente com padrões seguros (`debug=False`, `127.0.0.1`) (PB-01).

### F-07 [HIGH] Regra de negócio e acesso a dados nas rotas — Fat Routes, sem camada de controller (AP-07)
File: routes/task_routes.py:12-63, 86-154, 157-223, 241-271, 274-299
File: routes/report_routes.py:13-101, 104-155, 158-165
File: routes/user_routes.py:43-90, 93-132, 135-151, 154-183
Evidence: `def summary_report():` … `Task.query.filter_by(status='pending').count()` … `'completion_rate': round((completed / total) * 100, 2)`
Description: Os handlers HTTP fazem tudo: parse do JSON, validação, queries ORM, regra de negócio (overdue, completion rate, estatísticas por status/prioridade, cascata de exclusão de tasks do usuário), serialização e commit. `summary_report` tem ~89 linhas; `create_task` ~69; `update_task` ~67. Não existe camada de controller/serviço e `services/` está vazio de uso. Além disso, categorias são servidas por `report_routes.py` (domínio misturado).
Impact: Regras não testáveis sem subir HTTP; alterações de regra exigem editar várias rotas; alto acoplamento entre transporte e domínio.
Recommendation: Criar controllers por domínio (tasks, users, categories, reports) com a lógica de aplicação; deixar as rotas apenas mapeando HTTP → controller e mover categorias para seu próprio blueprint mantendo as mesmas URLs (PB-04, PB-03).

### F-08 [HIGH] Falta de integridade referencial — registros órfãos (AP-10)
File: routes/report_routes.py:211-223
File: routes/user_routes.py:140-146
File: models/task.py:13-14, 20-21
Evidence: `db.session.delete(cat)` (sem tratar tasks com `category_id = cat_id`)
Description: `DELETE /categories/<id>` apaga a categoria e deixa as tasks apontando para um `category_id` inexistente (SQLite não aplica FKs por padrão e os relacionamentos não têm `cascade`/`ondelete`). Em `DELETE /users/<id>` a cascata para tasks é feita manualmente na rota, regra que deveria estar no modelo.
Impact: Dados inconsistentes (`category_name` nulo com `category_id` preenchido, contagens erradas nos relatórios); a regra de cascata depende de cada rota lembrar de aplicá-la.
Recommendation: Definir a política no modelo (`cascade='all, delete-orphan'` para tasks do usuário; `ondelete='SET NULL'`/desassociação explícita para categoria) e executar a exclusão dentro de uma única transação no controller (PB-11).

### F-09 [HIGH] Acoplamento forte sem injeção de dependência / sem composition root (AP-09)
File: app.py:9-31
File: services/notification_service.py:5-10, 15
File: seed.py:2
Evidence: `server = smtplib.SMTP(self.email_host, self.email_port)`
Description: `app.py` cria a aplicação global em tempo de import, com config fixa e `db.create_all()` executado no import; `seed.py` importa `app` diretamente, herdando esses efeitos colaterais. `NotificationService` instancia o cliente SMTP com host/credenciais fixos dentro de si mesmo, sem possibilidade de injeção.
Impact: Impossível criar uma instância da app com outra configuração (ex.: banco de teste) ou substituir o envio de e-mail por um fake em testes.
Recommendation: Introduzir `create_app(config)` como composition root (config, db, blueprints, error handlers) mantendo `python app.py` funcional; `NotificationService` recebendo a configuração SMTP por parâmetro (PB-05).

### F-10 [MEDIUM] Queries N+1 e contagens repetidas (AP-12)
File: routes/task_routes.py:16, 41-57, 275-281
File: routes/user_routes.py:14, 22
File: routes/report_routes.py:15-30, 55-56, 161-163
Evidence: `user = User.query.get(t.user_id)` / `cat = Category.query.get(t.category_id)` (dentro de `for t in tasks`)
Description: `GET /tasks` faz 2 queries extras por task; `GET /users` carrega `u.tasks` (lazy) por usuário; `GET /reports/summary` faz uma query de tasks por usuário além de 12 `COUNT` separados e um `Task.query.all()`; `GET /categories` faz um `COUNT` por categoria; `GET /tasks/stats` faz 5 `COUNT` + `all()`.
Impact: Número de queries cresce linearmente com os dados; latência alta em bases maiores.
Recommendation: Usar `joinedload`/`selectinload` nos relacionamentos e agregações `GROUP BY` (`func.count`) para estatísticas (PB-06).

### F-11 [MEDIUM] Código duplicado e helpers ignorados (AP-13)
File: routes/task_routes.py:17-28, 30-39, 71-80, 110, 177, 283-287, 296
File: routes/user_routes.py:61, 71, 106, 120, 162-180
File: routes/report_routes.py:33-37, 67, 132-135, 151
File: models/task.py:38-60
File: utils/helpers.py:14-23, 57-116
Evidence: `if t.due_date:` / `if t.due_date < datetime.utcnow():` / `if t.status != 'done' and t.status != 'cancelled':`
Description: O cálculo de "overdue" é reescrito 6 vezes enquanto `Task.is_overdue()` existe e não é usado; a serialização de task é remontada campo a campo (task_routes 17-28, user_routes 162-169) em vez de `to_dict()`; a lista de status e a de roles são repetidas inline apesar de `VALID_STATUSES`/`VALID_ROLES` em `helpers.py`; a validação de create × update de task é duplicada e `process_task_data`, `validate_email`, `calculate_percentage` existem sem uso; completion rate é calculado em 3 lugares.
Impact: Correções precisam ser replicadas em vários pontos e divergem facilmente (ex.: update não faz `strip` do título como `process_task_data`).
Recommendation: Centralizar regras no model (`is_overdue`, `to_dict`), constantes de domínio em um único módulo e um validador de task reutilizado por create/update (PB-07).

### F-12 [MEDIUM] Validação de entrada ausente ou inconsistente (AP-14)
File: routes/task_routes.py:104, 113, 166-170, 182, 260-264
File: routes/user_routes.py:61, 102-103, 115, 124-125
File: routes/report_routes.py:173-180, 196-202
Evidence: `if priority < 1 or priority > 5:` / `tasks = tasks.filter(Task.priority == int(priority))`
Description: `priority` não tem tipo checado (string ou `null` → `TypeError` → 500); `int(priority)`/`int(user_id)` na busca estouram `ValueError` → 500; `len(data['title'])` com `null` → 500; `PUT /categories/<id>` não trata `get_json()` nulo (`'name' in None` → 500); `color` nunca é validada (existe `is_valid_color` sem uso); `PUT /users` aceita `name` vazio e `active` de qualquer tipo; regex de e-mail aceita `a@b`.
Impact: Entradas malformadas geram 500 em vez de 400 e dados inválidos chegam ao banco.
Recommendation: Validação centralizada por entidade (tipos, faixas, formatos) aplicada igualmente em create e update, retornando 400 com o mesmo formato de erro (PB-07).

### F-13 [MEDIUM] Tratamento de erros descentralizado e `except` nu (AP-15)
File: routes/task_routes.py:13, 62-63, 137, 151-154, 204, 221-223, 236-238
File: routes/user_routes.py:87-90, 130-132, 149-151
File: routes/report_routes.py:186-188, 207-209, 221-223
File: utils/helpers.py:46, 49, 88
File: services/notification_service.py:23-25
Evidence: `except:` / `return jsonify({'error': 'Erro interno'}), 500`
Description: Cada handler tem seu próprio `try/except` (muitos com `except:` nu, que captura até `KeyboardInterrupt`/`SystemExit`); `GET /tasks` engole qualquer exceção sem log; não há error handler global, então erros fora dos `try` (F-12) viram páginas HTML de 500 do Flask em vez de JSON.
Impact: Falhas silenciosas, respostas de erro inconsistentes (HTML × JSON), diagnóstico difícil.
Recommendation: Error handler centralizado (`@app.errorhandler`) com exceções de domínio (`NotFound`, `ValidationError`) mapeadas para 400/404/409 no formato `{'error': ...}`, rollback e log no handler (PB-08).

### F-14 [MEDIUM] Uso de APIs deprecated (AP-16)
File: routes/task_routes.py:31, 42, 51, 67, 72, 117, 122, 158, 188, 195, 215, 227, 285
File: routes/user_routes.py:29, 94, 136, 155, 172
File: routes/report_routes.py:35, 42, 45, 71, 105, 133, 192, 213
File: models/task.py:15-16, 52
File: models/user.py:14
File: models/category.py:11
File: utils/helpers.py:38
File: services/notification_service.py:35
File: seed.py:66-67, 69-70, 74
Evidence: `task = Task.query.get(task_id)` / `if t.due_date < datetime.utcnow():`
Description: `Model.query.get()` é legado no SQLAlchemy 2.x (requerido por Flask-SQLAlchemy 3.1.1) e emite `LegacyAPIWarning`; `datetime.utcnow()` (chamado e usado como `default=` das colunas) é deprecated desde Python 3.12 (versão não declarada no manifesto; a `.venv` local usa 3.13). A API `Model.query.filter_by/count/all` também é a interface legada 1.x.
Impact: Warnings em runtime hoje e quebra em versões futuras; `utcnow` gera datetimes naive.
Recommendation: `db.session.get(Model, id)`, `db.select(...)` e `datetime.now(timezone.utc)` (mantendo o formato serializado) (PB-12).

### F-15 [LOW] Imports não usados e código morto (AP-21)
File: app.py:7
File: routes/task_routes.py:7
File: routes/user_routes.py:6
File: routes/report_routes.py:7-8
File: models/task.py:3, 38-48
File: models/user.py:34-38
File: utils/helpers.py:3-7, 9-116
File: services/notification_service.py:1-48
File: requirements.txt:4-6
Evidence: `import os, sys, json, datetime` (só `datetime` é usado)
Description: `os`, `sys`, `json`, `time`, `hashlib`, `math` importados sem uso; `format_date`/`calculate_percentage` importados e nunca chamados; praticamente todo `utils/helpers.py`, `Task.validate_status/validate_priority`, `User.is_admin` e todo `NotificationService` nunca são usados; `marshmallow`, `requests` e `python-dotenv` estão no requirements sem uso.
Impact: Ruído, falsa impressão de que existem validações/serviços ativos, dependências desnecessárias.
Recommendation: Remover imports/código morto ou reaproveitá-los nas novas camadas (constantes, validação, guard de admin) (PB-07).

### F-16 [LOW] `print` como mecanismo de log (AP-22)
File: routes/task_routes.py:149, 153, 219, 234
File: routes/user_routes.py:83, 89
File: utils/helpers.py:39, 41
File: services/notification_service.py:21, 24
Evidence: `print(f"Erro ao criar task: {str(e)}")`
Description: Eventos e erros são registrados com `print`, sem nível, timestamp padronizado ou destino configurável.
Impact: Logs não filtráveis nem integráveis a agregadores; erros misturados ao stdout.
Recommendation: Usar `logging` configurado no composition root (`logger.info/exception`) (PB-08). (Os `print` de `seed.py:93-96` são saída de CLI e podem permanecer.)

### F-17 [LOW] Magic numbers / magic strings (AP-19)
File: routes/task_routes.py:96, 99, 113, 167, 169, 182
File: routes/user_routes.py:64, 115
File: routes/report_routes.py:24-28, 45, 129, 180
File: models/task.py:46
File: app.py:34
Evidence: `if len(title) < 3:` / `if t.priority <= 2:` / `timedelta(days=7)`
Description: Limites de título (3/200), faixa de prioridade (1..5), senha mínima (4), janela de 7 dias, "alta prioridade" (≤ 2), cor padrão `#000000` e porta 5000 espalhados como literais, embora constantes equivalentes existam em `utils/helpers.py:110-116`.
Impact: Regra de negócio implícita e difícil de alterar de forma consistente.
Recommendation: Constantes nomeadas em módulo de domínio único (PB-07).

### F-18 [LOW] Condicionais profundamente aninhadas / booleanos verbosos (AP-23)
File: routes/task_routes.py:30-39, 71-80, 284-287
File: routes/user_routes.py:171-180
File: routes/report_routes.py:34-36, 132-135
File: models/task.py:38-60
File: models/user.py:34-38
File: utils/helpers.py:21-23, 53-55
Evidence: `if self.role == 'admin': return True else: return False`
Description: Cálculo de overdue em três níveis de `if` com `else: False`; métodos booleanos escritos como `if cond: return True else: return False`.
Impact: Leitura difícil e maior chance de erro ao alterar a regra.
Recommendation: Guard clauses / expressão booleana direta (`return self.role == 'admin'`) (PB-07).

### F-19 [LOW] Nomenclatura ruim (AP-20)
File: routes/task_routes.py:16, 51
File: routes/user_routes.py:14
File: routes/report_routes.py:24-28, 55, 161
File: models/category.py:14
File: seed.py:78
Evidence: `p1 = Task.query.filter_by(priority=1).count()`
Description: Variáveis de 1–3 letras fora de laços triviais (`t`, `u`, `c`, `cat`, `d`, `td`, `p1`..`p5`) escondem a intenção.
Impact: Legibilidade reduzida.
Recommendation: Renomear variáveis internas para nomes descritivos, sem alterar chaves do JSON (PB-07).

## Deprecated APIs
| API | Location | Modern replacement |
|-----|----------|--------------------|
| `Model.query.get(id)` (SQLAlchemy 2.x legacy) | routes/task_routes.py:42, 51, 67, 117, 122, 158, 188, 195, 227; routes/user_routes.py:29, 94, 136, 155; routes/report_routes.py:105, 192, 213 | `db.session.get(Model, id)` |
| `Model.query.filter_by/filter/count/all` (API 1.x legada) | routes/*.py (ex.: routes/task_routes.py:14, 275-281; routes/report_routes.py:15-30) | `db.session.execute(db.select(Model).filter_by(...)).scalars()` / `db.session.scalar(db.select(func.count()))` |
| `datetime.utcnow()` (Python ≥ 3.12) | routes/task_routes.py:31, 72, 215, 285; routes/user_routes.py:172; routes/report_routes.py:35, 42, 45, 71, 133; models/task.py:15-16, 52; models/user.py:14; models/category.py:11; utils/helpers.py:38; services/notification_service.py:35; seed.py:66-67, 69-70, 74 | `datetime.now(timezone.utc)` |
| `hashlib.md5` para senha | models/user.py:29, 32 | `werkzeug.security.generate_password_hash` / `check_password_hash` (ver F-02) |

## Architecture Overview
- Current: Camadas parciais — `models/` contém entidades ORM (com métodos de regra não usados), mas as rotas (`routes/*.py`) concentram validação, queries, regras de negócio, serialização e tratamento de erro; `services/` e `utils/` são código morto; config hardcoded e app criada em import em `app.py`; categorias vivem no blueprint de relatórios; sem error handler global nem autenticação.
- Target:  `config.py` (env) + `create_app()` em `app.py`; `models/` (entidades + regras de domínio como `is_overdue`/`to_dict`); `controllers/` (tasks, users, categories, reports) com validação e orquestração; `routes/` finas por domínio (mesmas URLs); `middlewares/` (error handler + guard de auth); `services/notification_service.py` com config injetada.

================================
Total: 19 findings
================================
