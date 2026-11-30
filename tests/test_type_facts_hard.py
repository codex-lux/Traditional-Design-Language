"""WP-13.3 -- the prover learns the type: the four facts as hard, downgradable literals.

Lucas ruled on 15 Sep 2026 that the type's facts become HARD on the prover in a stated
precedence, each downgrade named. This file holds the prover to that: the ladder's order, the
typed downgrade key, each fact's literal on the reference plan, the three states (held /
downgraded / unjudged, and unjudged never held), the relation each literal states held to the
corpus's one spelling of the rule, the objective ranking the candidates, and the budget shares.

Solves are on a SMALL two-storey fixture (one of `geometry_cp`'s own, given an upper floor, a
massing and a fire), not on the shipped plans -- a CP solve of the reference plan is forty
seconds and its status is a fact about this machine's load; every assertion here about a
shipped plan is about the MODEL it is handed, which is deterministic and free.
"""
import copy
import json
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))
import modcache  # noqa: E402

pytest.importorskip("ortools", reason="COULD NOT EVALUATE: the CP-SAT engine needs OR-Tools")
from ortools.sat.python import cp_model  # noqa: E402
from conftest import deterministic_solver  # noqa: E402

GEO = modcache.load("geometry", os.path.join(ROOT, "build", "geometry.py"))
CP = modcache.load("geometry_cp", os.path.join(ROOT, "build", "geometry_cp.py"))
STK = modcache.load("stacking", os.path.join(ROOT, "build", "stacking.py"))
TF = modcache.load("typefacts", os.path.join(ROOT, "build", "typefacts.py"))
HE = modcache.load("hearths", os.path.join(ROOT, "build", "hearths.py"))

TIDEWATER = os.path.join(ROOT, "plans", "tidewater-georgian-careful.json")


def _tidewater():
    return json.load(open(TIDEWATER))


def _model(plan, downgraded=frozenset(), objective=False):
    levels, prep = GEO.prep_rooms(plan)
    fpd = CP._snap_fpd(GEO.derive_footprint(plan, None, prep))
    ew = GEO.entrance_walls(plan)
    m, rooms, reqs = CP._build(plan, prep, fpd, ew, frozenset(downgraded), objective=objective)
    return m, rooms, reqs, fpd, prep


def _two_storey_fixture():
    """`geometry_cp._feasible_fixture` with an upper floor whose rooms stack over the ground,
    a massing that puts its flues on the gable ends, and one stated fire on the parlor's
    declared W wall. Small enough to prove in seconds; every fact is stated on it."""
    p = CP._feasible_fixture()
    p["massing"] = "four-over-four"
    p["levels"][0]["rooms"][2]["hearth"] = [{"wall": "W", "width_in": 40.0}]
    p["levels"].append({"id": "upper", "index": 1, "floor_to_ceiling_ft": 9, "rooms": [
        {"id": "landing", "type": "landing", "width_ft": 8, "length_ft": 12,
         "stacks_over": "hall", "doors": [{"to": "chamber"}, {"to": "chamber2"}]},
        {"id": "chamber", "type": "bedroom", "width_ft": 13, "length_ft": 16,
         "exterior_walls": ["S", "W"], "stacks_over": "parlor", "doors": [{"to": "landing"}]},
        {"id": "chamber2", "type": "bedroom", "width_ft": 12, "length_ft": 14,
         "exterior_walls": ["N"], "stacks_over": "kitchen", "doors": [{"to": "landing"}]},
        # the bath is what lets the upper floor TILE the block: the fixture's footprint is
        # 50 x 12 ft, a bedroom's band (1.35) caps a 12 ft deep chamber at 16 ft wide, so
        # landing + two chambers reach 44 ft of the 50 and the exact-tiling literal was a
        # proven refusal (its core named `L1 element 0`) before this room existed
        {"id": "bath", "type": "bathroom", "width_ft": 8, "length_ft": 10,
         "exterior_walls": ["N", "E"], "doors": [{"to": "landing"}]},
    ]})
    return p


def _kinds(reqs):
    out = {}
    for _b, _t, k, key in reqs.lits:
        out.setdefault(k, []).append(key)
    return out


# ------------------------------------------------------------------ the ladder and the key
def test_the_rank_is_the_ruled_seven_with_the_wall_first_and_the_shape_last():
    """The 5 Sep order at both ends and the 15 Sep sequence between: authored walls, the
    parti's axis, then tiling > declared stacks > bearing continuity > hearth on its flue,
    then the room's own band. Sizes, doors, the entrance and capacity are never here."""
    assert CP._RANK == ("wall", "axis", "tiling", "stack", "bearing", "hearth", "shape")
    assert CP._RANK[0] == "wall" and CP._RANK[-1] == "shape"
    assert CP.TYPE_FACTS == ("tiling", "stack", "bearing", "hearth")
    assert CP._RANK.index("hearth") > CP._RANK.index("wall"), (
        "the hearth's wall must outrank a bare exterior_walls aspiration")
    for never in ("size", "door", "entrance", "void", "wall-soft"):
        assert never not in CP._RANK


def test_a_downgrade_key_carries_its_kind_so_an_axis_release_is_not_a_shape_release():
    """`downgraded` used to hold bare keys read by ARITY, and the axis pin and the shape pin
    share `(level, room)`: releasing the passage's axis read as releasing its proportion band.
    Typed, the two are distinct -- and the premise is asserted first."""
    plan = _tidewater()
    assert CP._dk("axis", (0, "passage")) != CP._dk("shape", (0, "passage"))
    _m, _r, reqs, _f, _p = _model(plan, downgraded={CP._dk("axis", (0, "passage"))})
    kinds = _kinds(reqs)
    assert (0, "passage") in kinds["shape"], "the passage's shape pin was released with its axis"
    assert "axis" not in kinds, "the axis pin was not released"
    _m, _r, reqs2, _f, _p = _model(plan, downgraded={CP._dk("shape", (0, "passage"))})
    kinds2 = _kinds(reqs2)
    assert (0, "passage") not in kinds2["shape"] and (0, "passage") in kinds2["axis"]


def test_every_kind_has_a_label_and_a_wall_keeps_its_old_spelling():
    assert CP._label("wall", (0, "hall", "N")) == "L0 hall N"       # parsed by hard_fact_violations
    assert CP._label("shape", (1, "chamber3")) == "L1 chamber3"
    assert CP._label("stack", (1, "landing")) == "L1 landing"
    assert CP._label("tiling", (0, 0)) == "L0 element 0"
    assert CP._label("bearing", (0, "x")) == "element 0 x"
    assert CP._label("hearth", (0, "dining", "W")) == "L0 dining W"


# ------------------------------------------------------------------ the facts, stated
def test_the_reference_plan_states_all_four_facts_by_key():
    """What the prover is ASKED on the shipped record, which is deterministic and free to
    build. Nothing is unjudged on this record.

    **EVERY COUNT HERE MOVED AT WP-13.5 AND EACH MOVED FOR A DIFFERENT REASON — that is why they
    are re-pinned one by one with the cause on each, instead of the list being replaced.** The
    container edit put the service programme into the dependency the record declares, so the
    ground level is laid into three massing elements where it was one.

    - `tiling` 2 -> 4. The key is `(level, element)` and the literal is stated once per element
      per placed level: level 0 now has three (main, hyphen, dependency) and level 1 still has
      one, because `blocks_for` lays only level 0 into elements.
    - `bearing` 2 -> 6. The key is `(element, axis)` — `_label` spells it `element 0 x` — so
      three elements take two axes apiece. It is NOT per level, which is worth saying because
      the old pair `[(0, 'x'), (0, 'y')]` reads exactly like a per-level key on a two-storey
      house and would have been re-pinned wrong by anyone who assumed it.
    - `stack` 5 -> 4. `hallbath stacks_over powder` is WITHDRAWN by WP-13.5, because the powder
      room is in a single-storey dependency now and no upper room can stand over it. The other
      four are untouched, and each is still one `stacking.lands` product.
    - `hearth` is UNCHANGED at three fires on the two flue walls. The hearths are in the main
      block and the container did not touch them.
    """
    _m, _r, reqs, _f, _p = _model(_tidewater())
    kinds = _kinds(reqs)
    assert kinds["tiling"] == [(0, 0), (0, 1), (0, 2), (1, 0)]
    assert sorted(kinds["stack"]) == sorted([(1, "landing"), (1, "upperpassage"), (1, "primary"),
                                             (1, "primarybath")])
    assert sorted(kinds["bearing"]) == [(0, "x"), (0, "y"), (1, "x"), (1, "y"), (2, "x"), (2, "y")]
    assert sorted(kinds["hearth"]) == [(0, "dining", "W"), (0, "drawing", "W"), (0, "library", "E")]
    assert reqs.unjudged == []
    # The premise the four counts above rest on, asserted rather than assumed: this record really
    # does state a three-element ground floor. Without it a reader would have no way to tell a
    # tiling literal per element from one per level, which is the mistake the note warns about.
    assert len({k[1] for k in kinds["tiling"] if k[0] == 0}) == 3, (
        "the shipped record no longer lays its ground floor into three massing elements, so "
        "every count in this test is about a different house -- re-read WP-13.5's record edit")


def test_a_fact_the_model_cannot_state_is_unjudged_by_name_and_never_held():
    plan = _tidewater()
    # a fire on a wall the massing puts no flue on
    plan["levels"][0]["rooms"][3]["hearth"][0]["wall"] = "N"        # drawing, W -> N
    _m, _r, reqs, _f, _p = _model(plan)
    assert (0, "drawing", "N") not in _kinds(reqs).get("hearth", [])
    unj = [(k, key) for k, key, why in reqs.unjudged]
    assert ("hearth", (0, "drawing", "N")) in unj
    why = next(w for k, key, w in reqs.unjudged if key == (0, "drawing", "N"))
    assert "flues on E/W" in why and "not this model's fact" in why
    # no massing at all: every fire is unjudged with THAT reason
    plan = _tidewater()
    del plan["massing"]
    _m, _r, reqs, _f, _p = _model(plan)
    assert "hearth" not in _kinds(reqs)
    assert len([1 for k, _key, _w in reqs.unjudged if k == "hearth"]) == 3
    assert all("names no massing" in w for k, _key, w in reqs.unjudged if k == "hearth")
    # a stack whose target is not on the level below
    plan = _tidewater()
    plan["levels"][1]["rooms"][0]["stacks_over"] = "no-such-room"    # landing
    _m, _r, reqs, _f, _p = _model(plan)
    assert (1, "landing") not in _kinds(reqs)["stack"]
    assert ("stack", (1, "landing")) in [(k, key) for k, key, _w in reqs.unjudged]
    # the framing catalogue unreadable: no capacity, no bearing fact
    saved = CP._span_capacity
    CP._span_capacity = lambda plan: None
    try:
        _m, _r, reqs, _f, _p = _model(_tidewater())
    finally:
        CP._span_capacity = saved
    assert "bearing" not in _kinds(reqs)
    assert any(k == "bearing" and "catalogue" in w for k, _key, w in reqs.unjudged)
    # and every refusal reaches the notes the record prints
    assert any("COULD NOT BE STATED" in n for n in reqs.notes)


def test_the_capacity_is_read_the_way_span_check_decides_it():
    """`_span_capacity` mirrors `structure.span_check`: 20 ft for a timber-bay style, the
    joist table's deepest member otherwise. Held to the table rather than to a number."""
    ST = modcache.load("structure", os.path.join(ROOT, "build", "structure.py"))
    tbl = ST.load_construction()["floor"]["light_frame_joist_spans"]
    assert CP._span_capacity({"style": "tidewater-georgian"}) == 20.0
    assert "tidewater-georgian" in ST._timber_bay_applies_to()
    assert CP._span_capacity({"style": "georgian-colonial-american"}) == max(
        m["max_clear_span_ft"] for m in tbl)
    assert "georgian-colonial-american" not in ST._timber_bay_applies_to()


# ------------------------------------------------------------------ the relations, driven
def _assume_only(m, reqs, kinds_and_keys):
    """Clear every assumption and assert only the literals named -- so a constraint can be
    driven against its own literal with nothing else hard but the model's plain facts."""
    m.ClearAssumptions()
    keep = [lit for lit, _t, k, key in reqs.lits if (k, key) in kinds_and_keys]
    assert len(keep) == len(kinds_and_keys), (kinds_and_keys, _kinds(reqs))
    m.AddAssumptions(keep)


def _solve(m, det_seconds=5.0):
    # deterministic time, never the wall clock (WP-16.8 §X.12): the largest need measured here is
    # 0.28 units, an INFEASIBLE proof, which a loaded clock could cut to UNKNOWN
    s = deterministic_solver(det_seconds)
    return s.Solve(m), s


def test_the_stack_literal_states_the_relation_stacking_lands_judges():
    """Under the literal the smaller of the two DRAWN rectangles lies at least
    `stacking.LANDS_FRACTION` inside the larger -- the rule itself, not the full-containment
    proxy (which was measured jointly infeasible on the reference plan while the rule is not).
    Driven three ways on the chamber over the parlor, with only this literal asserted: pushed
    entirely clear of the parlor it is INFEASIBLE; pushed 1 ft past the parlor's east face on
    one axis (12 x 8 of 13 x 8 inside, 92%) it is ADMITTED -- the proxy would have refused
    it, so this row is the discriminator between the two statements; and pushed 2 ft past the
    same face (11 x 8 of 13 x 8, 85%) it is refused. The fraction is asserted to be READ off
    stacking.py, and every admitted placement is re-judged by `stacking.lands` itself."""
    assert CP.STK is STK or CP.STK.LANDS_FRACTION == STK.LANDS_FRACTION
    assert CP._ceil_scaled(STK.LANDS_FRACTION) == (100, 90), "the premise: the rule is 90%"
    src = open(os.path.join(ROOT, "build", "geometry_cp.py"), encoding="utf-8").read()
    assert "STK.LANDS_FRACTION" in src and "0.9" not in src[src.index("def _lands_literal"):
                                                            src.index("def _span_capacity")]
    plan = _two_storey_fixture()
    # the fixture's block is 50 x 12 ft, so every drive keeps both rooms inside 12 ft of depth
    # AND leaves the ground's hard coverage floor a strip the porch can fill: the parlor is
    # held at 14 x 8 from y = 4 and the chamber at 13 x 8 (104 sf, the smaller of the two)
    # WP-19.1 (30 Nov 2026): the drives are re-cut for the block the fixture has now. Its entry
    # porch is appended outside the block, so the ground programme is 60 sf smaller and the
    # footprint is 50 x 11 ft where it was 50 x 12; and there is no porch on the ground floor
    # to fill a strip. The old drives held the parlor at 14 x 8 from y = 4, which no longer
    # fits in 11 ft, and any 8 ft room leaves a 3 ft strip nothing can fill, so every case
    # was refused by containment and coverage before the literal was read (the discriminator's
    # own "is blind" assertion said so). Both rooms take the block's whole depth instead: the
    # parlor 14 x 11 from y = 0 and the chamber 13 x 11 (143 sf, still the smaller). The three
    # fractions are the same three, because the protrusion is along x alone: clear, 12 of 13
    # (92%), 11 of 13 (85%).
    def _sizes(ch, pa, m):
        assert _f["H"] == 11.0, f"the fixture's block is {_f['W']} x {_f['H']}; re-cut the drives"
        m.Add(pa["w"] == 14), m.Add(pa["h"] == 11), m.Add(pa["y"] == 0)
        m.Add(ch["w"] == 13), m.Add(ch["h"] == 11)
    cases = (
        ("clear of the parlor",
         lambda ch, pa, m: (_sizes(ch, pa, m), m.Add(ch["x"] >= pa["x"] + pa["w"])),
         cp_model.INFEASIBLE),
        # 1 ft past the parlor's east face, inside it in y: 12 x 8 of 13 x 8 = 92%, LANDS
        ("1 ft past on one axis",
         lambda ch, pa, m: (_sizes(ch, pa, m), m.Add(ch["x"] + ch["w"] == pa["x"] + pa["w"] + 1),
                            m.Add(ch["y"] == pa["y"])),
         None),
        # 2 ft past the same face: 11 x 8 of 13 x 8 = 85%, refused (a y-protrusion on this
        # 12 ft block leaves a 2 ft strip no room's side floor can fill, so the ground's hard
        # coverage floor refuses it before the literal can -- measured, and not used)
        ("2 ft past on one axis",
         lambda ch, pa, m: (_sizes(ch, pa, m), m.Add(ch["x"] + ch["w"] == pa["x"] + pa["w"] + 2),
                            m.Add(ch["y"] == pa["y"])),
         cp_model.INFEASIBLE),
    )
    for label, drive, want in cases:
        m, rooms, reqs, _f, _p = _model(plan)
        _assume_only(m, reqs, {("stack", (1, "chamber"))})
        ch, pa = rooms[(1, "chamber")], rooms[(0, "parlor")]
        drive(ch, pa, m)
        st, s = _solve(m)
        if want is None:
            assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), label
            a = tuple(s.Value(ch[k]) for k in ("x", "y", "w", "h"))
            b = tuple(s.Value(pa[k]) for k in ("x", "y", "w", "h"))
            assert STK.lands(a, b), (label, a, b)
        else:
            assert st == want, (label, cp_model.CpSolver().StatusName(st))
            # and the discriminator is not blind: with the literal dropped the drive is admitted
            m2, rooms2, reqs2, _f, _p = _model(plan)
            _assume_only(m2, reqs2, set())
            drive(rooms2[(1, "chamber")], rooms2[(0, "parlor")], m2)
            st2, s2 = _solve(m2)
            assert st2 in (cp_model.OPTIMAL, cp_model.FEASIBLE), f"{label}: the discriminator is blind"
            a = tuple(s2.Value(rooms2[(1, "chamber")][k]) for k in ("x", "y", "w", "h"))
            b = tuple(s2.Value(rooms2[(0, "parlor")][k]) for k in ("x", "y", "w", "h"))
            assert not STK.lands(a, b), (label, a, b)


def test_the_proportion_ceiling_is_stated_to_the_hundredth():
    """The pre-existing red on main: `int(round(1.35 * 10))` is 14, so a bedroom at exactly
    1.40 to 1 (chamber3 drawn 21 x 15 on the reference plan) satisfied its own 1.35 pin.
    Driven on the chamber (a bedroom, band 1.35) at sizes the fixture's 12 ft deep block
    admits: 11 x 8 (1.375) is refused under the pin and 10 x 8 (1.25) is admitted. Under the
    old rounding 1.375 <= 1.4 passed."""
    # `_BAND_Q`, not `RATIO_SCALE`: the two parallel lines found this defect independently and
    # named the constant differently, and the merge kept ONE name (main's). `_ceil_scaled`
    # survives because `_lands_literal` calls it for a different quantity; see the constant.
    assert CP._BAND_Q == 100 and CP._ceil_scaled(1.35) == (100, 135)
    assert CP._ceil_scaled(1.35, 10) == (10, 14), "the defect's own rounding, stated explicitly"
    band, _src = GEO.shape_band("bedroom")
    assert band == 1.35, "the premise: a bedroom's own ceiling is 1.35"
    # WP-19.1 (30 Nov 2026): 11 x 8 and 10 x 8 became 15 x 11 and 14 x 11. The fixture's block
    # is 50 x 11 ft now (its porch is outside it), and an 8 ft deep chamber leaves a 3 ft strip
    # the upper floor cannot fill, so both old drives were refused whatever the pin said. At the
    # block's full depth 15 x 11 is 1.364 to 1, over 1.35 and under the old rounding's 1.4, and
    # 14 x 11 is 1.273. The refused drive is also run with the pin unassumed and must be
    # admitted there, so the refusal is the pin's and not the block's.
    assert 15 / 11 > band and 15 / 11 <= 1.4 and 14 / 11 <= band, "the drives straddle the two roundings"
    for w, h, want in ((15, 11, cp_model.INFEASIBLE), (14, 11, None)):
        m, rooms, reqs, _f, _p = _model(_two_storey_fixture())
        _assume_only(m, reqs, {("shape", (1, "chamber"))})
        m.Add(rooms[(1, "chamber")]["w"] == w)
        m.Add(rooms[(1, "chamber")]["h"] == h)
        st, _s = _solve(m)
        if want is None:
            assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), (w, h)
        else:
            assert st == want, (w, h)
            m2, rooms2, reqs2, _f, _p = _model(_two_storey_fixture())
            _assume_only(m2, reqs2, set())
            m2.Add(rooms2[(1, "chamber")]["w"] == w)
            m2.Add(rooms2[(1, "chamber")]["h"] == h)
            assert _solve(m2)[0] in (cp_model.OPTIMAL, cp_model.FEASIBLE), (
                f"{w} x {h} is refused with the pin unassumed: the drive is blind")


def test_the_tiling_literal_is_exact_and_the_capacity_floor_stands_beneath_it():
    """`TILING` is 1.0 and is the fact; `COVERAGE` is 0.97 and is the floor infeasibility is
    measured against. Driven: under the tiling literal a 1 sf hole is refused; with the
    literal dropped the same hole is admitted (the floor is 3%)."""
    assert CP.TILING == 1.0 and CP.COVERAGE == 0.97
    plan = _two_storey_fixture()
    for keep, want in (({("tiling", (0, 0))}, cp_model.INFEASIBLE), (set(), None)):
        m, rooms, reqs, fpd, prep = _model(plan)
        _assume_only(m, reqs, keep)
        Wi, Hi = int(round(fpd["W"])), int(round(fpd["H"]))
        m.Add(sum(rooms[(0, r["id"])]["a"] for r in prep[0]) <= Wi * Hi - 1)
        st, _s = _solve(m)
        if want is None:
            assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE)
        else:
            assert st == want


def test_the_bearing_literal_states_continuity_and_capacity():
    """Driven on the fixture. RE-CUT AT PHASE 17 (29 Oct 2026) TO THE RULED FACT: capacity is a
    SOFT charge now and the hard literal is continuity over each upper wall's whole run plus at
    least one upper bearing line (rulings 2 and 8, WP-17.4). So the name is kept and the halves
    are what the rulings say. Capacity: with no room edge of either storey on any inner x grid
    line the block is one clear span wider than the capacity, and under the x literal alone that
    is ADMITTED -- capacity refuses nothing. At least one upper bearing line: with both axis
    literals held and no room edge on ANY inner grid line, refused; admitted with the literals
    dropped. Continuity: an upper edge on a grid line with no ground edge on it is refused, and
    admitted with the literal dropped. The premise (the block is wider than the capacity) is
    asserted."""
    plan = _two_storey_fixture()
    m, rooms, reqs, fpd, prep = _model(plan)
    cap = CP._span_capacity(plan)
    bay = int(round(fpd["bay"]))
    inner = list(range(bay, int(round(fpd["W"])), bay))
    inner_y = list(range(bay, int(round(fpd["H"])), bay))
    assert fpd["W"] > cap and inner, (fpd, cap)
    # capacity: no longer hard (ruling 2), so the x literal alone admits a clear span over it
    _assume_only(m, reqs, {("bearing", (0, "x"))})
    for (lvl, rid), v in rooms.items():
        for L in inner:
            m.Add(v["x"] != L)
            m.Add(v["x"] + v["w"] != L)
    st, _s = _solve(m)
    assert st in (cp_model.OPTIMAL, cp_model.FEASIBLE), "capacity refuses under the bearing literal"
    # at least one upper bearing line (ruling 2): both axis literals held, no edge on any inner line
    def _no_inner_edge(mm, rr):
        for (lvl, rid), v in rr.items():
            for L in inner:
                mm.Add(v["x"] != L)
                mm.Add(v["x"] + v["w"] != L)
            for L in inner_y:
                mm.Add(v["y"] != L)
                mm.Add(v["y"] + v["h"] != L)
    both = {("bearing", (0, "x")), ("bearing", (0, "y"))}
    m1, rooms1, reqs1, _f, _p = _model(plan)
    _assume_only(m1, reqs1, both)
    _no_inner_edge(m1, rooms1)
    st1, _s = _solve(m1)
    assert st1 == cp_model.INFEASIBLE, "an upper floor with no bearing line at all is admitted"
    m2, rooms2, reqs2, _f, _p = _model(plan)
    _assume_only(m2, reqs2, set())
    _no_inner_edge(m2, rooms2)
    st2, _s = _solve(m2)
    assert st2 in (cp_model.OPTIMAL, cp_model.FEASIBLE), "the one-bearing-line discriminator is blind"
    # continuity: the landing's west edge on the first grid line, no ground edge on it
    L = inner[0]
    m3, rooms3, reqs3, _f, _p = _model(plan)
    _assume_only(m3, reqs3, {("bearing", (0, "x"))})
    m3.Add(rooms3[(1, "landing")]["x"] == L)
    for (lvl, rid), v in rooms3.items():
        if lvl == 0:
            m3.Add(v["x"] != L)
            m3.Add(v["x"] + v["w"] != L)
    st3, _s = _solve(m3)
    assert st3 == cp_model.INFEASIBLE
    m4, rooms4, reqs4, _f, _p = _model(plan)
    _assume_only(m4, reqs4, set())
    m4.Add(rooms4[(1, "landing")]["x"] == L)
    for (lvl, rid), v in rooms4.items():
        if lvl == 0:
            m4.Add(v["x"] != L)
            m4.Add(v["x"] + v["w"] != L)
    st4, _s = _solve(m4)
    assert st4 in (cp_model.OPTIMAL, cp_model.FEASIBLE), "the continuity discriminator is blind"


def test_the_hearth_literal_pins_the_fires_wall_to_the_face_and_outranks_the_wall_pin():
    plan = _two_storey_fixture()
    m, rooms, reqs, _f, _p = _model(plan)
    assert _kinds(reqs)["hearth"] == [(0, "parlor", "W")]
    _assume_only(m, reqs, {("hearth", (0, "parlor", "W"))})
    m.Add(rooms[(0, "parlor")]["x"] >= 1)
    st, _s = _solve(m)
    assert st == cp_model.INFEASIBLE
    # the same pin with the parlor's declared W wall released and the hearth held: the wall
    # is still pinned, which is what ranking the hearth above the wall means
    m2, rooms2, reqs2, _f, _p = _model(plan, downgraded={CP._dk("wall", (0, "parlor", "W")),
                                                          CP._dk("wall", (0, "parlor", "S"))})
    assert (0, "parlor", "W") not in _kinds(reqs2).get("wall", [])
    _assume_only(m2, reqs2, {("hearth", (0, "parlor", "W"))})
    m2.Add(rooms2[(0, "parlor")]["x"] >= 1)
    st2, _s = _solve(m2)
    assert st2 == cp_model.INFEASIBLE


def test_a_released_fact_keeps_its_charge_in_the_objective():
    """A downgraded stack, bearing axis or hearth is scored as the search scores it rather
    than forgotten: the objective gains terms and the notes say the charge."""
    plan = _two_storey_fixture()
    held, _r, _q, _f, _p = _model(plan, objective=True)
    n_held = len(held.Proto().objective.vars)
    for kind, key, phrase in (("stack", (1, "chamber"), f"{GEO.STACK_W:g} points"),
                              ("bearing", (0, "x"), f"{GEO.SPAN_W:g} points"),
                              ("hearth", (0, "parlor", "W"), "14 points")):
        m, _r, reqs, _f, _p = _model(plan, downgraded={CP._dk(kind, key)}, objective=True)
        assert key not in _kinds(reqs).get(kind, []), kind
        assert any(phrase in n and "downgraded" in n for n in reqs.notes), (kind, reqs.notes)
        if kind == "bearing":
            # PHASE 17 (29 Oct 2026, ruling 2): the capacity charge is in the objective whether the
            # bearing fact is held OR released, so releasing it adds none -- and must remove none
            assert len(m.Proto().objective.vars) >= n_held, "a released bearing dropped its charge"
            continue
        assert len(m.Proto().objective.vars) > n_held, f"a released {kind} adds no charge"


# ------------------------------------------------------------------ a solve, end to end
@pytest.fixture(scope="module")
def solved():
    GEO._SOLVE_CACHE.clear()
    out = GEO.solve(_two_storey_fixture(), None, 80, engine="cp", time_limit_s=40)
    if "error" in out:
        pytest.skip(f"COULD NOT EVALUATE: the fixture did not prove on this machine: {out['error']}")
    return out


def test_the_fixture_proves_and_the_verifier_agrees_fact_for_fact(solved):
    """The measured end state of the fixture (1.1 s on a quiet core): the ladder released, by
    proof, the walls, then bearing, tiling, stacks and the shape band -- and the reinstatement
    pass won back the stacks (all three, as one kind), the tiling (both levels), seven of the
    eight shape pins, and left `element 0 x` REFUSED BY PROOF: a 50 ft front over a 24 ft
    capacity needs an on-grid wall on both storeys at 10, 20, 30 or 40, and the porch, hall,
    parlor and kitchen cannot make one inside their own size floors and bands. The y axis
    holds vacuously (12 ft deep, no window over 24 ft). So this fixture exercises BOTH branches
    of the bearing fact and every other fact HELD -- and the point of the test is the agreement:
    what the model calls held the leaf verifies held, what the model refused the leaf does not
    call held, and no fact is held by absence."""
    sv = solved["geometry_report"]["solver"]
    assert sv["engine"] == "cp-sat"
    facts = sv["facts"]
    # `proven` and `carried` are the account's own split of what it downgraded (the audit of
    # Phase 17, finding 14): empty here, because nothing is downgraded
    assert facts["tiling"] == {"held": ["L0 element 0", "L1 element 0"], "downgraded": [],
                               "unjudged": [], "status": "held", "proven": [], "carried": []}
    assert facts["stack"]["held"] == ["L1 chamber", "L1 chamber2", "L1 landing"]
    assert facts["stack"]["status"] == "held"
    assert facts["hearth"] == {"held": ["L0 parlor W"], "downgraded": [], "unjudged": [],
                               "status": "held", "proven": [], "carried": []}
    # RE-CUT AT PHASE 17 (29 Oct 2026). `element 0 x` was REFUSED BY PROOF here because the
    # literal carried CAPACITY -- a 50 ft front over a 24 ft capacity needed an on-grid wall on
    # both storeys. Ruling 2 makes capacity a soft charge, still REPORTED, so the x axis is held
    # by continuity and the fixture holds every fact; the verifier agrees, and reports the
    # capacity half downgraded without refusing on it, which is the ruling's whole point.
    assert facts["bearing"] == {"held": ["element 0 x", "element 0 y"], "downgraded": [],
                                "unjudged": [], "status": "held", "proven": [], "carried": []}, facts["bearing"]
    assert not any("COULD NOT BE STATED" in n for n in sv["refinements"])
    # the verifier, reading the placed record alone, agrees fact for fact
    tf = solved["geometry_report"]["type_facts"]
    assert tf["status"] == {"tiling": "held", "stacks": "held", "bearing": "held",
                            "hearth": "held"}, tf["status"]
    assert tf["tiling"]["uncovered_sf"] == 0.0
    assert tf["bearing"]["halves"] == {"continuity": "held", "capacity": "downgraded"}
    assert tf["bearing"]["capacity_refuses"] is False
    assert tf["hearth"]["fires"][0]["inboard_ft"] == 0.0
    kept, broken, unjudged = STK.judge(solved)
    assert (len(kept), len(broken), len(unjudged)) == (3, 0, 0)


def test_a_held_stack_survives_the_absorb_pass(solved):
    """`_absorb` runs after the solve and is outside its proof (the fifth entry of that name in
    geometry_cp.py). Measured before the guard: the landing proved 90% inside the hall came
    off the absorb pass at 83% of it. With a stack or bearing fact HELD the level's proved
    rectangles are left as proved, so the record the verifier reads IS the record the model
    proved. The proved solution is not on the record, so this asserts the consequence the
    guard exists for and the premise that makes it non-vacuous: three claims held, all land."""
    sv = solved["geometry_report"]["solver"]
    assert sv["facts"]["stack"]["held"], "premise: a stack is held on this fixture"
    by = STK.rooms_by_level(solved)
    for rid, so in (("landing", "hall"), ("chamber", "parlor"), ("chamber2", "kitchen")):
        a, b = STK._rect(by[1][rid]), STK._rect(by[0][so])
        assert STK.lands(a, b), (rid, a, b)
    src = open(os.path.join(ROOT, "build", "geometry_cp.py"), encoding="utf-8").read()
    body = src[src.index("def _rects_scored(fpd, vals):"):src.index("def _polish(fpd, hint, budget, tag):")]
    assert 'k in ("bearing", "stack") and key and _dk(k, key) not in downgraded' in body, (
        "the absorb guard no longer keys on a held bearing or stack fact")


def test_the_objective_ranks_the_candidates_and_the_search_score_is_disclosure(solved):
    sv = solved["geometry_report"]["solver"]
    cands = sv["candidates"]
    assert cands and cands[0]["label"] == "hard-only phase A" and cands[0]["objective"] is None
    with_obj = [c["objective"] for c in cands if c["objective"] is not None]
    if not with_obj:
        assert "did not run" in sv["status"] and sv["objective"] is None
        pytest.skip("COULD NOT EVALUATE the ranking: no polish produced a placement on this machine")
    assert sv["objective"] == min(with_obj)
    assert "by the CP objective" in sv["status"]
    assert all("search_score" in c for c in cands)


@pytest.fixture(scope="module")
def solved_on_one_worker():
    """The same fixture on ONE worker (WP-17.5's override) WITH THE LINE GRID OFF, which is the
    formulation that runs the assumption ladder: on four workers the portfolio decides every fact
    HELD first and the ladder never runs, so its rounds can only be read here.

    THE GRID IS OFF BECAUSE THE HARD STEP NOW RUNS ON ONE WORKER TOO (26 Nov 2026) and holds every
    fact of this fixture there, so with it on the ladder is not reached on any worker count. The
    ladder is still what answers a house the hard steps cannot place (every composed diagram proven
    impossible goes through it); this fixture only stopped being one. `tests/test_line_grid.py`
    holds the one-worker hard step itself."""
    import os as _os
    saved = {k: _os.environ.get(k) for k in ("TDL_CP_WORKERS", "TDL_CP_LINE_GRID")}
    _os.environ["TDL_CP_WORKERS"] = "1"
    _os.environ["TDL_CP_LINE_GRID"] = "0"
    try:
        GEO._SOLVE_CACHE.clear()
        out = GEO.solve(_two_storey_fixture(), None, 80, engine="cp", time_limit_s=40)
    finally:
        GEO._SOLVE_CACHE.clear()
        for k, v in saved.items():
            if v is None:
                _os.environ.pop(k, None)
            else:
                _os.environ[k] = v
    if "error" in out:
        pytest.skip(f"COULD NOT EVALUATE: the fixture did not prove on one worker: {out['error']}")
    return out


def test_the_ladder_is_core_guided_and_never_releases_a_kind_its_core_does_not_name(solved_on_one_worker):
    """A conflict core is a set of literals infeasible together with the model's plain facts, so
    releasing a kind the core does not name leaves the core intact: that round proves nothing
    and costs a solve. The first seven-rank ladder released the first LIVE kind in rank order
    whatever the core said, and on the reference plan spent three rounds that way. On the
    fixture every round's note carries how many of the released kind the core named, and it is
    at least one on every round -- under the old rule round 1 would have released the tiling
    (live, rank 2) on a core that named only the bearing."""
    # ON ONE WORKER SINCE PHASE 17 (29 Oct 2026): the portfolio decides this fixture first on
    # four, so the ladder is read where it runs (`solved_on_one_worker`)
    rounds = solved_on_one_worker["geometry_report"]["solver"]["downgrade_rounds"]
    assert not any(r.startswith("portfolio (") for r in rounds), rounds
    # THE REINSTATEMENT PASS WRITES ITS OWN LINE (the audit of Phase 17, 30 Oct 2026, findings 9 and
    # 12): exactly one, after the rounds, and it is not a round -- it releases nothing, it says what
    # the pass offered back. Read apart, so every ROUND line is still held to the shape below.
    passes = [r for r in rounds if r.startswith(CP.REINSTATE_NOTE_PREFIX)]
    assert len(passes) == 1 and rounds[-1] == passes[0], rounds
    rounds = [r for r in rounds if not r.startswith(CP.REINSTATE_NOTE_PREFIX)]
    # WP-19.1 (30 Nov 2026): two rounds, where there were five. The fixture's porch is outside
    # the block, so the upper floor sizes it and it is 50 x 11 ft where it was 50 x 12. At 11 ft
    # deep a bedroom of its programme cannot keep its 1.35 band, so the first core names a shape
    # pin and no wall, and the ladder releases the SHAPE kind first, the highest rank of the
    # seven, with every lower kind still live. The second core names two walls and the walls
    # go. Then every type fact holds and nothing else is released. Identical on three runs on
    # one worker. This is the test's subject in a sharper form than the old fixture gave it:
    # the rank-order rule this replaced would have released the walls in round 0 on a core that
    # did not name one. So the premise is that some round released a kind while a LOWER-ranked
    # kind was still live, and each round is still held to its own core.
    assert len(rounds) >= 2, rounds
    for note in rounds:
        m = re.search(r"released all (\d+) live (\w+) pin\(s\).*?the conflict core named (\d+) of them", note)
        assert m, note
        assert int(m.group(3)) >= 1, f"a kind the core did not name was released: {note[:120]}"
    released = [re.search(r"live (\w+) pin", n).group(1) for n in rounds]
    rank = {k: i for i, k in enumerate(CP._RANK)}
    assert any(rank[released[i]] > rank[later] for i in range(len(released))
               for later in released[i + 1:]), (
        f"every round released the lowest-ranked live kind ({released}), so this fixture cannot "
        f"tell a core-guided ladder from a rank-ordered one")
    assert released[0] == "shape" and "wall" in released, released
    # NOT asserted: that the release order is the rank order. Measured, it is not -- round 1
    # released the bearing (rank 4) on a core that named it and not the tiling (rank 2), and
    # round 2 then released the tiling on a core that did. A core-guided ladder follows the
    # cores, and a core names what the solver happened to prove, so the sequence is the rank
    # order only among the kinds each core names. The first draft of this test asserted the
    # sorted order and went red on the correct behaviour.


def test_the_budget_shares_are_named_once_and_sum_to_one():
    assert abs(GEO.BUDGET_SHARE_FEASIBILITY + GEO.BUDGET_SHARE_REINSTATE
               + GEO.BUDGET_SHARE_POLISH - 1.0) < 1e-9
    src = open(os.path.join(ROOT, "build", "geometry_cp.py"), encoding="utf-8").read()
    for name in ("BUDGET_SHARE_FEASIBILITY", "BUDGET_SHARE_REINSTATE", "BUDGET_SHARE_POLISH"):
        assert f"GEO.{name}" in src, f"solve_cp does not read {name}"
    assert "time_limit_s - (time.monotonic() - started)) * 0.5" not in src, (
        "the feasibility rounds are sized off the whole budget again rather than their share")


def test_the_stack_relation_and_the_tally_agree_on_the_solved_fixture(solved):
    """One spelling: every claim the model held lands by `stacking.lands` on the record, and
    the tally the record carries (`geometry_report.stacking`, stacking.judge's own) agrees
    with the leaf's reading of it."""
    by = STK.rooms_by_level(solved)
    for rid, so in (("landing", "hall"), ("chamber", "parlor"), ("chamber2", "kitchen")):
        assert STK.lands(STK._rect(by[1][rid]), STK._rect(by[0][so])), rid
    tally = solved["geometry_report"]["stacking"]
    assert len(tally["kept"]) == 3 and not tally["broken"] and not tally["unjudged"]
    tf = solved["geometry_report"]["type_facts"]["stacks"]
    assert [r["room"] for r in tf["claims"]] == [e["room"] for e in tally["kept"]]
    assert all(r["fraction"] >= STK.LANDS_FRACTION for r in tf["claims"]), tf["claims"]
