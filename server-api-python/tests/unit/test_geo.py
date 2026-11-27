from __future__ import annotations

import pytest

from app.utils.geo import distance_km, haversine_km, normalize_location, slugify


def test_slugify() -> None:
    assert slugify("Salt Lake, Kolkata!") == "salt-lake-kolkata"
    assert slugify("  Sector V  ") == "sector-v"


def test_normalize_location_area_and_city() -> None:
    location = normalize_location("Salt Lake, Kolkata")
    assert location.area_slug == "salt-lake"
    assert location.city_slug == "kolkata"
    assert location.lat is None


def test_normalize_location_single_part() -> None:
    location = normalize_location("Kolkata")
    assert location.area_slug == "kolkata"
    assert location.city_slug == "kolkata"


def test_normalize_location_three_parts_uses_first_and_last() -> None:
    location = normalize_location("Sector V, Salt Lake, Kolkata")
    assert location.area_slug == "sector-v"
    assert location.city_slug == "kolkata"


def test_normalize_location_rejects_blank() -> None:
    with pytest.raises(ValueError):
        normalize_location(" , ")


def test_haversine_reasonable_distance() -> None:
    # Salt Lake to Park Street, Kolkata is roughly 10 km.
    km = haversine_km(22.58, 88.41, 22.55, 88.35)
    assert 6.0 < km < 9.0


def test_distance_requires_both_coordinate_pairs() -> None:
    location = normalize_location("Salt Lake, Kolkata", lat=22.58, lng=88.41)
    assert distance_km(location, lat=None, lng=None) is None
    assert distance_km(location, lat=22.58, lng=88.41) == pytest.approx(0.0)
