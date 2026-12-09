"""Persistência de usuários; senhas armazenadas apenas como hash."""
from werkzeug.security import check_password_hash, generate_password_hash

from src.database import transaction


def usuario_to_dict(row):
    """Serialização pública: nunca inclui a senha/hash."""
    return {
        "id": row["id"],
        "nome": row["nome"],
        "email": row["email"],
        "tipo": row["tipo"],
        "criado_em": row["criado_em"],
    }


def usuario_login_to_dict(row):
    return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}


class UsuarioModel:
    def __init__(self, get_db):
        self.get_db = get_db

    def listar(self):
        rows = self.get_db().execute("SELECT * FROM usuarios").fetchall()
        return [usuario_to_dict(row) for row in rows]

    def buscar_por_id(self, usuario_id):
        row = self.get_db().execute("SELECT * FROM usuarios WHERE id = ?", (usuario_id,)).fetchone()
        return usuario_to_dict(row) if row else None

    def email_existe(self, email):
        row = self.get_db().execute("SELECT 1 FROM usuarios WHERE email = ? LIMIT 1", (email,)).fetchone()
        return row is not None

    def autenticar(self, email, senha):
        row = self.get_db().execute(
            "SELECT * FROM usuarios WHERE email = ? ORDER BY id LIMIT 1", (email,)
        ).fetchone()
        if row and row["senha"] and check_password_hash(row["senha"], senha):
            return usuario_login_to_dict(row)
        return None

    def criar(self, nome, email, senha, tipo="cliente"):
        db = self.get_db()
        with transaction(db):
            cursor = db.execute(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                (nome, email, generate_password_hash(senha), tipo),
            )
        return cursor.lastrowid

    def contar(self):
        return self.get_db().execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
