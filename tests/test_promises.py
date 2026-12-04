"""Map of promises: the level rule, counting ads and residents per complex, and the map shipped with the repository."""
import json
from pathlib import Path
from types import SimpleNamespace

from adal import promises
from adal.match import load_registry

ROOT = Path(__file__).resolve().parent.parent


def complex_(cid, basis, stage="building"):
    return SimpleNamespace(complex_id=cid, basis_status=basis, construction_status=stage, address=f"plot of {cid}",
                           valid_on=lambda day: True)


def base(*points):
    return {"picture": {"src": "/assets/sat/city.png", "size": 512}, "outside": ["Far"],
            "points": [{"complex_id": cid, "name": name, "xy": [10.0, 20.0], "source": "https://example.org"} for cid, name in points]}


def ad(cid, flags=(), **extra):
    return {"prediction": {"complex_id": cid, "flags": list(flags)}, **extra}


def test_no_permit_with_ads_is_red_and_without_anything_is_yellow():
    assert promises.level("confirmed_absent", 1, {}, 0, None) == "red"
    assert promises.level("confirmed_absent", 0, {}, 0, "changed") == "red"
    assert promises.level("confirmed_absent", 0, {}, 2, "same") == "red"
    assert promises.level("confirmed_absent", 0, {}, 0, "same") == "yellow"


def test_permit_is_green_unless_ads_promise_a_risky_scheme():
    assert promises.level("permit", 3, {}, 0, "changed") == "green"
    assert promises.level("guarantee", 1, {"early_booking": 1}, 0, None) == "yellow"


def test_catalogue_only_point_is_grey():
    assert promises.level(None, 0, {}, 0, None) == "grey"


def test_view_counts_ads_schemes_and_residents_per_complex():
    registry = [complex_("A", "confirmed_absent"), complex_("B", "permit")]
    items = [ad("A", ["early_booking", "no_permit"]), ad("A", ["early_booking"], resident_reports=2),
             ad("A", [], kind="signal", reports=3), ad("B"), {"prediction": {}}]
    view = promises.view(base(("A", "Alpha"), ("B", "Beta"), (None, "Gamma")), registry, items, {"A": {"verdict": "changed"}})
    first = view["points"][0]
    assert (first["name"], first["level"], first["ads"], first["residents"], first["satellite"]) == ("Alpha", "red", 3, 5, "changed")
    assert first["schemes"] == {"early_booking": 2}
    assert [p["level"] for p in view["points"]] == ["red", "green", "grey"]
    assert view["counts"] == {"red": 1, "yellow": 0, "green": 1, "grey": 1}
    assert view["outside"] == ["Far"]


def test_view_is_empty_without_a_built_map():
    assert promises.view({}, [], [], {}) == {}


def test_load_map_survives_a_missing_or_broken_file(tmp_path):
    assert promises.load_map(tmp_path / "none.json") == {}
    (tmp_path / "bad.json").write_text("{", encoding="utf-8")
    assert promises.load_map(tmp_path / "bad.json") == {}


def test_shipped_map_places_every_registry_plot_on_the_picture():
    data = json.loads((ROOT / "data" / "map.json").read_text(encoding="utf-8"))
    size = data["picture"]["size"]
    assert (ROOT / "web" / data["picture"]["src"].lstrip("/")).is_file()
    ids = {c.complex_id for c in load_registry()}
    placed = {p["complex_id"] for p in data["points"] if p["complex_id"]}
    assert placed <= ids and len(placed) >= 7
    assert all(0 <= p["xy"][0] < size and 0 <= p["xy"][1] < size for p in data["points"])


def test_dashboard_carries_the_map():
    from adal import web
    view = promises.view(web.CITY_MAP, web.REGISTRY, [], web.SATELLITE)
    assert view["points"] and view["picture"]["src"] == "/assets/sat/city.png"
