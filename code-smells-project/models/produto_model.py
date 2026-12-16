import sqlite3
from typing import Any


class ProdutoModel:
    @staticmethod
    def _serialize(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "id": row["id"],
            "nome": row["nome"],
            "descricao": row["descricao"],
            "preco": row["preco"],
            "estoque": row["estoque"],
            "categoria": row["categoria"],
            "ativo": row["ativo"],
            "criado_em": row["criado_em"],
        }

    @classmethod
    def list_all(cls, conn: sqlite3.Connection) -> list[dict[str, Any]]:
        rows = conn.execute(
            "SELECT id, nome, descricao, preco, estoque, categoria, ativo, criado_em "
            "FROM produtos WHERE ativo = 1 ORDER BY id"
        ).fetchall()
        return [cls._serialize(row) for row in rows]

    @classmethod
    def get_by_id(cls, conn: sqlite3.Connection, produto_id: int) -> dict[str, Any] | None:
        row = conn.execute(
            "SELECT id, nome, descricao, preco, estoque, categoria, ativo, criado_em "
            "FROM produtos WHERE id = ? AND ativo = 1",
            (produto_id,),
        ).fetchone()
        return cls._serialize(row) if row else None

    @classmethod
    def create(
        cls,
        conn: sqlite3.Connection,
        nome: str,
        descricao: str,
        preco: float,
        estoque: int,
        categoria: str,
    ) -> int:
        with conn:
            cursor = conn.execute(
                "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) "
                "VALUES (?, ?, ?, ?, ?)",
                (nome, descricao, preco, estoque, categoria),
            )
            return int(cursor.lastrowid)

    @classmethod
    def update(
        cls,
        conn: sqlite3.Connection,
        produto_id: int,
        nome: str,
        descricao: str,
        preco: float,
        estoque: int,
        categoria: str,
    ) -> bool:
        with conn:
            cursor = conn.execute(
                "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? "
                "WHERE id = ? AND ativo = 1",
                (nome, descricao, preco, estoque, categoria, produto_id),
            )
            return cursor.rowcount > 0

    @classmethod
    def delete(cls, conn: sqlite3.Connection, produto_id: int) -> bool:
        with conn:
            has_order_items = conn.execute(
                "SELECT 1 FROM itens_pedido WHERE produto_id = ? LIMIT 1",
                (produto_id,),
            ).fetchone()
            if has_order_items:
                cursor = conn.execute(
                    "UPDATE produtos SET ativo = 0 WHERE id = ? AND ativo = 1",
                    (produto_id,),
                )
            else:
                cursor = conn.execute(
                    "DELETE FROM produtos WHERE id = ? AND ativo = 1",
                    (produto_id,),
                )
            return cursor.rowcount > 0

    @classmethod
    def search(
        cls,
        conn: sqlite3.Connection,
        termo: str = "",
        categoria: str | None = None,
        preco_min: float | None = None,
        preco_max: float | None = None,
    ) -> list[dict[str, Any]]:
        clauses = ["ativo = 1"]
        params: list[Any] = []

        if termo:
            clauses.append("(nome LIKE ? OR descricao LIKE ?)")
            like_pattern = f"%{termo}%"
            params.extend([like_pattern, like_pattern])
        if categoria:
            clauses.append("categoria = ?")
            params.append(categoria)
        if preco_min is not None:
            clauses.append("preco >= ?")
            params.append(preco_min)
        if preco_max is not None:
            clauses.append("preco <= ?")
            params.append(preco_max)

        query = (
            "SELECT id, nome, descricao, preco, estoque, categoria, ativo, criado_em "
            f"FROM produtos WHERE {' AND '.join(clauses)} ORDER BY id"
        )
        rows = conn.execute(query, params).fetchall()
        return [cls._serialize(row) for row in rows]
