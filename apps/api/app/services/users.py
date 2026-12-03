from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pydantic import EmailStr

from app.core.errors import ConflictError, EntityNotFoundError, InvalidOperationError
from app.models.user import UserCreate, UserProfile, UserUpdate
from app.repositories.json_store import JsonFileStore


def _email(value: EmailStr) -> str:
    return str(value).lower()


def _profile(document: dict[str, Any]) -> UserProfile:
    return UserProfile.model_validate(
        {
            "id": document["id"],
            "display_name": f"{document['first_name']} {document['last_name'][:1]}.",
            "preferred_language": document.get("preferred_language", "fr"),
            "experience_level": document.get("experience_level"),
            "sport": document.get("sport"),
            "goals": document.get("goals", []),
            "interests": document.get("interests", []),
            "accessibility": document.get("accessibility", {}),
            "created_at": document["created_at"],
            "updated_at": document["updated_at"],
        }
    )


def create_user(store: JsonFileStore, payload: UserCreate) -> UserProfile:
    document = payload.model_dump(mode="json")
    document["email"] = _email(payload.email)
    document["id"] = uuid4().hex
    document["created_at"] = datetime.now(UTC)
    document["updated_at"] = document["created_at"]

    def add_user(users: list[dict[str, Any]]) -> UserProfile:
        if any(user.get("email", "").casefold() == document["email"] for user in users):
            raise ConflictError("A user with this email already exists.")
        users.append(document)
        return _profile(document)

    return store.mutate("users", add_user)


def get_user(store: JsonFileStore, user_id: str) -> UserProfile:
    user = next(
        (record for record in store.read("users") if record.get("id") == user_id),
        None,
    )
    if user is None:
        raise EntityNotFoundError("User not found.")
    return _profile(user)


def update_user(
    store: JsonFileStore,
    user_id: str,
    payload: UserUpdate,
) -> UserProfile:
    changes = payload.model_dump(mode="json", exclude_unset=True)
    if not changes:
        raise InvalidOperationError("At least one profile field must be provided.")
    for field in ("first_name", "last_name", "email", "preferred_language"):
        if field in changes and changes[field] is None:
            raise InvalidOperationError(f"{field} cannot be null.")
    if changes.get("email") is not None:
        changes["email"] = str(changes["email"]).lower()
    if "accessibility" in changes and changes["accessibility"] is None:
        changes["accessibility"] = {
            "simplified_reading": False,
            "audio_descriptions": False,
            "text_scale": "default",
        }
    for field in ("goals", "interests"):
        if field in changes and changes[field] is None:
            changes[field] = []
    changes["updated_at"] = datetime.now(UTC)

    def apply_update(users: list[dict[str, Any]]) -> UserProfile:
        user = next(
            (record for record in users if record.get("id") == user_id),
            None,
        )
        if user is None:
            raise EntityNotFoundError("User not found.")
        email = changes.get("email")
        if email is not None and any(
            record.get("id") != user_id
            and record.get("email", "").casefold() == email
            for record in users
        ):
            raise ConflictError("A user with this email already exists.")
        user.update(changes)
        return _profile(user)

    return store.mutate("users", apply_update)


def delete_user(store: JsonFileStore, user_id: str) -> None:
    def remove_user(collections: dict[str, list[dict[str, Any]]]) -> None:
        users = collections["users"]
        user_index = next(
            (index for index, user in enumerate(users) if user.get("id") == user_id),
            None,
        )
        if user_index is None:
            raise EntityNotFoundError("User not found.")
        for collection_name in ("orders", "reviews", "carts"):
            if any(
                record.get("user_id") == user_id
                for record in collections[collection_name]
            ):
                raise ConflictError(f"Users with {collection_name} cannot be deleted.")
        users.pop(user_index)

    store.mutate_many(("users", "orders", "reviews", "carts"), remove_user)
