from fastapi import APIRouter, Depends

from app.core.dependencies import get_store
from app.repositories.json_store import JsonFileStore

router = APIRouter()


@router.get("/health")
def health_check(store: JsonFileStore = Depends(get_store)) -> dict[str, str]:
    store.check()
    return {"status": "ok", "storage": "json"}
