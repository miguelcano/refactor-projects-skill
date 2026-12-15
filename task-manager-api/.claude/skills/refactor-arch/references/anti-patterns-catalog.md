# Catálogo de Anti-patterns (Fase 2)

## Escala de severidade

| Severidade | Critério |
|---|---|
| **CRITICAL** | Falha grave de segurança ou arquitetura: expõe dados sensíveis, permite injeção/execução arbitrária, ou viola totalmente a separação de responsabilidades (God Class com DB + regras + rotas). |
| **HIGH** | Forte violação de MVC/SOLID que dificulta manutenção e testes: regra de negócio pesada em rotas/controllers, acoplamento sem injeção de dependência, estado global mutável, falta de integridade transacional, rotas sensíveis sem autenticação (AP-24). |
| **MEDIUM** | Padronização, duplicação, performance moderada: N+1, validação ausente/inconsistente, tratamento de erro espalhado, APIs deprecated, callback hell. |
| **LOW** | Legibilidade: nomes ruins, magic numbers, imports não usados, `print`/`console.log` como log, condicionais aninhadas. |

Regras de classificação:
- Na dúvida entre dois níveis, use o **mais alto** se houver impacto de segurança; caso contrário, o mais baixo.
- **Um finding por anti-pattern**: ocorrências do mesmo anti-pattern em vários arquivos são agrupadas em **um único finding**, com uma linha `File:` por arquivo (todas as linhas listadas). Só divida em findings separados quando a severidade ou a correção forem diferentes (ex.: senha devolvida na API × senha logada). Isso mantém o relatório legível — o número de findings deve refletir problemas distintos, não arquivos.
- Comandos `grep`: rode-os no Bash com as aspas exatamente como escritas (padrão entre aspas duplas; globs de `--include`/`--exclude` entre aspas simples — sem elas, shells como o zsh tentam expandi-los e o comando falha com "no matches found") e exclua `--exclude-dir={.claude,.venv,venv,node_modules,.git} --exclude='*.md' --exclude='*.lock' --exclude='package-lock.json'`. Se um padrão não retornar nada mas a leitura do código mostrar o problema, reporte assim mesmo — a leitura prevalece.
- Cada finding referencia o ID do catálogo (ex.: `AP-02`) e o padrão do playbook que o corrige (ex.: `PB-02`).

Os comandos `grep` abaixo são **pontos de partida**: sempre leia o trecho para confirmar antes de reportar (evite falsos positivos, como SQL parametrizado que só parece concatenado).

---

## CRITICAL

### AP-01 — Credenciais / segredos hardcoded
- **Sinais:** literais atribuídos a `SECRET_KEY`, `password`, `pass`, `pwd`, `token`, `api_key`, `*_KEY`, `smtp`, chaves `pk_live_`/`sk_live_`; objetos `config = {...}` com senhas; segredos devolvidos em respostas (`/health` expondo `secret_key`).
- **Detecção:**
  ```bash
  grep -rniE "(secret|passw|pwd|pass\b|token|api[_-]?key|private[_-]?key|gateway|smtp).{0,20}[:=] *['\"][^'\"]{3,}" .
  grep -rnE "pk_live_|sk_live_|AKIA[0-9A-Z]{16}" .
  ```
- **Playbook:** PB-01.

### AP-02 — SQL Injection
- **Sinais:** SQL montado com concatenação (`"... WHERE id = " + str(id)`), f-string/`%`/`.format` dentro de `execute(`, template literal `` `SELECT ... ${x}` `` em `db.run/get/all/query`.
- **Detecção:**
  ```bash
  grep -rnE "execute\(\s*f?['\"].*(\+|%|\{)" --include='*.py' .
  grep -rnE "(SELECT|INSERT|UPDATE|DELETE).*['\"] *\+ *[a-zA-Z_]" .
  grep -rnE "\.(run|get|all|query|exec)\(\s*\`[^\`]*\\$\{" --include='*.js' --include='*.ts' .
  ```
- **Playbook:** PB-02.

### AP-03 — God Class / God File
- **Sinais:** um arquivo/classe concentra rotas + SQL/ORM + regras + formatação de vários domínios; classes `*Manager`/`App` com `initDb` + `setupRoutes`; arquivo > ~300 linhas com mais de um domínio; um `models.py` com CRUD de todas as entidades.
- **Detecção:** `wc -l` por arquivo; `grep -c "def \|function \|=> {"`; verificar se o mesmo arquivo contém `route|app.get|Blueprint` **e** `execute|SELECT|db.` **e** regras de negócio.
- **Playbook:** PB-03.

### AP-04 — Execução arbitrária / endpoint destrutivo exposto
- **Sinais:** rota que recebe SQL/código do cliente e executa (`cursor.execute(dados["sql"])`, `eval`, `exec`, `child_process.exec(req.body...)`); rota que apaga o banco sem autenticação (`/admin/reset-db`).
- **Detecção:**
  ```bash
  grep -rnE "execute\((query|sql|dados|data|req)|eval\(|exec\(|child_process" .
  grep -rnE "DELETE FROM [a-z_]+\"?\)?$|DROP TABLE|TRUNCATE" .
  ```
- **Relatório:** uma linha `Routes:` por rota afetada; todas recebem o guard do PB-09 na Fase 3.
- **Playbook:** PB-09.

### AP-05 — Exposição de dados sensíveis
- **Sinais:** serialização de entidade que inclui `senha`/`password`/hash; logs com número de cartão, senha ou chave (`console.log(\`... ${cc} ... ${key}\`)`); mensagens de erro devolvendo `str(e)` com detalhes internos; token falso/previsível (`'fake-jwt-token-' + id`).
- **Detecção:**
  ```bash
  grep -rnE "['\"](senha|password|pass)['\"] *:" .
  grep -rnE "(print|console\.log|logger\.\w+)\(.*(card|cc|senha|password|key|token)" .
  grep -rnE "jsonify\(\{['\"]erro['\"]: *str\(e\)|res\.status\(500\)\.send\(err" .
  ```
- **Playbook:** PB-10.

### AP-06 — Armazenamento inseguro de senha
- **Sinais:** senha gravada em texto puro (`INSERT ... senha`), comparação `WHERE senha = '...'`, `hashlib.md5`/`sha1` para senha, "hash" caseiro (base64, loops), ausência de salt.
- **Detecção:**
  ```bash
  grep -rnE "md5|sha1\(|base64|badCrypto|btoa\(" .
  grep -rnE "senha *= *'|password *= *'|AND senha|AND password" .
  ```
- **Playbook:** PB-10.

---

## HIGH

### AP-07 — Regra de negócio na camada de rota (Fat Route / Fat Controller)
- **Sinais:** handler HTTP com > ~30 linhas; cálculo de totais, descontos, estoque, estatísticas, notificações ou status de pagamento dentro da função da rota; queries ORM/SQL diretamente na rota.
- **Detecção:** ler cada handler do inventário de endpoints; `grep -nE "\.query\.|execute\(|db\.(run|get|all)" routes/ controllers*`.
- **Playbook:** PB-04.

### AP-08 — Estado global mutável / conexão singleton global
- **Sinais:** `global x` em Python; variáveis de módulo mutáveis (`let globalCache = {}`, `let totalRevenue = 0`, `db_connection = None` + `global`); listas acumuladas em instâncias compartilhadas; `check_same_thread=False` com conexão única compartilhada entre threads.
- **Detecção:**
  ```bash
  grep -rnE "^\s*global |check_same_thread=False" --include='*.py' .
  grep -rnE "^(let|var) +\w+ *= *(\{|\[|0|null)" --include='*.js' .
  ```
- **Playbook:** PB-05.

### AP-09 — Acoplamento forte sem injeção de dependência
- **Sinais:** classes/funções que instanciam a própria dependência (`new sqlite3.Database(...)` no construtor, `NotificationService()` com SMTP fixo); módulos importam a conexão concreta em vez de recebê-la; impossível trocar o banco num teste.
- **Detecção:** `grep -rnE "new [A-Z]\w+\(|= *[A-Z]\w+Service\(\)|sqlite3\.connect\(" .` dentro de construtores/handlers.
- **Playbook:** PB-05.

### AP-10 — Falta de integridade transacional / registros órfãos
- **Sinais:** várias escritas relacionadas sem transação (pedido + itens + baixa de estoque; matrícula + pagamento); `return` de erro no meio de escritas parciais; `DELETE` de entidade-pai sem tratar filhos (mensagem "ficaram sujos no banco"); falta de `ON DELETE`/cascade.
- **Detecção:** localizar funções com ≥ 2 `INSERT/UPDATE/DELETE` sem `BEGIN/commit/rollback`/`session.begin()`/`db.serialize`+transaction; `grep -rnE "DELETE FROM (users|usuarios)" .`
- **Playbook:** PB-11.

### AP-11 — Configuração insegura de execução
- **Sinais:** `debug=True`/`DEBUG = True` fixos; `host='0.0.0.0'` com debug; `CORS(app)` liberando todas as origens sem configuração; banco em memória como "produção"; porta/host fixos no código. Rotas sem autenticação **não** entram aqui: são AP-24.
- **Detecção:** `grep -rnE "debug *= *True|DEBUG.*True|CORS\(app\)|0\.0\.0\.0|:memory:" .`
- **Playbook:** PB-01.

### AP-24 — Rota sensível sem autenticação/autorização
- **Sinais:** rota sem nenhuma checagem de identidade (decorator, middleware ou verificação de token antes da operação) que:
  - expõe dados administrativos, financeiros ou de outros usuários (`/admin/*`, relatórios de receita/vendas/produtividade, listagem de todos os usuários ou pedidos com dados pessoais);
  - apaga ou altera dados de outros usuários ou do sistema (`DELETE` de usuário/categoria, `PUT` que muda papel de usuário);
  - aceita campo privilegiado vindo do payload (`role`, `is_admin`, `admin`) na criação ou atualização de usuário.
- **Não são AP-24:** rotas públicas por natureza (login, health check, catálogo público, cadastro que não aceita campo privilegiado) e operações do próprio recurso quando o projeto já autentica o usuário.
- **Detecção:** inventário de rotas da Fase 1 + busca por qualquer mecanismo de autenticação; leia cada rota sensível para confirmar que nada a protege.
  ```bash
  grep -rnE "@\w+\.(route|get|post|put|patch|delete)\(|(app|router)\.(get|post|put|patch|delete)\(" .
  grep -rniE "login_required|require_|auth|jwt|bearer|x-[a-z-]*token|verify_token" .
  grep -rnE "['\"](role|is_admin|admin)['\"]" .
  ```
- **Relatório:** uma linha `Routes:` por rota afetada (`MÉTODO /caminho (arquivo:linha)`). A Fase 3 aplica o guard em **todas** elas.
- **Severidade:** HIGH (CRITICAL quando a rota também executa SQL/código arbitrário ou apaga o banco — nesse caso, AP-04).
- **Playbook:** PB-09.

---

## MEDIUM

### AP-12 — Queries N+1
- **Sinais:** query dentro de `for`/`forEach` (`for row in rows: cursor.execute(...)`, `courses.forEach(c => db.all(...))`, `User.query.get(t.user_id)` em loop, `len(u.tasks)` em loop de usuários, `.count()` por categoria).
- **Detecção:** ler o corpo de laços que contenham `execute|query|\.get\(|\.all\(|\.count\(`.
  ```bash
  grep -rnA8 -E "^\s*for .* in |\.forEach\(" . | grep -E "execute|query|\.get\(|\.all\(|\.count\("
  ```
- **Playbook:** PB-06.

### AP-13 — Código duplicado
- **Sinais:** o mesmo bloco de validação, serialização (`dict` montado campo a campo), cálculo de "overdue" ou contagem por status repetido em várias funções/arquivos; helpers existentes não utilizados enquanto a lógica é reescrita inline.
- **Detecção:** comparar handlers semelhantes (criar × atualizar); `grep -rn "valid_statuses\|categorias_validas\|'pending', 'in_progress'" .`
- **Playbook:** PB-07.

### AP-14 — Validação de entrada ausente ou inconsistente
- **Sinais:** acesso direto `dados["x"]` sem checar tipo; comparações numéricas sem verificar tipo (`if preco < 0` com string → 500); `request.get_json()` sem tratar `None`; validação presente na criação e ausente na atualização; IDs não validados.
- **Detecção:** comparar regras de create × update; `grep -rnE "get_json\(\)|req\.body\." .`
- **Playbook:** PB-07.

### AP-15 — Tratamento de erros descentralizado
- **Sinais:** `try/except Exception` em todo handler retornando 500; `except:` nu; erros engolidos (`(err) => { res.send(...) }` ignorando `err`); formatos de erro diferentes por rota; ausência de error handler global.
- **Detecção:**
  ```bash
  grep -rnE "except:|except Exception" --include='*.py' .
  grep -rnE "\(err[,)]" --include='*.js' . 
  ```
- **Playbook:** PB-08.

### AP-16 — Uso de APIs deprecated / obsoletas
- **Sinais / equivalente moderno** — verifique a tabela da stack detectada:

| Stack | API obsoleta | Substituir por |
|---|---|---|
| Python ≥ 3.12 | `datetime.utcnow()` / `datetime.utcfromtimestamp()` | `datetime.now(timezone.utc)` / `datetime.fromtimestamp(ts, timezone.utc)` |
| SQLAlchemy 2.x / Flask-SQLAlchemy 3.x | `Model.query.get(id)` (LegacyAPIWarning) | `db.session.get(Model, id)` |
| SQLAlchemy 2.x | `Model.query.filter_by(...)` (API legada 1.x) | `db.session.execute(db.select(Model).filter_by(...)).scalars()` |
| Flask ≥ 2.3 | `@app.before_first_request`, `flask.json.JSONEncoder`, `app.json_encoder` | lógica no `create_app()`, `app.json` provider |
| Python | `hashlib.md5/sha1` para senhas | `werkzeug.security.generate_password_hash` / `hashlib.scrypt` / `bcrypt` |
| Node.js | `new Buffer(x)` | `Buffer.from(x)` |
| Node.js | `url.parse()` | `new URL()` |
| Node.js | `crypto.createCipher` | `crypto.createCipheriv` |
| Node.js | hash caseiro / base64 como "criptografia" | `crypto.scryptSync` / `crypto.pbkdf2Sync` com salt |
| Express 4 → 5 | `req.param()`, `res.send(status)`, `res.json(obj, status)`, `app.del()` | `req.params/req.query`, `res.sendStatus()`, `res.status().json()`, `app.delete()` |
| Express | pacote `body-parser` separado | `express.json()` / `express.urlencoded()` |
| Node (sqlite3 etc.) | APIs só-callback aninhadas | `util.promisify` / async-await |

- **Detecção:**
  ```bash
  grep -rnE "utcnow\(|utcfromtimestamp\(|\.query\.get\(|before_first_request|JSONEncoder|hashlib\.(md5|sha1)" --include='*.py' .
  grep -rnE "new Buffer\(|url\.parse\(|createCipher\(|req\.param\(|body-parser|app\.del\(" --include='*.js' .
  ```
  Na Fase 2 não execute a aplicação: baseie-se no código e nas versões declaradas no manifesto (ex.: `Model.query.get` só é deprecated com SQLAlchemy ≥ 2.0; `utcnow` com Python ≥ 3.12 — se a versão do Python não for declarada, reporte assim mesmo, citando a versão a partir da qual é deprecated).
- **Severidade:** MEDIUM (suba para CRITICAL quando o uso obsoleto for criptográfico para senhas — nesse caso reporte em AP-06).
- **Playbook:** PB-12.

### AP-17 — Callback hell / fluxo assíncrono aninhado
- **Sinais:** ≥ 3 níveis de callbacks aninhados; contadores manuais (`pending--; if (pending === 0)`) para sincronizar; `const self = this` para escapar de `function`.
- **Detecção:** `grep -rnE "pending--|Pending--|const self = this" --include='*.js' .`; indentação profunda.
- **Playbook:** PB-12.

### AP-18 — Efeitos colaterais acoplados ao fluxo (notificações inline)
- **Sinais:** envio de e-mail/SMS/push simulado com `print` dentro do controller; serviço de notificação com SMTP hardcoded instanciado no handler; cache gravado como efeito colateral de log.
- **Detecção:** `grep -rniE "ENVIANDO|EMAIL|SMS|PUSH|NOTIFICA|smtplib|logAndCache" .`
- **Playbook:** PB-04 (extrair para serviço injetado).

---

## LOW

### AP-19 — Magic numbers / magic strings
- **Sinais:** literais de regra de negócio no meio do código (`0.1`, `10000`, `5000`, faixas de prioridade `1..5`, listas de status repetidas, `'#000000'`, `cc.startsWith("4")`, portas fixas).
- **Detecção:** `grep -rnE "[^a-zA-Z_][0-9]{3,}|0\.[0-9]+|startsWith\(\"[0-9]" .`
- **Playbook:** PB-07 (constantes nomeadas).

### AP-20 — Nomenclatura ruim
- **Sinais:** variáveis de 1–3 letras fora de laços curtos (`u`, `e`, `p`, `cid`, `cc`, `d`, `t`), nomes que não revelam intenção (`AppManager`, `badCrypto`, `utils.js` com config), payloads com campos abreviados.
- **Detecção:** `grep -rnE "\b(let|var|const) +[a-z]{1,3} *=" .`; leitura dos handlers.
- **Playbook:** PB-07.
- Observação: **não** renomeie campos do contrato HTTP (ex.: `usr`, `eml`); renomeie apenas variáveis internas.

### AP-21 — Imports não usados / código morto
- **Sinais:** `import os, sys, json` sem uso; funções/constantes definidas e nunca chamadas; serviços nunca instanciados; variáveis exportadas sem uso.
- **Detecção:** para cada import, `grep -c` do nome no arquivo; para cada função pública, `grep -rn` do nome no projeto.
- **Playbook:** PB-07.

### AP-22 — `print`/`console.log` como mecanismo de log
- **Sinais:** `print(` / `console.log(` em código de aplicação para eventos e erros; banners no boot.
- **Detecção:** `grep -rnE "^\s*print\(|console\.log\(" .`
- **Playbook:** PB-08 (logger configurado).

### AP-23 — Condicionais profundamente aninhadas
- **Sinais:** `if` dentro de `if` dentro de `if` com `else: return False` (arrow code); funções booleanas com `if x: return True else: return False`.
- **Detecção:** leitura; `grep -rnB1 -A3 "return True$" --include='*.py' .`
- **Playbook:** PB-07 (guard clauses / expressão booleana direta).
