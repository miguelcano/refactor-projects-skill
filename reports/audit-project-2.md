================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js, versão não declarada) + Express ^4.18.2 (SQLite em memória via sqlite3 ^5.1.6, SQL manual)
Files:   3 analyzed | ~180 lines of code
Profile: Monolito desestruturado
Date:    2026-12-15

## Summary
CRITICAL: 4 | HIGH: 6 | MEDIUM: 6 | LOW: 4

## Findings

### F-01 [CRITICAL] God Class / God File (AP-03)
File: src/AppManager.js:4-139
Evidence: `class AppManager {` / `initDb() {` / `setupRoutes(app) {`
Description: A classe `AppManager` cria a conexão com o banco (linha 7), cria o schema e os seeds (10-23), registra as três rotas (25-137) e contém dentro dos handlers todo o SQL, a regra de aprovação de pagamento, a criação de usuário, a matrícula, a auditoria e o cálculo de receita do relatório financeiro. Rotas, regras de negócio e acesso a dados de quatro entidades (usuários, cursos, matrículas, pagamentos) vivem no mesmo arquivo.
Impact: Nenhuma parte pode ser testada ou reutilizada isoladamente; qualquer mudança em uma regra exige mexer no arquivo que também define rotas e schema, aumentando o risco de regressão.
Recommendation: Decompor em config, database (conexão + schema + seed), models por entidade, controllers (checkout, relatório, usuários), routes e composition root (PB-03).

### F-02 [CRITICAL] Credenciais / segredos hardcoded (AP-01)
File: src/utils.js:1-7
Evidence: `dbPass: "senha_super_secreta_prod_123",` / `paymentGatewayKey: "pk_live_1234567890abcdef",`
Description: Usuário e senha de banco de produção, a chave live do gateway de pagamento, o usuário SMTP e a porta estão fixos no código-fonte e versionados no git.
Impact: Qualquer pessoa com acesso ao repositório obtém a senha do banco e a chave do gateway; trocar um segredo exige novo deploy de código.
Recommendation: Módulo `config` lendo variáveis de ambiente (`PORT`, `PAYMENT_GATEWAY_KEY`, `DB_*`, `SMTP_USER`), sem valores secretos padrão, com `.env.example` documentado (PB-01).

### F-03 [CRITICAL] Exposição de dados sensíveis em log (AP-05)
File: src/AppManager.js:45
Evidence: ``console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`);``
Description: Cada checkout grava no stdout o número completo do cartão de crédito e a chave live do gateway de pagamento.
Impact: Vazamento de PAN (violação direta de PCI-DSS) e da chave do gateway para qualquer sistema/pessoa com acesso aos logs.
Recommendation: Nunca logar cartão nem chave; registrar no máximo os 4 últimos dígitos mascarados via logger configurado (PB-10).

### F-04 [CRITICAL] Armazenamento inseguro de senha (AP-06)
File: src/utils.js:17-23
File: src/AppManager.js:18, 68
Evidence: `hash += Buffer.from(pwd).toString('base64').substring(0, 2);` / `let hash = badCrypto(p || "123456");`
Description: `badCrypto` repete 10.000 vezes os 2 primeiros caracteres do base64 da senha e corta em 10 caracteres: é reversível para os 2 primeiros caracteres, sem salt, e senhas com o mesmo prefixo geram o mesmo "hash". Quando `pwd` não é enviado, o usuário é criado com a senha padrão `"123456"`. O seed grava a senha `'123'` em texto puro (linha 18).
Impact: Senhas triviais de recuperar ou colidir; contas criadas no checkout sem senha ficam com uma senha conhecida por qualquer um.
Recommendation: Hash com `crypto.scryptSync` + salt aleatório por usuário (formato `salt:hash`), seed também com hash, e sem senha padrão conhecida (PB-10).

### F-05 [HIGH] Rota sensível sem autenticação/autorização (AP-24)
File: src/AppManager.js:80-129, 131-137
Routes: GET /api/admin/financial-report (src/AppManager.js:80)
Routes: DELETE /api/users/:id (src/AppManager.js:131)
Evidence: `app.get('/api/admin/financial-report', (req, res) => {` / `app.delete('/api/users/:id', (req, res) => {`
Description: Não existe nenhum mecanismo de autenticação no projeto (grep por auth/token/jwt sem resultados). Qualquer cliente anônimo lê o relatório financeiro administrativo (receita por curso e nome + valor pago de cada aluno) e apaga qualquer usuário pelo id.
Impact: Vazamento de dados financeiros e pessoais de todos os alunos; qualquer pessoa pode remover contas de outros usuários.
Recommendation: Guard por token (`ADMIN_TOKEN` + header `X-Admin-Token`, fechado por padrão) em todas as rotas listadas (PB-09)

### F-06 [HIGH] Regra de negócio na camada de rota (AP-07)
File: src/AppManager.js:28-78, 80-129
Evidence: `let status = cc.startsWith("4") ? "PAID" : "DENIED";` / `courseData.revenue += payment.amount;`
Description: O handler de checkout (51 linhas) decide a aprovação do pagamento, cria usuário, gera hash de senha, matricula, registra pagamento e auditoria; o handler do relatório (50 linhas) monta e soma a receita por curso. Todo o SQL está dentro dos handlers.
Impact: Regras de pagamento e de receita não podem ser testadas sem HTTP nem reaproveitadas; handlers longos e difíceis de manter.
Recommendation: Extrair regras para controllers/serviços (`paymentGateway`, `checkoutController`, `reportController`) e SQL para models; rotas apenas mapeiam HTTP → controller (PB-04).

### F-07 [HIGH] Falta de integridade transacional / registros órfãos (AP-10)
File: src/AppManager.js:50-61, 69-71, 133-135
Evidence: `this.db.run("INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)", ...` / `res.send("Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.");`
Description: O checkout faz até quatro escritas encadeadas (usuário, matrícula, pagamento, auditoria) sem transação: uma falha no pagamento deixa usuário e matrícula gravados sem pagamento. O `DELETE` de usuário remove só a linha de `users`, deixando matrículas e pagamentos órfãos (a própria resposta admite isso).
Impact: Banco inconsistente (matrículas sem pagamento, pagamentos de usuários inexistentes que aparecem como "Unknown" no relatório financeiro).
Recommendation: Executar as escritas do checkout em uma transação (`BEGIN`/`COMMIT`/`ROLLBACK`) e apagar pagamentos → matrículas → usuário na mesma transação (PB-11).

### F-08 [HIGH] Estado global mutável (AP-08)
File: src/utils.js:9-10, 14, 25
File: src/AppManager.js:2, 59
Evidence: `let globalCache = {};` / `let totalRevenue = 0;` / `globalCache[key] = data;`
Description: `globalCache` é um objeto de módulo mutado a cada checkout e exportado; `totalRevenue` é um contador global exportado (e importado em AppManager) sem uso real.
Impact: Estado compartilhado entre requisições que cresce sem limite (vazamento de memória) e torna o comportamento dependente da ordem das chamadas; impossível isolar em testes.
Recommendation: Remover o estado global; se cache for necessário, um serviço injetado com escopo definido (PB-05).

### F-09 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: src/AppManager.js:7
File: src/app.js:8-10
Evidence: `this.db = new sqlite3.Database(':memory:');` / `const manager = new AppManager();`
Description: A classe instancia a própria conexão SQLite concreta no construtor e os handlers usam `this.db` diretamente; não há como fornecer outro banco.
Impact: Impossível testar com banco isolado ou trocar o driver sem reescrever a classe.
Recommendation: Criar a conexão no composition root e injetá-la nos models/controllers (PB-05).

### F-10 [HIGH] Configuração insegura de execução (AP-11)
File: src/AppManager.js:7
File: src/utils.js:6
File: src/app.js:12
Evidence: `this.db = new sqlite3.Database(':memory:');` / `port: 3000`
Description: Banco em memória fixo no código (todos os dados, inclusive pagamentos, somem a cada restart) e porta fixa, sem possibilidade de configuração por ambiente.
Impact: Perda de dados em produção; impossível ajustar porta/banco por ambiente sem editar código.
Recommendation: `DB_PATH` (padrão `:memory:` para preservar o comportamento atual), `PORT` e `APP_HOST` lidos do ambiente pelo módulo `config` (PB-01).

### F-11 [MEDIUM] Queries N+1 (AP-12)
File: src/AppManager.js:83-106
Evidence: `courses.forEach(c => {` / `this.db.get("SELECT name, email FROM users WHERE id = ?", [enr.user_id], ...` / `this.db.get("SELECT amount, status FROM payments WHERE enrollment_id = ?", ...`
Description: O relatório faz 1 query de cursos + 1 query de matrículas por curso + 2 queries (usuário e pagamento) por matrícula.
Impact: Número de queries cresce linearmente com cursos × matrículas; o relatório fica lento com volume real.
Recommendation: Uma única query com `LEFT JOIN` entre courses, enrollments, users e payments, agregando no model/controller (PB-06).

### F-12 [MEDIUM] Callback hell / fluxo assíncrono aninhado (AP-17)
File: src/AppManager.js:26, 37-77, 83-128, 97, 117, 120
Evidence: `const self = this;` / `coursesPending--;` / `enrPending--;`
Description: O checkout aninha 6 níveis de callbacks e precisa de `const self = this` para alcançar o banco dentro de `function(err)`; o relatório sincroniza callbacks com contadores manuais (`coursesPending--`, `enrPending--`).
Impact: Fluxo difícil de ler e propenso a respostas duplicadas ou que nunca são enviadas (ex.: um erro em um callback interno deixa a requisição pendurada).
Recommendation: Promisificar o acesso ao banco e reescrever os fluxos com async/await (PB-12).

### F-13 [MEDIUM] Tratamento de erros descentralizado (AP-15)
File: src/AppManager.js:38, 41, 51, 55, 57-60, 70, 84, 92-93, 104-106, 133-135
Evidence: `this.db.all("SELECT * FROM enrollments WHERE course_id = ?", [c.id], (err, enrollments) => {` / `let enrPending = enrollments.length;` / `this.db.run("DELETE FROM users WHERE id = ?", [id], (err) => {`
Description: Cada callback trata (ou ignora) o erro à sua maneira: erro de banco no lookup de curso vira 404 (linha 38); os erros das linhas 57, 92, 104, 106 e 133 são ignorados — na linha 93 um erro faz `enrollments.length` lançar TypeError dentro do callback, derrubando o processo; o DELETE responde sucesso mesmo com erro. Não há error handler global.
Impact: Falhas silenciosas, respostas enganosas e queda do servidor inteiro por exceção não capturada.
Recommendation: Propagar erros via async/await e um middleware de erro centralizado do Express que responde 500 de forma uniforme e loga o erro (PB-08).

### F-14 [MEDIUM] Validação de entrada ausente ou inconsistente (AP-14)
File: src/AppManager.js:29-35, 46, 132
Evidence: `if (!u || !e || !cid || !cc) return res.status(400).send("Bad Request");` / `let status = cc.startsWith("4") ? "PAID" : "DENIED";`
Description: O checkout só verifica presença dos campos: `card` numérico (ex.: `4111222233334444` sem aspas) faz `cc.startsWith` lançar TypeError dentro do callback do sqlite e derruba o processo; tipos de `usr`, `eml` e `c_id` não são verificados. `:id` do DELETE não é validado.
Impact: Um único payload malformado derruba a API para todos os clientes (DoS trivial).
Recommendation: Validar tipos (strings não vazias, `card` string, `c_id` inteiro) no controller, respondendo 400 "Bad Request" como hoje (PB-07).

### F-15 [MEDIUM] Uso de APIs deprecated / obsoletas (AP-16)
File: src/AppManager.js:11-21, 37-77, 83-128, 133
Evidence: `this.db.get("SELECT * FROM courses WHERE id = ? AND active = 1", [cid], (err, course) => {`
Description: Todo o acesso a dados usa a API só-callback do `sqlite3`, que o catálogo classifica como obsoleta frente a `util.promisify`/async-await; o schema e os seeds dependem de `db.serialize` com `run` sem callback, sem saber quando terminam.
Impact: Impede composição com async/await, dificulta transações e tratamento de erro (causa raiz de F-12 e F-13).
Recommendation: Wrapper promisificado (`run`/`get`/`all` retornando Promise) usado por todos os models; schema/seed aguardados antes de `listen` (PB-12).

### F-16 [MEDIUM] Efeitos colaterais acoplados ao fluxo (AP-18)
File: src/AppManager.js:59
File: src/utils.js:12-15
Evidence: ``logAndCache(`last_checkout_${userId}`, course.title);``
Description: O checkout chama uma função que ao mesmo tempo loga e grava em cache global; o cache nunca é lido em lugar algum.
Impact: Efeito colateral invisível e sem propósito no fluxo de pagamento, misturando log e estado.
Recommendation: Remover o cache não utilizado e registrar o evento via logger injetado (PB-04).

### F-17 [LOW] Magic numbers / magic strings (AP-19)
File: src/AppManager.js:46, 68
File: src/utils.js:6, 19
Evidence: `cc.startsWith("4")` / `badCrypto(p || "123456")` / `for(let i = 0; i < 10000; i++)`
Description: Regra de aprovação de cartão ("começa com 4"), senha padrão, número de iterações do pseudo-hash e porta aparecem como literais soltos.
Impact: Regras de negócio escondidas e difíceis de alterar de forma consistente.
Recommendation: Constantes nomeadas (`APPROVED_CARD_PREFIX`, status `PAID`/`DENIED`) e config por ambiente (PB-07).

### F-18 [LOW] Nomenclatura ruim (AP-20)
File: src/AppManager.js:4, 29-33
File: src/utils.js:17
Evidence: `let u = req.body.usr;` / `let cc = req.body.card;` / `function badCrypto(pwd) {`
Description: Variáveis internas `u`, `e`, `p`, `cid`, `cc`; classe `AppManager` e arquivo `utils.js` (que guarda config) não revelam intenção; `badCrypto`.
Impact: Leitura e revisão do código mais lentas e propensas a erro.
Recommendation: Nomes descritivos nas variáveis internas (`name`, `email`, `password`, `courseId`, `cardNumber`), mantendo os campos do contrato (`usr`, `eml`, `pwd`, `c_id`, `card`) (PB-07).

### F-19 [LOW] Imports não usados / código morto (AP-21)
File: src/AppManager.js:2
File: src/utils.js:2-5, 10, 25
Evidence: `const { config, logAndCache, badCrypto, totalRevenue } = require('./utils');`
Description: `totalRevenue` é importado e nunca usado; `globalCache` é exportado sem consumidores; `dbUser`, `dbPass` e `smtpUser` não são lidos em lugar nenhum; a query da linha 104 busca `email` sem usá-lo.
Impact: Ruído e falsa impressão de funcionalidades existentes.
Recommendation: Remover símbolos e campos não usados (PB-07).

### F-20 [LOW] console.log como mecanismo de log (AP-22)
File: src/app.js:13
File: src/utils.js:13
File: src/AppManager.js:45
Evidence: ``console.log(`Frankenstein LMS rodando na porta ${config.port}...`);``
Description: Boot, cache e processamento de pagamento usam `console.log` direto, sem nível nem formato.
Impact: Impossível filtrar/silenciar logs por nível; facilita logar dados sensíveis (F-03).
Recommendation: Logger mínimo com níveis (`info`/`error`) injetado nos componentes (PB-08).

## Deprecated APIs
| API | Location | Modern replacement |
|-----|----------|--------------------|
| Hash caseiro com base64 (`badCrypto`) para senha | src/utils.js:17-23 | `crypto.scryptSync` com salt aleatório (reportado como CRITICAL em F-04) |
| API só-callback do `sqlite3` (`db.run/get/all` aninhados) | src/AppManager.js:11-21, 37-77, 83-128, 133 | `util.promisify` / wrapper com Promise + async/await |

## Architecture Overview
- Current: `src/app.js` cria o Express e delega tudo a `AppManager`, que concentra conexão, schema, seed, rotas, SQL e regras; `src/utils.js` mistura config hardcoded, estado global e um pseudo-hash de senha.
- Target:  `src/config` (env) → `src/database` (conexão promisificada, schema, seed) → `src/models` (SQL parametrizado por entidade) → `src/controllers` (checkout, relatório, usuários) → `src/routes` (mapeamento HTTP + guard `requireAdminToken`) + `src/middlewares` (erro, guard) com `src/app.js` como composition root.

================================
Total: 20 findings
================================
