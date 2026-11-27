"""Location normalisation and distance helpers.

MVP deliberately does not geocode: the client sends a human label plus optional
coordinates. The label is slugified into city/area for metadata filters.
"""

from __future__ import annotations

import math
import re

from app.domain.models import NormalizedLocation

_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def slugify(value: str) -> str:
    return _NON_ALNUM_RE.sub("-", value.strip().lower()).strip("-")


def normalize_location(
    label: str,
    *,
    lat: float | None = None,
    lng: float | None = None,
) -> NormalizedLocation:
    parts = [part.strip() for part in label.split(",") if part.strip()]
    if not parts:
        raise ValueError("location label must not be empty")
    city_slug = slugify(parts[-1])
    area_slug = slugify(parts[0]) if len(parts) > 1 else city_slug
    return NormalizedLocation(
        label=label.strip(),
        city_slug=city_slug or "unknown",
        area_slug=area_slug or city_slug or "unknown",
        lat=lat,
        lng=lng,
    )


def haversine_km(
    lat1: float,
    lng1: float,
    lat2: float,
    lng2: float,
) -> float:
    radius_km = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)
    a = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    return 2 * radius_km * math.asin(math.sqrt(a))


def distance_km(
    origin: NormalizedLocation,
    *,
    lat: float | None,
    lng: float | None,
) -> float | None:
    if origin.lat is None or origin.lng is None or lat is None or lng is None:
        return None
    return haversine_km(origin.lat, origin.lng, lat, lng)
