"""Acesso a dados de usuários. Senhas são guardadas como hash e nunca serializadas."""
from werkzeug.security import check_password_hash, generate_password_hash

USUARIO_COLUNAS_PUBLICAS = "id, nome, email, tipo, criado_em"
TIPO_PADRAO = "cliente"


class UsuarioModel:
    def __init__(self, get_db):
        self._get_db = get_db

    def listar(self):
        rows = self._get_db().execute(f"SELECT {USUARIO_COLUNAS_PUBLICAS} FROM usuarios").fetchall()
        return [dict(row) for row in rows]

    def buscar_por_id(self, usuario_id):
        row = self._get_db().execute(
            f"SELECT {USUARIO_COLUNAS_PUBLICAS} FROM usuarios WHERE id = ?", (usuario_id,)
        ).fetchone()
        return dict(row) if row else None

    def autenticar(self, email, senha):
        rows = self._get_db().execute(
            "SELECT id, nome, email, tipo, senha FROM usuarios WHERE email = ?", (email,)
        ).fetchall()
        for row in rows:
            if row["senha"] and check_password_hash(row["senha"], senha):
                return {"id": row["id"], "nome": row["nome"], "email": row["email"], "tipo": row["tipo"]}
        return None

    def criar(self, nome, email, senha, tipo=TIPO_PADRAO):
        db = self._get_db()
        with db:
            cursor = db.execute(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                (nome, email, generate_password_hash(senha), tipo),
            )
        return cursor.lastrowid
