"""analyze_product: raw catalogue JSON (or a normalized record) -> ProductFacts.

Everything returned comes from the input data. Nothing is invented: missing
information is reported in ``ProductFacts.missing_fields`` instead.
"""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from pydantic import ValidationError

from ..errors import AIEngineInputError
from ..schemas.product import Benefit, Feature, Price, ProductFacts, Rating, Variant
from ..textutils import (
    clean_line,
    dedupe,
    first_sentences,
    normalize,
    parse_number,
    split_lines,
    strip_html,
    truncate,
)
from ..vocab import TYPE_DEFAULT_SPORT, canonical_sport, detect_product_type, detect_sports

_NOT_APPLICABLE = {"non concerne", "non applicable", "n/a", "na", "-", "aucun", "none"}
_MAX_VALUE_CHARS = 220


# ------------------------------------------------------------ safe getters
def _s(value: Any) -> str | None:
    if isinstance(value, str):
        text = value.strip()
        return text or None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    return None


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _dicts(value: Any) -> list[dict[str, Any]]:
    return [x for x in _list(value) if isinstance(x, dict)]


def _num(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        return parse_number(value)
    return None


def _label(label: str) -> str:
    return label[:1].upper() + label[1:] if label else label


# ------------------------------------------------------------ public entry
def analyze_product(product_data: Mapping[str, Any] | ProductFacts) -> ProductFacts:
    """Normalize one product into :class:`ProductFacts`.

    Accepts the raw Decathlon catalogue JSON (detected by ``supermodelId``), an
    already normalized record (detected by ``product_id``) or a ProductFacts.

    Raises:
        AIEngineInputError: the input is not a recognizable product.
    """
    if isinstance(product_data, ProductFacts):
        return product_data
    if not isinstance(product_data, Mapping):
        raise AIEngineInputError(
            "product_data must be a dict (catalogue JSON or normalized product), "
            f"got {type(product_data).__name__}"
        )
    if "supermodelId" in product_data:
        try:
            return _from_catalogue(product_data)
        except AIEngineInputError:
            raise
        except (ValidationError, TypeError, ValueError, KeyError) as exc:
            raise AIEngineInputError(f"malformed catalogue product: {exc}") from exc
    if "product_id" in product_data:
        return _from_normalized(product_data)
    raise AIEngineInputError(
        "unrecognized product format: expected the Decathlon catalogue JSON "
        "(with 'supermodelId') or a normalized product (with 'product_id' and 'name')"
    )


# ---------------------------------------------------------- normalized input
def _from_normalized(data: Mapping[str, Any]) -> ProductFacts:
    try:
        facts = ProductFacts.model_validate(dict(data))
    except ValidationError as exc:
        raise AIEngineInputError(f"invalid normalized product: {exc.error_count()} error(s): {exc}") from exc
    sports = dedupe(s for s in (canonical_sport(x) for x in facts.sports) if s)
    sport = canonical_sport(facts.sport) if facts.sport else (sports[0] if sports else None)
    ptype = normalize(facts.product_type).replace(" ", "_") or "generic"
    if ptype == "generic":
        found = detect_product_type(normalize(facts.name))
        if found:
            ptype = found[0]
            if facts.product_subtype is None and found[1]:
                facts = facts.model_copy(update={"product_subtype": found[1]})
    if not sport:
        sport = TYPE_DEFAULT_SPORT.get(ptype)
    if sport and sport not in sports:
        sports = [sport, *sports]
    update: dict[str, Any] = {
        "product_type": ptype,
        "sport": sport,
        "sports": sports,
        "data_source": facts.data_source or "normalized",
    }
    facts = facts.model_copy(update=update)
    missing = dedupe([*facts.missing_fields, *_missing_fields(facts)])
    return facts.model_copy(update={"missing_fields": missing})


# --------------------------------------------------------- catalogue input
def _from_catalogue(d: Mapping[str, Any]) -> ProductFacts:
    product_id = _s(d.get("supermodelId"))
    if not product_id:
        raise AIEngineInputError("catalogue product has an empty 'supermodelId'")
    name = _s(d.get("webLabel")) or _s(d.get("natureLabel")) or product_id

    nature = d.get("commercialProductNature")
    nature_label = _s(nature.get("label")) if isinstance(nature, dict) else None
    nature_text = normalize(" ".join(filter(None, [_s(d.get("natureLabel")), nature_label])))
    found = detect_product_type(nature_text) or detect_product_type(normalize(name))
    ptype, subtype = found if found else ("generic", None)

    designed_for = strip_html(_s(d.get("designedFor")))
    catchline = clean_line(_s(d.get("catchline")))
    description = strip_html(_s(d.get("description")))

    specs, levels = _specs(d)
    benefits = _benefits(d)
    features = _features(d)
    variants, price, available = _variants_and_price(d)
    sizes = dedupe(s for v in variants for s in v.sizes_all)
    colors = dedupe(c for v in variants for c in v.colors)
    composition = _s(next((m.get("composition") for m in _dicts(d.get("models")) if _s(m.get("composition"))), None))
    weight = _weight(d)

    disciplines = dedupe(_s(s.get("sportLabel")) or "" for s in _dicts(d.get("sports")))
    if not disciplines:
        disciplines = dedupe(_s(s.get("name")) or "" for s in _dicts(d.get("sportDisciplines")))
    sports = dedupe(
        c
        for c in (
            canonical_sport(x)
            for x in [
                *disciplines,
                *(_s(g.get("sportGroupLabel")) or "" for g in _dicts(d.get("sportGroups"))),
            ]
        )
        if c
    )
    primary_text = normalize(" ".join([name, catchline, designed_for, _s(d.get("supermodelPath")) or ""]))
    from_text = [s for s in detect_sports(primary_text) if s in sports]
    sport = from_text[0] if from_text else (sports[0] if sports else TYPE_DEFAULT_SPORT.get(ptype))
    if sport and sport not in sports:
        sports = [sport, *sports]

    maintenance = dedupe(
        [
            *split_lines(_s(d.get("maintenanceAdv"))),
            *(_s(c.get("name")) or "" for c in _dicts(d.get("careInstructions"))),
        ]
    )
    care_symbols = dedupe(_s(c.get("careSymbolLabel")) or "" for c in _dicts(d.get("careSymbols")))
    storage = split_lines(_s(d.get("storageAdv")))
    limitations = dedupe([_s(d.get("usageRestriction")) or ""])
    warranty_years, warranty_text = _warranty(_s(d.get("guarantee")))

    rating_raw = d.get("reviews") if isinstance(d.get("reviews"), dict) else {}
    average = _num(rating_raw.get("notation"))
    count = _num(rating_raw.get("count"))
    rating = Rating(
        average=average if average is not None and 0 <= average <= 5 else None,
        count=int(count) if count is not None and count >= 0 else None,
    )
    climate = d.get("climateImpactKgCO2e")
    co2 = _num(climate.get("total")) if isinstance(climate, dict) else None

    spare_url = next((_s(m.get("sparePartsUrl")) for m in _dicts(d.get("models")) if _s(m.get("sparePartsUrl"))), None)

    categories = dedupe(
        (_s(path[-1]) or "")
        for path in _list(d.get("categoriesNames"))
        if isinstance(path, list) and path
    )[:40]

    facts = ProductFacts(
        product_id=product_id,
        name=name,
        brand=_s(d.get("brandLabel")),
        product_type=ptype,
        product_subtype=subtype,
        sport=sport,
        sports=sports,
        disciplines=disciplines,
        primary_use=first_sentences(designed_for or catchline or description, 2, 300) or None,
        target_expertise=_target_expertise(levels),
        categories=categories,
        catchline=catchline or None,
        description=description or None,
        specs=specs,
        benefits=benefits,
        features=features,
        composition=composition,
        materials=_materials(composition),
        weight_kg=weight,
        colors=colors,
        sizes=sizes,
        variants=variants,
        maintenance_advice=maintenance,
        care_symbols=care_symbols,
        storage_advice=storage,
        limitations=limitations,
        warranty_years=warranty_years,
        warranty_text=warranty_text,
        lab_tests=strip_html(_s(d.get("labTests"))) or None,
        user_guide_url=_s(d.get("notice")),
        spare_parts_url=spare_url,
        url=_s(d.get("url")),
        price=price,
        available=available,
        rating=rating,
        co2_kg=round(co2, 2) if co2 is not None else None,
        compat_tokens=_compat_tokens(ptype, specs, benefits),
        data_source="decathlon_catalogue",
    )
    groups = _spec_groups(facts)
    facts = facts.model_copy(update={"spec_groups": groups})
    return facts.model_copy(update={"missing_fields": _missing_fields(facts)})


def _specs(d: Mapping[str, Any]) -> tuple[dict[str, str], list[str]]:
    grouped: dict[str, list[str]] = {}
    levels: list[str] = []
    for item in _dicts(d.get("structurationValues")):
        label = _s(item.get("structurationTypeLabel"))
        value = _s(item.get("structurationValueLabel"))
        if not label or not value or normalize(value) in _NOT_APPLICABLE:
            continue
        values = grouped.setdefault(label, [])
        if value not in values:
            values.append(value)
        if normalize(label) == "niveau de pratique":
            levels.append(value)
    return {label: ", ".join(values) for label, values in grouped.items()}, levels


_PRO_LEVEL_RE = re.compile(r"\b(?:confirme|expert|avance|professionnel|competition)\b")


def _target_expertise(levels: list[str]) -> str:
    mapped: set[str] = set()
    for value in levels:
        n = normalize(value)
        if "debutant" in n or "beginner" in n:
            mapped.add("amateur")
        elif _PRO_LEVEL_RE.search(n):
            mapped.add("professional")
        elif "tous niveaux" in n or "all levels" in n:
            mapped.add("all")
    if not mapped:
        return "unknown"
    if {"amateur", "professional"} <= mapped:
        return "all"
    specific = mapped - {"all"}
    return next(iter(specific)) if specific else "all"


def _benefits(d: Mapping[str, Any]) -> list[Benefit]:
    out: list[Benefit] = []
    for item in _dicts(d.get("productBenefits")):
        label = _s(item.get("productBenefitLabel"))
        text = clean_line(_s(item.get("productBenefitValue")))
        if label and text:
            out.append(Benefit(label=label, text=text))
    return out


def _features(d: Mapping[str, Any]) -> list[Feature]:
    out: list[Feature] = []
    for item in _dicts(d.get("functionalities")):
        title = clean_line(_s(item.get("functionalityTitle")))
        text = strip_html(_s(item.get("functionalityValue")))
        if title and text:
            out.append(Feature(title=title, text=text))
    return out


def _variants_and_price(d: Mapping[str, Any]) -> tuple[list[Variant], Price, bool]:
    variants: list[Variant] = []
    all_prices: list[float] = []
    available_prices: list[float] = []
    currency: str | None = None
    for index, model in enumerate(_dicts(d.get("models"))):
        skus = _dicts(model.get("skus"))
        skus.sort(key=lambda s: _num(s.get("sizeValueSortOrder")) or 0.0)
        sizes_all: list[str] = []
        sizes_available: list[str] = []
        prices: list[float] = []
        available_model_prices: list[float] = []
        model_currency: str | None = None
        model_available = False
        for sku in skus:
            size = _s(sku.get("size")) or _s(sku.get("sizeValueLabel"))
            is_available = sku.get("availability") is True
            price = _num(sku.get("price"))
            model_currency = model_currency or _s(sku.get("currency"))
            if size:
                sizes_all.append(size)
                if is_available:
                    sizes_available.append(size)
            if price is not None and price >= 0:
                prices.append(price)
                if is_available:
                    available_model_prices.append(price)
            model_available = model_available or is_available
        currency = currency or model_currency
        all_prices.extend(prices)
        available_prices.extend(available_model_prices)
        chosen = available_model_prices or prices
        variants.append(
            Variant(
                variant_id=_s(model.get("modelId")) or f"model-{index}",
                label=_s(model.get("webLabel")),
                colors=dedupe(_s(c.get("colorLabel")) or "" for c in _dicts(model.get("colors"))),
                sizes_all=dedupe(sizes_all),
                sizes_available=dedupe(sizes_available),
                available=model_available,
                price=min(chosen) if chosen else None,
                currency=model_currency,
            )
        )
    chosen_prices = available_prices or all_prices
    price = Price(
        min=min(chosen_prices) if chosen_prices else None,
        max=max(chosen_prices) if chosen_prices else None,
        currency=currency,
    )
    return variants, price, any(v.available for v in variants)


def _weight(d: Mapping[str, Any]) -> float | None:
    raw = _s(d.get("communicationWeight"))
    if raw:
        m = re.search(r"(\d+(?:[.,]\d+)?)\s*(kg|g)\b", normalize(raw))
        if m:
            value = float(m.group(1).replace(",", "."))  # machine-formatted number
            return round(value / 1000, 4) if m.group(2) == "g" else value
    for model in _dicts(d.get("models")):
        for sku in _dicts(model.get("skus")):
            w = sku.get("weight")
            if isinstance(w, dict) and normalize(_s(w.get("unitText"))) == "kg":
                value = _num(w.get("value"))
                if value is not None:
                    return value
    return None


def _warranty(raw: str | None) -> tuple[int | None, str | None]:
    if not raw:
        return None, None
    lines = split_lines(raw)
    if not lines:
        return None, None
    years = int(lines[0]) if lines[0].isdigit() else None
    rest = " ".join(lines[1:]) if years is not None else " ".join(lines)
    return years, rest or None


def _materials(composition: str | None) -> list[str]:
    if not composition:
        return []
    body = composition.split(":", 1)[1] if ":" in composition else composition
    return dedupe(re.sub(r"[\d.,]+\s*%\s*", "", part).strip() for part in body.split(","))


def _compat_tokens(ptype: str, specs: Mapping[str, str], benefits: list[Benefit]) -> list[str]:
    """Technical tokens usable to verify accessory compatibility (bikes only)."""
    if ptype != "bike":
        return []
    tokens: list[str] = []
    norm_specs = {normalize(k): normalize(v) for k, v in specs.items()}
    benefit_text = normalize(" ".join(b.text for b in benefits))
    for label, value in norm_specs.items():
        if "taille de roue" in label and (m := re.search(r"\d{3}", value)):
            tokens.append(f"wheel_size:{m.group()}")
        if "vitesse" in label and (m := re.search(r"\d+", value)):
            tokens.append(f"gears:{m.group()}")
        if "cadre" in label:
            if "aluminium" in value:
                tokens.append("frame:aluminium")
            if "carbone" in value:
                tokens.append("frame:carbon")
    if m := re.search(r"(\d{3})\s*x\s*(\d{2,3})\s*c?(?![a-z0-9])", benefit_text):
        tokens += [f"wheel_size:{m.group(1)}", f"tire:{m.group(1)}x{m.group(2)}", f"tire_width:{m.group(2)}"]
    for b in benefits:
        if "frein" in normalize(b.label):
            n = normalize(b.text)
            if "disque" in n:
                tokens.append("brake:disc")
            if "hydraulique" in n:
                tokens.append("brake:hydraulic")
    return dedupe(tokens)


# --------------------------------------------------------------- spec groups
_BIKE_GROUPS: list[tuple[str, str]] = [
    ("suspension", r"debattement|amortisseur"),
    ("brakes", r"frein|brake"),
    ("drivetrain", r"vitesse|transmission|cassette|plateau|derailleur|gears?|speed"),
    ("tires_wheels", r"pneu|roue|rendement|jante|tire|wheel"),
    ("frame_geometry", r"cadre|geometri|taille|sizes?|poids|weight|fourche|suspension|charge|legerete|position|frame"),
]
_SOCKS_GROUPS: list[tuple[str, str]] = [
    ("pack_quantity", r"conditionnement|\blot\b|quantite"),
    ("material", r"matiere|composition"),
    ("resistance", r"renforc|resistance|maintien"),
    ("size", r"hauteur|taille|tige|sizes?"),
    ("sporting_usage", r"niveau|intensite|sport|discipline"),
    ("comfort", r"irritation|confort|epaisseur|style|option|bouclette"),
]
_GROUP_RULES: dict[str, list[tuple[str, str]]] = {"bike": _BIKE_GROUPS, "socks": _SOCKS_GROUPS}


def _spec_groups(facts: ProductFacts) -> dict[str, list[str]]:
    """Group verified facts into type-specific sections (bike != socks)."""
    items: list[tuple[str, str]] = list(facts.specs.items())
    items += [(b.label, b.text) for b in facts.benefits]
    if facts.composition:
        items.append(("composition", facts.composition))
    labels_norm = " ".join(normalize(label) for label, _ in items)
    if facts.weight_kg is not None and "poids" not in labels_norm:
        items.append(("weight", f"{facts.weight_kg:g} kg"))
    if facts.sizes:
        items.append(("sizes", ", ".join(facts.sizes)))
    if facts.disciplines:
        shown = facts.disciplines[:6]
        extra = len(facts.disciplines) - len(shown)
        items.append(("disciplines", ", ".join(shown) + (f" (+{extra})" if extra > 0 else "")))

    rules = _GROUP_RULES.get(facts.product_type)
    groups: dict[str, list[str]] = {}
    for label, value in items:
        line = f"{_label(label)}: {truncate(value, _MAX_VALUE_CHARS)}"
        key = "specifications"
        if rules:
            key = "other"
            for group, pattern in rules:
                if re.search(pattern, normalize(label)):
                    key = group
                    break
            if facts.product_type == "bike" and normalize(label) == "disciplines":
                key = "terrain"
        if line not in groups.setdefault(key, []):
            groups[key].append(line)
    if facts.product_type == "bike" and facts.maintenance_advice:
        groups["maintenance"] = [truncate(m, _MAX_VALUE_CHARS) for m in facts.maintenance_advice[:3]]
    return {k: v for k, v in groups.items() if v}


# ------------------------------------------------------------ missing data
def _missing_fields(facts: ProductFacts) -> list[str]:
    missing: list[str] = []
    if facts.price.min is None:
        missing.append("price")
    if not facts.specs and not facts.spec_groups and not facts.benefits:
        missing.append("specs")
    if not facts.benefits:
        missing.append("benefits")
    if not facts.description and not facts.catchline and not facts.primary_use:
        missing.append("description")
    if not facts.maintenance_advice:
        missing.append("maintenance")
    if not facts.sizes:
        missing.append("sizes")
    if facts.rating.average is None:
        missing.append("rating")
    if not facts.sport:
        missing.append("sport")
    if facts.target_expertise == "unknown":
        missing.append("target_expertise")
    if facts.product_type == "bike":
        pool = normalize(" ".join([*facts.specs, *(b.label for b in facts.benefits)]))
        if not re.search(r"geometri|reach|stack", pool):
            missing.append("frame_geometry_details")
        missing.append("workshop_availability")
    return missing
