import logging

logger = logging.getLogger(__name__)


class NotificationService:
    def notify_order_created(self, pedido_id: int, usuario_id: int) -> None:
        logger.info(
            "Order created notification dispatched: pedido_id=%s usuario_id=%s",
            pedido_id,
            usuario_id,
        )

    def notify_order_status_changed(self, pedido_id: int, novo_status: str) -> None:
        if novo_status == "aprovado":
            logger.info("Order approved notification dispatched: pedido_id=%s", pedido_id)
        elif novo_status == "cancelado":
            logger.info(
                "Order cancelled notification dispatched (stock restored): pedido_id=%s",
                pedido_id,
            )
