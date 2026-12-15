# Desafio — Skill `refactor-arch`: Refatoração Arquitetural Automatizada

Skill para **Claude Code** que analisa, audita e refatora projetos backend legados para o padrão **MVC**, de forma agnóstica de tecnologia. Ela foi validada em três projetos: dois em Python/Flask e um em Node.js/Express.

```
.
├── code-smells-project/      # Projeto 1 — Python/Flask (E-commerce)   → refatorado
├── ecommerce-api-legacy/     # Projeto 2 — Node.js/Express (LMS + checkout) → refatorado
├── task-manager-api/         # Projeto 3 — Python/Flask (Task Manager)  → refatorado
│   └── .claude/skills/refactor-arch/   # a skill (idêntica nos 3 projetos)
│       ├── SKILL.md
│       └── references/
│           ├── project-analysis.md       # heurísticas da Fase 1
│           ├── anti-patterns-catalog.md  # catálogo (24 anti-patterns) da Fase 2
│           ├── report-template.md        # formato do relatório
│           ├── mvc-guidelines.md         # arquitetura-alvo
│           └── refactoring-playbook.md   # 12 padrões de transformação antes/depois
└── reports/
    ├── audit-project-1.md
    ├── audit-project-2.md
    └── audit-project-3.md
```

---

## A) Análise Manual

Feita **antes** de escrever a skill, lendo o código-fonte original. As linhas referem-se aos arquivos originais (commit `23a678f`).

### Projeto 1 — `code-smells-project` (Python/Flask, API de e-commerce)

Monolito de 4 arquivos: `app.py` (rotas + endpoints admin), `controllers.py` (handlers), `models.py` (SQL de 4 domínios) e `database.py` (conexão global + schema + seed).

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 1 | CRITICAL | **SQL Injection**: praticamente todas as queries são montadas por concatenação, inclusive o login | `models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 148-151, 157-166, 280, 289-297` | `' OR '1'='1` no login autentica sem senha; `/produtos/busca?q=` permite ler ou apagar tabelas. |
| 2 | CRITICAL | **Endpoint de SQL arbitrário e reset do banco sem autenticação** (`/admin/query`, `/admin/reset-db`) | `app.py:47-78` | Qualquer cliente executa qualquer SQL ou apaga todos os dados. É uma porta de entrada para RCE e perda total de dados. |
| 3 | CRITICAL | **Credenciais hardcoded e vazadas**: `SECRET_KEY` fixa, e `/health` devolve `secret_key`, `db_path` e `debug` | `app.py:7`, `controllers.py:285-289` | Com a chave, é possível forjar sessões. O segredo fica público no Git e em uma rota sem autenticação. |
| 4 | CRITICAL | **Senhas em texto puro**, comparadas no SQL e devolvidas por `GET /usuarios` | `database.py:75-83`, `models.py:83, 99, 109-111` | Um vazamento do banco ou de uma resposta da API expõe a senha de todos os usuários. |
| 5 | HIGH | **God File**: `models.py` concentra CRUD, regras (estoque, desconto) e formatação de 4 domínios | `models.py:1-314` | Não é possível testar ou alterar um domínio sem tocar nos outros. Viola o SRP. |
| 6 | HIGH | **Estado global mutável**: conexão SQLite única, global, com `check_same_thread=False` | `database.py:4-11` | A mesma conexão é compartilhada entre threads do servidor, o que causa condições de corrida e impede injetar outro banco em testes. |
| 7 | HIGH | **Regra de negócio e efeitos colaterais no controller**: notificações por e-mail/SMS/push simuladas com `print`; cancelamento "devolve estoque" só no log | `controllers.py:208-210, 247-250` | O fluxo de negócio fica espalhado e o cancelamento deixa o estoque inconsistente. |
| 8 | HIGH | `DEBUG=True` fixo e servidor em `0.0.0.0` | `app.py:8, 88` | O debugger do Werkzeug exposto na rede permite execução remota de código. |
| 9 | MEDIUM | **N+1 queries**: para cada pedido busca os itens e, para cada item, o produto | `models.py:171-233` | O número de queries cresce como pedidos × itens e degrada a listagem. |
| 10 | MEDIUM | **Validação duplicada e inconsistente**: criar e atualizar produto repetem regras, mas o update não valida nome nem categoria. Tipos não são checados (`"preco": "abc"` → 500) | `controllers.py:24-96` | Os dados ficam inconsistentes e a validação é corrigida em um lugar e esquecida no outro. |
| 11 | MEDIUM | **Tratamento de erro espalhado**: `try/except Exception` em todo handler, devolvendo `str(e)` | `controllers.py` (todas as funções) | Vaza detalhes internos ao cliente, e não há um formato de erro único. |
| 12 | MEDIUM | Serialização de linha → dict copiada 6 vezes | `models.py:12-21, 31-40, 79-86, 95-102, 178-185, 304-313` | Adicionar um campo exige editar vários lugares. |
| 13 | LOW | **Magic numbers** nas faixas de desconto (`10000`, `0.1`, `5000`...) e listas literais de categorias e status | `models.py:256-262`, `controllers.py:52, 242` | A regra de negócio fica escondida e precisa ser repetida em outros pontos. |
| 14 | LOW | `print` usado como log | `controllers.py:8, 57, 106, 161, 179, 182, 208-210` | Sem níveis nem destino configurável, e e-mails de usuários aparecem no stdout. |
| 15 | LOW | Imports não usados (`sqlite3` em models, `os` em database) e parâmetro `id` que sombreia o builtin | `models.py:2`, `database.py:2`, `controllers.py:14` | Ruído que dificulta a leitura. |

### Projeto 2 — `ecommerce-api-legacy` (Node.js/Express, LMS com checkout)

Três arquivos. `AppManager.js` é uma God Class: cria o banco, faz o seed, define todas as rotas e contém toda a lógica de negócio.

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 1 | CRITICAL | **Credenciais hardcoded**: senha do banco, chave `pk_live_` do gateway e usuário SMTP | `src/utils.js:1-7` | Segredos de produção versionados no Git. |
| 2 | CRITICAL | **God Class** `AppManager`: schema, seed, rotas, pagamento, auditoria e relatório | `src/AppManager.js:4-139` | Viola totalmente a separação de responsabilidades. Nada é testável isoladamente. |
| 3 | CRITICAL | **Vazamento de dados de cartão**: número completo do cartão e chave do gateway no log | `src/AppManager.js:45` | Viola o PCI-DSS. Os logs passam a conter dados sensíveis. |
| 4 | CRITICAL | **"Criptografia" caseira** (`badCrypto` = base64 repetido, sem salt) e senha padrão `123456` quando `pwd` não é enviado | `src/utils.js:17-23`, `src/AppManager.js:68` | O hash é reversível e determinístico. Usuários criados sem senha recebem uma senha previsível. |
| 5 | HIGH | **Sem transação/integridade**: matrícula, pagamento e auditoria em escritas independentes. `DELETE /users/:id` deixa matrículas e pagamentos órfãos (a própria resposta admite) | `src/AppManager.js:50-63, 131-137` | Uma falha no meio do fluxo deixa uma matrícula sem pagamento. O banco fica inconsistente. |
| 6 | HIGH | **Estado global mutável** (`globalCache`, `totalRevenue`) exportado do módulo | `src/utils.js:9-15, 25` | Cria efeitos colaterais invisíveis e vazamento de memória, e impede escalar horizontalmente. |
| 7 | HIGH | **Acoplamento sem DI**: o construtor instancia `new sqlite3.Database(':memory:')` | `src/AppManager.js:7` | Impossível trocar o banco ou testar com outro. |
| 8 | HIGH | Endpoints administrativos (`/api/admin/financial-report`, `DELETE /api/users/:id`) **sem autenticação** | `src/AppManager.js:80, 131` | Qualquer pessoa vê o faturamento e apaga usuários. |
| 9 | MEDIUM | **N+1** no relatório financeiro: para cada curso, as matrículas; para cada matrícula, o usuário e o pagamento | `src/AppManager.js:83-128` | O número de queries é cursos × matrículas × 2. |
| 10 | MEDIUM | **Callback hell** com contadores manuais (`coursesPending--`, `enrPending--`) | `src/AppManager.js:37-77, 89-127` | É difícil de ler, e um erro faz a requisição ficar pendurada para sempre. |
| 11 | MEDIUM | **Erros ignorados**: `err` descartado no audit log, no relatório (se `enrollments` vier `undefined`, o servidor quebra) e no delete | `src/AppManager.js:57, 92-93, 104-106, 133` | Falhas silenciosas e possível crash do processo. |
| 12 | MEDIUM | Validação fraca: `pwd` opcional, cartão sem validação de formato, `c_id` sem checagem de tipo | `src/AppManager.js:29-35` | Dados inválidos chegam ao banco. |
| 13 | LOW | **Nomes ruins**: `u`, `e`, `p`, `cid`, `cc`, `self`; `utils.js` guarda config; nome `AppManager` | `src/AppManager.js:26-33` | Prejudica a leitura. |
| 14 | LOW | **Magic rule** de aprovação de pagamento (`cc.startsWith("4")`) e `console.log` como log | `src/AppManager.js:45-46, 59`, `src/utils.js:13` | Regra de negócio implícita, e os logs ficam sem estrutura. |
| 15 | LOW | Import não usado (`totalRevenue`) | `src/AppManager.js:2` | Código morto. |

### Projeto 3 — `task-manager-api` (Python/Flask + SQLAlchemy, Task Manager)

Já tem `models/`, `routes/`, `services/` e `utils/`, mas as rotas concentram regras e queries, os serviços e helpers não são usados e há falhas de segurança.

| # | Severidade | Problema | Local | Por que é relevante |
|---|---|---|---|---|
| 1 | CRITICAL | **Segredos hardcoded**: `SECRET_KEY` e senha SMTP | `app.py:13`, `services/notification_service.py:7-10` | Credenciais versionadas no Git. |
| 2 | CRITICAL | **Hash da senha exposto**: `User.to_dict()` inclui `password`, devolvido em `GET /users/<id>`, `POST /users`, `PUT /users/<id>` e `/login` | `models/user.py:16-25`, `routes/user_routes.py:33, 85, 129, 209` | Expõe os hashes para ataques offline. |
| 3 | CRITICAL | **MD5 para senhas** (sem salt) | `models/user.py:27-32` | MD5 é quebrado por força bruta e rainbow tables em segundos. |
| 4 | HIGH | **Regra de negócio nas rotas**: relatórios, cálculo de atraso, estatísticas e validações dentro dos handlers. Não existe camada de controller | `routes/report_routes.py:12-155`, `routes/task_routes.py:11-299` | As rotas viram fat controllers: nada é reutilizável nem testável sem HTTP. |
| 5 | HIGH | **Autenticação falsa**: token `'fake-jwt-token-' + id`; qualquer um cria usuários `admin` | `routes/user_routes.py:52, 71, 210` | O token é previsível e permite escalar privilégios. |
| 6 | HIGH | `debug=True` fixo em `0.0.0.0` | `app.py:34` | Debugger remoto exposto. |
| 7 | MEDIUM | **N+1**: `User.query.get`/`Category.query.get` por task, `len(u.tasks)` por usuário, `count()` por categoria e por usuário | `routes/task_routes.py:41-57`, `routes/user_routes.py:22`, `routes/report_routes.py:53-68, 159-164` | O número de queries cresce linearmente com os dados. |
| 8 | MEDIUM | **Duplicação**: a lógica de "overdue" aparece 6 vezes; a validação de task é repetida em create e update e já existia em `utils/helpers.process_task_data`, que nunca é usado | `routes/task_routes.py:30-39, 71-80, 283-287`, `routes/user_routes.py:171-180`, `routes/report_routes.py:33-43, 132-135`, `models/task.py:50-60` | Regra divergente em cada lugar e manutenção multiplicada. |
| 9 | MEDIUM | **APIs deprecated**: `datetime.utcnow()` (deprecated no Python 3.12) e `Model.query.get()` (legado no SQLAlchemy 2.x) | `models/*.py`, `routes/*.py`, `seed.py:66-74` | Já gera `DeprecationWarning`/`LegacyAPIWarning` e vai quebrar em versões futuras. |
| 10 | MEDIUM | **`except:` nu** e erros genéricos | `routes/task_routes.py:62, 137, 204, 236`, `routes/user_routes.py:130, 149`, `routes/report_routes.py:186, 207, 221` | Engole até `KeyboardInterrupt` e esconde bugs. |
| 11 | MEDIUM | **Validação ausente**: `priority` string → `TypeError` 500; `PUT /categories/<id>` sem body → 500; cor sem validação | `routes/task_routes.py:113, 182`, `routes/report_routes.py:196-202` | Entrada inválida derruba o handler. |
| 12 | MEDIUM | Responsabilidade mal posicionada: CRUD de categorias dentro de `report_routes.py`; `NotificationService` nunca é usado | `routes/report_routes.py:157-223`, `services/notification_service.py` | Organização enganosa e código morto com credenciais. |
| 13 | LOW | **Imports não usados** (`os, sys, json`, `time`, `hashlib`, `math`...) | `app.py:7`, `routes/task_routes.py:7`, `routes/user_routes.py:6`, `routes/report_routes.py:7-8`, `utils/helpers.py:3-7` | Ruído. |
| 14 | LOW | **Magic numbers/strings**: listas de status e roles e a faixa de prioridade 1..5 repetidas, enquanto as constantes de `utils/helpers.py:110-116` não são usadas | `routes/task_routes.py:110, 113, 177, 182`, `routes/user_routes.py:71, 120` | Inconsistência quando a regra muda. |
| 15 | LOW | **Condicionais aninhadas e booleanos verbosos** (`if x: return True else: return False`) | `models/task.py:38-60`, `models/user.py:34-38` | Prejudica a leitura. |
| 16 | LOW | `print` como log | `routes/task_routes.py:149, 153, 219, 234`, `routes/user_routes.py:83, 89, 147` | Logs sem nível nem estrutura. |

---

## B) Construção da Skill

### Decisões de design

- **`SKILL.md` como prompt.** Define o papel do agente, as **regras invioláveis** e as **3 fases sequenciais**, cada uma com entradas, passos e formato de saída. As regras invioláveis são:
  - nada é modificado antes da confirmação;
  - todo finding precisa de `arquivo:linha` verificado;
  - o contrato HTTP é preservado;
  - o comando de execução original continua funcionando;
  - a skill é agnóstica e se adapta ao nível de organização do projeto.
- **Conhecimento separado em 5 referências Markdown**, carregadas **sob demanda**, uma por fase: a Fase 1 lê só `project-analysis.md` e a Fase 3 lê as guidelines e o playbook. Isso economiza contexto e deixa cada arquivo com uma responsabilidade:

  | Área exigida | Arquivo | Conteúdo |
  |---|---|---|
  | Análise de projeto | `project-analysis.md` | Tabelas manifesto → linguagem/framework, sinais de banco/ORM, como achar entry point e endpoints, e a classificação do projeto em **3 perfis** (monolito / camadas parciais / MVC adequado), que decide a estratégia da Fase 3 |
  | Catálogo de anti-patterns | `anti-patterns-catalog.md` | 24 anti-patterns (6 CRITICAL, 6 HIGH, 7 MEDIUM, 5 LOW), cada um com sinais, comandos `grep` de detecção e o padrão do playbook que o corrige. Inclui uma tabela de **APIs deprecated** por stack com o equivalente moderno |
  | Template de relatório | `report-template.md` | Estrutura fixa, regras de ordenação e IDs, evidência obrigatória e um exemplo de finding bem escrito |
  | Guidelines de arquitetura | `mvc-guidelines.md` | Responsabilidades (pode / não pode) de cada camada, regra de dependência, estrutura-alvo para Flask e Express, estratégia para projetos parcialmente organizados, error handling e config |
  | Playbook de refatoração | `refactoring-playbook.md` | **12 padrões** (PB-01…PB-12) com código antes/depois em Python e JS, mapeados para os anti-patterns, e a ordem recomendada de aplicação |

- **Pausa obrigatória.** A Fase 2 termina com `Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]` e encerra o turno. As Fases 1 e 2 são somente leitura. O relatório só é salvo depois da confirmação (passo 3.0).
- **Validação por linha de base.** Antes de editar, a Fase 3 sobe a aplicação **original** e grava status e corpo de cada endpoint. Depois da refatoração, repete as mesmas requisições e compara status codes e chaves do JSON. Qualquer diferença precisa estar listada como *mudança intencional*; senão, é tratada como bug. Por fim, roda de novo os `grep` do catálogo.
- **Segurança × contrato.** O contrato HTTP tem prioridade. As exceções são correções de segurança: parar de devolver senha ou segredo e exigir autenticação nas rotas sensíveis.
- **O que a auditoria aponta, a refatoração protege.** Findings de rota sem autenticação (AP-24) e de execução arbitrária/destrutiva (AP-04) listam cada rota numa linha `Routes:`. Na Fase 3, **toda** rota listada recebe o guard do PB-09 na própria definição da rota: header `X-Admin-Token` comparado em tempo constante com `ADMIN_TOKEN`, fechado por padrão (sem `ADMIN_TOKEN` configurado, 403; sem token ou com token errado, 401). A validação testa os quatro casos em cada rota.

### Anti-patterns do catálogo e por quê

| Severidade | Anti-patterns | Motivação (vista na análise manual) |
|---|---|---|
| CRITICAL | AP-01 segredos hardcoded · AP-02 SQL injection · AP-03 God Class · AP-04 execução arbitrária / endpoint destrutivo · AP-05 exposição de dados sensíveis · AP-06 senha insegura | Os três projetos têm segredos no código. O P1 tem SQLi e `/admin/query`. O P2 tem `AppManager` e cartão no log. O P3 devolve hash MD5 |
| HIGH | AP-07 regra de negócio na rota · AP-08 estado global mutável · AP-09 acoplamento sem DI · AP-10 falta de transação / órfãos · AP-11 config de execução insegura · AP-24 rota sensível sem autenticação | Os três projetos misturam fluxo e HTTP e rodam `debug=True`. O P1 tem conexão global, o P2 tem `globalCache` e o P3 tem rotas com 90 linhas. Nenhum dos três autentica relatórios, exclusões ou a escolha de `role` |
| MEDIUM | AP-12 N+1 · AP-13 duplicação · AP-14 validação · AP-15 erros espalhados · **AP-16 APIs deprecated** · AP-17 callback hell · AP-18 efeitos colaterais inline | Pedidos×itens no P1, relatório financeiro no P2, `utcnow`/`query.get` no P3 e callbacks aninhados no P2 |
| LOW | AP-19 magic numbers · AP-20 nomes ruins · AP-21 código morto · AP-22 `print` como log · AP-23 condicionais aninhadas | Faixas de desconto, `u/e/p/cc`, `helpers.py` sem uso |

### Como a skill é agnóstica

- Nenhuma regra cita nomes de arquivos dos projetos. A detecção parte de **manifestos** (`requirements.txt`, `package.json`, `pom.xml`, `go.mod`…) e de **sinais de código** com variantes por linguagem.
- Os `grep` do catálogo cobrem Python e JS. O playbook traz exemplos nas duas linguagens e pede que o agente "traduza para a stack detectada".
- A estrutura-alvo é definida **por responsabilidade**, com exemplos para Flask, Express e outras stacks (Spring, FastAPI).
- O **perfil** do projeto muda a estratégia. No P3, que já tinha camadas parciais, a skill manteve `models/` e `routes/` e introduziu `controllers/`, `config/`, `middlewares/` e um composition root, em vez de recriar tudo em `src/`.
- A mesma pasta foi copiada sem alteração para os 3 projetos (hashes idênticos).

### Desafios encontrados e como resolvi

1. **Relatório inflado (iteração 1 → 2).** A regra "um finding por arquivo" gerou 57 findings no P3, 9 deles da mesma deprecation. Mudei para **um finding por anti-pattern, com uma linha `File:` por arquivo** (só divide se a severidade ou a correção forem diferentes). Na iteração 2, o P3 caiu para 19, o P1 de 25 para 21 e o P2 de 26 para 19. Depois da correção do item 8, os totais finais ficaram em 21 (P1), 20 (P2) e 17 (P3), como na seção C.
2. **Evidência com template literal JS.** O agente escapava crases com `\`. O template agora manda usar code span com crases duplas.
3. **Caminho do relatório.** Passado como argumento relativo, ele caía dentro do projeto. O `SKILL.md` agora resolve caminhos relativos a partir da raiz do repositório git.
4. **`grep` de segredos sem resultado.** O padrão falhou por escape de aspas no shell do agente. Acrescentei as exclusões padrão e a regra "se o grep não achar mas a leitura mostrar, reporte: a leitura prevalece".
5. **Validação sem regressões.** "A aplicação inicia" não basta. Por isso a Fase 3 grava a linha de base **antes** de editar e compara depois, o que separou as mudanças intencionais (senha removida, 500 → 400) das regressões.
6. **Ambiente.** No zsh, `HOST` já vem com o nome da máquina, então `HOST` como variável de bind fazia o servidor escutar no lugar errado. Os projetos usam `APP_HOST`.
7. **Globs no zsh.** Os `grep` com `--include=*.py` sem aspas falhavam com "no matches found", porque o zsh tenta expandir o glob. Todos os globs do catálogo agora estão entre aspas, e o catálogo explica o motivo.
8. **Auditoria × refatoração desalinhadas (revisão de código).** Uma revisão apontou que os relatórios marcavam como HIGH a falta de autenticação (por exemplo, `GET /api/admin/financial-report` e `DELETE /api/users/:id` no P2, e a criação de usuário com `role` do payload no P3), mas a Fase 3 deixava essas rotas abertas: o playbook mandava proteger só endpoints destrutivos e apenas reportar os demais. A correção criou o AP-24 (separado da configuração insegura do AP-11), a linha `Routes:` obrigatória no relatório e a regra de que toda rota listada recebe o guard, fechado por padrão, com validação dos quatro casos.

---

## C) Resultados

### Resumo das auditorias (Fase 2 — iteração final)

| Projeto | Stack | Arquivos | CRITICAL | HIGH | MEDIUM | LOW | Total | Relatório |
|---|---|---|---|---|---|---|---|---|
| 1 — code-smells-project | Python + Flask 3.1.1 (sqlite3) | 4 (~780 linhas) | 6 | 6 | 5 | 4 | **21** | [audit-project-1.md](reports/audit-project-1.md) |
| 2 — ecommerce-api-legacy | Node.js + Express ^4.18.2 (sqlite3) | 3 (~180 linhas) | 4 | 6 | 6 | 4 | **20** | [audit-project-2.md](reports/audit-project-2.md) |
| 3 — task-manager-api | Python + Flask 3.0.0 (SQLAlchemy) | 15 (~1158 linhas) | 3 | 3 | 5 | 6 | **17** | [audit-project-3.md](reports/audit-project-3.md) |

Cobertura da análise manual: a Fase 2 reencontrou ≥ 5 dos problemas documentados na seção A em cada projeto (SQLi, `/admin/query`, senhas, God File, N+1, magic numbers no P1; segredos, cartão no log, God Class, N+1, callback hell no P2; hash exposto, MD5, rotas gordas, N+1, deprecated no P3).

### Rotas protegidas (findings de rota sem autenticação)

Cada finding AP-04/AP-24 lista suas rotas em linhas `Routes:` no relatório, e a Fase 3 aplicou o guard (`X-Admin-Token` × `ADMIN_TOKEN`, fechado por padrão) na definição de cada uma delas.

| Projeto | Finding | Rotas protegidas | Onde está o guard |
|---|---|---|---|
| P1 | F-01 (AP-04, CRITICAL) | `POST /admin/reset-db`, `POST /admin/query` | `@require_admin_token` em `src/views/admin_routes.py` |
| P1 | F-07 (AP-24, HIGH) | `GET /usuarios`, `GET /usuarios/<id>`, `GET /pedidos`, `GET /pedidos/usuario/<id>`, `PUT /pedidos/<id>/status`, `GET /relatorios/vendas`, `POST /produtos`, `PUT /produtos/<id>`, `DELETE /produtos/<id>` | `@require_admin_token` em `src/views/*_routes.py` |
| P2 | F-05 (AP-24, HIGH) | `GET /api/admin/financial-report`, `DELETE /api/users/:id` | middleware `adminOnly` em `src/routes/reportRoutes.js:6` e `src/routes/userRoutes.js:9` |
| P3 | F-04 (AP-24, HIGH) | `GET /users`, `GET /users/<id>`, `POST /users` (aceita `role`), `PUT /users/<id>`, `DELETE /users/<id>`, `GET /reports/summary`, `GET /reports/user/<id>`, `DELETE /categories/<id>` | `@require_admin_token` em `routes/user_routes.py`, `routes/report_routes.py` e `routes/category_routes.py` |

Ficaram públicas, por decisão registrada no relatório: login, health e índice nos três projetos; no P1, a vitrine de produtos, o cadastro (que não aceita `tipo`) e a criação de pedidos; no P2, o checkout; no P3, as rotas de tasks e a leitura/criação/edição de categorias (dados compartilhados, sem campo privilegiado).

### Estrutura antes × depois

**Projeto 1 — code-smells-project** (monolito → MVC completo em `src/`)
```
ANTES                          DEPOIS
app.py                         app.py                      # entry point (python app.py)
controllers.py                 .env.example
models.py                      src/
database.py                    ├── app.py                  # composition root: create_app()
                               ├── config/settings.py
                               ├── database.py             # conexão por request, schema/seed, migração de senhas
                               ├── errors.py · validators.py
                               ├── models/      produto · usuario · pedido · admin
                               ├── controllers/ produto · usuario · pedido · relatorio · health · admin
                               ├── views/       produto · usuario · pedido · relatorio · system · admin (Blueprints)
                               ├── services/notification_service.py
                               └── middlewares/ error_handler.py · auth.py (require_admin_token)
```

**Projeto 2 — ecommerce-api-legacy** (God Class → MVC em `src/`)
```
ANTES                          DEPOIS
src/app.js                     .env.example
src/AppManager.js              src/
src/utils.js                   ├── app.js                  # composition root + listen (npm start)
                               ├── config/index.js · errors.js
                               ├── database/   connection.js (promisificado + transaction) · schema.js
                               ├── models/     user · course · enrollment · payment · auditLog · report
                               ├── controllers/ checkout · report · user
                               ├── routes/     checkout · report · user (express.Router)
                               ├── services/   logger · passwordHasher (scrypt) · paymentGateway
                               └── middlewares/ asyncHandler · errorHandler · requireAdminToken
```

**Projeto 3 — task-manager-api** (camadas parciais → MVC, preservando o que já existia)
```
ANTES                          DEPOIS
app.py                         app.py                      # create_app() + entry point
database.py                    .env.example · errors.py · database.py · seed.py
seed.py                        config/settings.py          # NOVO
models/ task·user·category     models/ task·user·category  # regras de domínio, consultas, serialização segura
routes/ task·user·report       controllers/ task·user·category·report   # NOVO
services/notification_service  routes/ task·user·category·report·health # finas; categories em blueprint próprio
utils/helpers.py (morto)       middlewares/ error_handler.py · auth.py   # NOVO
                               services/token_service.py (assinado)      # notification_service (morto) removido
                               utils/ validators · clock · numbers       # helpers.py removido
```

### Checklist de validação

| Item | P1 Flask | P2 Express | P3 Flask |
|---|---|---|---|
| **Fase 1** — Linguagem detectada | ✅ Python | ✅ JavaScript/Node | ✅ Python |
| Framework detectado | ✅ Flask 3.1.1 | ✅ Express ^4.18.2 | ✅ Flask 3.0.0 + SQLAlchemy |
| Domínio descrito | ✅ E-commerce | ✅ LMS + checkout | ✅ Task Manager |
| Nº de arquivos condiz | ✅ 4 | ✅ 3 | ✅ 15 |
| **Fase 2** — Segue o template | ✅ | ✅ | ✅ |
| Arquivo e linhas exatos | ✅ | ✅ | ✅ |
| Ordenado CRITICAL → LOW | ✅ | ✅ | ✅ |
| ≥ 5 findings | ✅ 21 | ✅ 20 | ✅ 17 |
| APIs deprecated | ✅ nenhuma aplicável (justificado) | ✅ hash caseiro, sqlite3 só-callback | ✅ `utcnow`, `query.get`, `Model.query` |
| Rotas sem autenticação listadas (`Routes:`) | ✅ 11 | ✅ 2 | ✅ 8 |
| Pausa antes da Fase 3 | ✅ | ✅ | ✅ |
| **Fase 3** — Estrutura MVC | ✅ | ✅ | ✅ |
| Config extraída (sem hardcoded) | ✅ `src/config/settings.py` | ✅ `src/config/index.js` | ✅ `config/settings.py` |
| Models abstraem dados | ✅ | ✅ | ✅ |
| Views/Routes separadas | ✅ `src/views/` | ✅ `src/routes/` | ✅ `routes/` |
| Controllers concentram o fluxo | ✅ | ✅ | ✅ |
| Error handling centralizado | ✅ | ✅ | ✅ |
| Entry point claro | ✅ `app.py` → `create_app()` | ✅ `src/app.js` | ✅ `app.py` → `create_app()` |
| Aplicação inicia sem erros | ✅ | ✅ | ✅ |
| Endpoints originais respondem | ✅ 19/19 | ✅ 3/3 | ✅ 22/22 |
| Guard nas rotas listadas (401 sem token / token errado, resposta da linha de base com token, 403 sem `ADMIN_TOKEN`) | ✅ 11/11 | ✅ 2/2 | ✅ 8/8 |

### Mudanças intencionais de comportamento (correções de segurança/validação)

- **Todos:** as rotas da tabela "Rotas protegidas" exigem o header `X-Admin-Token` igual a `ADMIN_TOKEN`. Sem o header ou com token errado respondem 401; com `ADMIN_TOKEN` não definido respondem 403.
- **P1:**
  - `senha` saiu de `/usuarios`; `secret_key`, `db_path` e `debug` saíram de `/health`.
  - `/admin/query` aceita só `SELECT`, numa conexão somente leitura.
  - O payload de SQLi no `/login` passou a responder 401.
  - As senhas agora são hashes (scrypt); senhas em texto puro de um banco antigo são convertidas no boot.
  - Entradas inválidas respondem 400 em vez de 500; erros 500 não expõem mais `str(e)`.
- **P2:**
  - O `DELETE /api/users/:id` também remove matrículas e pagamentos, na mesma transação.
  - Um checkout recusado não cria mais o usuário; checkout sem senha grava `NULL` em vez do hash de `123456`.
  - O cartão é logado mascarado.
- **P3:**
  - `password` saiu das respostas.
  - O token de login agora é assinado com `SECRET_KEY`.
  - MD5 virou scrypt, com migração no login.
  - `role` aceita só valores válidos, mesmo com o token.
  - Entradas inválidas respondem 400 em JSON em vez de 500 em HTML.

### Verificação das aplicações após a refatoração

Além da validação feita pela própria skill (linha de base × resultado), subi cada aplicação de novo com o comando original e chamei rotas protegidas e públicas:

```
# P1 — python app.py (ADMIN_TOKEN=t0k)
sem header        relatorio=401 usuarios=401 pedidos=401 query=401 produtos=200
token errado      relatorio=401 usuarios=401 pedidos=401 query=401 produtos=200
token correto     relatorio=200 usuarios=200 pedidos=200 query=200 produtos=200
sem ADMIN_TOKEN   relatorio=403 produtos=200

# P2 — node src/app.js (ADMIN_TOKEN=t0k)
sem header        financial-report=401 delete-user=401
token errado      financial-report=401 delete-user=401
token correto     financial-report=200 delete-user=200
sem ADMIN_TOKEN   financial-report=403 delete-user=403

# P3 — python seed.py && python app.py (ADMIN_TOKEN=t0k)
sem header        POST /users (role admin)=401 PUT /users/2=401 reports/summary=401 tasks=200
token errado      POST /users (role admin)=401 PUT /users/2=401 reports/summary=401 tasks=200
token correto     POST /users (role admin)=201 PUT /users/2=200 reports/summary=200 tasks=200
sem ADMIN_TOKEN   POST /users=403 tasks=200
```

Nenhum `Traceback` nos logs. A comparação feita pela skill cobriu 28 requisições no P1, 7 no P2 e as 22 rotas do P3: status codes e chaves do JSON iguais à linha de base, exceto nas mudanças intencionais acima.

### Observações sobre stacks diferentes

- **Python/Flask monolito (P1):** decomposição completa em `src/` com application factory. A maior parte do trabalho foi segurança (SQLi, senhas, endpoints admin, rotas sem autenticação) e transação de pedido.
- **Node/Express (P2):** o mesmo catálogo detectou problemas que não existem nos projetos Python, como callback hell, estado de módulo e cartão no log. O guard virou um middleware na lista de handlers de cada rota (`router.get(path, adminOnly, handler)`), com `crypto.timingSafeEqual`. Nenhuma dependência nova foi necessária.
- **Python/Flask em camadas parciais (P3):** a skill classificou o perfil como "camadas parciais" e **preservou** `models/` e `routes/` (sem mover para `src/`), introduzindo só o que faltava. Foi o projeto com mais APIs deprecated, corrigidas de forma centralizada (`utils/clock.utcnow`, `db.session.get`).
- **Autenticação:** nenhum dos projetos tinha autenticação funcional, então o guard usa um token administrativo por variável de ambiente. Consequência no P1: como não há login de cliente, `GET /pedidos/usuario/<id>` e `GET /usuarios/<id>` passam a exigir o token administrativo. Um login de usuário de verdade fica como evolução fora do escopo.

---

## D) Como Executar

### Pré-requisitos
- [Claude Code](https://docs.anthropic.com/en/docs/claude-code/overview) instalado e autenticado.
- Python 3.10+ e Node.js 18+.

### Executar a skill
```bash
# Projeto 1
cd code-smells-project
claude "/refactor-arch reports/audit-project-1.md"

# Projeto 2
cd ../ecommerce-api-legacy
claude "/refactor-arch reports/audit-project-2.md"

# Projeto 3
cd ../task-manager-api
claude "/refactor-arch reports/audit-project-3.md"
```
O argumento é opcional e define onde o relatório é salvo, relativo à raiz do repositório. Sem ele, o relatório vai para `reports/audit-<projeto>.md`. A skill imprime a análise e a auditoria e **pergunta antes de alterar qualquer arquivo**: responda `y` para executar a Fase 3.

### Validar que a refatoração funcionou
```bash
# Projeto 1
cd code-smells-project
python -m venv .venv && .venv/bin/pip install -r requirements.txt
ADMIN_TOKEN=troque-me .venv/bin/python app.py              # http://127.0.0.1:5000
curl localhost:5000/produtos                                # pública
curl localhost:5000/relatorios/vendas                       # 401
curl -H "X-Admin-Token: troque-me" localhost:5000/relatorios/vendas   # 200

# Projeto 2
cd ecommerce-api-legacy
npm install && ADMIN_TOKEN=troque-me npm start              # http://localhost:3000
curl -H "X-Admin-Token: troque-me" localhost:3000/api/admin/financial-report
# demais requisições de exemplo em api.http

# Projeto 3
cd task-manager-api
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python seed.py && ADMIN_TOKEN=troque-me .venv/bin/python app.py   # http://127.0.0.1:5000
curl localhost:5000/tasks                                   # pública
curl -H "X-Admin-Token: troque-me" localhost:5000/reports/summary
```
As variáveis de ambiente de cada projeto estão documentadas no respectivo `.env.example`. Sem elas, os projetos sobem com defaults de desenvolvimento, e as rotas protegidas respondem 403 até que `ADMIN_TOKEN` seja definido.
