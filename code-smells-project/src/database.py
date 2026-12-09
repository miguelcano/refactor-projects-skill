"""Conexão SQLite por requisição (flask.g), criação de schema e seed."""
import logging
import secrets
import sqlite3
from contextlib import contextmanager

from flask import current_app, g
from werkzeug.security import generate_password_hash

logger = logging.getLogger(__name__)

SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        descricao TEXT,
        preco REAL,
        estoque INTEGER,
        categoria TEXT,
        ativo INTEGER DEFAULT 1,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        email TEXT,
        senha TEXT,
        tipo TEXT DEFAULT 'cliente',
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pedidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER,
        status TEXT DEFAULT 'pendente',
        total REAL,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS itens_pedido (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pedido_id INTEGER,
        produto_id INTEGER,
        quantidade INTEGER,
        preco_unitario REAL
    )
    """,
)

SEED_PRODUTOS = (
    ("Notebook Gamer", "Notebook potente para jogos", 5999.99, 10, "informatica"),
    ("Mouse Wireless", "Mouse sem fio ergonômico", 89.90, 50, "informatica"),
    ("Teclado Mecânico", "Teclado mecânico RGB", 299.90, 30, "informatica"),
    ("Monitor 27''", "Monitor 27 polegadas 144hz", 1899.90, 15, "informatica"),
    ("Headset Gamer", "Headset com microfone", 199.90, 25, "informatica"),
    ("Cadeira Gamer", "Cadeira ergonômica", 1299.90, 8, "moveis"),
    ("Webcam HD", "Webcam 1080p", 249.90, 20, "informatica"),
    ("Hub USB", "Hub USB 3.0 7 portas", 79.90, 40, "informatica"),
    ("SSD 1TB", "SSD NVMe 1TB", 449.90, 35, "informatica"),
    ("Camiseta Dev", "Camiseta estampa código", 59.90, 100, "vestuario"),
)

# Clientes de demonstração; a senha do admin vem de SEED_ADMIN_PASSWORD (ou é gerada).
SEED_CLIENTES = (
    ("João Silva", "joao@email.com", "123456", "cliente"),
    ("Maria Santos", "maria@email.com", "senha123", "cliente"),
)

HASH_PREFIXES = ("scrypt:", "pbkdf2:")


def connect(database_path):
    connection = sqlite3.connect(database_path, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def get_db():
    """Conexão da requisição atual (uma por request, fechada no teardown)."""
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE_PATH"])
    return g.db


def close_db(_exc=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


@contextmanager
def transaction(connection, immediate=False):
    """Commit no sucesso, rollback em qualquer exceção."""
    if connection.in_transaction:
        connection.commit()
    connection.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
    try:
        yield connection
    except BaseException:
        connection.rollback()
        raise
    else:
        connection.commit()


def init_db(database_path, admin_password=""):
    """Cria o schema, popula dados de exemplo e migra senhas legadas em texto puro."""
    connection = connect(database_path)
    try:
        with transaction(connection):
            for statement in SCHEMA:
                connection.execute(statement)
            if connection.execute("SELECT COUNT(*) FROM produtos").fetchone()[0] == 0:
                _seed(connection, admin_password)
            _hash_legacy_passwords(connection)
    finally:
        connection.close()


def _seed(connection, admin_password):
    connection.executemany(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        SEED_PRODUTOS,
    )
    if not admin_password:
        admin_password = secrets.token_urlsafe(12)
        logger.warning(
            "SEED_ADMIN_PASSWORD não definida; admin@loja.com criado com senha aleatória não divulgada "
            "(defina SEED_ADMIN_PASSWORD antes do primeiro boot para usar o login de admin)"
        )
    usuarios = (("Admin", "admin@loja.com", admin_password, "admin"),) + SEED_CLIENTES
    connection.executemany(
        "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
        [(nome, email, generate_password_hash(senha), tipo) for nome, email, senha, tipo in usuarios],
    )


def _hash_legacy_passwords(connection):
    rows = connection.execute("SELECT id, senha FROM usuarios").fetchall()
    legados = [
        (generate_password_hash(row["senha"]), row["id"])
        for row in rows
        if row["senha"] and not row["senha"].startswith(HASH_PREFIXES)
    ]
    if legados:
        connection.executemany("UPDATE usuarios SET senha = ? WHERE id = ?", legados)
