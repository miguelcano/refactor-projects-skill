================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python (versão não declarada) + Flask 3.1.1 (SQLite via sqlite3 nativo, SQL manual)
Files:   4 analyzed | ~780 lines of code
Profile: Monolito desestruturado
Date:    2026-12-09

## Summary
CRITICAL: 6 | HIGH: 6 | MEDIUM: 5 | LOW: 4

## Findings

### F-01 [CRITICAL] SQL Injection (AP-02)
File: models.py:28, 47-50, 57-61, 68, 92, 109-111, 126-129, 140, 148-151, 155, 157-161, 163-166, 174, 188, 192, 220, 224, 279-281, 289-299
Evidence: `"SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"`
Description: Todas as queries de models.py são montadas por concatenação de strings. Entradas de texto vindas da requisição chegam cruas ao SQL: email/senha do login (109-111), nome/descricao/categoria de produto (47-50, 57-61), nome/email/senha de usuário (126-129) e os filtros `q`/`categoria` da busca (291, 293).
Impact: Um payload `' OR '1'='1' --` no email do `POST /login` autentica sem senha (como o primeiro usuário, o admin). Pela busca ou pelo cadastro dá para ler/alterar qualquer tabela. Um apóstrofo legítimo num nome ("Monitor 27''") já quebra o INSERT.
Recommendation: Usar queries parametrizadas (`?`) em todos os acessos, inclusive no `WHERE 1=1` dinâmico da busca, montando a lista de parâmetros junto com os fragmentos (PB-02).

### F-02 [CRITICAL] Execução arbitrária / endpoint destrutivo exposto (AP-04)
File: app.py:47-57, 59-78
Evidence: `query = dados.get("sql", "")` ... `cursor.execute(query)`
Description: `POST /admin/query` executa qualquer SQL enviado no corpo e faz `commit` se não for SELECT. `POST /admin/reset-db` apaga as quatro tabelas. Nenhum dos dois tem autenticação, e os dois ficam expostos em `0.0.0.0`.
Impact: Qualquer cliente da rede lê a tabela `usuarios` com as senhas, altera preços e pedidos, roda `DROP TABLE` ou apaga toda a base com uma requisição.
Recommendation: Remover `/admin/query`, ou bloqueá-lo (mudança intencional de contrato). Proteger `/admin/reset-db` com um guard de admin/token configurado por variável de ambiente e desligado por padrão, e mover o SQL para o model (PB-09).

### F-03 [CRITICAL] Exposição de dados sensíveis — senha devolvida na API (AP-05)
File: models.py:83, 99
Evidence: `"senha": row["senha"],`
Description: `get_todos_usuarios` e `get_usuario_por_id` serializam a coluna `senha`, devolvida em texto puro por `GET /usuarios` e `GET /usuarios/<id>` (controllers.py:132, 140).
Impact: Qualquer cliente obtém a senha em claro de todos os usuários, inclusive a do admin (`admin123`).
Recommendation: Remover `senha` da serialização pública com um serializer único de usuário sem campos sensíveis (mudança intencional de contrato) (PB-10).

### F-04 [CRITICAL] Credenciais / segredos hardcoded e expostos (AP-01)
File: app.py:7
File: controllers.py:285-289
File: database.py:76
Evidence: `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"` / `"secret_key": "minha-chave-super-secreta-123"`
Description: A `SECRET_KEY` do Flask está fixa no código e é devolvida em texto puro por `GET /health`, junto com `db_path` e `debug: True`. O seed cria um admin com a credencial fixa `admin@loja.com` / `admin123`.
Impact: A chave de assinatura de sessão fica pública no repositório e na API, então dá para forjar cookies e sessões. A credencial padrão do admin é conhecida por qualquer pessoa.
Recommendation: Criar um módulo `config` que lê `SECRET_KEY`, `DB_PATH` e `DEBUG` de variáveis de ambiente (com `.env.example`). Tirar `secret_key` da resposta do `/health` (mudança intencional). Ler as credenciais do seed do ambiente ou gerá-las (PB-01).

### F-05 [CRITICAL] Armazenamento inseguro de senha (AP-06)
File: models.py:109-111, 126-129
File: database.py:75-83
Evidence: `"INSERT INTO usuarios (nome, email, senha, tipo) VALUES ('" + nome + "', '" + email + "', '" + senha + "', '" + tipo + "')"`
Description: As senhas são gravadas em texto puro no cadastro e no seed, e o login compara a senha direto no SQL (`AND senha = '...'`).
Impact: Qualquer vazamento do `loja.db`, ou o `/admin/query` (F-02), expõe todas as senhas reutilizáveis dos clientes.
Recommendation: Gravar hash com salt (`werkzeug.security.generate_password_hash`). No login, buscar o usuário por email e validar com `check_password_hash`. O seed também passa a gravar hash (PB-10).

### F-06 [CRITICAL] God File / ausência de separação de responsabilidades (AP-03)
File: models.py:1-314
File: app.py:1-88
Evidence: `def criar_pedido(usuario_id, itens):` / `def relatorio_vendas():` / `def login_usuario(email, senha):` (mesmo arquivo)
Description: models.py (314 linhas) concentra o acesso a dados, a serialização e as regras de negócio de quatro domínios: produtos, usuários, pedidos e relatórios. Ali ficam, por exemplo, a validação de estoque, o cálculo de total e as faixas de desconto. app.py junta configuração, registro de rotas, handlers com SQL direto (`/admin/*`) e bootstrap do servidor.
Impact: Nenhuma camada pode ser testada ou trocada isoladamente, e qualquer mudança num domínio mexe no arquivo de todos.
Recommendation: Decompor em models por entidade (`models/produto.py`, `usuario.py`, `pedido.py`), controllers por domínio, views/rotas finas por blueprint, `config.py` e um `create_app()` como composition root (PB-03).

### F-07 [HIGH] Configuração insegura de execução e endpoints sem proteção (AP-11)
File: app.py:8, 9, 47, 59, 88
File: controllers.py:286, 288
Evidence: `app.run(host="0.0.0.0", port=5000, debug=True)`
Description: O debug está ligado de forma fixa (`DEBUG = True` e `debug=True`) com bind em `0.0.0.0`, e o `/health` se declara `"ambiente": "producao"`. `CORS(app)` libera todas as origens sem configuração. As rotas administrativas e financeiras (`/admin/*`, `/relatorios/vendas`, `GET /pedidos`, `GET /usuarios`) não têm autenticação.
Impact: O debugger do Werkzeug exposto na rede permite execução remota de código. Qualquer origem web pode chamar a API pelo navegador da vítima, e dados financeiros e de clientes ficam públicos.
Recommendation: Ler DEBUG/HOST/PORT/CORS_ORIGINS do `config` (debug desligado por padrão) e aplicar um guard nas rotas `/admin/*` (PB-01, PB-09).

### F-08 [HIGH] Falta de integridade transacional / registros órfãos (AP-10)
File: models.py:133-169, 65-70
File: controllers.py:245-250
Evidence: `if produto["estoque"] < item["quantidade"]:` ... `"UPDATE produtos SET estoque = estoque - " + str(item["quantidade"])`
Description: `criar_pedido` faz vários INSERT/UPDATE (pedido, itens e baixa de estoque) sem transação explícita nem `rollback`. Se uma exceção ocorrer no meio, os comandos pendentes continuam na conexão global compartilhada e serão confirmados pelo próximo `commit` de outra requisição. A checagem de estoque (144) é separada da baixa (163-166), sem condição atômica, então requisições concorrentes podem deixar o estoque negativo. `deletar_produto` apaga o produto sem tratar `itens_pedido`, deixando itens órfãos que passam a aparecer como "Desconhecido" (models.py:196). Cancelar um pedido não devolve o estoque: só imprime "Devolver estoque" (controllers.py:249-250).
Impact: Pedidos sem itens ou estoque baixado sem pedido, estoque inconsistente e histórico de pedidos corrompido.
Recommendation: Envolver o fluxo do pedido em uma transação (`with conn:`/commit-rollback), fazer a baixa com `UPDATE ... WHERE estoque >= ?` checando `rowcount`, tratar os dependentes na exclusão e centralizar a devolução de estoque no cancelamento, se for adotada como regra (PB-11).

### F-09 [HIGH] Exposição de detalhes internos em mensagens de erro (AP-05)
File: controllers.py:12, 22, 62, 96, 109, 126, 134, 144, 165, 186, 220, 227, 235, 255, 262, 292
File: app.py:78
Evidence: `return jsonify({"erro": str(e)}), 500`
Description: Todo handler devolve `str(e)` ao cliente em erros 500, incluindo mensagens do SQLite (`near "x": syntax error`, nomes de tabelas e colunas) e `KeyError`/`TypeError` internos.
Impact: Facilita a exploração do SQL injection (F-01), porque o erro revela a estrutura da query e do schema, e vaza detalhes de implementação.
Recommendation: Usar um error handler central que registra a exceção no log e devolve uma mensagem genérica, mantendo a chave `erro` e o status 500 (PB-10, PB-08).

### F-10 [HIGH] Regra de negócio fora da camada correta (Fat Controller / regra no model de dados) (AP-07)
File: models.py:139-146, 256-262
File: controllers.py:24-62, 237-252, 264-290
Evidence: `if faturamento > 10000:` / `desconto = faturamento * 0.1`
Description: As regras de pedido (validação de estoque, cálculo do total) e as faixas de desconto do relatório estão na camada de acesso a dados. Os handlers HTTP fazem validação de domínio inline: `criar_produto` tem 39 linhas e define a lista de categorias válidas. `atualizar_status_pedido` decide notificações. `health_check` executa SQL direto no controller (266-274).
Impact: Regras sem um ponto único de verdade, impossíveis de testar sem HTTP e banco, e duplicadas entre fluxos (ver F-16).
Recommendation: Mover as regras (total, estoque, desconto, transições de status) para controllers/serviços de domínio. Os models ficam só com a persistência, e as rotas só com o mapeamento HTTP (PB-04).

### F-11 [HIGH] Estado global mutável / conexão singleton global (AP-08)
File: database.py:4-5, 7-10
Evidence: `global db_connection` / `db_connection = sqlite3.connect(db_path, check_same_thread=False)`
Description: Uma única conexão SQLite global de módulo é compartilhada por todas as threads do servidor (`check_same_thread=False`), sem lock e sem escopo por requisição.
Impact: Há condições de corrida entre requisições concorrentes (cursores e transações misturados, ver F-08), e o estado vaza entre testes.
Recommendation: Usar uma conexão por requisição (`flask.g` + `teardown_appcontext`) ou uma factory de conexão criada no `create_app()` (PB-05).

### F-12 [HIGH] Acoplamento forte sem injeção de dependência (AP-09)
File: models.py:1, 5, 25, 44, 55, 66, 73, 90, 106, 123, 134, 172, 204, 236, 276, 286
File: controllers.py:3, 266
File: app.py:4, 49, 66
File: database.py:7-86
Evidence: `from database import get_db` ... `db = get_db()`
Description: Todas as funções buscam a conexão concreta global chamando `get_db()`. Esse mesmo `get_db()` cria o schema e faz o seed como efeito colateral da primeira chamada (database.py:14-84), com caminho de banco fixo.
Impact: Não dá para trocar o banco num teste nem inicializar o schema de forma controlada, e o primeiro acesso a qualquer rota altera o banco.
Recommendation: Separar a inicialização do schema e o seed (`init_db`) do acesso à conexão. Receber a conexão ou o repositório por parâmetro, ou obtê-la de `flask.g`, configurado no composition root (PB-05).

### F-13 [MEDIUM] Validação de entrada ausente ou inconsistente (AP-14)
File: controllers.py:43-46, 81-90, 118-121, 169-171, 195-201, 239-240
File: models.py:139-146
File: app.py:61-62
Evidence: `dados = request.get_json()` / `email = dados.get("email", "")`
Description: Os campos não têm checagem de tipo: `preco` como string faz `preco < 0` lançar TypeError, que vira 500. O update de produto não valida tamanho do nome nem categoria, ao contrário do create. Com corpo ausente, `login`, `atualizar_status_pedido` e `/admin/query` chamam `.get` em `None` e retornam 500. `preco_min`/`preco_max` inválidos retornam 500. Os itens do pedido não são validados: `produto_id` ausente gera KeyError, e uma `quantidade` negativa ou zero passa na checagem de estoque, gera total negativo e aumenta o estoque. O email não é verificado quanto a duplicidade.
Impact: Erros 500 para entrada inválida do cliente e corrupção de dados: estoque inflado e pedidos com valor negativo.
Recommendation: Criar validadores reutilizáveis por entidade (tipos, faixas, quantidade > 0, categoria) aplicados igualmente em create e update, com retorno 400 no formato atual (PB-07).

### F-14 [MEDIUM] Queries N+1 (AP-12)
File: models.py:177-199, 209-231, 139-141, 154-156
Evidence: `for item in itens:` / `cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))`
Description: Para cada pedido, `get_pedidos_usuario` e `get_todos_pedidos` fazem uma query de itens e, para cada item, outra query do nome do produto. `criar_pedido` consulta o mesmo produto duas vezes por item.
Impact: O número de queries cresce em 1 + P + I, e a listagem de pedidos degrada linearmente com o volume.
Recommendation: Buscar itens e nomes com um único `JOIN` (`itens_pedido JOIN produtos`) filtrado pelos ids dos pedidos e agrupar em memória. No pedido, carregar os produtos uma vez com `WHERE id IN (...)` (PB-06).

### F-15 [MEDIUM] Tratamento de erros descentralizado (AP-15)
File: controllers.py:10, 21, 60, 95, 108, 125, 133, 143, 164, 185, 218, 226, 234, 254, 261, 291
File: app.py:77
Evidence: `except Exception as e:` / `return jsonify({"erro": str(e)}), 500`
Description: Há 17 blocos `try/except Exception` copiados em cada handler e nenhum error handler global. Os formatos de erro variam: `{"erro"}`, `{"erro", "sucesso": False}` e `{"status": "erro", "detalhes"}` no health.
Impact: Repetição, respostas inconsistentes e ponto fácil de esquecer o tratamento ou vazar detalhes (F-09).
Recommendation: Usar um `@app.errorhandler` central e exceções de domínio (ex.: `NotFoundError`, `ValidationError`) mapeadas para 400/404/500, preservando as chaves atuais de cada resposta (PB-08).

### F-16 [MEDIUM] Código duplicado (AP-13)
File: controllers.py:28-46, 72-90
File: models.py:12-21, 31-40, 304-313, 79-86, 95-102, 177-199, 209-231
Evidence: `if "nome" not in dados:` / `return jsonify({"erro": "Nome é obrigatório"}), 400` (repetido em criar e atualizar)
Description: A validação de produto está copiada entre `criar_produto` e `atualizar_produto`, e as cópias já divergem. O dict de produto é montado campo a campo em 3 lugares, o de usuário em 2, e o carregamento de pedidos com itens é idêntico em `get_pedidos_usuario` e `get_todos_pedidos`.
Impact: As correções precisam ser replicadas, e as cópias divergem (ver F-13).
Recommendation: Extrair um validador de produto, serializers `produto_to_dict`/`usuario_to_dict` e um helper único de carregamento de pedidos com itens (PB-07).

### F-17 [MEDIUM] Efeitos colaterais acoplados ao fluxo (notificações inline) (AP-18)
File: controllers.py:208-210, 247-250
Evidence: `print("ENVIANDO EMAIL: Pedido " + str(resultado["pedido_id"]) + " criado para usuario " + str(usuario_id))`
Description: O envio de e-mail, SMS e push e as notificações de mudança de status são simulados com `print` dentro dos handlers.
Impact: Não dá para trocar a implementação por um envio real, testar sem efeitos colaterais nem desligar as notificações, e uma falha de notificação derrubaria a requisição.
Recommendation: Extrair um `NotificationService` injetado no controller de pedidos, com uma implementação de log por padrão (PB-04).

### F-18 [LOW] `print` como mecanismo de log (AP-22)
File: app.py:56, 83-86
File: controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 219
Evidence: `print("Login falhou: " + email)`
Description: Eventos, erros e o banner de boot usam `print`, sem nível, timestamp ou destino configurável. O login registra emails (PII) a cada tentativa.
Impact: Não dá para filtrar ou desligar logs em produção, e dados pessoais vão para o stdout.
Recommendation: Usar o módulo `logging` configurado no composition root, com níveis apropriados e sem PII (PB-08).

### F-19 [LOW] Magic numbers / magic strings (AP-19)
File: models.py:257-262
File: controllers.py:47-52, 242, 285
File: app.py:36, 88
Evidence: `elif faturamento > 5000:` / `desconto = faturamento * 0.05`
Description: As faixas de desconto (1000/5000/10000 → 2%/5%/10%), os limites de nome (2/200), as listas de categorias e status, a versão "1.0.0" (duplicada em app.py e controllers.py) e a porta 5000 aparecem como literais no meio do código.
Impact: Regra de negócio implícita, com alterações em vários pontos e risco de divergência.
Recommendation: Definir constantes nomeadas no domínio (`FAIXAS_DESCONTO`, `CATEGORIAS_VALIDAS`, `STATUS_PEDIDO`, `NOME_MIN/MAX`) e mover versão e porta para o config (PB-07).

### F-20 [LOW] Imports não usados / código morto (AP-21)
File: database.py:2
File: models.py:2
File: controllers.py:268
Evidence: `import os` / `import sqlite3`
Description: `os` não é usado em database.py e `sqlite3` não é usado em models.py. `SELECT 1` no health é executado e descartado.
Impact: Ruído e dependências aparentes que não existem.
Recommendation: Remover imports e statements sem efeito (PB-07).

### F-21 [LOW] Nomenclatura ruim (AP-20)
File: controllers.py:14, 56, 64, 98, 136, 160
File: models.py:24, 187, 191, 219, 223
Evidence: `id = models.criar_produto(nome, descricao, preco, estoque, categoria)` / `cursor3 = db.cursor()`
Description: A variável `id` sombreia o builtin do Python em vários handlers e models, e `cursor2`/`cursor3` não revelam intenção.
Impact: Prejudica a leitura e cria risco de bugs sutis ao usar `id()`.
Recommendation: Renomear variáveis internas (`produto_id`, `itens_cursor`) sem alterar os nomes das rotas nem as chaves do JSON (PB-07).

## Deprecated APIs
| API | Location | Modern replacement |
|-----|----------|--------------------|
| None detected | — | — |

Justificativa: o projeto usa Flask 3.1.1 com `sqlite3` nativo. Não há uso de `before_first_request`, `JSONEncoder`/`app.json_encoder`, `datetime.utcnow()`/`utcfromtimestamp()`, `Model.query.get` (sem SQLAlchemy) nem `hashlib.md5/sha1` (grep de AP-16 sem ocorrências). O problema criptográfico é a ausência de hash, reportada em F-05.

## Architecture Overview
- Current: Pseudo-MVC plano em 4 arquivos. app.py junta config hardcoded, registro de rotas, handlers administrativos com SQL direto e boot. controllers.py tem handlers HTTP com validação, notificações e SQL do health. models.py é um arquivo único com SQL concatenado, serialização e regras de negócio de todos os domínios. database.py mantém a conexão global e cria schema e seed como efeito colateral. Não há error handler central nem autenticação.
- Target:  Pacote com `config.py` (env), `database.py` (conexão por request + `init_db`/seed), `models/` por entidade (SQL parametrizado, transações, sem N+1), `controllers/` por domínio (regras, validação, `NotificationService`), `views/` com blueprints finos, `middlewares/` (error handler + guard admin) e `app.py` como composition root (`create_app()`), mantendo `python app.py`.

================================
Total: 21 findings
================================
