import sqlite3
from typing import Any
from middlewares.error_handler import NotFoundError, ValidationError


class PedidoModel:
    @classmethod
    def create(
        cls,
        conn: sqlite3.Connection,
        usuario_id: int,
        itens: list[dict[str, Any]],
    ) -> dict[str, Any]:
        with conn:
            user = conn.execute(
                "SELECT id FROM usuarios WHERE id = ?",
                (usuario_id,),
            ).fetchone()
            if user is None:
                raise NotFoundError(f"Usuário {usuario_id} não encontrado")

            aggregated_quantities: dict[int, int] = {}
            for item in itens:
                produto_id = item["produto_id"]
                quantidade = item["quantidade"]
                aggregated_quantities[produto_id] = (
                    aggregated_quantities.get(produto_id, 0) + quantidade
                )

            product_cache: dict[int, sqlite3.Row] = {}
            total = 0.0
            for produto_id, total_qty in aggregated_quantities.items():
                produto = conn.execute(
                    "SELECT id, nome, preco, estoque FROM produtos WHERE id = ? AND ativo = 1",
                    (produto_id,),
                ).fetchone()
                if produto is None:
                    raise ValidationError(f"Produto {produto_id} não encontrado")
                if produto["estoque"] < total_qty:
                    raise ValidationError(f"Estoque insuficiente para {produto['nome']}")
                product_cache[produto_id] = produto
                total += float(produto["preco"]) * total_qty

            order_cursor = conn.execute(
                "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)",
                (usuario_id, round(total, 2)),
            )
            pedido_id = int(order_cursor.lastrowid)

            for item in itens:
                produto = product_cache[item["produto_id"]]
                conn.execute(
                    "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) "
                    "VALUES (?, ?, ?, ?)",
                    (pedido_id, item["produto_id"], item["quantidade"], produto["preco"]),
                )
                stock_cursor = conn.execute(
                    "UPDATE produtos SET estoque = estoque - ? WHERE id = ? AND estoque >= ?",
                    (item["quantidade"], item["produto_id"], item["quantidade"]),
                )
                if stock_cursor.rowcount == 0:
                    raise ValidationError(f"Estoque insuficiente para {produto['nome']}")

            return {"pedido_id": pedido_id, "total": round(total, 2)}

    @classmethod
    def list_orders(
        cls, conn: sqlite3.Connection, usuario_id: int | None = None
    ) -> list[dict[str, Any]]:
        base_query = """
            SELECT
                p.id AS pedido_id,
                p.usuario_id,
                p.status,
                p.total,
                p.criado_em,
                ip.produto_id,
                ip.quantidade,
                ip.preco_unitario,
                COALESCE(pr.nome, 'Desconhecido') AS produto_nome
            FROM pedidos p
            LEFT JOIN itens_pedido ip ON ip.pedido_id = p.id
            LEFT JOIN produtos pr ON pr.id = ip.produto_id
        """
        params: tuple[Any, ...] = ()
        if usuario_id is not None:
            base_query += " WHERE p.usuario_id = ?"
            params = (usuario_id,)
        base_query += " ORDER BY p.id, ip.id"

        rows = conn.execute(base_query, params).fetchall()
        orders_by_id: dict[int, dict[str, Any]] = {}
        for row in rows:
            pedido_id = row["pedido_id"]
            if pedido_id not in orders_by_id:
                orders_by_id[pedido_id] = {
                    "id": pedido_id,
                    "usuario_id": row["usuario_id"],
                    "status": row["status"],
                    "total": row["total"],
                    "criado_em": row["criado_em"],
                    "itens": [],
                }
            if row["produto_id"] is not None:
                orders_by_id[pedido_id]["itens"].append(
                    {
                        "produto_id": row["produto_id"],
                        "produto_nome": row["produto_nome"],
                        "quantidade": row["quantidade"],
                        "preco_unitario": row["preco_unitario"],
                    }
                )
        return list(orders_by_id.values())

    @classmethod
    def update_status(
        cls, conn: sqlite3.Connection, pedido_id: int, novo_status: str
    ) -> bool:
        with conn:
            order = conn.execute(
                "SELECT id, status FROM pedidos WHERE id = ?",
                (pedido_id,),
            ).fetchone()
            if order is None:
                return False

            previous_status = order["status"]
            conn.execute(
                "UPDATE pedidos SET status = ? WHERE id = ?",
                (novo_status, pedido_id),
            )

            if novo_status == "cancelado" and previous_status != "cancelado":
                items = conn.execute(
                    "SELECT produto_id, quantidade FROM itens_pedido WHERE pedido_id = ?",
                    (pedido_id,),
                ).fetchall()
                for item in items:
                    conn.execute(
                        "UPDATE produtos SET estoque = estoque + ? WHERE id = ?",
                        (item["quantidade"], item["produto_id"]),
                    )
            return True
