from flask import jsonify
from config import DISCOUNT_TIERS
from database import get_db
from models import RelatorioModel


class RelatorioController:
    @staticmethod
    def _calculate_discount(faturamento: float) -> float:
        for threshold, rate in DISCOUNT_TIERS:
            if faturamento > threshold:
                return faturamento * rate
        return 0.0

    @classmethod
    def relatorio_vendas(cls):
        metrics = RelatorioModel.get_sales_metrics(get_db())
        total_pedidos = metrics["total_pedidos"]
        faturamento = metrics["faturamento"]
        desconto = cls._calculate_discount(faturamento)

        relatorio = {
            "total_pedidos": total_pedidos,
            "faturamento_bruto": round(faturamento, 2),
            "desconto_aplicavel": round(desconto, 2),
            "faturamento_liquido": round(faturamento - desconto, 2),
            "pedidos_pendentes": metrics["pendentes"],
            "pedidos_aprovados": metrics["aprovados"],
            "pedidos_cancelados": metrics["cancelados"],
            "ticket_medio": round(faturamento / total_pedidos, 2) if total_pedidos > 0 else 0,
        }
        return jsonify({"dados": relatorio, "sucesso": True}), 200
