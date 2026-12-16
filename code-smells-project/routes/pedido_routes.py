from flask import Blueprint
from controllers import PedidoController


def create_pedido_blueprint(controller: PedidoController) -> Blueprint:
    pedido_bp = Blueprint("pedidos", __name__)

    pedido_bp.add_url_rule(
        "/pedidos", "criar_pedido", controller.criar_pedido, methods=["POST"]
    )
    pedido_bp.add_url_rule(
        "/pedidos", "listar_todos_pedidos", controller.listar_todos_pedidos, methods=["GET"]
    )
    pedido_bp.add_url_rule(
        "/pedidos/usuario/<int:usuario_id>",
        "listar_pedidos_usuario",
        controller.listar_pedidos_usuario,
        methods=["GET"],
    )
    pedido_bp.add_url_rule(
        "/pedidos/<int:pedido_id>/status",
        "atualizar_status_pedido",
        controller.atualizar_status_pedido,
        methods=["PUT"],
    )
    return pedido_bp
