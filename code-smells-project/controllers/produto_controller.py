import logging
from typing import Any
from flask import jsonify, request
from config import (
    MAX_PRODUCT_NAME_LENGTH,
    MIN_PRODUCT_NAME_LENGTH,
    VALID_PRODUCT_CATEGORIES,
)
from database import get_db
from middlewares import NotFoundError, ValidationError
from models import ProdutoModel

logger = logging.getLogger(__name__)


class ProdutoController:
    @staticmethod
    def _validate_payload(payload: Any) -> dict[str, Any]:
        if not isinstance(payload, dict):
            raise ValidationError("Dados inválidos")

        if "nome" not in payload:
            raise ValidationError("Nome é obrigatório")
        if "preco" not in payload:
            raise ValidationError("Preço é obrigatório")
        if "estoque" not in payload:
            raise ValidationError("Estoque é obrigatório")

        nome = payload["nome"]
        descricao = payload.get("descricao", "")
        preco = payload["preco"]
        estoque = payload["estoque"]
        categoria = payload.get("categoria", "geral")

        if not isinstance(nome, str):
            raise ValidationError("Nome deve ser uma string")
        nome = nome.strip()
        if len(nome) < MIN_PRODUCT_NAME_LENGTH:
            raise ValidationError("Nome muito curto")
        if len(nome) > MAX_PRODUCT_NAME_LENGTH:
            raise ValidationError("Nome muito longo")

        if not isinstance(descricao, str):
            raise ValidationError("Descrição deve ser uma string")

        if isinstance(preco, bool) or not isinstance(preco, (int, float)):
            raise ValidationError("Preço deve ser um número")
        if preco < 0:
            raise ValidationError("Preço não pode ser negativo")

        if isinstance(estoque, bool) or not isinstance(estoque, int):
            raise ValidationError("Estoque deve ser um número inteiro")
        if estoque < 0:
            raise ValidationError("Estoque não pode ser negativo")

        if categoria not in VALID_PRODUCT_CATEGORIES:
            raise ValidationError(
                f"Categoria inválida. Válidas: {list(VALID_PRODUCT_CATEGORIES)}"
            )

        return {
            "nome": nome,
            "descricao": descricao,
            "preco": float(preco),
            "estoque": estoque,
            "categoria": categoria,
        }

    @classmethod
    def listar_produtos(cls):
        produtos = ProdutoModel.list_all(get_db())
        logger.info("Listing products count=%d", len(produtos))
        return jsonify({"dados": produtos, "sucesso": True}), 200

    @classmethod
    def buscar_produto(cls, produto_id: int):
        produto = ProdutoModel.get_by_id(get_db(), produto_id)
        if not produto:
            raise NotFoundError("Produto não encontrado")
        return jsonify({"dados": produto, "sucesso": True}), 200

    @classmethod
    def criar_produto(cls):
        validated = cls._validate_payload(request.get_json(silent=True))
        produto_id = ProdutoModel.create(get_db(), **validated)
        logger.info("Product created produto_id=%d", produto_id)
        return (
            jsonify(
                {
                    "dados": {"id": produto_id},
                    "sucesso": True,
                    "mensagem": "Produto criado",
                }
            ),
            201,
        )

    @classmethod
    def atualizar_produto(cls, produto_id: int):
        conn = get_db()
        if not ProdutoModel.get_by_id(conn, produto_id):
            raise NotFoundError("Produto não encontrado")
        validated = cls._validate_payload(request.get_json(silent=True))
        ProdutoModel.update(conn, produto_id, **validated)
        logger.info("Product updated produto_id=%d", produto_id)
        return jsonify({"sucesso": True, "mensagem": "Produto atualizado"}), 200

    @classmethod
    def deletar_produto(cls, produto_id: int):
        deleted = ProdutoModel.delete(get_db(), produto_id)
        if not deleted:
            raise NotFoundError("Produto não encontrado")
        logger.info("Product deleted produto_id=%d", produto_id)
        return jsonify({"sucesso": True, "mensagem": "Produto deletado"}), 200

    @classmethod
    def buscar_produtos(cls):
        termo = request.args.get("q", "")
        categoria = request.args.get("categoria") or None
        preco_min_raw = request.args.get("preco_min")
        preco_max_raw = request.args.get("preco_max")

        preco_min = None
        preco_max = None
        try:
            if preco_min_raw is not None and preco_min_raw != "":
                preco_min = float(preco_min_raw)
            if preco_max_raw is not None and preco_max_raw != "":
                preco_max = float(preco_max_raw)
        except ValueError as exc:
            raise ValidationError("Parâmetros preco_min e preco_max devem ser numéricos") from exc

        resultados = ProdutoModel.search(
            get_db(),
            termo=termo,
            categoria=categoria,
            preco_min=preco_min,
            preco_max=preco_max,
        )
        return (
            jsonify({"dados": resultados, "total": len(resultados), "sucesso": True}),
            200,
        )
