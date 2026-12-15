# Guidelines de Arquitetura — MVC alvo (Fase 3)

Para APIs HTTP, o "V" do MVC é a **camada de apresentação HTTP**: definição de rotas + serialização da resposta (JSON). Não há templates HTML, mas a responsabilidade é a mesma: traduzir o resultado do controller para o formato que o cliente vê.

## 1. Camadas e responsabilidades

| Camada | Pode | Não pode |
|---|---|---|
| **Config** (`config/`) | Ler variáveis de ambiente (com defaults seguros para desenvolvimento), expor constantes de configuração | Conter lógica de negócio; conter segredos reais commitados |
| **Models** (`models/`) | Representar entidades e tabelas; executar queries **parametrizadas**; regras intrínsecas da entidade (`is_overdue`, `check_password`); transações de persistência | Conhecer `request`/`response`, status HTTP ou JSON de resposta |
| **Controllers** (`controllers/`) | Orquestrar o fluxo do caso de uso: validar entrada, chamar models/serviços, aplicar regras de negócio, decidir sucesso/erro (lançando erros de domínio) | Escrever SQL; montar respostas HTTP manualmente com `try/except` genérico; acessar variáveis globais |
| **Views / Routes** (`views/` ou `routes/`) | Mapear método+URL → controller; extrair parâmetros da requisição; serializar o resultado e definir status code | Conter regras de negócio, queries ou validações complexas |
| **Services** (`services/`, opcional) | Integrações externas e efeitos colaterais (e-mail, gateway de pagamento, hashing), recebidos por injeção | Acessar `request` |
| **Middlewares** (`middlewares/`) | Error handler central, autenticação/guards, logging de requisição | Regra de negócio |
| **Composition root** (`app.py`/`create_app`, `src/app.js`) | Criar config, conexão de banco, serviços, controllers; registrar rotas e middlewares | Definir rotas ou lógica inline |

### Regra de dependência
```
views/routes ──▶ controllers ──▶ models
                      │
                      └──▶ services
middlewares ◀── composition root ──▶ (cria e injeta tudo)
config  ◀── lido apenas pelo composition root (e passado adiante)
```
- Dependências apontam **para dentro**: models não importam controllers; controllers não importam views.
- Dependências são **injetadas** (parâmetros de construtor/factory) — não instanciadas dentro das classes.
- Nenhuma variável global mutável. Estado compartilhado (conexão, cache) é criado no composition root e injetado.

## 2. Estrutura-alvo por stack

Preserve o comando de execução original. Nomes de arquivos seguem a convenção da linguagem (snake_case em Python, camelCase em JS).

### Python / Flask
```
<projeto>/
├── app.py                      # entry point: from src.app import create_app; app.run(...) com config
├── requirements.txt
├── .env.example
└── src/
    ├── __init__.py
    ├── app.py                  # composition root: create_app(config) → Flask app
    ├── config/
    │   └── settings.py         # lê os.environ; DEBUG, SECRET_KEY, DATABASE_*, PORT, CORS_ORIGINS
    ├── database.py             # conexão/sessão + schema + seed (sem estado global mutável exposto)
    ├── models/
    │   └── <entidade>_model.py
    ├── controllers/
    │   └── <entidade>_controller.py
    ├── views/                  # (ou routes/, se o projeto já usa esse nome)
    │   └── <entidade>_routes.py   # Blueprints + serialização
    ├── services/               # opcional
    └── middlewares/
        └── error_handler.py
```
- Use o padrão **application factory** (`create_app`). Scripts auxiliares existentes (ex.: `seed.py`) devem continuar funcionando — ajuste seus imports.
- Projetos com Flask-SQLAlchemy mantêm o `db = SQLAlchemy()` em `src/database.py` e `db.init_app(app)` no factory.

### Node.js / Express
```
<projeto>/
├── package.json                # "start" continua apontando para o entry point
├── .env.example
└── src/
    ├── app.js                  # composition root + app.listen (entry point)
    ├── config/
    │   └── index.js            # process.env com defaults de desenvolvimento
    ├── database/
    │   └── connection.js       # abre a conexão, cria schema/seed, expõe helpers promisificados
    ├── models/
    │   └── <entidade>Model.js
    ├── controllers/
    │   └── <entidade>Controller.js
    ├── routes/                 # camada View/Routes (express.Router)
    │   └── <entidade>Routes.js
    ├── services/               # opcional: paymentGateway, passwordHasher...
    └── middlewares/
        ├── asyncHandler.js
        └── errorHandler.js
```
- Converta callbacks em `async/await` (`util.promisify` ou wrapper) dentro de `database/`.
- Se não houver loader de `.env` nas dependências, leia `process.env` diretamente (não adicione dependências sem necessidade).

### Outras stacks
Aplique as mesmas camadas com a convenção idiomática (ex.: Spring: `controller/`, `service/`, `repository/`, `config/`; FastAPI: `routers/`, `services/`, `models/`, `core/config.py`).

## 3. Projetos parcialmente organizados

Quando o projeto já tem pastas como `models/`, `routes/`, `services/`, `utils/`:
1. **Mantenha** o que está correto (ex.: models ORM bem definidos) e o nome das pastas existentes quando já cumprem o papel (`routes/` = camada View).
2. **Introduza** o que falta: `config/`, `controllers/`, `middlewares/error_handler`, composition root.
3. **Mova** regras de negócio e queries das rotas para controllers/models; as rotas ficam com poucas linhas por handler.
4. **Elimine duplicação** concentrando validações e serialização em um único lugar; reaproveite helpers existentes ou remova os não usados.
5. **Conecte ou remova** serviços órfãos (código que nunca é chamado não deve permanecer com credenciais hardcoded).
6. Se mover os pacotes para `src/` exigir mudar muitos imports, é aceitável manter as pastas na raiz — o importante é a separação de responsabilidades, config externa e error handler central.

## 4. Error handling centralizado

- Defina erros de domínio (`NotFoundError`, `ValidationError`, `ConflictError`, `UnauthorizedError`, `ForbiddenError`) com `status_code` e mensagem.
- Controllers **lançam** esses erros; o middleware/handler global converte para JSON **no mesmo formato que a API já usava** (ex.: `{"erro": "...", "sucesso": false}` ou `{"error": "..."}`).
- Erros inesperados → 500 com mensagem genérica; o detalhe vai para o log, nunca para o cliente.
- Respostas de erro devem manter os status codes originais (400/401/403/404/409/500).

### 4.1 Autenticação das rotas sensíveis

- Toda rota listada em `Routes:` nos findings AP-04/AP-24 recebe o guard do PB-09 **na própria definição da rota** (decorator no Flask, middleware no array da rota no Express). Não use um `before_request`/`app.use` global com lista de caminhos: fica longe da rota e quebra em silêncio quando uma rota muda.
- O guard compara o header `X-Admin-Token` com `ADMIN_TOKEN` (variável de ambiente) em tempo constante.
- Fechado por padrão: `ADMIN_TOKEN` ausente → 403; header ausente ou errado → 401. As respostas usam o formato de erro da API (seção 4).
- Se o projeto já tem autenticação funcional (sessão, JWT validado), use-a com checagem de papel em vez do token administrativo.
- `ADMIN_TOKEN` vai para o módulo de config, o `.env.example` e o README do projeto, com o header a enviar.

## 5. Configuração

- Todo segredo e todo valor dependente de ambiente vem de variável de ambiente: `SECRET_KEY`, credenciais, chaves de gateway, `DEBUG`, `PORT`, `DATABASE_URL/PATH`, `CORS_ORIGINS`.
- Defaults: seguros (`DEBUG=False`) e funcionais para desenvolvimento local (porta e banco originais), de modo que `python app.py`/`npm start` continue subindo sem `.env`.
- Segredos sem valor definido: gerar um valor aleatório em runtime para desenvolvimento (ex.: `secrets.token_hex(32)`) e registrar um aviso — nunca um literal fixo no código.
- Crie `.env.example` documentando cada variável (sem valores reais).

## 6. Critérios de pronto (checklist da Fase 3)

- [ ] Estrutura de diretórios segue o MVC acima
- [ ] Configuração extraída para módulo de config (sem segredos hardcoded)
- [ ] Models abstraem os dados (sem SQL fora de models)
- [ ] Views/Routes apenas roteiam e serializam
- [ ] Controllers concentram o fluxo da aplicação
- [ ] Error handling centralizado
- [ ] Guard aplicado em toda rota listada nos findings AP-04/AP-24 (401 sem token, 403 sem `ADMIN_TOKEN` configurado)
- [ ] Entry point claro (composition root)
- [ ] Aplicação inicia sem erros com o comando original
- [ ] Endpoints originais respondem como na linha de base
