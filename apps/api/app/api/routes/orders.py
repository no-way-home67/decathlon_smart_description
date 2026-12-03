from typing import Annotated

from fastapi import APIRouter, Body, Depends, Header, status

from app.core.dependencies import get_store
from app.models.order import CheckoutRequest, OrderResponse
from app.repositories.json_store import JsonFileStore
from app.services.orders import checkout_order, get_order

router = APIRouter()
SessionId = Annotated[
    str,
    Header(
        alias="X-Session-ID",
        min_length=8,
        max_length=128,
        pattern=r"^[A-Za-z0-9_-]+$",
    ),
]


@router.post(
    "/checkout",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def post_checkout(
    session_id: SessionId,
    payload: Annotated[CheckoutRequest | None, Body()] = None,
    idempotency_key: Annotated[
        str | None,
        Header(alias="Idempotency-Key", min_length=8, max_length=128),
    ] = None,
    store: JsonFileStore = Depends(get_store),
) -> OrderResponse:
    return checkout_order(
        store,
        session_id,
        user_id=payload.user_id if payload else None,
        idempotency_key=idempotency_key,
    )


@router.get("/{order_id}", response_model=OrderResponse)
def read_order(
    order_id: str,
    store: JsonFileStore = Depends(get_store),
) -> OrderResponse:
    return get_order(store, order_id)
