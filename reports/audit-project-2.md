================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js, versão não declarada) + Express ^4.18.2 (SQLite em memória via sqlite3 ^5.1.6, SQL manual)
Files:   3 analyzed | ~180 lines of code
Profile: Monolito desestruturado
Date:    2026-12-09

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 6 | LOW: 4

## Findings

### F-01 [CRITICAL] Credenciais / segredos hardcoded (AP-01)
File: src/utils.js:1-7
Evidence: `dbPass: "senha_super_secreta_prod_123",` / `paymentGatewayKey: "pk_live_1234567890abcdef",` / `smtpUser: "no-reply@fullcycle.com.br",`
Description: O objeto `config` em `utils.js` contém senha de banco "de produção", chave *live* do gateway de pagamento, usuário SMTP e porta fixos no código-fonte; não há leitura de variáveis de ambiente em nenhum ponto do projeto.
Impact: Qualquer pessoa com acesso ao repositório obtém a chave do gateway e a senha do banco; rotacionar segredos exige alterar código e fazer novo deploy; impossível ter configurações distintas por ambiente.
Recommendation: Criar módulo `config` que lê `process.env` (com defaults seguros apenas para valores não sensíveis, como `PORT=3000`) e um `.env.example` sem valores reais (PB-01).

### F-02 [CRITICAL] Exposição de dados sensíveis em log (AP-05)
File: src/AppManager.js:45
Evidence: `` console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`); ``
Description: A cada checkout, o número completo do cartão de crédito e a chave *live* do gateway são escritos em texto puro no stdout.
Impact: Vazamento de PAN (violação PCI-DSS) e da chave do gateway para qualquer agregador de logs ou pessoa com acesso aos logs do servidor.
Recommendation: Remover o log do cartão e da chave; se necessário, registrar apenas os 4 últimos dígitos mascarados via logger estruturado (PB-10).

### F-03 [CRITICAL] Armazenamento inseguro de senha (AP-06)
File: src/utils.js:17-23
File: src/AppManager.js:18, 68-69
Evidence: `hash += Buffer.from(pwd).toString('base64').substring(0, 2);` / `let hash = badCrypto(p || "123456");`
Description: `badCrypto` concatena 10000 vezes os 2 primeiros caracteres do base64 da senha e trunca em 10 caracteres — é uma codificação reversível e sem salt (senhas com o mesmo prefixo geram o mesmo "hash"). O seed grava a senha `'123'` em texto puro, e o checkout aplica a senha padrão `"123456"` quando `pwd` não é enviado.
Impact: Senhas recuperáveis/colidíveis trivialmente em caso de vazamento do banco; usuários criados sem senha recebem uma senha conhecida.
Recommendation: Usar `crypto.scryptSync` (ou `pbkdf2Sync`) com salt aleatório por usuário e comparação em tempo constante; não aplicar senha padrão (PB-10).

### F-04 [CRITICAL] God Class / God File (AP-03)
File: src/AppManager.js:4-139
Evidence: `class AppManager {` / `initDb() {` / `setupRoutes(app) {`
Description: A classe `AppManager` cria a conexão (l. 7), define o schema e o seed (l. 10-23), registra todas as rotas HTTP (l. 25-138), executa todo o SQL, decide a aprovação do pagamento, cria usuários, matrícula, pagamento, auditoria e monta o relatório financeiro — três domínios (checkout, financeiro, usuários) num único arquivo.
Impact: Nenhuma parte é testável isoladamente; qualquer mudança em uma regra exige editar a mesma classe que contém rotas e acesso a dados; alto risco de regressão.
Recommendation: Decompor em `config/`, `database/` (conexão + schema/seed), `models/` (users, courses, enrollments, payments, audit_logs), `controllers/` (checkout, report, users), `routes/` e `middlewares/`, com `app.js` como composition root (PB-03).

### F-05 [HIGH] Regra de negócio na camada de rota (Fat Route) (AP-07)
File: src/AppManager.js:28-78, 80-129, 131-137
Evidence: `let status = cc.startsWith("4") ? "PAID" : "DENIED";` / `courseData.revenue += payment.amount;`
Description: O handler de `POST /api/checkout` tem 51 linhas e contém validação, busca de curso, criação de usuário, hash de senha, decisão de pagamento, matrícula, pagamento e auditoria; o handler do relatório (50 linhas) calcula receita e lista de alunos; todos executam SQL diretamente na rota.
Impact: Regras de pagamento e de faturamento não podem ser reutilizadas nem testadas sem subir o servidor HTTP.
Recommendation: Rotas apenas mapeiam HTTP → controller; o controller orquestra models e um serviço de pagamento (`PaymentGateway`) que encapsula a decisão de aprovação (PB-04).

### F-06 [HIGH] Falta de integridade transacional / registros órfãos (AP-10)
File: src/AppManager.js:12-16, 48-57, 69-71, 133-135
Evidence: `this.db.run("INSERT INTO users (name, email, pass) VALUES (?, ?, ?)", [u, e, hash], function(err) {` / `res.send("Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.");`
Description: O checkout faz até 4 escritas relacionadas (users l. 69, enrollments l. 50, payments l. 54, audit_logs l. 57) sem transação: o usuário é criado antes de o pagamento ser avaliado, então um pagamento recusado (l. 48) deixa o usuário persistido, e uma falha no INSERT de payments deixa matrícula sem pagamento. O `DELETE` de usuário não remove matrículas/pagamentos, e o schema não declara `FOREIGN KEY`/`ON DELETE`.
Impact: Dados inconsistentes (matrículas sem pagamento, pagamentos de usuários inexistentes) que distorcem o relatório financeiro.
Recommendation: Envolver o checkout em `BEGIN`/`COMMIT`/`ROLLBACK` e decidir o pagamento antes de qualquer escrita; na exclusão de usuário, remover dependentes na mesma transação (ou FKs com `ON DELETE CASCADE` + `PRAGMA foreign_keys = ON`) (PB-11).

### F-07 [HIGH] Endpoints administrativos/destrutivos sem proteção e banco em memória (AP-11)
File: src/AppManager.js:7, 80, 131
Evidence: `app.get('/api/admin/financial-report', (req, res) => {` / `app.delete('/api/users/:id', (req, res) => {`
Description: O relatório financeiro (receita e nome de todos os alunos) e a exclusão de usuários estão acessíveis a qualquer cliente anônimo; o banco é `':memory:'`, então todos os dados são perdidos a cada reinício.
Impact: Exposição de dados financeiros e pessoais e exclusão arbitrária de contas por qualquer pessoa; perda total de dados em restart.
Recommendation: Middleware de autenticação/autorização para rotas administrativas (ex.: token administrativo via env) e caminho do banco configurável via `config` (PB-09, PB-01).

### F-08 [HIGH] Estado global mutável (AP-08)
File: src/utils.js:9-10, 14, 25
File: src/AppManager.js:2
Evidence: `let globalCache = {};` / `let totalRevenue = 0;` / `globalCache[key] = data;`
Description: `globalCache` é um objeto de módulo mutado a cada checkout e exportado; `totalRevenue` é exportado como primitivo (o importador recebe uma cópia, então nunca refletiria atualizações).
Impact: Estado compartilhado que cresce sem limite (vazamento de memória), não é isolável em testes e é semanticamente enganoso (`totalRevenue` nunca é atualizado).
Recommendation: Eliminar o estado de módulo; se cache for necessário, encapsulá-lo em um serviço injetado com escopo e limite definidos (PB-05).

### F-09 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: src/AppManager.js:7
File: src/app.js:8-10
Evidence: `this.db = new sqlite3.Database(':memory:');` / `const manager = new AppManager();`
Description: A classe instancia a própria conexão SQLite concreta no construtor e todas as rotas usam `this.db` diretamente; `app.js` não tem como fornecer outra conexão ou configuração.
Impact: Impossível substituir o banco em testes ou trocar o driver sem editar a classe; conexão, schema e rotas têm o mesmo ciclo de vida.
Recommendation: Criar a conexão no composition root a partir do `config` e injetá-la nos models/controllers (PB-05).

### F-10 [MEDIUM] Tratamento de erros descentralizado e erros engolidos (AP-15)
File: src/AppManager.js:38, 41, 51, 55, 57, 70, 84, 92-93, 104, 106, 133-135
File: src/app.js:5-10
Evidence: `this.db.all("SELECT * FROM enrollments WHERE course_id = ?", [c.id], (err, enrollments) => {` / `let enrPending = enrollments.length;`
Description: Cada callback trata `err` de um jeito (texto 500, 404 para erro de banco na l. 38) ou o ignora: em l. 92-93 um erro deixa `enrollments` indefinido e `enrollments.length` lança `TypeError` dentro do callback do sqlite3 (fora do alcance do Express, derrubando o processo); l. 57, 104, 106 e 133 descartam `err`; o DELETE responde sucesso mesmo em falha. Não há error handler global em `app.js`.
Impact: Falhas silenciosas, respostas inconsistentes e possibilidade de crash do servidor inteiro por um erro de banco.
Recommendation: Models baseados em Promise que propagam erros, controllers `async` com encaminhamento para um middleware de erro centralizado com formato único (PB-08).

### F-11 [MEDIUM] Validação de entrada ausente ou inconsistente (AP-14)
File: src/AppManager.js:29-35, 46, 68, 132
Evidence: `if (!u || !e || !cid || !cc) return res.status(400).send("Bad Request");` / `let status = cc.startsWith("4") ? "PAID" : "DENIED";`
Description: A validação só verifica truthiness: `card` numérico (ex.: `4111...` sem aspas) faz `cc.startsWith` lançar `TypeError` dentro do callback do banco (crash do processo); não há validação de formato de e-mail, de tipo de `c_id` nem de `:id` no DELETE; `pwd` é opcional e recebe padrão silencioso.
Impact: Entradas malformadas derrubam o serviço ou geram dados inválidos.
Recommendation: Função de validação dedicada no controller (tipos, formato de e-mail, `card` como string numérica, `c_id`/`id` inteiros positivos), retornando o mesmo 400 atual (PB-07).

### F-12 [MEDIUM] Queries N+1 (AP-12)
File: src/AppManager.js:89-106
Evidence: `courses.forEach(c => {` / `this.db.get("SELECT name, email FROM users WHERE id = ?", [enr.user_id], (err, user) => {` / `this.db.get("SELECT amount, status FROM payments WHERE enrollment_id = ?", [enr.id], (err, payment) => {`
Description: O relatório executa 1 query de cursos + 1 por curso (enrollments) + 2 por matrícula (users e payments): 1 + C + 2E queries.
Impact: O tempo do relatório cresce linearmente com o número de matrículas; com milhares de alunos o endpoint se torna lento.
Recommendation: Uma única query com `LEFT JOIN` courses → enrollments → users → payments, agregando em memória no model/controller (PB-06).

### F-13 [MEDIUM] Callback hell / API só-callback (AP-17)
File: src/AppManager.js:26, 37-77, 83-128, 86, 93-99, 117-121
Evidence: `const self = this;` / `enrPending--;` / `coursesPending--;`
Description: O checkout aninha 5 níveis de callbacks de banco (l. 37 → 40 → 50 → 54 → 57) e precisa de `const self = this` para escapar de `function(err)`; o relatório sincroniza com contadores manuais (`coursesPending`, `enrPending`). Usa exclusivamente a API de callbacks do `sqlite3`.
Impact: Fluxo difícil de seguir e de tratar erros; ordem dos itens do relatório não determinística; propenso a respostas duplas ou ausentes.
Recommendation: Encapsular `db.run/get/all` com `util.promisify`/Promises e reescrever os fluxos com `async/await` (PB-12).

### F-14 [MEDIUM] Efeito colateral acoplado ao fluxo (cache gravado como log) (AP-18)
File: src/AppManager.js:59
File: src/utils.js:12-15
Evidence: `` logAndCache(`last_checkout_${userId}`, course.title); `` / `globalCache[key] = data;`
Description: O checkout chama uma função que ao mesmo tempo loga e grava em um cache global que nunca é lido por nenhum código.
Impact: Responsabilidades misturadas, memória crescente sem benefício e acoplamento do controller a um utilitário com efeito colateral oculto.
Recommendation: Remover o cache não utilizado; manter apenas log via logger injetado (ou serviço de auditoria explícito) (PB-04).

### F-15 [MEDIUM] Código duplicado (AP-13)
File: src/AppManager.js:95-98, 118-121, 41, 84
Evidence: `report.push(courseData);` / `coursesPending--;` / `if (coursesPending === 0) res.json(report);`
Description: O bloco de finalização de curso no relatório é repetido em dois ramos, e a resposta `res.status(500).send("Erro DB")` é repetida em vários handlers.
Impact: Correções precisam ser replicadas em vários pontos; fácil esquecer um ramo.
Recommendation: Com async/await, consolidar a montagem do relatório em uma única função e delegar erros ao middleware central (PB-07).

### F-16 [LOW] Magic numbers / magic strings (AP-19)
File: src/AppManager.js:46, 68
File: src/utils.js:6, 19
Evidence: `cc.startsWith("4")` / `badCrypto(p || "123456")` / `for(let i = 0; i < 10000; i++) {`
Description: A regra de aprovação de pagamento (cartão começando com "4"), a senha padrão, o número de iterações e a porta estão como literais no meio do código.
Impact: Regras de negócio escondidas e difíceis de alterar ou configurar.
Recommendation: Constantes nomeadas (ex.: `APPROVED_CARD_PREFIX`) e configuração via `config` (PB-07).

### F-17 [LOW] Nomenclatura ruim (AP-20)
File: src/AppManager.js:4, 29-33
File: src/utils.js:1, 17
Evidence: `let u = req.body.usr;` / `let cc = req.body.card;` / `function badCrypto(pwd) {`
Description: Variáveis internas de 1–3 letras (`u`, `e`, `p`, `cid`, `cc`), classe genérica `AppManager`, função `badCrypto` e configuração dentro de `utils.js`.
Impact: Código que não revela intenção e dificulta revisão.
Recommendation: Renomear variáveis internas (`name`, `email`, `password`, `courseId`, `cardNumber`) mantendo os campos do contrato HTTP (`usr`, `eml`, `pwd`, `c_id`, `card`) (PB-07).

### F-18 [LOW] Imports não usados / código morto (AP-21)
File: src/AppManager.js:2
File: src/utils.js:2-3, 5, 10, 25
Evidence: `const { config, logAndCache, badCrypto, totalRevenue } = require('./utils');` / `dbUser: "admin_master",`
Description: `totalRevenue` é importado e nunca usado; `config.dbUser`, `config.dbPass` e `config.smtpUser` nunca são lidos; `globalCache` e `totalRevenue` são exportados sem consumidor real.
Impact: Ruído que confunde a leitura e mantém segredos desnecessários no código.
Recommendation: Remover imports, chaves de config e exports sem uso (PB-07).

### F-19 [LOW] `console.log` como mecanismo de log (AP-22)
File: src/app.js:13
File: src/utils.js:13
File: src/AppManager.js:45
Evidence: `` console.log(`Frankenstein LMS rodando na porta ${config.port}...`); `` / `` console.log(`[LOG] Salvando no cache: ${key}`); ``
Description: Eventos de boot e de negócio são registrados com `console.log`, sem níveis nem estrutura (o caso de l. 45 também vaza dados — ver F-02).
Impact: Sem controle de nível/destino de log; difícil filtrar em produção.
Recommendation: Módulo `logger` simples com níveis, usado por app e middleware de erro (PB-08).

## Deprecated APIs
| API | Location | Modern replacement |
|-----|----------|--------------------|
| Hash caseiro com base64 como "criptografia" de senha (`badCrypto`) | src/utils.js:17-23 (uso em src/AppManager.js:68) | `crypto.scryptSync` / `crypto.pbkdf2Sync` com salt (ver F-03) |
| APIs só-callback aninhadas do `sqlite3` (`db.run/get/all` com callbacks) | src/AppManager.js:37-77, 83-128, 133 | `util.promisify` / wrappers Promise + `async/await` (ver F-13) |

Nenhum uso de `new Buffer()`, `url.parse()`, `crypto.createCipher`, `req.param()`, `app.del()` ou `body-parser` (o projeto já usa `Buffer.from` e `express.json()`).

## Architecture Overview
- Current: Monolito desestruturado — `src/app.js` instancia `AppManager`; `src/AppManager.js` concentra rotas, SQL, schema/seed, regras de pagamento e relatório; `src/utils.js` mistura configuração com segredos hardcoded, estado global e "criptografia"; não há error handler nem autenticação.
- Target:  `src/config/` (env) · `src/database/` (conexão + schema/seed injetáveis) · `src/models/` (User, Course, Enrollment, Payment, AuditLog com Promises/transações) · `src/services/` (payment gateway, password hashing) · `src/controllers/` (checkout, report, users) · `src/routes/` · `src/middlewares/` (auth admin, error handler) · `src/app.js` como composition root (`npm start` inalterado).

================================
Total: 19 findings
================================
