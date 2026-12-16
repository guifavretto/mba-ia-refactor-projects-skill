import logging
from flask import jsonify, request
from config import VALID_ORDER_STATUSES
from database import get_db
from middlewares import NotFoundError, ValidationError
from models import PedidoModel
from services import NotificationService

logger = logging.getLogger(__name__)


class PedidoController:
    def __init__(self, notifier: NotificationService | None = None):
        self._notifier = notifier or NotificationService()

    def criar_pedido(self):
        dados = request.get_json(silent=True)
        if not isinstance(dados, dict):
            raise ValidationError("Dados inválidos")

        usuario_id = dados.get("usuario_id")
        itens = dados.get("itens")

        if isinstance(usuario_id, bool) or not isinstance(usuario_id, int) or usuario_id <= 0:
            raise ValidationError("Usuario ID é obrigatório")
        if not isinstance(itens, list) or len(itens) == 0:
            raise ValidationError("Pedido deve ter pelo menos 1 item")

        validated_items = []
        for item in itens:
            if not isinstance(item, dict):
                raise ValidationError("Cada item do pedido deve ser um objeto válido")
            produto_id = item.get("produto_id")
            quantidade = item.get("quantidade")
            if isinstance(produto_id, bool) or not isinstance(produto_id, int) or produto_id <= 0:
                raise ValidationError("produto_id inválido em item do pedido")
            if isinstance(quantidade, bool) or not isinstance(quantidade, int) or quantidade <= 0:
                raise ValidationError("quantidade deve ser um inteiro positivo")
            validated_items.append({"produto_id": produto_id, "quantidade": quantidade})

        resultado = PedidoModel.create(get_db(), usuario_id, validated_items)
        self._notifier.notify_order_created(resultado["pedido_id"], usuario_id)
        logger.info("Order created pedido_id=%d", resultado["pedido_id"])
        return (
            jsonify(
                {
                    "dados": resultado,
                    "sucesso": True,
                    "mensagem": "Pedido criado com sucesso",
                }
            ),
            201,
        )

    def listar_pedidos_usuario(self, usuario_id: int):
        pedidos = PedidoModel.list_orders(get_db(), usuario_id=usuario_id)
        return jsonify({"dados": pedidos, "sucesso": True}), 200

    def listar_todos_pedidos(self):
        pedidos = PedidoModel.list_orders(get_db())
        return jsonify({"dados": pedidos, "sucesso": True}), 200

    def atualizar_status_pedido(self, pedido_id: int):
        dados = request.get_json(silent=True)
        if not isinstance(dados, dict):
            raise ValidationError("Dados inválidos")

        novo_status = dados.get("status", "")
        if novo_status not in VALID_ORDER_STATUSES:
            raise ValidationError("Status inválido")

        updated = PedidoModel.update_status(get_db(), pedido_id, novo_status)
        if not updated:
            raise NotFoundError("Pedido não encontrado")

        self._notifier.notify_order_status_changed(pedido_id, novo_status)
        return jsonify({"sucesso": True, "mensagem": "Status atualizado"}), 200
