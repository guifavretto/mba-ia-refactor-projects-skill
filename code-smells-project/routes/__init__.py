from routes.pedido_routes import create_pedido_blueprint
from routes.produto_routes import produto_bp
from routes.relatorio_routes import relatorio_bp
from routes.system_routes import system_bp
from routes.usuario_routes import usuario_bp

__all__ = [
    "produto_bp",
    "usuario_bp",
    "create_pedido_blueprint",
    "relatorio_bp",
    "system_bp",
]
