================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python (não declarada; 3.13 no .venv) + Flask 3.1.1 (SQLite via sqlite3 nativo, SQL manual)
Files:   4 analyzed | ~780 lines of code
Profile: Monolito desestruturado
Date:    2026-12-15

## Summary
CRITICAL: 6 | HIGH: 6 | MEDIUM: 5 | LOW: 4

## Findings

### F-01 [CRITICAL] Execução arbitrária / endpoint destrutivo exposto (AP-04)
File: app.py:47-57, 59-78
Routes: POST /admin/reset-db (app.py:47)
Routes: POST /admin/query (app.py:59)
Evidence: `query = dados.get("sql", "")` / `cursor.execute(query)` / `cursor.execute("DELETE FROM usuarios")`
Description: `/admin/query` executa qualquer SQL recebido no corpo da requisição (SELECT, UPDATE, DROP...) e faz commit; `/admin/reset-db` apaga todas as tabelas. Nenhuma das duas rotas verifica identidade.
Impact: Qualquer cliente anônimo lê a tabela `usuarios` com senhas, altera preços/estoque ou destrói o banco inteiro com uma requisição.
Recommendation: Guard por token (`ADMIN_TOKEN` + header `X-Admin-Token`, fechado por padrão) nas duas rotas; mover a lógica para controller/model de administração (PB-09)

### F-02 [CRITICAL] SQL Injection (AP-02)
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 289-299
Evidence: `"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"`
Description: Praticamente todas as queries são montadas por concatenação de strings com dados do cliente (login, cadastro, criação/atualização de produto, busca `q`/`categoria`, status de pedido).
Impact: `' OR '1'='1` no login autentica sem senha; a busca e o cadastro permitem ler/alterar qualquer tabela.
Recommendation: Queries parametrizadas (`?`) em todos os acessos (PB-02)

### F-03 [CRITICAL] Credenciais / segredos hardcoded e expostos (AP-01)
File: app.py:7
File: controllers.py:285-289
Evidence: `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"` / `"secret_key": "minha-chave-super-secreta-123"`
Description: A SECRET_KEY do Flask está fixa no código e o `/health` a devolve publicamente, junto com `db_path` e `debug` fixos.
Impact: Quem lê o repositório ou chama `/health` obtém a chave usada para assinar sessões/cookies.
Recommendation: Módulo `config` lendo variáveis de ambiente (`SECRET_KEY`, com `.env.example`) e remover o segredo da resposta do `/health` (PB-01)

### F-04 [CRITICAL] Exposição de dados sensíveis (AP-05)
File: models.py:83, 99
File: controllers.py:12, 22, 62, 96, 109, 126, 134, 144, 165, 186, 220, 227, 235, 255, 262, 292
File: app.py:78
Evidence: `"senha": row["senha"],` / `return jsonify({"erro": str(e)}), 500`
Description: `GET /usuarios` e `GET /usuarios/<id>` serializam a senha de cada usuário; todos os handlers devolvem `str(e)` (mensagens internas de exceção/SQLite) no corpo do 500.
Impact: Vazamento em massa de senhas (em texto puro, ver F-05) e de detalhes internos que facilitam explorar a injeção de F-02.
Recommendation: Serializador de usuário sem `senha` (PB-10) e error handler central com mensagem genérica (PB-08)

### F-05 [CRITICAL] Armazenamento inseguro de senha (AP-06)
File: models.py:109-111, 126-129
File: database.py:75-83
Evidence: `"INSERT INTO usuarios (nome, email, senha, tipo) VALUES ('" + nome + "', '" + email + "', '" + senha + "', '" + tipo + "')"`
Description: Senhas são gravadas em texto puro (cadastro e seed) e o login compara a senha diretamente no `WHERE senha = '...'`.
Impact: Qualquer leitura do banco (F-01, F-02, F-04) expõe as senhas reais dos usuários.
Recommendation: Hash com `werkzeug.security.generate_password_hash`/`check_password_hash`, inclusive no seed, com migração das senhas legadas (PB-10)

### F-06 [CRITICAL] God File / responsabilidades misturadas (AP-03)
File: app.py:1-88
File: models.py:1-314
File: controllers.py:1-292
Evidence: `@app.route("/admin/query", methods=["POST"])` + `cursor.execute(query)` no mesmo arquivo da configuração e do bootstrap
Description: `app.py` mistura configuração, registro de rotas, handlers com SQL direto e bootstrap; `models.py` concentra CRUD de todas as entidades (produtos, usuários, pedidos, relatórios) mais regras de negócio (desconto, validação de estoque); `controllers.py` reúne todos os domínios em um único arquivo.
Impact: Qualquer mudança toca arquivos que concentram tudo; impossível testar camadas isoladamente.
Recommendation: Decompor em config / models por entidade / controllers por domínio / views (blueprints) / middlewares, com composition root (PB-03)

### F-07 [HIGH] Rota sensível sem autenticação/autorização (AP-24)
File: app.py:14-16, 18-19, 24-26, 28
Routes: GET /usuarios (app.py:18)
Routes: GET /usuarios/<int:id> (app.py:19)
Routes: GET /pedidos (app.py:24)
Routes: GET /pedidos/usuario/<int:usuario_id> (app.py:25)
Routes: PUT /pedidos/<int:pedido_id>/status (app.py:26)
Routes: GET /relatorios/vendas (app.py:28)
Routes: POST /produtos (app.py:14)
Routes: PUT /produtos/<int:id> (app.py:15)
Routes: DELETE /produtos/<int:id> (app.py:16)
Evidence: `app.add_url_rule("/usuarios", "listar_usuarios", controllers.listar_usuarios, methods=["GET"])`
Description: O projeto não tem nenhum mecanismo de autenticação. Qualquer cliente anônimo lista todos os usuários (com e-mail e senha) e consulta qualquer usuário por id, lista todos os pedidos ou os pedidos de qualquer usuário, muda o status de qualquer pedido, lê o relatório de faturamento e cria, altera ou apaga produtos do catálogo.
Impact: Vazamento de dados pessoais e financeiros e adulteração de pedidos e do catálogo sem rastreabilidade.
Recommendation: Guard por token (`ADMIN_TOKEN` + header `X-Admin-Token`, fechado por padrão) em todas as rotas listadas (PB-09)

### F-08 [HIGH] Regra de negócio e acesso a dados na camada errada (AP-07)
File: app.py:47-78
File: controllers.py:264-290
File: models.py:139-146, 235-273
Evidence: `if faturamento > 10000:` / `desconto = faturamento * 0.1` (dentro do model)
Description: Handlers de `app.py` e o `health_check` executam SQL diretamente; o model decide regras de negócio (faixas de desconto do relatório, validação de existência/estoque do pedido devolvendo dicionário `{"erro": ...}`), enquanto o controller só repassa.
Impact: Regras não testáveis isoladamente e espalhadas entre camadas; o model conhece mensagens de erro HTTP.
Recommendation: Controllers orquestram regras (desconto, validação de pedido) e models só acessam dados (PB-04)

### F-09 [HIGH] Estado global mutável / conexão singleton compartilhada (AP-08)
File: database.py:4-10
Evidence: `global db_connection` / `db_connection = sqlite3.connect(db_path, check_same_thread=False)`
Description: Uma única conexão SQLite global é compartilhada por todas as threads do servidor, com `check_same_thread=False` desativando a proteção do driver.
Impact: Requisições concorrentes compartilham a mesma transação (um commit de uma requisição confirma escritas parciais de outra) e podem corromper o estado do cursor.
Recommendation: Conexão por requisição (`flask.g` + `teardown_appcontext`) criada a partir da config (PB-05)

### F-10 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: database.py:5, 10
File: models.py:1
File: controllers.py:3
File: app.py:4
Evidence: `db_path = "loja.db"` / `from database import get_db`
Description: O caminho do banco é fixo no módulo e todas as camadas importam a conexão concreta global; não há como apontar para outro banco (ex.: testes) sem editar código.
Impact: Impossível testar com banco isolado ou trocar a configuração por ambiente.
Recommendation: `DATABASE_PATH` vindo da config, conexão obtida via app context e inicialização no composition root (PB-05)

### F-11 [HIGH] Falta de integridade transacional (AP-10)
File: models.py:133-169, 65-70
Evidence: `cursor.execute("INSERT INTO pedidos ...")` ... `cursor.execute("UPDATE produtos SET estoque = estoque - " ...)` ... `db.commit()`
Description: `criar_pedido` grava pedido, itens e baixa de estoque sem transação explícita nem rollback; uma exceção no meio (ex.: item sem `quantidade`) deixa escritas pendentes na conexão compartilhada, que o próximo `commit` de qualquer requisição confirma. A checagem de estoque e a baixa não são atômicas. `deletar_produto` apaga o produto deixando `itens_pedido` órfãos.
Impact: Pedidos sem itens, estoque inconsistente e overselling sob concorrência.
Recommendation: Transação única com rollback em erro e baixa de estoque condicional (`estoque >= ?`) (PB-11)

### F-12 [HIGH] Configuração insegura de execução (AP-11)
File: app.py:8, 9, 88
Evidence: `app.run(host="0.0.0.0", port=5000, debug=True)` / `CORS(app)`
Description: Debug fixo em `True` com bind em todas as interfaces (expõe o debugger interativo do Werkzeug na rede) e CORS liberado para qualquer origem; host/porta fixos.
Impact: Execução remota de código via debugger e chamadas cross-origin irrestritas.
Recommendation: `DEBUG`, `APP_HOST`, `PORT` e `CORS_ORIGINS` via variáveis de ambiente, com padrões seguros (PB-01)

### F-13 [MEDIUM] Queries N+1 (AP-12)
File: models.py:177-192, 209-224, 139-140, 154-155
Evidence: `for item in itens:` / `cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))`
Description: Para cada pedido é feita uma query de itens e, para cada item, outra query de produto; `criar_pedido` consulta cada produto duas vezes.
Impact: Número de queries cresce com pedidos × itens; listagens lentas.
Recommendation: Uma query com `JOIN` agrupada em memória e leitura única dos produtos do pedido (PB-06)

### F-14 [MEDIUM] Validação de entrada ausente ou inconsistente (AP-14)
File: controllers.py:43-46, 64-90, 169-170, 195-201, 239-240
File: app.py:61-62
Evidence: `if preco < 0:` / `email = dados.get("email", "")`
Description: Tipos não são checados (`preco: "abc"` gera TypeError → 500); `atualizar_produto` não valida tamanho do nome nem categoria, ao contrário de `criar_produto`; `login`, `atualizar_status_pedido` e `/admin/query` chamam `.get` em `None` sem corpo JSON (500); itens do pedido não são validados (`produto_id`/`quantidade` ausentes ou negativos).
Impact: Erros 500 para entrada inválida e dados inconsistentes (quantidade negativa aumenta o estoque).
Recommendation: Validadores únicos reutilizados em create/update, checando tipo e faixa (PB-07)

### F-15 [MEDIUM] Código duplicado (AP-13)
File: controllers.py:28-46, 72-90
File: models.py:12-21, 30-40, 80-86, 96-102, 177-201, 209-233, 304-313
Evidence: `if "nome" not in dados:` (repetido em criar e atualizar) / `"preco": row["preco"],` (serialização repetida)
Description: Validação de produto copiada entre criar e atualizar; serialização de produto/usuário montada campo a campo em várias funções; `get_pedidos_usuario` e `get_todos_pedidos` são cópias.
Impact: Correções precisam ser replicadas e divergem (como já ocorre na validação de update).
Recommendation: Serializadores e validadores compartilhados; uma única função de listagem de pedidos com filtro opcional (PB-07)

### F-16 [MEDIUM] Tratamento de erros descentralizado (AP-15)
File: controllers.py:10, 21, 60, 95, 108, 125, 133, 143, 164, 185, 218, 226, 234, 254, 261, 291
File: app.py:77
Evidence: `except Exception as e:` / `return jsonify({"erro": str(e)}), 500`
Description: Cada handler tem seu próprio `try/except Exception` genérico; não existe error handler global.
Impact: Comportamento de erro inconsistente e vazamento de detalhes (F-04).
Recommendation: Exceções de domínio + `errorhandler` central (PB-08)

### F-17 [MEDIUM] Efeitos colaterais acoplados ao fluxo (AP-18)
File: controllers.py:208-210, 247-250
Evidence: `print("ENVIANDO EMAIL: Pedido " + str(resultado["pedido_id"]) + ...)`
Description: Notificações de e-mail/SMS/push e de mudança de status são simuladas com `print` dentro dos controllers.
Impact: Impossível trocar/mockar o canal de notificação; regra de notificação misturada ao fluxo HTTP.
Recommendation: Serviço de notificação injetado, chamado pelo controller (PB-04)

### F-18 [LOW] `print` como mecanismo de log (AP-22)
File: controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 219
File: app.py:56, 83-86
Evidence: `print("Login bem-sucedido: " + email)`
Description: Eventos e erros são registrados com `print`, sem nível nem formato; e-mails de usuários são impressos.
Impact: Logs não filtráveis e dados pessoais em stdout.
Recommendation: `logging` configurado no composition root (PB-08)

### F-19 [LOW] Magic numbers / magic strings (AP-19)
File: models.py:257-262
File: controllers.py:47-52, 242
File: app.py:88
Evidence: `elif faturamento > 5000:` / `desconto = faturamento * 0.05`
Description: Faixas e percentuais de desconto, limites de nome (2/200), lista de categorias, lista de status e porta 5000 espalhados como literais.
Impact: Regras de negócio difíceis de localizar e alterar.
Recommendation: Constantes nomeadas em um módulo de domínio (PB-07)

### F-20 [LOW] Imports não usados (AP-21)
File: database.py:2
File: models.py:2
Evidence: `import os` / `import sqlite3`
Description: `os` em `database.py` e `sqlite3` em `models.py` são importados e nunca usados.
Impact: Ruído e dependências aparentes falsas.
Recommendation: Remover imports mortos (PB-07)

### F-21 [LOW] Nomenclatura ruim (AP-20)
File: controllers.py:14, 56, 64, 98, 136, 160
File: models.py:24, 54, 65, 89, 187-192, 219-224
Evidence: `id = models.criar_produto(nome, descricao, preco, estoque, categoria)` / `cursor3 = db.cursor()`
Description: Variáveis e parâmetros chamados `id` sombreiam o builtin; cursores numerados (`cursor2`, `cursor3`) não revelam intenção.
Impact: Legibilidade e risco de bug ao usar `id()`.
Recommendation: Renomear variáveis internas (`produto_id`, `itens_cursor`) sem mudar o contrato HTTP (PB-07)

## Deprecated APIs
| API | Location | Modern replacement |
|-----|----------|--------------------|
| None detected | — | Busca por `utcnow`, `utcfromtimestamp`, `.query.get`, `before_first_request`, `JSONEncoder`, `hashlib.md5/sha1` sem ocorrências; o projeto usa Flask 3.1.1 e `sqlite3` nativo sem APIs obsoletas. |

## Architecture Overview
- Current: `app.py` concentra configuração fixa, registro de rotas, handlers admin com SQL e bootstrap; `controllers.py` reúne todos os domínios com try/except por handler; `models.py` mistura SQL concatenado de todas as entidades com regras de negócio; `database.py` mantém uma conexão global única.
- Target:  `src/` com `config/`, `models/` por entidade (SQL parametrizado), `controllers/` por domínio, `views/` (blueprints finos com guard PB-09 nas rotas sensíveis), `middlewares/` (auth + error handler), `services/notification_service.py` e `create_app()` como composition root; `python app.py` continua sendo o comando.

================================
Total: 21 findings
================================
