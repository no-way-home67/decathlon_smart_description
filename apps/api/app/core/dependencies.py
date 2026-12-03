from fastapi import HTTPException, Request, status

from app.repositories.json_store import JsonFileStore


def get_store(request: Request) -> JsonFileStore:
    store = getattr(request.app.state, "data_store", None)
    if not isinstance(store, JsonFileStore):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="JSON data files are unavailable.",
        )
    return store
