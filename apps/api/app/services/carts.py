from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import uuid4

from app.core.errors import ConflictError, EntityNotFoundError, InvalidOperationError
from app.models.cart import CartItemCreate, CartItemUpdate, CartLine, CartResponse
from app.repositories.json_store import JsonFileStore
from app.services.products import load_product_record


def _decimal(value: Any) -> Decimal:
    if isinstance(value, Decimal):
        return value
    if value is not None:
        return Decimal(str(value))
    raise ConflictError("The catalog price for this variant is unavailable.")


def _product_variant(
    store: JsonFileStore,
    product_id: str,
    variant_id: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    product = load_product_record(store.products_dir, product_id)
    if product is None:
        raise EntityNotFoundError("Product not found.")
    variant = next(
        (
            item
            for item in product.get("variants", [])
            if item.get("variant_id") == variant_id
        ),
        None,
    )
    if variant is None:
        raise EntityNotFoundError("Product variant not found.")
    if variant.get("currency") is None:
        raise ConflictError("The catalog currency for this variant is unavailable.")
    return product, variant


def _ensure_sellable(variant: dict[str, Any]) -> None:
    if variant.get("sellable_online") is False or variant.get("available_online") is False:
        raise ConflictError("This product variant is not available online.")


def _active_cart(carts: list[dict[str, Any]], session_id: str) -> dict[str, Any] | None:
    return next(
        (cart for cart in carts if cart.get("session_id") == session_id),
        None,
    )


def add_item(
    store: JsonFileStore,
    session_id: str,
    payload: CartItemCreate,
) -> CartResponse:
    _, variant = _product_variant(store, payload.product_id, payload.variant_id)
    _ensure_sellable(variant)
    if _decimal(variant.get("price")) <= 0:
        raise ConflictError("The catalog price for this variant is invalid.")

    def add(carts: list[dict[str, Any]]) -> None:
        now = datetime.now(UTC)
        cart = _active_cart(carts, session_id)
        if cart is None:
            cart = {
                "session_id": session_id,
                "status": "active",
                "items": [],
                "created_at": now,
            }
            carts.append(cart)
        elif cart.get("status") == "checked_out":
            cart["status"] = "active"
            cart["items"] = []

        matching = next(
            (
                item
                for item in cart["items"]
                if item.get("product_id") == payload.product_id
                and item.get("variant_id") == payload.variant_id
            ),
            None,
        )
        if matching is not None:
            if matching["quantity"] + payload.quantity > 99:
                raise InvalidOperationError("Cart item quantity cannot exceed 99.")
            matching["quantity"] += payload.quantity
        else:
            cart["items"].append(
                {
                    "item_id": uuid4().hex,
                    "product_id": payload.product_id,
                    "variant_id": payload.variant_id,
                    "quantity": payload.quantity,
                }
            )
        cart["updated_at"] = now

    store.mutate("carts", add)
    return get_cart(store, session_id)


def update_item(
    store: JsonFileStore,
    session_id: str,
    item_id: str,
    payload: CartItemUpdate,
) -> CartResponse:
    def update(carts: list[dict[str, Any]]) -> None:
        cart = _active_cart(carts, session_id)
        if cart is None:
            raise EntityNotFoundError("Cart item not found.")
        if cart.get("status") == "checked_out":
            raise ConflictError("This cart has already been checked out.")
        item = next(
            (line for line in cart.get("items", []) if line.get("item_id") == item_id),
            None,
        )
        if item is None:
            raise EntityNotFoundError("Cart item not found.")
        item["quantity"] = payload.quantity
        cart["updated_at"] = datetime.now(UTC)

    store.mutate("carts", update)
    return get_cart(store, session_id)


def remove_item(store: JsonFileStore, session_id: str, item_id: str) -> CartResponse:
    def remove(carts: list[dict[str, Any]]) -> None:
        cart = _active_cart(carts, session_id)
        if cart is None:
            raise EntityNotFoundError("Cart item not found.")
        if cart.get("status") == "checked_out":
            raise ConflictError("This cart has already been checked out.")
        items = cart.get("items", [])
        remaining = [item for item in items if item.get("item_id") != item_id]
        if len(remaining) == len(items):
            raise EntityNotFoundError("Cart item not found.")
        cart["items"] = remaining
        cart["updated_at"] = datetime.now(UTC)

    store.mutate("carts", remove)
    return get_cart(store, session_id)


def clear_cart(store: JsonFileStore, session_id: str) -> CartResponse:
    def clear(carts: list[dict[str, Any]]) -> None:
        cart = _active_cart(carts, session_id)
        now = datetime.now(UTC)
        if cart is None:
            carts.append(
                {
                    "session_id": session_id,
                    "status": "active",
                    "items": [],
                    "created_at": now,
                    "updated_at": now,
                }
            )
        else:
            cart.update({"status": "active", "items": [], "updated_at": now})

    store.mutate("carts", clear)
    return get_cart(store, session_id)


def build_priced_lines(
    store: JsonFileStore,
    cart: dict[str, Any],
    *,
    require_sellable: bool = False,
) -> tuple[list[dict[str, Any]], Decimal, str | None]:
    lines: list[dict[str, Any]] = []
    subtotal = Decimal("0")
    currency: str | None = None
    for item in cart.get("items", []):
        product, variant = _product_variant(
            store,
            item["product_id"],
            item["variant_id"],
        )
        if require_sellable:
            _ensure_sellable(variant)
        line_currency = variant["currency"]
        if currency is not None and currency != line_currency:
            raise ConflictError("A cart cannot contain products in different currencies.")
        currency = line_currency
        unit_price = _decimal(variant.get("price"))
        quantity = int(item["quantity"])
        line_total = unit_price * quantity
        subtotal += line_total
        lines.append(
            {
                "item_id": item.get("item_id", ""),
                "product_id": item["product_id"],
                "product_name": product.get("name") or item["product_id"],
                "variant_id": item["variant_id"],
                "variant_label": variant.get("label") or variant.get("model_label"),
                "quantity": quantity,
                "unit_price": unit_price,
                "line_total": line_total,
                "currency": line_currency,
            }
        )
    return lines, subtotal, currency


def get_cart(store: JsonFileStore, session_id: str) -> CartResponse:
    cart = _active_cart(store.read("carts"), session_id)
    if cart is None:
        return CartResponse(
            session_id=session_id,
            status="active",
            items=[],
            subtotal=Decimal("0"),
            currency=None,
            created_at=None,
            updated_at=None,
        )
    priced_lines, subtotal, currency = build_priced_lines(store, cart)
    return CartResponse(
        session_id=session_id,
        status=cart.get("status", "active"),
        items=[CartLine.model_validate(line) for line in priced_lines],
        subtotal=subtotal,
        currency=currency,
        created_at=cart.get("created_at"),
        updated_at=cart.get("updated_at"),
    )
