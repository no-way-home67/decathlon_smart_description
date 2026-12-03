from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import uuid4

from app.core.errors import ConflictError, EntityNotFoundError
from app.models.order import OrderPage, OrderResponse
from app.repositories.json_store import JsonFileStore
from app.services.carts import build_priced_lines


def _order_response(document: dict[str, Any]) -> OrderResponse:
    return OrderResponse.model_validate(document)


def _money(value: Decimal) -> str:
    return str(value)


def checkout_order(
    store: JsonFileStore,
    session_id: str,
    *,
    user_id: str | None,
    idempotency_key: str | None,
) -> OrderResponse:
    def checkout(collections: dict[str, list[dict[str, Any]]]) -> OrderResponse:
        orders = collections["orders"]
        carts = collections["carts"]
        users = collections["users"]
        existing = next(
            (
                order
                for order in orders
                if idempotency_key
                and order.get("session_id") == session_id
                and order.get("idempotency_key") == idempotency_key
            ),
            None,
        )
        cart = next(
            (record for record in carts if record.get("session_id") == session_id),
            None,
        )
        if existing is not None:
            if cart is not None:
                cart.update(
                    {
                        "status": "checked_out",
                        "items": [],
                        "updated_at": datetime.now(UTC),
                        "checked_out_order": existing["order_number"],
                    }
                )
            return _order_response(existing)

        if cart is None or not cart.get("items"):
            raise ConflictError("Cannot check out an empty cart.")
        if cart.get("status") == "checked_out":
            raise ConflictError("This cart has already been checked out.")

        resolved_user_id = user_id or cart.get("user_id")
        if resolved_user_id is not None and not any(
            user.get("id") == resolved_user_id for user in users
        ):
            raise EntityNotFoundError("User not found.")

        lines, subtotal, currency = build_priced_lines(
            store,
            cart,
            require_sellable=True,
        )
        if currency is None:
            raise ConflictError("Cannot check out an empty cart.")

        now = datetime.now(UTC)
        document: dict[str, Any] = {
            "id": uuid4().hex,
            "order_number": f"DS-{uuid4().hex[:12].upper()}",
            "session_id": session_id,
            "user_id": resolved_user_id,
            "status": "confirmed",
            "simulated": True,
            "items": [
                {
                    "product_id": line["product_id"],
                    "product_name": line["product_name"],
                    "variant_id": line["variant_id"],
                    "variant_label": line["variant_label"],
                    "quantity": line["quantity"],
                    "unit_price": _money(line["unit_price"]),
                    "line_total": _money(line["line_total"]),
                    "currency": line["currency"],
                }
                for line in lines
            ],
            "subtotal": _money(subtotal),
            "total": _money(subtotal),
            "currency": currency,
            "created_at": now,
        }
        if idempotency_key:
            document["idempotency_key"] = idempotency_key
        orders.append(document)
        cart.update(
            {
                "status": "checked_out",
                "items": [],
                "updated_at": now,
                "checked_out_order": document["order_number"],
            }
        )
        return _order_response(document)

    return store.mutate_many(("carts", "orders", "users"), checkout)


def get_order(store: JsonFileStore, order_id: str) -> OrderResponse:
    order = next(
        (record for record in store.read("orders") if record.get("id") == order_id),
        None,
    )
    if order is None:
        raise EntityNotFoundError("Order not found.")
    return _order_response(order)


def list_user_orders(
    store: JsonFileStore,
    user_id: str,
    *,
    skip: int,
    limit: int,
) -> OrderPage:
    if not any(user.get("id") == user_id for user in store.read("users")):
        raise EntityNotFoundError("User not found.")
    orders = [
        order
        for order in store.read("orders")
        if order.get("user_id") == user_id
    ]
    orders.sort(key=lambda order: order.get("created_at", ""), reverse=True)
    return OrderPage(
        items=[_order_response(order) for order in orders[skip : skip + limit]],
        total=len(orders),
        skip=skip,
        limit=limit,
    )
