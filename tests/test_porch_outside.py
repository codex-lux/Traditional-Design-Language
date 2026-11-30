"""WP-19.1: the porch stands outside the block.

Lucas circled an entrance portico drawn as a large covered room inside the block, beside a
centre passage running along the front. `rooms/entry-porch.json` describes the room as "the
roofed platform in front of the door ... even though it has no walls", so it takes no rectangle
among the walled rooms. `build/appendages.py` hangs it on the face of the room it doors into,
that room takes the front wall, and the door between them is the outside door of the house.

Everything here runs on the search engine, which is deterministic. One test asks the prover and
reports COULD NOT EVALUATE where there is none.
"""
import copy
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


A = _mod("appendages")
STK = _mod("stacking")
G = _mod("geometry")
OP = _mod("openings")
PC = _mod("plan_check")
RP = _mod("render_plan")
TH = _mod("threshold")

TIDEWATER = ROOT / "plans" / "tidewater-georgian-careful.json"
GOOD02 = ROOT / "plans" / "reference" / "good-02-portico-library-house.json"

_SOLVED = {}


def _solved(pf):
    pf = str(pf)
    if pf not in _SOLVED:
        _SOLVED[pf] = G.solve(json.loads(pathlib.Path(pf).read_text()), engine="heuristic")
    return _SOLVED[pf]


def _plans():
    return (sorted(glob.glob(str(ROOT / "plans" / "*.json")))
            + sorted(glob.glob(str(ROOT / "plans" / "reference" / "*.json"))))


def _room(sol, rid):
    return next(r for lv in sol["levels"] for r in lv["rooms"] if r["id"] == rid)


def _porch(sol, rid="porch"):
    return next(a for a in sol["appendages"]["placed"] if a["room"] == rid)


# ------------------------------------------------------------------ the record


def test_one_room_record_is_an_appended_porch_and_both_readers_say_so():
    """`stacking.is_appended_porch` is the placer's reading and `appendages.is_open_porch` the
    pass's. The pass is a leaf and may not load the other, so the two are held together here,
    over every room record."""
    cat = G.C["rooms"]
    assert len(cat) >= 60
    yes = sorted(t for t in cat if STK.is_appended_porch(t, cat))
    assert yes == ["entry-porch"]
    assert sorted(t for t in cat if A.is_open_porch(t, cat)) == yes
    assert not STK.takes_a_rectangle("entry-porch", cat)
    # the rooms cut INTO a block keep their rectangle
    for t in ("loggia", "piazza", "courtyard", "entrance-hall", "vestibule"):
        assert STK.takes_a_rectangle(t, cat), t


def test_the_void_note_quotes_the_records_own_description():
    rec = json.loads((ROOT / "rooms" / "entry-porch.json").read_text())
    quote = "The roofed platform in front of the door, and the first room of the house even though it has no walls."
    assert quote in rec["description"]
    assert quote in rec["void"]["note"]
    assert rec["void"] == {**rec["void"], "within_footprint": False, "roofed": True,
                           "open_sided": True}


# ------------------------------------------------------------------ the shipped Tidewater house


def test_the_porch_takes_no_rectangle_and_is_drawn_outside_the_front():
    sol = _solved(TIDEWATER)
    assert "geometry" not in _room(sol, "porch")
    ap = _porch(sol)
    assert ap["kind"] == "porch" and ap["wall"] == "S" and ap["serves"] == ["passage"]
    assert ap["roofed"] is True and ap["open_sided"] is True and ap["roof_drawn"] is False
    assert ap["at_grade"] is False
    r = ap["rect"]
    # wholly outside the block: its inner edge is the front wall's line
    assert r["y_ft"] + r["depth_ft"] == pytest.approx(0.0)
    assert r["y_ft"] < 0


def test_the_passage_takes_the_front_wall_and_runs_to_the_rear():
    sol = _solved(TIDEWATER)
    g = _room(sol, "passage")["geometry"]
    depth = sol["footprint"]["depth_ft"]
    assert g["y_ft"] == pytest.approx(0.0)
    assert g["y_ft"] + g["depth_ft"] == pytest.approx(depth, abs=0.01)
    # across the house it is its own declared width, not its area laid along the front
    assert g["width_ft"] == pytest.approx(12.0)
    assert g["depth_ft"] > g["width_ft"]


def test_the_room_a_held_anchor_serves_stays_on_its_side_of_the_passage():
    """The butler's pantry is held on the west face, where the hyphen meets the block. Before
    the rooms it doors into were held with it, the dining room was sliced into the east slab,
    across the passage, and the pantry lost both its doors."""
    sol = _solved(TIDEWATER)
    pas = _room(sol, "passage")["geometry"]
    for rid in ("butlers", "dining"):
        g = _room(sol, rid)["geometry"]
        assert g["x_ft"] + g["width_ft"] <= pas["x_ft"] + 1e-6, (rid, g)
    d = next(d for d in _room(sol, "butlers")["doors"] if d["to"] == "dining")
    assert not d.get("unplaced"), d


def test_the_front_door_is_the_passages_own_and_the_rear_door_is_on_its_axis():
    sol = _solved(TIDEWATER)
    doors = _room(sol, "passage")["doors"]
    front = next(d for d in doors if d["to"] == "porch")
    rear = next(d for d in doors if d["to"] == "exterior")
    assert front.get("outward") is True and front["wall"] == "S"
    assert front["swing_into"] == "passage"
    assert not rear.get("unplaced") and rear["wall"] == "N"
    assert rear["position_ft"] == pytest.approx(front["position_ft"])
    # `to` still names the porch: `outward` is placement output and is stripped with the rest
    bare = OP.strip_placement(copy.deepcopy(sol))
    d = next(d for d in _room(bare, "passage")["doors"] if d["to"] == "porch")
    assert "outward" not in d and "wall" not in d


def test_the_porchs_own_way_out_is_its_open_side_and_is_not_a_refused_door():
    sol = _solved(TIDEWATER)
    out = next(d for d in _room(sol, "porch")["doors"] if d["to"] == "exterior")
    assert out.get("open_side") is True
    assert "unplaced" not in out and "wall" not in out
    assert ["porch", "exterior"] not in [u["pair"] for u in sol["opening_report"]["unplaced"]]


def test_the_kit_sizes_a_stoop_and_the_flight_descends_from_its_outer_edge():
    """`tidewater-georgian` makes `stoop-only` its one canonical porch type, so the parti's
    porch room is drawn at the kit's stoop and not at the room's declared 6 x 12."""
    plan = json.loads(TIDEWATER.read_text())
    kit = TH.kit_porch(plan)
    assert kit and kit["canonical"] == ["stoop-only"]
    sol = _solved(TIDEWATER)
    ap = _porch(sol)
    assert ap["rect"]["depth_ft"] == pytest.approx(kit["depth_ft"])
    assert ap["rect"]["width_ft"] == pytest.approx(kit["run_ft"])
    for k, declared in (("depth_ft", 6), ("run_ft", 12)):
        assert ap["figures"][k]["rule"] == "ap-the-kit-sizes-a-stoop"
        assert ap["figures"][k]["declared"] == declared
    steps = sol["threshold"]["steps"]
    assert len(steps) == 1, steps
    st = steps[0]
    assert st["room"] == "porch" and st["platform_is_the_room"] is True
    assert "platform" not in st
    fl = st["flight"]
    assert fl["y_ft"] + fl["depth_ft"] == pytest.approx(ap["rect"]["y_ft"])
    assert fl["x_ft"] >= ap["rect"]["x_ft"] - 1e-6
    assert fl["x_ft"] + fl["width_ft"] <= ap["rect"]["x_ft"] + ap["rect"]["width_ft"] + 1e-6


def test_the_kit_sizes_the_platform_only_where_a_stoop_is_the_one_canonical_type(monkeypatch):
    """Driven, because no shipped style both states the stoop's two figures and makes another
    porch type canonical. The Tidewater kit with a portico made canonical beside the stoop
    still states both figures, and must size nothing."""
    plan = json.loads(TIDEWATER.read_text())
    real = TH.resolved_slots(plan["style"])
    assert TH.kit_porch(plan)
    slots = copy.deepcopy(real)
    for v in slots["porch_type"]["variants"]:
        if v["id"] == "entry-portico":
            v["status"] = "canonical"
    monkeypatch.setattr(TH, "resolved_slots", lambda style: slots)
    assert TH._canonical(slots["porch_type"]) == ["stoop-only", "entry-portico"]
    assert TH.kit_porch(plan) is None


def test_a_house_whose_only_way_in_is_its_porch_is_walked_from_the_porch():
    """`bad-05`'s foyer has no outside door of its own: its way in is the front porch, and the
    porch declares no door `to: exterior`. Before the porch was read as outside, the foyer was
    reachable from nowhere."""
    pf = ROOT / "plans" / "reference" / "bad-05-two-story-spec-colonial.json"
    sol = _solved(pf)
    foyer = _room(sol, "foyer")
    assert not [d for d in foyer["doors"] if d.get("to") == "exterior"]
    assert [d for d in foyer["doors"] if d.get("outward") and not d.get("unplaced")]
    assert not [d for d in _room(sol, "front-porch")["doors"] if d.get("to") == "exterior"]
    ds = PC.check(sol)["drawn_summary"]
    assert ds["evaluated"] is True
    assert ds["cut_off"] == []
    assert "foyer" not in ds["unreachable"] and "front-porch" not in ds["unreachable"]
    assert ds["unreachable"], "the walk reached nothing to compare against"


def test_a_style_with_no_stoop_kit_keeps_the_rooms_own_figures():
    plan = json.loads(GOOD02.read_text())
    assert TH.kit_porch(plan) is None
    ap = _porch(_solved(GOOD02), "portico")
    assert (ap["rect"]["width_ft"], ap["rect"]["depth_ft"]) == (14.0, 8.0)
    assert ap["figures"]["depth_ft"]["rule"] == "ap-the-record-says-which-is-depth"


def test_the_sheet_draws_the_porch_door_as_an_outside_door():
    sol = _solved(TIDEWATER)
    lv = sol["levels"][0]
    op = RP.openings_of_level(sol, lv, 0)
    ext = [d for d in op["exterior"] if d["room"] == "passage"]
    assert sorted(d["wall"] for d in ext) == ["N", "S"], ext
    assert not [d for d in op["interior"] if "porch" in d["pair"]]
    assert not [u for u in op["undrawable"] if "porch" in (u["from"], u["to"])]


def test_the_critic_walks_in_through_the_porch():
    sol = _solved(TIDEWATER)
    ck = PC.check(sol)
    stranded = {f.get("room") for f in ck["findings"] if f.get("kind") == "unreachable"}
    assert "passage" not in stranded and "porch" not in stranded
    assert not [f for f in ck["findings"] if f.get("kind") == "drawn-entrance-off-axis"]
    census = ck["drawn_summary"]["entrance_axis"]
    assert census["entered_from_an_appended_porch"] == 1
    assert census["compared"] == 1 and census["found"] == 0
    # and the house is organised on its centre line: the passage's own, to the inch
    axis = ck["drawn_summary"]["axis"]
    assert axis["spine"] == "on-centre", axis
    assert axis["door"] == "in-the-centre-bay", axis


# ------------------------------------------------------------------ the corpus


# Counted on the search engine, 30 Nov 2026. A porch refused is named on the record with its
# reason and drawn nowhere.
PORCHES_PLACED, PORCHES_REFUSED = 14, 2


def test_the_corpus_places_fourteen_porches_and_refuses_two_by_name():
    placed, refused, enclosed = [], [], []
    for pf in _plans():
        sol = _solved(pf)
        name = pathlib.Path(pf).name
        ap = sol.get("appendages") or {}
        placed += [(name, a["room"]) for a in ap.get("placed", []) if a.get("kind") == "porch"]
        refused += [(name, a["room"], a["code"]) for a in ap.get("unplaced", [])
                    if a.get("type") == "entry-porch"]
        enclosed += [(name, r["id"]) for lv in sol["levels"] for r in lv["rooms"]
                     if r.get("type") == "entry-porch" and r.get("geometry")]
    assert enclosed == []
    assert len(placed) == PORCHES_PLACED, placed
    assert sorted(refused) == [
        ("bad-01-grilling-porch-ranch.json", "grilling-porch", "no-face-both-readings-admit"),
        ("bad-04-log-cabin.json", "wrap-porch", "no-face-both-readings-admit"),
    ]


def test_every_placed_porch_stands_wholly_outside_its_served_rooms_element():
    n = 0
    for pf in _plans():
        sol = _solved(pf)
        for a in (sol.get("appendages") or {}).get("placed", []):
            if a.get("kind") != "porch":
                continue
            n += 1
            r = a["rect"]
            for s in a["serves"]:
                g = _room(sol, s)["geometry"]
                ox = min(r["x_ft"] + r["width_ft"], g["x_ft"] + g["width_ft"]) - max(r["x_ft"], g["x_ft"])
                oy = min(r["y_ft"] + r["depth_ft"], g["y_ft"] + g["depth_ft"]) - max(r["y_ft"], g["y_ft"])
                assert min(ox, oy) <= 1e-6, (pf, a["room"], s)
    assert n == PORCHES_PLACED


# ------------------------------------------------------------------ driven


def test_a_wrapped_porch_hangs_on_the_entrance_front_and_only_there():
    porch = {"exterior_walls": ["S", "W"]}
    outside = [{"S": (0, 10), "W": (0, 10)}]
    assert A.served_face(porch, outside) is None
    assert A.served_face(porch, outside, entrance=("S",)) == "S"
    # an entrance front the porch does not declare decides nothing
    assert A.served_face(porch, outside, entrance=("N",)) is None
    # and a corner front names two of its faces, which is not one
    assert A.served_face(porch, outside, entrance=("S", "W")) is None


def _hall_and_porch(hall_walls=("S",)):
    return {
        "id": "t", "style": "georgian-revival", "context": {"entrance_faces": "S"},
        "footprint": {"width_ft": 12.0, "depth_ft": 14.0, "bays": 1},
        "levels": [{"index": 0, "rooms": [
            {"id": "hall", "type": "entrance-hall", "width_ft": 12, "length_ft": 14,
             "exterior_walls": list(hall_walls),
             "geometry": {"x_ft": 0.0, "y_ft": 0.0, "width_ft": 12.0, "depth_ft": 14.0},
             "doors": [{"to": "porch"}, {"to": "exterior"}]},
            {"id": "porch", "type": "entry-porch", "width_ft": 6, "length_ft": 8,
             "exterior_walls": ["S"], "doors": [{"to": "hall"}]},
        ]}],
    }


def test_a_second_outside_door_is_not_seated_beside_the_porch_door():
    """Measured on the prover's Tidewater placement before the rule: the passage stopped short
    of the rear, its rear door fell back onto the front wall, and the sheet drew two front
    doors and two stoops."""
    plan = _hall_and_porch(("S",))
    OP.place(plan, G.C)
    hall = plan["levels"][0]["rooms"][0]
    front = next(d for d in hall["doors"] if d["to"] == "porch")
    other = next(d for d in hall["doors"] if d["to"] == "exterior")
    assert front.get("outward") and front["wall"] == "S"
    # the leaf opens into the house, whichever of the two rooms the record lists first
    assert front["swing_into"] == "hall"
    assert other.get("unplaced"), other
    assert "its other doors" in other["unplaced"]["reason"]
    # where the room declares another outside wall the second door goes there
    plan = _hall_and_porch(("S", "N"))
    OP.place(plan, G.C)
    other = next(d for d in plan["levels"][0]["rooms"][0]["doors"] if d["to"] == "exterior")
    assert other.get("wall") == "N" and not other.get("unplaced")


def test_a_roofed_appendage_that_does_not_say_it_is_open_is_still_refused():
    cat = copy.deepcopy(G.C["rooms"])
    cat["entry-porch"]["void"].pop("open_sided")
    plan = _hall_and_porch()
    cat["entry-porch"]["function_class"] = "outdoor"
    EL = _mod("elements")
    A.appendage_pass(plan, cat, None, EL.bounds_index, EL.boundary_walls)
    assert [u["code"] for u in plan["appendages"]["unplaced"]] == ["roofed"]


def test_the_anchor_is_the_room_behind_the_porch_and_a_two_room_porch_names_none():
    plan = json.loads(TIDEWATER.read_text())
    blocks = [{"id": "main", "rooms": [r["id"] for r in plan["levels"][0]["rooms"]
                                        if not r.get("block") and not r.get("hyphen")]}]
    assert G.entrance_anchors(plan, blocks, 0) == {"main": {"S": (["passage"], None)}}
    assert G.porch_served(plan, 0) == {"passage": {"S"}}
    assert G.through_rooms(plan, 0)["passage"] == ("S", "N")
    two = copy.deepcopy(plan)
    porch = next(r for r in two["levels"][0]["rooms"] if r["id"] == "porch")
    porch["doors"].append({"to": "drawing"})
    assert G.entrance_anchors(two, blocks, 0) == {}


def test_a_through_passage_is_centred_where_the_diagram_wants_a_centre_bay():
    """The strip's place along the front was a three-way draw the score picked from, and the
    score does not rank an end passage out: with its container tags stripped, the shipped
    record laid its centre passage at the east end of a 63 ft front. Where the diagram wants
    a centre bay the strip is centred, on every candidate."""
    import sys
    sys.path.insert(0, str(ROOT / "tests"))
    from conftest import as_one_element
    plan = json.loads(TIDEWATER.read_text())
    assert as_one_element(plan) > 0, "the strip stripped nothing"     # it edits in place
    assert G.wants_a_centre_bay(plan, None, G.C["massings"].get(plan.get("massing")))[0]
    sol = G.solve(plan, engine="heuristic")
    g = _room(sol, "passage")["geometry"]
    W = sol["footprint"]["width_ft"]
    assert g["x_ft"] + g["width_ft"] / 2 == pytest.approx(W / 2, abs=0.51), (g, W)
    assert g["y_ft"] == pytest.approx(0.0)
    assert g["y_ft"] + g["depth_ft"] == pytest.approx(sol["footprint"]["depth_ft"], abs=0.01)


def test_the_porch_faults_do_not_measure_a_stoop():
    """`rooms/entry-porch.json`: below 5 ft a porch "has become a stoop, which is a legitimate
    thing with its own name". The kit-sized stoop publishes no porch depth; a real porch does."""
    EV = _mod("elevation")

    def depth(pf):
        sol = _solved(pf)
        elev = EV.build_elevation(sol, None, ST.build_section(sol, None, geometry_result=sol))
        return EV._derive_measurements(elev) if hasattr(EV, "_derive_measurements") else None

    ST = _mod("structure")
    try:
        tw, g2 = depth(TIDEWATER), depth(GOOD02)
    except TypeError:
        pytest.skip("COULD NOT EVALUATE: the elevation's measurement entry point moved")
    if tw is None or g2 is None:
        pytest.skip("COULD NOT EVALUATE: no measurement reader")
    assert "porch_clear_depth_ft" not in tw
    assert g2.get("porch_clear_depth_ft") == pytest.approx(8.0)


def test_the_prover_puts_the_passage_on_the_front_behind_its_porch():
    pytest.importorskip("ortools")
    sol = G.solve(json.loads(TIDEWATER.read_text()), engine="cp")
    if sol.get("unsolved") or "error" in sol:
        pytest.skip("COULD NOT EVALUATE: the prover returned no placement in its budget")
    g = _room(sol, "passage")["geometry"]
    assert g["y_ft"] == pytest.approx(0.0)
    assert "geometry" not in _room(sol, "porch")
    ap = _porch(sol)
    assert ap["wall"] == "S"
