from typing import Annotated

from fastapi import APIRouter, Depends, Header

from app.core.dependencies import get_store
from app.models.cart import CartItemCreate, CartItemUpdate, CartResponse
from app.repositories.json_store import JsonFileStore
from app.services.carts import add_item, clear_cart, get_cart, remove_item, update_item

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


@router.get("", response_model=CartResponse)
def read_cart(
    session_id: SessionId,
    store: JsonFileStore = Depends(get_store),
) -> CartResponse:
    return get_cart(store, session_id)


@router.post("/items", response_model=CartResponse)
def post_cart_item(
    payload: CartItemCreate,
    session_id: SessionId,
    store: JsonFileStore = Depends(get_store),
) -> CartResponse:
    return add_item(store, session_id, payload)


@router.patch("/items/{item_id}", response_model=CartResponse)
def patch_cart_item(
    item_id: str,
    payload: CartItemUpdate,
    session_id: SessionId,
    store: JsonFileStore = Depends(get_store),
) -> CartResponse:
    return update_item(store, session_id, item_id, payload)


@router.delete("/items/{item_id}", response_model=CartResponse)
def delete_cart_item(
    item_id: str,
    session_id: SessionId,
    store: JsonFileStore = Depends(get_store),
) -> CartResponse:
    return remove_item(store, session_id, item_id)


@router.delete("", response_model=CartResponse)
def delete_cart(
    session_id: SessionId,
    store: JsonFileStore = Depends(get_store),
) -> CartResponse:
    return clear_cart(store, session_id)
