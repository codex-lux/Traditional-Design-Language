"""WP-19.1, on Lucas's ruling of 30 Nov 2026 ("fix four, pin one"): no outward opening is
seated on a run of wall another room stands against.

His third circle: "You're never going to have a wall that connects directly into the middle of
a doorway." A room's boundary wall is its own massing element's face, and the opening seater
read every such face as outdoors. Where the next element stands against it, a window looked at
a room and a door opened onto the end of the next element's wall.
"""
import glob
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _mod(name, sub="build"):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, ROOT / sub / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


G = _mod("geometry")
OP = _mod("openings")


def _plans():
    return (sorted(glob.glob(str(ROOT / "plans" / "*.json")))
            + sorted(glob.glob(str(ROOT / "plans" / "reference" / "*.json"))))


def _facing(sol):
    """Every outward opening whose own span another placed room stands against, and the count
    of outward openings looked at. The gate row's reading, kept apart from the rule's code."""
    bad, n = [], 0
    for lv in sol["levels"]:
        rects = {r["id"]: r["geometry"] for r in lv["rooms"] if r.get("geometry")}
        for r in lv["rooms"]:
            g = rects.get(r["id"])
            if not g:
                continue
            x, y, w, h = g["x_ft"], g["y_ft"], g["width_ft"], g["depth_ft"]
            ops = [(d["wall"], d["position_ft"], d.get("width_ft") or 3.0)
                   for d in r.get("doors", [])
                   if d.get("to") == "exterior" and d.get("position_ft") is not None and d.get("wall")]
            for wn in r.get("windows", []):
                ops += [(wn["wall"], p, wn.get("width_ft") or 3.0)
                        for p in (wn.get("positions_ft") or []) if wn.get("wall")]
            for wall, pos, wd in ops:
                n += 1
                lo, hi = pos - wd / 2, pos + wd / 2
                line = {"S": y, "N": y + h, "W": x, "E": x + w}[wall]
                for oid, o in rects.items():
                    if oid == r["id"]:
                        continue
                    if wall in "NS":
                        near = o["y_ft"] if wall == "N" else o["y_ft"] + o["depth_ft"]
                        a, b = max(lo, o["x_ft"]), min(hi, o["x_ft"] + o["width_ft"])
                    else:
                        near = o["x_ft"] if wall == "E" else o["x_ft"] + o["width_ft"]
                        a, b = max(lo, o["y_ft"]), min(hi, o["y_ft"] + o["depth_ft"])
                    if abs(near - line) <= 0.05 and b - a > 0.05:
                        bad.append((r["id"], wall, round(pos, 2), oid))
    return bad, n


def test_no_shipped_plan_seats_an_outward_opening_against_another_room():
    total = 0
    for pf in _plans():
        sol = G.solve(json.loads(pathlib.Path(pf).read_text()), engine="heuristic")
        bad, n = _facing(sol)
        total += n
        assert bad == [], (pathlib.Path(pf).name, bad)
    # 97 measured on the search, 30 Nov 2026: the seated outside doors and window units of the
    # sixteen plans. A floor, so the sweep cannot pass by looking at nothing.
    assert total >= 90, f"the sweep looked at {total} outward openings"


def _two_elements():
    """A main room and a wing room standing against its east wall over y 4 to 12."""
    main = {"id": "main", "name": "Main", "type": "parlor",
            "geometry": {"x_ft": 0.0, "y_ft": 0.0, "width_ft": 20.0, "depth_ft": 16.0}}
    wing = {"id": "wing", "name": "Wing", "type": "kitchen",
            "geometry": {"x_ft": 20.0, "y_ft": 4.0, "width_ft": 10.0, "depth_ft": 8.0}}
    envs = {"main": (0.0, 0.0, 20.0, 16.0), "wing": (20.0, 4.0, 30.0, 12.0)}
    return [main, wing], envs


def test_the_run_another_room_stands_against_is_kept_with_its_wall_and_a_pier():
    rooms, envs = _two_elements()
    spans = OP.adjoining_spans(rooms, 20.0, 16.0, envs, 1.0)
    got = {key: (span, what) for key, span, what in spans}
    assert set(got) == {("main", "E"), ("wing", "W")}
    # the wing's own extent, widened by the 1 ft wall and the minimum solid either side
    pad = 1.0 + OP.MIN_SOLID_FT
    assert got[("main", "E")][0] == pytest.approx((4.0 - pad, 12.0 + pad))
    assert "Wing" in got[("main", "E")][1] and "stands against this wall" in got[("main", "E")][1]
    # the wing's west wall is wholly against the main room
    assert got[("wing", "W")][0] == pytest.approx((4.0 - pad, 12.0 + pad))


def test_a_room_that_only_touches_at_a_corner_or_stands_off_reserves_nothing():
    rooms, envs = _two_elements()
    rooms[1]["geometry"]["y_ft"] = 16.0           # corner to corner
    envs["wing"] = (20.0, 16.0, 30.0, 24.0)
    assert OP.adjoining_spans(rooms, 20.0, 16.0, envs, 1.0) == []
    rooms, envs = _two_elements()
    rooms[1]["geometry"]["x_ft"] = 27.0           # a 7 ft gap: a detached wing
    envs["wing"] = (27.0, 4.0, 37.0, 12.0)
    assert OP.adjoining_spans(rooms, 20.0, 16.0, envs, 1.0) == []


def test_a_window_and_a_door_are_seated_clear_of_the_adjoining_room_or_refused_by_name():
    plan = json.loads((ROOT / "plans" / "tidewater-georgian-careful.json").read_text())
    sol = G.solve(plan, engine="heuristic")
    by = {r["id"]: r for lv in sol["levels"] for r in lv["rooms"]}
    # the premise: the back hall is the hyphen and stands against the main block's west wall
    hall, block = by["backhall"]["geometry"], sol["footprint"]
    assert hall["x_ft"] + hall["width_ft"] == pytest.approx(0.0)
    lo, hi = hall["y_ft"], hall["y_ft"] + hall["depth_ft"]
    west = [r for r in sol["levels"][0]["rooms"]
            if r.get("geometry") and abs(r["geometry"]["x_ft"]) < 0.05 and not r.get("block")
            and not r.get("hyphen")]
    assert west, "no main-block room stands on the west wall"
    seen = 0
    for r in west:
        for wn in r.get("windows", []):
            if wn.get("wall") != "W":
                continue
            for p in wn.get("positions_ft") or []:
                seen += 1
                half = (wn.get("width_ft") or 3.0) / 2
                assert p + half <= lo or p - half >= hi, (r["id"], p, (lo, hi))
            for part in ([wn["unplaced"]] if wn.get("unplaced") else []) + list(wn.get("parts") or []):
                seen += 1
    assert seen, "no west window was seated or refused; the rule was not exercised"
    assert sol["opening_report"]["adjoining_runs"] > 0
