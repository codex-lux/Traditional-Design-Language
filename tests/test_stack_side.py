"""WHICH SIDE OF THE HOUSE A STACK STANDS ON (Phase 15, WP-15.8, the audit).

The elevation read a stack's relation to a face from the face's NAME: every exterior stack stood
"in front of" both long faces, and a stack at either long wall was "in the plane" of both. That was
true of every stack the corpus draws, which all stand at gable ends, and false of the one the placer
seats wherever a fire is stated. Auditor D moved the Tidewater dining fire to the rear (N) wall:

  the south front   drew the rear stack from grade to cap, through the house
  both gable faces  floated it at the eave past the corner, under "THEY STAND AT THE FAR END, SO
                    THE HOUSE HIDES THE REST", where nothing of the house stands in front of it

`elevation.stack_side` reads the wall off the square the placement seats and `stack_relation` says
how each face sees it. No shipped plan seats a stack on a long wall, so the case is DRIVEN, with the
premise asserted: the drive must seat a stack outboard of the rear wall.
"""
import json
import os
import re
import sys
import tempfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))
import modcache  # noqa: E402


def _L(n):
    return modcache.load(n, os.path.join(ROOT, "build", n + ".py"))


GEO, ST, RF, EL, RE = (_L(n) for n in ("geometry", "structure", "roof", "elevation",
                                       "render_elevation"))


def _elevation(plan):
    saved = GEO._SOLVE_CACHE
    GEO._SOLVE_CACHE = {}
    try:
        placed = GEO.solve(plan, None, 250, engine="heuristic")
    finally:
        GEO._SOLVE_CACHE = saved
    sec = ST.build_section(placed, None, geometry_result=placed)
    rf = RF.build_roof(placed, None, section=sec)
    return EL.build_elevation(placed, None, section=sec, roof=rf)


def _tidewater():
    with open(os.path.join(ROOT, "plans", "tidewater-georgian-careful.json"), encoding="utf-8") as fh:
        return json.load(fh)


@pytest.fixture(scope="module")
def shipped():
    return _elevation(_tidewater())


@pytest.fixture(scope="module")
def rear():
    """The dining room's stated fire moved to its N wall, on a flue of its own (auditor D's drive)."""
    # WP-19.1 (30 Nov 2026): the drive is auditor D's again, the dining room's fire. The dining
    # room holds the block's W and N walls on this placement (16.5 x 24.02 ft at (0, 12)), so a
    # fire moved to its N wall has an exterior wall and its stack is seated outboard of the
    # rear. For one cut of WP-19.1 the dining room was drawn in the south-west corner with an
    # interior N wall, and this fixture moved the drawing room's fire instead; the slab beside
    # the passage has been filled since and the drawing room is in front of the library, off
    # the rear wall. The premise below still requires one stack outboard of the rear wall.
    plan = _tidewater()
    moved = 0
    for lv in plan["levels"]:
        for r in lv["rooms"]:
            if r["id"] == "dining":
                r["hearth"][0]["wall"] = "N"
                r["hearth"][0]["flue"] = "north-stack"
                moved += 1
    assert moved == 1, "the premise: the shipped record states the dining room's fire"
    el = _elevation(plan)
    fp = el["footprint"]
    north = [c for c in el["roof_record"]["chimneys"]["positions"]
             if EL.stack_side(c, fp) == "N"]
    assert len(north) == 1, ("the premise: the drive seats one stack outboard of the rear wall",
                             [c.get("plan_rect_ft") for c in el["roof_record"]["chimneys"]["positions"]])
    return el, north[0]


def _svg(el, face):
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, f"{face}.svg")
        RE.render_elevation(el, out, face=face)
        return open(out, encoding="utf-8").read()


def _mark(el, face, stack):
    got = [mk for mk in EL.stack_marks(el, face)["marks"]
           if mk["stack"].get("plan_rect_ft") == stack.get("plan_rect_ft")]
    return got[0] if got else None


# ------------------------------------------------------------------ the reader
def test_the_side_is_read_off_the_square():
    fp = {"width_ft": 40.0, "depth_ft": 30.0}
    for rect, side in (([-2, 10, 0, 12], "W"), ([40, 10, 42, 12], "E"), ([10, -2, 12, 0], "S"),
                       ([10, 30, 12, 32], "N"), ([10, 10, 12, 12], "interior")):
        assert EL.stack_side({"plan_rect_ft": rect}, fp) == side, (rect, side)
    assert EL.stack_side({}, fp) is None


def test_each_face_sees_each_wall_one_way():
    for side in "NSEW":
        opp = {"N": "S", "S": "N", "E": "W", "W": "E"}[side]
        for face in "NSEW":
            want = "front" if face == side else "behind" if face == opp else "end"
            assert EL.stack_relation(face, side) == want, (face, side)
    assert EL.stack_relation("S", "interior") == EL.stack_relation("E", None) == "interior"


# ------------------------------------------------------------------ the shipped gable stacks
def test_a_gable_face_carries_its_own_stacks_axis_and_not_the_far_gables(shipped):
    """The Tidewater E and W faces each carried `[32.22, 32.22]`, the far gable's stack counted as
    standing in the near gable's plane. Each carries its own now, and a long face none."""
    fp = shipped["footprint"]
    positions = shipped["roof_record"]["chimneys"]["positions"]
    for face in "EW":
        own = [c for c in positions if EL.stack_side(c, fp) == face]
        assert own, ("the premise: a stack stands at the", face, "gable")
        assert len(shipped["faces"][face]["stack_axes_ft"]) == len(own), (
            face, shipped["faces"][face]["stack_axes_ft"])
    for face in "SN":
        assert shipped["faces"][face]["stack_axes_ft"] == [], face


# ------------------------------------------------------------------ the rear stack
def test_the_front_sees_the_rear_stack_above_the_ridge_only(rear):
    el, stack = rear
    mk = _mark(el, "S", stack)
    assert mk and not mk["from_grade"] and mk["relation"] == "behind", mk
    ridge = el["roof_record"]["main"]["ridge"]["grade_to_ridge_ft"]
    assert min(h for _u, h in mk["outline"]) == pytest.approx(ridge, abs=1e-6), mk["outline"]
    said = " ".join(_svg(el, "S").split())
    assert "THEY STAND BEHIND THE FAR WALL, SO THE HOUSE HIDES THEM UP TO THE RIDGE" in said


def test_its_own_wall_and_both_gables_see_it_from_the_ground(rear, shipped):
    el, stack = rear
    D = el["footprint"]["depth_ft"]
    for face, rel in (("N", "front"), ("E", "end"), ("W", "end")):
        mk = _mark(el, face, stack)
        assert mk and mk["from_grade"] and mk["relation"] == rel, (face, mk)
        assert min(h for _u, h in mk["outline"]) == 0.0, (face, mk["outline"])
        if face == "E":
            # it stands beyond the corner, past the gable's own depth: E runs south to north
            assert min(u for u, _h in mk["outline"]) >= D - 1e-6, (face, mk["outline"])
        elif face == "W":
            # and the W face is drawn as seen from outside, north on its LEFT (R2, WP-16.3), so a
            # stack north of the house stands before the face's left edge
            assert max(u for u, _h in mk["outline"]) <= 1e-6, (face, mk["outline"])
    said = " ".join(_svg(el, "E").split())
    # PHASE 17 (29 Oct 2026): the gridded service wing (ruling 4) puts the drawing room back on the
    # west gable, so with the dining fire driven north the west stack stands at the drawing room's
    # own axis, apart from the east one, and shows above the roof on the E face -- and the far-end
    # note is said, of THAT stack. The rear stack must never be its cause: it is drawn from grade on
    # E, and the note follows exactly the far-end stacks the face draws above the roof.
    fp = el["footprint"]
    above = [mk for mk in EL.stack_marks(el, "E")["marks"] if not mk["from_grade"]]
    assert all(mk["stack"] is not stack and EL.stack_side(mk["stack"], fp) in ("E", "W")
               for mk in above), ("the rear stack is drawn above the roof line on E", above)
    far_end = [mk for mk in above if EL.stack_side(mk["stack"], fp) in ("E", "W")]
    assert ("THEY STAND AT THE FAR END" in said) == bool(far_end), (
        "the far-end note does not follow the far-end stacks the E face draws above the roof",
        len(far_end))
    # WP-19.1 (30 Nov 2026): with the dining room's fire driven north, the drawing room's is
    # the one left on the west flue, and it is refused: that room stands east of the passage
    # and its W wall is 28.5 ft inboard. So the driven house has no west stack, the E face
    # draws no far-end stack, and the note is not said. (The Phase 17 paragraph above, where
    # the drawing room held the west gable, is of an earlier placement.) That leaves the
    # equality above holding on its empty side only. The side where the note is said is read on
    # the shipped record, whose west stack shows above the roof on the E face.
    assert not far_end, ("the driven house seats a far-end stack again; say which", far_end)
    sfp = shipped["footprint"]
    s_above = [mk for mk in EL.stack_marks(shipped, "E")["marks"] if not mk["from_grade"]]
    assert [EL.stack_side(mk["stack"], sfp) for mk in s_above] == ["W"], (
        "the premise: the shipped E face draws the west stack above the roof", s_above)
    assert "THEY STAND AT THE FAR END" in " ".join(_svg(shipped, "E").split())


def test_a_stack_beside_the_face_is_drawn_behind_it_and_one_before_its_wall_in_front(rear):
    """The paint order follows the relation: a stack beyond the corner ("end") is drawn before the
    wall, so the face's projections at the corner stand over it; a stack in front of its own wall
    is drawn after it."""
    el, stack = rear
    assert _mark(el, "E", stack)["relation"] == "end"
    assert _mark(el, "N", stack)["relation"] == "front"
    for face in "EN":
        svg = _svg(el, face)
        wall = svg.index('class="wf"')
        polys = [m.start() for m in re.finditer(r'<polygon class="ch[ "]', svg)]
        marks = EL.stack_marks(el, face)["marks"]
        assert len(polys) == len(marks) >= 2, (face, len(polys), len(marks))
        want = sum(1 for mk in marks if mk["relation"] == "end")
        assert sum(p < wall for p in polys) == want, (face, want, polys, wall)


def test_no_front_window_is_refused_for_a_stack_forty_feet_behind_it(rear):
    el, stack = rear
    assert el["faces"]["S"]["stack_axes_ft"] == [], el["faces"]["S"]["stack_axes_ft"]
    assert not [x for x in EL.opening_rects(el, "S")["refused"] if x.get("cause") == "stack"]
    assert el["faces"]["N"]["stack_axes_ft"], "its own wall carries its axis"


# ------------------------------------------------------------------ the DXF, in the sheet's order
def test_the_dxf_draws_each_relation_in_the_sheets_order(rear):
    """The same four views in the CAD file (WP-15.8, commit 4). A stack beyond the corner is drawn
    before the wall, as the sheet paints it; one in front of its own wall after everything, over a
    mask of its own outline; one the house hides up to its ridge over nothing, with no mask. The
    shipped corpus seats no stack on a long wall, so the rear stack is the only place the long
    faces' two relations and the gables' "end" of a long-wall stack are drawn at all."""
    ezdxf = pytest.importorskip("ezdxf", reason="COULD NOT EVALUATE: ezdxf is not installed")
    DX = _L("export_dxf")
    el, stack = rear

    def _said(e):
        tags = [v for _c, v in e.get_xdata("TDL")]
        return json.loads("".join(tags[1:]))

    def _box(pts):
        return [round(f(p[i] for p in pts), 3) for i in (0, 1) for f in (min, max)]

    for face, rel in (("S", "behind"), ("N", "front"), ("E", "end"), ("W", "end")):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "e.dxf")
            assert "error" not in DX.export_elevation_dxf(el, path, face=face)
            msp = ezdxf.readfile(path).modelspace()
            at = {id(e): i for i, e in enumerate(msp)}
            (poly,) = [e for e in msp.query("LWPOLYLINE") if e.dxf.layer == "TDL-ELEV-STACK"
                       and _said(e).get("plan_rect_ft") == stack.get("plan_rect_ft")]
            said = _said(poly)
            assert said["relation"] == rel and said["from_grade"] == (rel != "behind"), (face, said)
            (wall,) = [e for e in msp.query("LWPOLYLINE") if e.dxf.layer == "TDL-ELEV-WALL"]
            assert (at[id(poly)] < at[id(wall)]) == (rel == "end"), (face, rel)
            own = [m for m in msp.query("WIPEOUT")
                   if _box([(v[0], v[1]) for v in m.boundary_path_wcs()]) == _box(poly.get_points())]
            assert len(own) == (1 if rel == "front" else 0), (face, rel, len(own))
            if own:
                later = [e for e in msp if e.dxf.layer not in ("TDL-ELEV-STACK", "TDL-ELEV-MASK",
                                                               "TDL-ELEV-ANNO")]
                assert max(at[id(e)] for e in later) < at[id(own[0])] < at[id(poly)], face


# ------------------------------------------------------------------ what the stack lines say, driven
def test_the_from_grade_line_leaves_a_judged_size_to_the_judgment_line(shipped):
    """S06 (WP-15.8's audit, auditor M): the from-grade sentence saying "AT THE 22 IN SQUARE THE
    RECORD STATES" of a size the record calls a judgment passed, because nothing read that clause.
    On the shipped record the size is a judgment and the sentence says nothing of it; driven with
    the judgment withdrawn, it states the size as the record's."""
    assert shipped.get("chimney_stack_plan_judgment") and shipped.get("chimney_stack_plan_in"), \
        "the premise: the shipped stack's size is a judgment"
    for el, judged in ((shipped, True), (dict(shipped, chimney_stack_plan_judgment=False), False)):
        (line,) = [n for n in EL.stack_notes(el, EL.stack_marks(el, "S"))
                   if n.startswith("EXTERIOR STACKS DRAWN FROM GRADE")]
        assert ("THE RECORD STATES" in line) is (not judged), (judged, line)


def test_a_stack_inside_the_gable_wall_is_said_to_rise_inside_it(shipped):
    """S07 (auditor M): no shipped stack is interior, so the interior sentence swapped for the
    far-end one passed. Driven: the west stack's square moved just inside its gable wall."""
    import copy as _copy
    el = _copy.deepcopy(shipped)
    fp = el["footprint"]
    pos = el["roof_record"]["chimneys"]["positions"]
    west = [c for c in pos if EL.stack_side(c, fp) == "W"]
    assert len(west) == 1, "the premise: one stack at the west gable"
    x0, y0, x1, y1 = west[0]["plan_rect_ft"]
    west[0]["plan_rect_ft"] = [0.5, y0, 0.5 + (x1 - x0), y1]
    el["roof_record"]["chimneys"]["positions"] = west
    assert EL.stack_side(west[0], fp) == "interior", "the drive landed: the stack is interior"
    sm = EL.stack_marks(el, "S")
    assert sm["marks"] and not any(m["from_grade"] for m in sm["marks"]), sm["marks"]
    (line,) = [n for n in EL.stack_notes(el, sm) if n.startswith("STACKS DRAWN ABOVE THE ROOF")]
    assert "RISE INSIDE THE GABLE WALL" in line and "FAR END" not in line, line


def test_an_interior_stack_is_masked_over_the_roof_in_the_dxf(shipped):
    """WP-15.8's audit pass (auditor ab601): the sheet paints an interior stack over the roof, so
    the ridge behind it is hidden; the DXF drew the ridge straight through it, because only a stack
    in front of its own wall had a mask. Driven with the same interior square as the test above:
    the stack's own outline is masked, after the roof and before the stack."""
    import copy as _copy
    ezdxf = pytest.importorskip("ezdxf", reason="COULD NOT EVALUATE: ezdxf is not installed")
    DX = _L("export_dxf")
    el = _copy.deepcopy(shipped)
    fp = el["footprint"]
    pos = el["roof_record"]["chimneys"]["positions"]
    west = [c for c in pos if EL.stack_side(c, fp) == "W"]
    x0, y0, x1, y1 = west[0]["plan_rect_ft"]
    west[0]["plan_rect_ft"] = [0.5, y0, 0.5 + (x1 - x0), y1]
    el["roof_record"]["chimneys"]["positions"] = west
    assert EL.stack_marks(el, "S")["marks"][0]["relation"] == "interior", "the drive landed"
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "e.dxf")
        assert "error" not in DX.export_elevation_dxf(el, path, face="S")
        msp = ezdxf.readfile(path).modelspace()
        at = {id(e): i for i, e in enumerate(msp)}
        (poly,) = [e for e in msp.query("LWPOLYLINE") if e.dxf.layer == "TDL-ELEV-STACK"]
        box = lambda pts: [round(f(p[i] for p in pts), 3) for i in (0, 1) for f in (min, max)]  # noqa: E731
        own = [m for m in msp.query("WIPEOUT")
               if box([(v[0], v[1]) for v in m.boundary_path_wcs()]) == box(poly.get_points())]
        roof = [at[id(e)] for e in msp if e.dxf.layer == "TDL-ELEV-ROOF"]
        assert own and roof, ("the interior stack carries no mask of its own outline", len(own))
        assert max(roof) < at[id(own[0])] < at[id(poly)], "the mask is not between the roof and the stack"


def test_each_face_draws_the_rear_stack_where_its_square_stands(rear):
    """S01 (WP-15.8's audit, auditor M): the only plan that draws stacks draws a mirror-symmetric
    pair, one at each gable, so a face reading every stack end for end drew the same picture and
    V17, V23 and X3 all agreed. The rear stack stands off the house's centre line: every face that
    draws it draws it at its own square, along the face as the face runs.

    SINCE WP-16.3 THE N AND W FACES RUN FROM THEIR FAR END (R2: drawn as seen from outside), so
    the square's span on those faces is its distance from the east end and from the north end.
    The expected spans are written out here with the footprint's own numbers and not through
    `elevation.face_u_outside`, which is the conversion under test."""
    el, stack = rear
    x0, y0, x1, y1 = stack["plan_rect_ft"]
    W = el["footprint"]["width_ft"]
    D = el["footprint"]["depth_ft"]
    assert abs((x0 + x1) / 2.0 - W / 2.0) > 2.0, ("the premise: the stack is off the centre line", x0, x1, W)
    assert EL.FACE_MIRRORED == {"S": False, "E": False, "N": True, "W": True}, EL.FACE_MIRRORED
    for face, (lo, hi) in (("S", (x0, x1)), ("N", (W - x1, W - x0)),
                           ("E", (y0, y1)), ("W", (D - y1, D - y0))):
        mk = _mark(el, face, stack)
        us = [u for u, _h in mk["outline"]]
        assert abs(min(us) - lo) < 0.01 and abs(max(us) - hi) < 0.01, (face, min(us), max(us), lo, hi)
