import sqlite3
from typing import Any
from werkzeug.security import check_password_hash, generate_password_hash


class UsuarioModel:
    @staticmethod
    def _serialize_public(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "nome": row["nome"],
            "email": row["email"],
            "tipo": row["tipo"],
            "criado_em": row["criado_em"],
        }

    @classmethod
    def list_all(cls, conn: sqlite3.Connection) -> list[dict[str, Any]]:
        rows = conn.execute(
            "SELECT id, nome, email, tipo, criado_em FROM usuarios ORDER BY id"
        ).fetchall()
        return [cls._serialize_public(row) for row in rows]

    @classmethod
    def get_by_id(cls, conn: sqlite3.Connection, usuario_id: int) -> dict[str, Any] | None:
        row = conn.execute(
            "SELECT id, nome, email, tipo, criado_em FROM usuarios WHERE id = ?",
            (usuario_id,),
        ).fetchone()
        return cls._serialize_public(row) if row else None

    @classmethod
    def email_exists(cls, conn: sqlite3.Connection, email: str) -> bool:
        row = conn.execute(
            "SELECT 1 FROM usuarios WHERE email = ? LIMIT 1",
            (email,),
        ).fetchone()
        return row is not None

    @classmethod
    def create(
        cls,
        conn: sqlite3.Connection,
        nome: str,
        email: str,
        senha: str,
        tipo: str = "cliente",
    ) -> int:
        password_hash = generate_password_hash(senha)
        with conn:
            cursor = conn.execute(
                "INSERT INTO usuarios (nome, email, senha, tipo) VALUES (?, ?, ?, ?)",
                (nome, email, password_hash, tipo),
            )
            return int(cursor.lastrowid)

    @classmethod
    def authenticate(
        cls, conn: sqlite3.Connection, email: str, senha: str
    ) -> dict[str, Any] | None:
        row = conn.execute(
            "SELECT id, nome, email, senha, tipo FROM usuarios WHERE email = ?",
            (email,),
        ).fetchone()
        if not row or not check_password_hash(row["senha"], senha):
            return None
        return {
            "id": row["id"],
            "nome": row["nome"],
            "email": row["email"],
            "tipo": row["tipo"],
        }
