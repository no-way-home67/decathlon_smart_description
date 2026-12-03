from fastapi import APIRouter, Depends, Query, Response, status

from app.core.dependencies import get_store
from app.models.order import OrderPage
from app.models.user import UserCreate, UserProfile, UserUpdate
from app.repositories.json_store import JsonFileStore
from app.services.orders import list_user_orders
from app.services.users import create_user, delete_user, get_user, update_user

router = APIRouter()


@router.post("", response_model=UserProfile, status_code=status.HTTP_201_CREATED)
def post_user(
    payload: UserCreate,
    store: JsonFileStore = Depends(get_store),
) -> UserProfile:
    return create_user(store, payload)


@router.get("/{user_id}", response_model=UserProfile)
def read_user(
    user_id: str,
    store: JsonFileStore = Depends(get_store),
) -> UserProfile:
    return get_user(store, user_id)


@router.patch("/{user_id}", response_model=UserProfile)
def patch_user(
    user_id: str,
    payload: UserUpdate,
    store: JsonFileStore = Depends(get_store),
) -> UserProfile:
    return update_user(store, user_id, payload)


@router.get("/{user_id}/orders", response_model=OrderPage)
def read_user_orders(
    user_id: str,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    store: JsonFileStore = Depends(get_store),
) -> OrderPage:
    return list_user_orders(store, user_id, skip=skip, limit=limit)


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_user(
    user_id: str,
    store: JsonFileStore = Depends(get_store),
) -> Response:
    delete_user(store, user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
