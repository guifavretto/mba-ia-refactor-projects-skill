import sqlite3
from typing import Any


class RelatorioModel:
    @staticmethod
    def get_sales_metrics(conn: sqlite3.Connection) -> dict[str, Any]:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_pedidos,
                COALESCE(SUM(total), 0) AS faturamento,
                SUM(CASE WHEN status = 'pendente' THEN 1 ELSE 0 END) AS pendentes,
                SUM(CASE WHEN status = 'aprovado' THEN 1 ELSE 0 END) AS aprovados,
                SUM(CASE WHEN status = 'cancelado' THEN 1 ELSE 0 END) AS cancelados
            FROM pedidos
            """
        ).fetchone()
        return {
            "total_pedidos": int(row["total_pedidos"] or 0),
            "faturamento": float(row["faturamento"] or 0.0),
            "pendentes": int(row["pendentes"] or 0),
            "aprovados": int(row["aprovados"] or 0),
            "cancelados": int(row["cancelados"] or 0),
        }

    @staticmethod
    def get_health_counts(conn: sqlite3.Connection) -> dict[str, int]:
        row = conn.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM produtos WHERE ativo = 1) AS produtos,
                (SELECT COUNT(*) FROM usuarios) AS usuarios,
                (SELECT COUNT(*) FROM pedidos) AS pedidos
            """
        ).fetchone()
        return {
            "produtos": int(row["produtos"]),
            "usuarios": int(row["usuarios"]),
            "pedidos": int(row["pedidos"]),
        }
