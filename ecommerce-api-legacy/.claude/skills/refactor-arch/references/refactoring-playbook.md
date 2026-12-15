# Playbook de Refatoração (Fase 3)

Cada padrão (PB-xx) resolve um ou mais anti-patterns do catálogo (AP-xx). Os exemplos estão em Python e JavaScript; traduza para a stack detectada mantendo a mesma ideia.

| Padrão | Resolve |
|---|---|
| PB-01 Externalizar configuração | AP-01, AP-11 |
| PB-02 Queries parametrizadas | AP-02 |
| PB-03 Decompor God Class em camadas MVC | AP-03 |
| PB-04 Extrair regra de negócio para controller/serviço | AP-07, AP-18 |
| PB-05 Injeção de dependência + composition root | AP-08, AP-09 |
| PB-06 Eliminar N+1 | AP-12 |
| PB-07 Validação e serialização únicas, constantes nomeadas | AP-13, AP-14, AP-19, AP-20, AP-21, AP-23 |
| PB-08 Error handler centralizado + logger | AP-15, AP-22 |
| PB-09 Guard de autenticação em rotas sensíveis e neutralização de endpoints perigosos | AP-04, AP-24 |
| PB-10 Hash de senha seguro e respostas sem dados sensíveis | AP-05, AP-06 |
| PB-11 Transações e integridade referencial | AP-10 |
| PB-12 Modernizar APIs deprecated e callbacks | AP-16, AP-17 |

---

## PB-01 — Externalizar configuração

**Antes**
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
app.config["DEBUG"] = True
app.run(host="0.0.0.0", port=5000, debug=True)
```
```js
const config = { dbPass: "senha_super_secreta_prod_123", paymentGatewayKey: "pk_live_123", port: 3000 };
```

**Depois**
```python
# src/config/settings.py
import os, secrets, logging

def _bool(name, default="false"):
    return os.environ.get(name, default).lower() in ("1", "true", "yes")

class Settings:
    DEBUG = _bool("FLASK_DEBUG")
    HOST = os.environ.get("HOST", "127.0.0.1")
    PORT = int(os.environ.get("PORT", "5000"))
    DATABASE_PATH = os.environ.get("DATABASE_PATH", "loja.db")
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "*").split(",")
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    if "SECRET_KEY" not in os.environ:
        logging.getLogger(__name__).warning("SECRET_KEY não definida; usando chave efêmera de desenvolvimento")
```
```js
// src/config/index.js
const crypto = require('crypto');
module.exports = Object.freeze({
  port: Number(process.env.PORT || 3000),
  paymentGatewayKey: process.env.PAYMENT_GATEWAY_KEY || '',
  dbUser: process.env.DB_USER || '',
  dbPass: process.env.DB_PASS || '',
});
```
Crie `.env.example` listando as variáveis. Nunca devolva configuração em respostas (`/health` não expõe `secret_key`, `debug`, `db_path`).

---

## PB-02 — Queries parametrizadas

**Antes**
```python
cursor.execute("SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'")
query += " AND (nome LIKE '%" + termo + "%')"
```
**Depois**
```python
cursor.execute("SELECT * FROM usuarios WHERE email = ?", (email,))

clauses, params = ["1=1"], []
if termo:
    clauses.append("(nome LIKE ? OR descricao LIKE ?)")
    params += [f"%{termo}%", f"%{termo}%"]
if categoria:
    clauses.append("categoria = ?")
    params.append(categoria)
cursor.execute(f"SELECT * FROM produtos WHERE {' AND '.join(clauses)}", params)  # só fragmentos fixos são interpolados
```
```js
// Antes: db.get(`SELECT * FROM users WHERE email = '${email}'`)
const user = await db.get('SELECT id FROM users WHERE email = ?', [email]);
```

---

## PB-03 — Decompor God Class / God File em camadas MVC

**Antes** (`AppManager.js` faz tudo)
```js
class AppManager {
  constructor() { this.db = new sqlite3.Database(':memory:'); }
  initDb() { /* CREATE TABLE + seeds */ }
  setupRoutes(app) {
    app.post('/api/checkout', (req, res) => { /* validação + SQL + pagamento + log */ });
    app.get('/api/admin/financial-report', (req, res) => { /* SQL em loops */ });
  }
}
```
**Depois** (uma responsabilidade por módulo)
```js
// src/models/courseModel.js
module.exports = (db) => ({
  findActiveById: (id) => db.get('SELECT * FROM courses WHERE id = ? AND active = 1', [id]),
});

// src/controllers/checkoutController.js
module.exports = ({ courseModel, userModel, enrollmentModel, paymentGateway }) => ({
  async checkout(input) { /* fluxo do caso de uso; lança NotFoundError/ValidationError */ },
});

// src/routes/checkoutRoutes.js  (camada View/Routes)
module.exports = (controller) => {
  const router = require('express').Router();
  router.post('/api/checkout', asyncHandler(async (req, res) => {
    const result = await controller.checkout(req.body);
    res.status(200).json({ msg: 'Sucesso', enrollment_id: result.enrollmentId });
  }));
  return router;
};
```
Para Python, divida `models.py` (CRUD de todas as entidades) em `models/produto_model.py`, `models/usuario_model.py`, `models/pedido_model.py`, e `controllers.py` em um controller por domínio.

---

## PB-04 — Extrair regra de negócio da rota para controller/serviço

**Antes** (regra + notificação dentro do handler)
```python
def criar_pedido():
    dados = request.get_json()
    resultado = models.criar_pedido(dados["usuario_id"], dados["itens"])
    print("ENVIANDO EMAIL: Pedido " + str(resultado["pedido_id"]))
    print("ENVIANDO SMS: Seu pedido foi recebido!")
    return jsonify({"dados": resultado, "sucesso": True}), 201
```
**Depois**
```python
# src/controllers/pedido_controller.py
class PedidoController:
    def __init__(self, pedido_model, produto_model, notifier):
        self.pedidos, self.produtos, self.notifier = pedido_model, produto_model, notifier

    def criar(self, dados):
        usuario_id, itens = validar_pedido(dados)          # lança ValidationError
        resultado = self.pedidos.criar(usuario_id, itens)   # transação no model
        self.notifier.pedido_criado(resultado["pedido_id"], usuario_id)
        return resultado

# src/views/pedido_routes.py
@bp.post("/pedidos")
def criar_pedido():
    resultado = controller.criar(request.get_json(silent=True))
    return jsonify({"dados": resultado, "sucesso": True, "mensagem": "Pedido criado com sucesso"}), 201
```
Notificações, e-mails e gateways viram serviços (`services/notification_service.py`) injetados no controller.

---

## PB-05 — Injeção de dependência e composition root (sem estado global)

**Antes**
```python
db_connection = None
def get_db():
    global db_connection
    if db_connection is None:
        db_connection = sqlite3.connect("loja.db", check_same_thread=False)
    return db_connection
```
```js
let globalCache = {};
function logAndCache(key, data) { globalCache[key] = data; }
```
**Depois**
```python
# src/database.py — conexão por requisição, guardada em flask.g
import sqlite3
from flask import g, current_app

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db

def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()

# src/app.py — composition root
def create_app(settings=Settings):
    app = Flask(__name__)
    app.config.from_object(settings)
    app.teardown_appcontext(close_db)
    produto_controller = ProdutoController(ProdutoModel(get_db))
    app.register_blueprint(create_produto_routes(produto_controller))
    register_error_handlers(app)
    return app
```
```js
// src/services/cacheService.js — estado encapsulado e injetado
class CacheService { constructor() { this.store = new Map(); } set(k, v) { this.store.set(k, v); } }
// src/app.js
const cache = new CacheService();
const checkoutController = createCheckoutController({ ...models, cache, paymentGateway });
```

---

## PB-06 — Eliminar queries N+1

**Antes**
```python
for row in pedidos:
    cursor.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(row["id"]))
    for item in cursor.fetchall():
        cursor.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))
```
**Depois** (uma query com JOIN e agrupamento em memória)
```python
rows = db.execute("""
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.produto_id, i.quantidade, i.preco_unitario, pr.nome AS produto_nome
    FROM pedidos p
    LEFT JOIN itens_pedido i ON i.pedido_id = p.id
    LEFT JOIN produtos pr ON pr.id = i.produto_id
    WHERE (? IS NULL OR p.usuario_id = ?)
    ORDER BY p.id""", (usuario_id, usuario_id)).fetchall()
```
SQLAlchemy:
```python
# Antes: for t in tasks: User.query.get(t.user_id)
tasks = db.session.execute(
    db.select(Task).options(joinedload(Task.user), joinedload(Task.category))
).scalars().all()
# Contagens por grupo em uma query
counts = dict(db.session.execute(
    db.select(Task.status, db.func.count()).group_by(Task.status)).all())
```
JavaScript (relatório):
```js
const rows = await db.all(`
  SELECT c.id AS course_id, c.title, u.name AS student, p.amount, p.status
  FROM courses c
  LEFT JOIN enrollments e ON e.course_id = c.id
  LEFT JOIN users u ON u.id = e.user_id
  LEFT JOIN payments p ON p.enrollment_id = e.id
  ORDER BY c.id, e.id`);
```

---

## PB-07 — Validação/serialização em um único lugar, constantes nomeadas, nomes claros

**Antes** (duplicado em criar e atualizar, magic numbers, nomes curtos)
```python
if "nome" not in dados: return jsonify({"erro": "Nome é obrigatório"}), 400
if preco < 0: return jsonify({"erro": "Preço não pode ser negativo"}), 400
categorias_validas = ["informatica", "moveis", ...]
if faturamento > 10000: desconto = faturamento * 0.1
```
```js
let u = req.body.usr; let e = req.body.eml; let cc = req.body.card;
```
**Depois**
```python
# src/models/produto_model.py (ou src/validators.py)
CATEGORIAS_VALIDAS = ("informatica", "moveis", "vestuario", "geral", "eletronicos", "livros")
NOME_MIN, NOME_MAX = 2, 200

def validar_produto(dados):
    if not isinstance(dados, dict):
        raise ValidationError("Dados inválidos")
    for campo, msg in (("nome", "Nome é obrigatório"), ("preco", "Preço é obrigatório"), ("estoque", "Estoque é obrigatório")):
        if campo not in dados:
            raise ValidationError(msg)
    if not isinstance(dados["preco"], (int, float)) or dados["preco"] < 0:
        raise ValidationError("Preço não pode ser negativo")
    ...

FAIXAS_DESCONTO = ((10000, 0.10), (5000, 0.05), (1000, 0.02))  # (faturamento mínimo, taxa)
def calcular_desconto(faturamento):
    return next((faturamento * taxa for minimo, taxa in FAIXAS_DESCONTO if faturamento > minimo), 0)
```
```js
const { usr: name, eml: email, pwd: password, c_id: courseId, card: cardNumber } = req.body; // contrato mantido
```
Também: remover imports não usados; trocar `if x: return True else: return False` por `return x`; achatar `if` aninhados com guard clauses:
```python
def is_overdue(self, now=None):
    now = now or datetime.now(timezone.utc).replace(tzinfo=None)
    return bool(self.due_date) and self.due_date < now and self.status not in CLOSED_STATUSES
```

---

## PB-08 — Error handler centralizado e logger

**Antes**
```python
def buscar_produto(id):
    try:
        ...
    except Exception as e:
        print("ERRO: " + str(e))
        return jsonify({"erro": str(e)}), 500
```
**Depois**
```python
# src/errors.py
class AppError(Exception):
    status_code = 400
    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.message = message
        if status_code: self.status_code = status_code
class ValidationError(AppError): status_code = 400
class NotFoundError(AppError): status_code = 404

# src/middlewares/error_handler.py
logger = logging.getLogger(__name__)
def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({"erro": err.message, "sucesso": False}), err.status_code
    @app.errorhandler(Exception)
    def handle_unexpected(err):
        if isinstance(err, HTTPException):
            return jsonify({"erro": err.description}), err.code
        logger.exception("Erro não tratado")
        return jsonify({"erro": "Erro interno do servidor"}), 500
```
```js
// src/middlewares/asyncHandler.js
module.exports = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);
// src/middlewares/errorHandler.js — registrado por último no app
module.exports = (err, req, res, _next) => {
  if (err.statusCode) return res.status(err.statusCode).send(err.message); // mantém o formato texto original
  console.error(err);
  res.status(500).send('Erro interno');
};
```
Substitua `print`/`console.log` por `logging`/um logger simples; nunca logue segredos ou dados de cartão.

---

## PB-09 — Guard de autenticação em rotas sensíveis e neutralização de endpoints perigosos

Aplica-se a **toda** rota listada em `Routes:` nos findings AP-04 e AP-24. Não há exceção para rotas "só de leitura" (relatórios, listagens): se a Fase 2 apontou a falta de autenticação, a Fase 3 protege a rota. Rotas não listadas ficam inalteradas.

Regras do guard:
1. Token administrativo em variável de ambiente (`ADMIN_TOKEN`), lido pelo módulo de config; o cliente envia o header `X-Admin-Token`.
2. **Fechado por padrão**: `ADMIN_TOKEN` não configurado → 403 (rota desabilitada); header ausente ou diferente → 401.
3. Comparação em tempo constante (`hmac.compare_digest`; `crypto.timingSafeEqual` após checar o tamanho).
4. Aplicado **na definição de cada rota** (decorator/middleware da rota), não em filtro global por lista de caminhos.
5. Erros no formato de erro que a API já usa, via error handler central.
6. Se o projeto já tem autenticação funcional, use-a com checagem de papel em vez do token.
7. Documente `ADMIN_TOKEN` e o header no `.env.example` e no README do projeto; liste cada rota em "Protected routes" e em "Intentional behavior changes" no resumo da Fase 3.

**Antes** (Flask)
```python
@app.route("/admin/query", methods=["POST"])
def executar_query():
    cursor.execute(request.get_json().get("sql"))

@app.route("/relatorios/vendas")
def relatorio_vendas():
    return jsonify(controllers.relatorio_vendas())
```
**Depois** (Flask)
```python
# src/middlewares/auth.py
def require_admin_token(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        expected = current_app.config.get("ADMIN_TOKEN")
        provided = request.headers.get("X-Admin-Token", "")
        if not expected:
            raise ForbiddenError("Rota administrativa desabilitada (defina ADMIN_TOKEN)")
        if not hmac.compare_digest(provided, expected):
            raise UnauthorizedError("Token administrativo ausente ou inválido")
        return view(*args, **kwargs)
    return wrapper

# src/views/admin_routes.py
@bp.post("/admin/query")
@require_admin_token
def executar_query():
    ...  # além do token: aceitar apenas SELECT (somente leitura)

# src/views/relatorio_routes.py
@bp.get("/relatorios/vendas")
@require_admin_token
def relatorio_vendas():
    return jsonify(relatorio_controller.vendas())
```

**Antes** (Express)
```javascript
app.get('/api/admin/financial-report', (req, res) => { /* ... */ });
app.delete('/api/users/:id', (req, res) => { /* ... */ });
```
**Depois** (Express)
```javascript
// src/middlewares/requireAdminToken.js
function requireAdminToken(config) {
  return (req, res, next) => {
    const expected = config.adminToken;
    if (!expected) return next(new ForbiddenError('Rota administrativa desabilitada (defina ADMIN_TOKEN)'));
    const provided = Buffer.from(req.get('X-Admin-Token') || '');
    const valid = provided.length === Buffer.byteLength(expected)
      && crypto.timingSafeEqual(provided, Buffer.from(expected));
    return valid ? next() : next(new UnauthorizedError('Token administrativo ausente ou inválido'));
  };
}

// src/routes/adminRoutes.js
const adminOnly = requireAdminToken(config);
router.get('/api/admin/financial-report', adminOnly, adminController.financialReport);
router.delete('/api/users/:id', adminOnly, userController.remove);
```

**Campo privilegiado no payload** (`role` na criação de usuário): a rota listada recebe o guard; além disso, o controller aceita `role` apenas de uma lista de valores válidos, para que nem um administrador grave papéis inexistentes.

---

## PB-10 — Hash de senha seguro e respostas sem dados sensíveis

**Antes**
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
"senha": row["senha"],                      # devolvido em GET /usuarios
```
```js
function badCrypto(pwd) { /* base64 repetido */ }
console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`);
```
**Depois**
```python
from werkzeug.security import generate_password_hash, check_password_hash  # já vem com Flask
def set_password(self, pwd): self.password = generate_password_hash(pwd)
def check_password(self, pwd): return check_password_hash(self.password, pwd)

def to_dict(self):          # nunca inclui o hash
    return {"id": self.id, "nome": self.nome, "email": self.email, "tipo": self.tipo}
```
```js
// src/services/passwordHasher.js
const crypto = require('crypto');
exports.hash = (pwd) => {
  const salt = crypto.randomBytes(16).toString('hex');
  return `${salt}:${crypto.scryptSync(pwd, salt, 64).toString('hex')}`;
};
exports.verify = (pwd, stored) => {
  const [salt, key] = stored.split(':');
  return crypto.timingSafeEqual(Buffer.from(key, 'hex'), crypto.scryptSync(pwd, salt, 64));
};
// log sem dados sensíveis
logger.info(`Processando pagamento do cartão final ${cardNumber.slice(-4)}`);
```
Seeds com senhas em texto puro passam a gravar o hash; o login compara com `check_password_hash` (a busca é por e-mail, não por senha).

---

## PB-11 — Transações e integridade referencial

**Antes**
```python
for item in itens:
    if produto["estoque"] < item["quantidade"]:
        return {"erro": "Estoque insuficiente"}   # escritas anteriores podem ficar pendentes
cursor.execute("INSERT INTO pedidos ...")
for item in itens: cursor.execute("UPDATE produtos SET estoque = estoque - ...")
db.commit()
```
```js
app.delete('/api/users/:id', (req, res) => db.run("DELETE FROM users WHERE id = ?", [id], () => res.send("...ficaram sujos")));
```
**Depois**
```python
def criar(self, usuario_id, itens):
    db = self.get_db()
    try:
        with db:  # sqlite3: commit no sucesso, rollback em exceção
            total = 0
            for item in itens:
                produto = db.execute("SELECT preco, estoque, nome FROM produtos WHERE id = ?", (item["produto_id"],)).fetchone()
                if produto is None:
                    raise ValidationError(f"Produto {item['produto_id']} não encontrado")
                if produto["estoque"] < item["quantidade"]:
                    raise ValidationError(f"Estoque insuficiente para {produto['nome']}")
                total += produto["preco"] * item["quantidade"]
            ...
    except sqlite3.Error:
        raise
```
```js
async deleteUser(id) {
  await db.transaction(async (tx) => {
    await tx.run('DELETE FROM payments WHERE enrollment_id IN (SELECT id FROM enrollments WHERE user_id = ?)', [id]);
    await tx.run('DELETE FROM enrollments WHERE user_id = ?', [id]);
    await tx.run('DELETE FROM users WHERE id = ?', [id]);
  });
}
```
Em ORMs, prefira `cascade="all, delete-orphan"` no relacionamento ou exclusão explícita dentro da mesma sessão.

---

## PB-12 — Modernizar APIs deprecated e fluxos com callbacks

**Antes**
```python
created_at = db.Column(db.DateTime, default=datetime.utcnow)
task = Task.query.get(task_id)
```
```js
db.get(sql1, [a], (err, x) => { db.run(sql2, [b], function (err) { self.db.run(sql3, [c], () => { ... }); }); });
```
**Depois**
```python
from datetime import datetime, timezone
def utcnow():                       # helper único; mantém datetimes "naive" em UTC compatíveis com o banco
    return datetime.now(timezone.utc).replace(tzinfo=None)
created_at = db.Column(db.DateTime, default=utcnow)
task = db.session.get(Task, task_id)
```
```js
// src/database/connection.js
const { promisify } = require('util');
function wrap(raw) {
  return {
    get: promisify(raw.get.bind(raw)),
    all: promisify(raw.all.bind(raw)),
    run: (sql, params = []) => new Promise((resolve, reject) =>
      raw.run(sql, params, function (err) { err ? reject(err) : resolve({ lastID: this.lastID, changes: this.changes }); })),
  };
}
// uso
const course = await db.get('SELECT * FROM courses WHERE id = ? AND active = 1', [courseId]);
const { lastID: enrollmentId } = await db.run('INSERT INTO enrollments (user_id, course_id) VALUES (?, ?)', [userId, courseId]);
```

---

## Ordem recomendada de aplicação

1. PB-01 (config) → 2. PB-05 (composition root / DB) → 3. PB-02 + PB-11 (models seguros) → 4. PB-03/PB-04 (controllers e routes) → 5. PB-08 (erros) → 6. PB-09/PB-10 (segurança) → 7. PB-06 (performance) → 8. PB-07/PB-12 (limpeza e modernização).

Após cada etapa grande, rode a verificação de sintaxe; ao final, a validação completa do `SKILL.md` (3.4).
