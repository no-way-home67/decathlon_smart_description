"""Adapters between the backend's MongoDB documents and the engine's schemas.

The engine stays database-agnostic: the backend reads documents (products, users,
reviews, carts, orders) and these functions translate them. Collections follow
``decathlon_smart_description`` (products, users, reviews, carts, orders).
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from typing import Any

from ..errors import AIEngineInputError
from ..product_intelligence import analyze_product
from ..schemas.common import ExpertiseLevel, parse_level
from ..schemas.product import Benefit, ProductFacts
from ..schemas.profile import SportProfile
from ..schemas.reviews import ReviewItem
from ..sport_dna import build_sport_profile
from ..textutils import clean_line, normalize
from ..vocab import canonical_sport, detect_product_type

PUBLISHED = "published"
PAID_ORDER_STATUSES = frozenset({"confirmed", "paid", "shipped", "delivered"})
_SUPPORTED_LANGS = ("fr", "en", "ar")


def _id(value: Any) -> str:
    """Mongo ids may be ObjectId, {"$oid": ...} or plain strings."""
    if isinstance(value, Mapping) and "$oid" in value:
        value = value["$oid"]
    return str(value) if value is not None else ""


def _doc_id(doc: Mapping[str, Any]) -> str:
    """Document id: Mongo ``_id`` or a plain ``id`` (JSON-file backend)."""
    return _id(doc.get("_id") if doc.get("_id") is not None else doc.get("id"))


# ----------------------------------------------------------------- products
def product_from_doc(doc: Mapping[str, Any]) -> ProductFacts:
    """``products`` document -> ``ProductFacts``.

    If the document carries the full Decathlon catalogue JSON in ``raw`` (recommended),
    the whole detail (specs, benefits, maintenance, warranty...) is used. Otherwise the
    thin schema (``attributes``, ``highlights``, ``variants``) is mapped, and missing
    information stays reported in ``missing_fields`` instead of being invented.
    """
    if not isinstance(doc, Mapping) or not doc.get("_id") or not doc.get("name"):
        raise AIEngineInputError("product document needs '_id' and 'name'")
    pid = _id(doc["_id"])

    raw = doc.get("raw")
    if isinstance(raw, Mapping) and raw:
        facts = analyze_product(raw)
        update: dict[str, Any] = {"product_id": pid, "data_source": "backend+catalogue"}
        for key in ("type", "product_type"):
            if doc.get(key):
                update["product_type"] = str(doc[key])
        if doc.get("subtype"):
            update["product_subtype"] = str(doc["subtype"])
        if doc.get("target_level") in ("amateur", "professional", "all"):
            update["target_expertise"] = doc["target_level"]
        if doc.get("compatible_with"):
            update["compatible_with"] = [str(x) for x in doc["compatible_with"]]
        return facts.model_copy(update=update)

    price = doc.get("price") if isinstance(doc.get("price"), Mapping) else {}
    amount = price.get("amount")
    rating = doc.get("rating") if isinstance(doc.get("rating"), Mapping) else {}
    found = detect_product_type(normalize(doc["name"]))
    ptype = str(doc.get("type") or (found[0] if found else "generic"))
    sub = doc.get("subtype") or (found[1] if found else None)
    sport = canonical_sport(doc["category"]) if doc.get("category") else None
    attributes = doc.get("attributes") if isinstance(doc.get("attributes"), Mapping) else {}
    benefits = [_benefit(h) for h in (doc.get("highlights") or [])]
    data: dict[str, Any] = {
        "product_id": pid,
        "name": str(doc["name"]),
        "brand": doc.get("brand"),
        "product_type": ptype,
        "product_subtype": sub,
        "sport": sport,
        "sports": [sport] if sport else [],
        "description": doc.get("description") or None,
        "specs": {normalize(str(k)): clean_line(str(v)) for k, v in attributes.items() if v not in (None, "")},
        "benefits": [b.model_dump() for b in benefits if b.text],
        "price": {"min": amount, "max": amount, "currency": price.get("currency")},
        "rating": {"average": rating.get("average"), "count": rating.get("count")},
        "available": bool(doc.get("available", True)),
        "target_expertise": doc.get("target_level") or "unknown",
        "compatible_with": [str(x) for x in doc.get("compatible_with") or []],
        "data_source": "backend",
        "missing_fields": ["detailed_specs"] if len(attributes) < 5 else [],
    }
    return analyze_product(data)


def _benefit(item: Any) -> Benefit:
    if isinstance(item, Mapping):
        return Benefit(label=str(item.get("label") or "highlight"), text=clean_line(str(item.get("text") or "")))
    return Benefit(label="highlight", text=clean_line(str(item)))


# -------------------------------------------------------------------- users
def level_from_user(user: Mapping[str, Any] | None) -> ExpertiseLevel | None:
    """``users.experience_level`` (beginner / intermediate / expert) -> engine level.

    Anonymous visitors or an unknown value return ``None``; the description generator then uses
    the accessible beginner text and flags ``expertise_level_assumed``.
    """
    if not user:
        return None
    try:
        return parse_level(user.get("experience_level"))
    except ValueError:
        return None


def language_from_user(user: Mapping[str, Any] | None, default: str = "fr") -> str:
    lang = (user or {}).get("preferred_language")
    return lang if lang in _SUPPORTED_LANGS else default


def profile_from_user(
    user: Mapping[str, Any] | None,
    existing_profile: SportProfile | Mapping[str, Any] | None = None,
    events: Sequence[Mapping[str, Any]] = (),
    *,
    visitor_id: str | None = None,
) -> SportProfile:
    """Update the Sport DNA with the user's stated profile plus new behavioural events.

    The user's level, interests and goals are *explicit* choices (they beat any inference).
    Anonymous users: pass ``user=None`` and a ``visitor_id`` (e.g. the cart ``session_id``).
    """
    stated: list[dict[str, Any]] = []
    if user:
        level = level_from_user(user)
        if level is not None:
            stated.append({"event_type": "expertise_selected", "event_id": f"user-level-{level.value}", "expertise_level": level.value})
        words = [str(x) for x in [*(user.get("interests") or []), *(user.get("sporting_goals") or []), *(user.get("goals") or [])] if x]
        if words:
            stated.append({"event_type": "preference_set", "event_id": "user-interests-" + "|".join(sorted(words)), "interests": words[:20]})
        visitor_id = visitor_id or _doc_id(user)
    return build_sport_profile([*stated, *events], existing_profile, visitor_id=visitor_id or None)


# ------------------------------------------------------------------ reviews
def verified_pairs_from_orders(orders: Iterable[Mapping[str, Any]]) -> set[tuple[str, str]]:
    """``{(user_id, product_id)}`` for confirmed purchases: used to mark reviews as verified."""
    pairs: set[tuple[str, str]] = set()
    for order in orders:
        if str(order.get("status", "")).lower() not in PAID_ORDER_STATUSES or not order.get("user_id"):
            continue
        for item in order.get("items") or []:
            if item.get("product_id"):
                pairs.add((_id(order["user_id"]), str(item["product_id"])))
    return pairs


def review_from_doc(
    doc: Mapping[str, Any], user: Mapping[str, Any] | None = None, *, verified: bool = False
) -> ReviewItem | None:
    """``reviews`` document -> ``ReviewItem``; ``None`` if not published or unusable.

    ``user`` (the reviewer's ``users`` document) gives the reviewer's declared level and sport
    interests for peer matching. ``is_demo`` documents are labelled ``source="MOCK"``.
    """
    if str(doc.get("status", PUBLISHED)).lower() != PUBLISHED:
        return None
    text = clean_line(str(doc.get("comment") or doc.get("body") or doc.get("text") or ""))
    rating = doc.get("rating")
    if not text or not isinstance(rating, (int, float)) or not 1 <= rating <= 5:
        return None
    level = level_from_user(user)
    state = {ExpertiseLevel.AMATEUR: "amateur", ExpertiseLevel.INTERMEDIATE: "intermediate", ExpertiseLevel.PROFESSIONAL: "professional"}.get(level) if level else None
    interests = [normalize(str(x)) for x in [*((user or {}).get("interests") or []), (user or {}).get("sport")] if x]
    sport = next((s for s in (canonical_sport(i) for i in interests) if s), None)
    return ReviewItem(
        review_id=_doc_id(doc) or "unknown",
        product_id=str(doc["product_id"]) if doc.get("product_id") else None,
        rating=float(rating),
        text=text,
        title=doc.get("title") or None,
        date=doc.get("created_at"),
        helpful_count=int(doc.get("helpful_count") or 0),
        verified_purchase=verified,
        reviewer_sport=sport,
        reviewer_level=state,  # type: ignore[arg-type]
        source="MOCK" if doc.get("is_demo") else None,
    )


def reviews_from_docs(
    docs: Iterable[Mapping[str, Any]],
    users_by_id: Mapping[str, Mapping[str, Any]] | None = None,
    verified: set[tuple[str, str]] | None = None,
) -> list[ReviewItem]:
    """Convert many ``reviews`` documents (joining users and verified purchases)."""
    users_by_id = users_by_id or {}
    verified = verified or set()
    out: list[ReviewItem] = []
    for doc in docs:
        uid = _id(doc.get("user_id"))
        pid = str(doc.get("product_id") or "")
        item = review_from_doc(doc, users_by_id.get(uid), verified=(uid, pid) in verified)
        if item is not None:
            out.append(item)
    return out


# ------------------------------------------------------------------- events
def events_from_cart(cart: Mapping[str, Any], products_by_id: Mapping[str, ProductFacts] | None = None) -> list[dict[str, Any]]:
    """Cart items -> ``cart_add`` events (ids make re-sending the same cart harmless)."""
    return _item_events("cart_add", cart.get("items") or [], f"cart:{_id(cart.get('_id')) or cart.get('session_id')}", cart.get("updated_at"), products_by_id, "item_id")


def events_from_orders(orders: Iterable[Mapping[str, Any]], products_by_id: Mapping[str, ProductFacts] | None = None) -> list[dict[str, Any]]:
    """Confirmed orders -> ``purchase`` events (only used if ``consent.purchase_history`` is true)."""
    events: list[dict[str, Any]] = []
    for order in orders:
        if str(order.get("status", "")).lower() in PAID_ORDER_STATUSES:
            events += _item_events("purchase", order.get("items") or [], f"order:{order.get('order_number') or _id(order.get('_id'))}", order.get("created_at"), products_by_id, "product_id")
    return events


def _item_events(kind: str, items: Sequence[Mapping[str, Any]], prefix: str, ts: Any, products: Mapping[str, ProductFacts] | None, id_key: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    for item in items:
        pid = str(item.get("product_id") or "")
        if not pid:
            continue
        event: dict[str, Any] = {"event_type": kind, "event_id": f"{prefix}:{item.get(id_key) or pid}", "product_id": pid, "timestamp": ts}
        facts = (products or {}).get(pid)
        if facts is not None:
            event.update(sport=facts.sport, product_type=facts.product_type, product_subtype=facts.product_subtype, product_level=facts.target_expertise if facts.target_expertise in ("amateur", "professional", "all") else None)
        events.append({k: v for k, v in event.items() if v is not None})
    return events
