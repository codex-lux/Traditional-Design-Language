"""WP-13.2. The DXF's door arcs, read back and held to the record -- the third spelling of the
door swing, after `render_plan.py`'s SVG and `Sheet.jsx`'s.

Until Phase 13 `export_dxf.py` drew every interior door as `add_arc((px - dw, py), 2*dw, 0, 90)`:
hinged on the west or south jamb, swept 0 -> 90 degrees, one arc for a pair, reading neither the
hinge nor `swing_positive` off the opening it had itself derived. The gate
(`tests/test_sheet_coherence.py::test_every_door_arc_in_the_dxf_swings_the_way_the_record_says`)
measured 7 of 13 leaves wrong on the search sheet and 15 of 24 on the prover's -- every leaf whose
record swings negative, and both leaves of every pair. Nothing in `tests/test_export.py` looked
at where the door ink went; its round trip reads FINDINGS and XDATA, and an arc carries neither.

So this file reads the ARC entities back with ezdxf and holds each to the opening
`derive_openings` states, exactly as the gate does, on a DETERMINISTIC placement (the search
engine, the reference plan), so the defect is caught here as well as at the gate. COULD NOT
EVALUATE without ezdxf, never a pass.
"""
import json
import math
import os
import sys

import pytest

from conftest import ROOT

sys.path.insert(0, os.path.join(ROOT, "build"))
import modcache  # noqa: E402

IN = 12.0


def _b(name):
    return modcache.load(name, os.path.join(ROOT, "build", name + ".py"))


# the door types the SVG's `_door` draws with no leaf -- the renderer's own one spelling
LEAFLESS = _b("render_plan").LEAFLESS


# WP-13.4: THE RECORD THIS FILE IS ABOUT IS REFUSED, AND THE FIXTURE SAYS SO RATHER THAN
# SUBSTITUTING ONE. Lucas ruled 15 Sep 2026 that a placement breaking a hard fact of the type
# is not drawn, and the reference plan's own bearing fact is downgraded on the search -- so
# `export_dxf._solved_copy` refuses it and there is no DXF to read arcs out of.
#
# The substitution every other suite in this package took is NOT available here, and the reason
# is this file's own first test: it asserts that the record "states leaves in every quadrant so
# no arm is untested", which is a property of a twelve-room house with doors hinged both ways on
# both axes. The drawable record this corpus is left with is a seven-room open-concept plan; run
# on it, three of the four arms of `_expected_leaves` would never be entered and the file would
# go GREEN having checked a quarter of what it claims. A guard that runs only where the bug
# cannot occur is not a guard, and one that keeps its docstring while losing its population is
# worse -- it converts a gap into a claim.
#
# So this is a COULD NOT EVALUATE with the loss named. It comes back the moment a record with
# leaves in every quadrant is drawable again, which is what WP-13.5's container edit is for.
@pytest.fixture(scope="module")
def dxf(tmp_path_factory):
    ezdxf = pytest.importorskip("ezdxf", reason="COULD NOT EVALUATE: ezdxf is not installed")
    G, EX = _b("geometry"), _b("export_dxf")
    plan = json.load(open(os.path.join(ROOT, "plans", "tidewater-georgian-careful.json")))
    G._SOLVE_CACHE.clear()
    placed = G.solve(plan, engine="heuristic")
    assert "error" not in placed, placed.get("error")
    path = str(tmp_path_factory.mktemp("doors") / "plan.dxf")
    res = EX.export_plan_dxf(placed, path)      # carries geometry, so drawn as it stands
    if "refused_placement" in res:
        pytest.skip(
            "COULD NOT EVALUATE: the reference plan's placement is REFUSED under the 15 Sep "
            "2026 ruling, so the exporter draws no sheet and there are no arcs to read. "
            "WP-13.2's door-arc guard is DARK until a record with leaves in every quadrant is "
            "drawable again -- it is not passing, and it is not deleted. Refused for: "
            + "; ".join(res["refused_placement"].get("facts") or []))
    assert "error" not in res, res
    return placed, res, ezdxf.readfile(path)


def _level_openings(placed, i, lv):
    """`derive_openings` as `render_plan.render()` and the exporter call it: with the level's
    placed appendages and each room's own element. The bare call is one leaf short on this
    plan (the breakfast-terrace door). ONE spelling since WP-13.2: `openings_of_level`."""
    return _b("render_plan").openings_of_level(placed, lv, i)


def _expected_leaves(placed):
    """(hinge ft, radius ft, closed deg, open deg, label) per leaf the record states -- the
    gate's spelling: a single leaf hinged on the jamb the RECORD names (`hinge`: "low" is the
    west or south jamb, "high" the east or north) at the full width, a pair as two half-width
    leaves on both jambs, open toward `swing_positive` (+y off a horizontal wall, +x off a
    vertical one), closed along the wall toward the far end of its run."""
    out = []
    levels = [lv for lv in placed["levels"] if any(r.get("geometry") for r in lv["rooms"])]
    for i, lv in enumerate(levels):
        for d in _level_openings(placed, i, lv)["interior"]:
            if d["type"] in LEAFLESS:
                continue
            half = d["width_ft"] / 2.0
            low = (d.get("hinge") or "low") == "low"
            label = f"L{lv.get('index', i)} {d['from']}-{d['to']}"
            if d["horiz"]:
                px, py = d["pos_ft"], d["at_ft"]
                open_deg = 90 if d["swing_positive"] else 270
                if d["type"] == "double":
                    out += [((px - half, py), half, 0, open_deg, label), ((px + half, py), half, 180, open_deg, label)]
                elif low:
                    out.append(((px - half, py), 2 * half, 0, open_deg, label))
                else:
                    out.append(((px + half, py), 2 * half, 180, open_deg, label))
            else:
                px, py = d["at_ft"], d["pos_ft"]
                open_deg = 0 if d["swing_positive"] else 180
                if d["type"] == "double":
                    out += [((px, py - half), half, 90, open_deg, label), ((px, py + half), half, 270, open_deg, label)]
                elif low:
                    out.append(((px, py - half), 2 * half, 90, open_deg, label))
                else:
                    out.append(((px, py + half), 2 * half, 270, open_deg, label))
    return out


def _door_arcs(doc):
    return [e for e in doc.modelspace() if e.dxftype() == "ARC" and e.dxf.layer.upper().endswith("-DOOR")]


def _contains(arc, deg):
    s, e = arc.dxf.start_angle % 360, arc.dxf.end_angle % 360
    span = (e - s) % 360 or 360
    return (deg - s) % 360 <= span + 1e-6, span


def test_the_record_states_leaves_in_every_quadrant_so_no_arm_is_untested(dxf):
    """The vacuity pin. A plan whose doors all swung positive off horizontal walls would have
    been green over the old `0, 90` for every one of them."""
    placed, _res, _doc = dxf
    leaves = _expected_leaves(placed)
    assert len(leaves) >= 6, f"COULD NOT EVALUATE: {len(leaves)} leaves derived"
    seen = {(closed % 180 == 0, open_deg) for _h, _r, closed, open_deg, _l in leaves}
    # (horizontal wall?, open direction): both walls, both swing signs
    want = {(True, 90), (True, 270), (False, 0), (False, 180)}
    assert want <= seen, f"the record exercises {sorted(seen)} and not {sorted(want - seen)}"
    labels = [l for _h, _r, _c, _o, l in leaves]
    assert any(labels.count(l) == 2 for l in labels), \
        "no pair of leaves on this plan -- the half-width, two-hinge branch is untested"


def test_every_leaf_has_its_arc_on_the_hinge_at_its_radius_swung_the_way_the_record_says(dxf):
    placed, _res, doc = dxf
    arcs = _door_arcs(doc)
    leaves = _expected_leaves(placed)
    bad = []
    for (hx, hy), r, closed, open_deg, label in leaves:
        near = [a for a in arcs
                if math.hypot(a.dxf.center.x - hx * IN, a.dxf.center.y - hy * IN) <= 0.5
                and abs(a.dxf.radius - r * IN) <= 0.5]
        if not near:
            bad.append(f"{label}: no arc centred on ({hx:.2f},{hy:.2f}) ft at r={r:.2f} ft")
            continue
        ok = []
        for a in near:
            in_open, span = _contains(a, open_deg)
            in_closed, _ = _contains(a, closed)
            if in_open and in_closed and abs(span - 90) <= 1e-6:
                ok.append(a)
        if not ok:
            a = near[0]
            bad.append(f"{label}: the arc at the hinge runs {a.dxf.start_angle:.0f}->{a.dxf.end_angle:.0f} deg "
                       f"and the leaf closes at {closed} and opens toward {open_deg}")
    assert not bad, f"{len(bad)} of {len(leaves)} leaves: " + "; ".join(bad[:6])
    # and no arc the record does not state -- the old exporter's one-per-pair would leave
    # a stray at twice the radius beside the two the pair now gets
    assert len(arcs) == len(leaves), f"{len(arcs)} door arcs in the file for {len(leaves)} leaves on the record"


def test_every_leaf_line_runs_from_its_hinge_to_its_open_tip(dxf):
    """Beside each arc a LINE from the hinge to the tip, as the SVG draws the leaf -- so a
    drafter sees a door and not a quarter-circle floating off a wall."""
    placed, _res, doc = dxf
    lines = [e for e in doc.modelspace() if e.dxftype() == "LINE" and e.dxf.layer.upper().endswith("-DOOR")]
    bad = []
    for (hx, hy), r, _closed, open_deg, label in _expected_leaves(placed):
        tx = hx * IN + r * IN * math.cos(math.radians(open_deg))
        ty = hy * IN + r * IN * math.sin(math.radians(open_deg))
        hit = any(math.hypot(ln.dxf.start.x - hx * IN, ln.dxf.start.y - hy * IN) <= 0.5
                  and math.hypot(ln.dxf.end.x - tx, ln.dxf.end.y - ty) <= 0.5 for ln in lines)
        if not hit:
            bad.append(label)
    assert not bad, f"{len(bad)} leaves have no line from hinge to tip: {bad[:6]}"


def test_the_pair_line_still_carries_its_xdata_and_the_importer_cross_checks_it(dxf):
    """The per-pair opening line and its `TDL::door::L<n>::<room>::<di>` header survive the
    rewrite: `import_dxf` reads the header, finds the door in the carried room record, and
    counts it. The count must be the number of interior pairs the derivation drew."""
    placed, _res, doc = dxf
    IM = _b("import_dxf")
    back = IM.read_plan_dxf(doc.filename)
    assert "error" not in back, back.get("error")
    levels = [lv for lv in placed["levels"] if any(r.get("geometry") for r in lv["rooms"])]
    pairs = sum(len(_level_openings(placed, i, lv)["interior"]) for i, lv in enumerate(levels))
    assert pairs >= 6, f"COULD NOT EVALUATE: {pairs} interior pairs"
    assert back["cross_checks"]["doors"] == pairs, (
        f"the importer cross-checked {back['cross_checks']['doors']} doors against {pairs} pairs drawn")


def test_an_undrawable_door_reaches_the_result_with_its_reason(dxf):
    """`derive_openings` names every declared interior door the placement leaves no wall for,
    and the reason travels: the exporter's `doors_not_drawn` used to say `L0 a-b` and nothing
    else. On this placement the gate counts 14 of 31 declared doors undrawable."""
    placed, res, _doc = dxf
    levels = [lv for lv in placed["levels"] if any(r.get("geometry") for r in lv["rooms"])]
    und = [u for i, lv in enumerate(levels) for u in _level_openings(placed, i, lv)["undrawable"]
           if u["to"] != "exterior"]
    if not und:
        pytest.skip("COULD NOT EVALUATE: every declared interior door is drawable on this placement")
    listed = res.get("doors_not_drawn") or []
    assert len(listed) == len(und), f"{len(listed)} listed against {len(und)} undrawable"
    for u in und:
        line = next((s for s in listed if f"{u['from']}-{u['to']}" in s), None)
        assert line, f"{u['from']}-{u['to']} is undrawable and not listed"
        assert u["reason"] and u["reason"] in line, f"{line!r} does not carry the reason {u['reason']!r}"


# ------------------------------------------------------------ the elevation's doorcase

def test_the_dxf_dresses_only_the_entrance_door_with_the_casing_source():
    """WP-13.3 (the lead's pass). The elevation draws the plan's placed openings now, so a door
    rect on a face is ANY placed exterior door there -- the Tidewater plan seats three on its N
    wall -- and only the one carrying `entrance` is the composition's subject.
    `render_elevation._entrance` returned before the casing on `if not rect.get("entrance")`
    from the day the flag existed; `export_dxf`'s loop went on dressing every door rect with the
    casing and the sidelights, so the CAD file drew a back door as a doorcase. This half reads
    the source, so it runs where ezdxf is absent (CI's corpus shards have installed it since
    WP-16.0, and the behavioural half below runs there): the condition must sit between the
    leaf's rectangle and the casing's, the same test the SVG makes, and must be the rect's own
    flag rather than a face or a count.

    The casing is found by the name it is assigned to, `cw = `, and not by the expression: WP-16.4
    (30 Sep 2026) made it the plain casing where the kit refuses the doorcase, and the guard read
    the old expression and failed on a change that kept its property -- a guard pinned to a
    spelling."""
    src = open(os.path.join(ROOT, "build", "export_dxf.py")).read()
    loop = src[src.index("for r in EL.opening_rects(elev, face)"):]
    door = loop[loop.index('if r["kind"] == "door":'):]
    body = door[:door.index("_win(r)")]
    i_leaf = body.index('dxfattribs={"layer": opening}')
    i_gate = body.index('if not r.get("entrance"):')
    i_case = body.index("cw = ")
    assert i_leaf < i_gate < i_case, "the entrance gate must sit between the leaf and the casing"
    assert "continue" in body[i_gate:i_case], "the gate must skip the casing, not merely note it"
    svg = open(os.path.join(ROOT, "build", "render_elevation.py")).read()
    assert 'if not rect.get("entrance"):' in svg, "the SVG's own gate, which this one mirrors"


def test_the_dxf_draws_one_doorcase_per_face_with_an_entrance(tmp_path):
    """The behavioural half of the guard above, COULD NOT EVALUATE without ezdxf. A face that
    places doors and is NOT the entrance front must carry its leaves on the opening layer and
    NO casing polyline on the sash layer wider than a leaf; the entrance face carries exactly
    one.

    **THE NON-ENTRANCE FACE IS READ AND NOT NAMED (WP-13.5).** This said *"the reference plan's
    N face"* and hard-coded `"N"`, which was true of a one-rectangle Tidewater house: the back
    hall and the kitchen doored the rear. WP-13.5 moved both into the west dependency, and the
    elevation draws the MAIN BLOCK, so that face now places no door at all and the guard failed
    on its own premise — a selector gone stale, this repository's most-repeated test defect, in
    the loud direction rather than the quiet one.

    So the face is chosen by the property the test is about, and the premise — that some
    non-entrance face places a door — is asserted, so the day no face does the suite says so
    instead of quietly testing one branch.

    **AND THE PREMISE THEN RAN OUT ANYWAY, ON THE SHIPPED READING, AT THE 17 SEP MERGE.**
    Re-measured on the merged tree: the SHIPPED record places doors on S only (two of them, the
    passage's entrance and the porch's), so `plain` came back empty and the guard failed loudly
    a second time — the docstring's own *"S 1 door, N 0, E 1, W 0"* was itself a figure about a
    tree that no longer exists, and E draws nothing at all now. The ONE-ELEMENT reading of the
    same record still places a door on N (the back hall's, at 16.83 ft), so this takes that
    reading, with `tests/test_one_bay_system.py`'s stated reason: the elevation is of the MAIN
    BLOCK, and what is under test here is the EXPORTER's casing rule rather than which rooms
    the container puts in a wing. Both halves stay real — the entrance face carries two doors
    and must still draw exactly ONE casing, which is a stronger check than the single-door
    front it had before."""
    ezdxf = pytest.importorskip("ezdxf", reason="COULD NOT EVALUATE: ezdxf is not installed")
    G, EX, EL, ST = _b("geometry"), _b("export_dxf"), _b("elevation"), _b("structure")
    plan = json.load(open(os.path.join(ROOT, "plans", "tidewater-georgian-careful.json")))
    for lv in plan.get("levels", []):
        for r in lv.get("rooms", []):
            r.pop("block", None)
            r.pop("hyphen", None)
    G._SOLVE_CACHE.clear()
    placed = G.solve(plan, engine="heuristic")
    section = ST.build_section(placed, geometry_result=placed)
    elev = EL.build_elevation(placed, section=section)
    entrance = elev["entrance_face"]
    plain = [f for f in "SNEW" if f != entrance
             and any(r["kind"] == "door" for r in EL.opening_rects(elev, f)["rects"])]
    assert plain, (
        "premise: no face but the entrance front places a door, so the no-casing half of this "
        "guard has nothing to run on")
    for face, want in ((plain[0], 0), (entrance, 1)):
        doors = [r for r in EL.opening_rects(elev, face)["rects"] if r["kind"] == "door"]
        assert doors, f"premise: face {face} places no door"
        path = str(tmp_path / f"{face}.dxf")
        EX.export_elevation_dxf(elev, path, face)
        doc = ezdxf.readfile(path)
        # A CASING IS THE CLOSED POLYLINE ON THE SASH LAYER THAT FRAMES A DOOR: its extent holds
        # the leaf's, jamb to jamb and sill to head. RE-CUT (WP-14.3). The discriminator was
        # "wider than every leaf", and it stopped being one the moment the sash was drawn as its
        # members: a window's rails and cross muntins are closed polylines on the same layer,
        # 42.5 in across on the one-element N face against the back hall's leaf, and 28 of them
        # read as casings on a face that draws none. A member of a window never frames a door.
        polys = [[(p[0], p[1]) for p in e.get_points()] for e in doc.modelspace().query("LWPOLYLINE")
                 if e.dxf.layer.upper().endswith("SASH")]

        def frames(poly, d):
            xs, ys = [p[0] for p in poly], [p[1] for p in poly]
            return (min(xs) < d["x0_in"] - 0.5 and max(xs) > d["x1_in"] + 0.5
                    and min(ys) <= d["sill_in"] + 0.5 and max(ys) >= d["head_in"] - 0.5)
        casings = [poly for poly in polys if any(frames(poly, d) for d in doors)]
        assert len(casings) == want, (face, want, len(casings))
        # and the premise the re-cut rests on, on the face that draws no casing: its sash layer
        # carries window members wider than its leaf, so the width reading this replaces would
        # have counted them. (On the entrance face the leaf is the widest thing on the layer, and
        # the width reading happened to hold there.)
        if want == 0:
            # WP-19.1 (30 Nov 2026): the margin is 0.25 in, where it was 1.0. The passage runs
            # from the front wall to the rear now, so its rear door stands on this face: the
            # one-element N face places three doors (the passage's 42.0 in leaf, the back
            # hall's and the kitchen's 36.0) where it placed the two 36.0 in ones. The widest
            # window member on the sash layer is still the landing sash's 42.5 in rail, which
            # is wider than every leaf here by half an inch where it was wider by 6.5. The
            # retired reading was "wider than every leaf", so it would still count that rail
            # as a casing; the 1.0 in margin was slack, and at 42.0 against 42.5 it hid a
            # premise that holds. The casing count above is unchanged: three doors, none framed.
            leaf_w = max(r["x1_in"] - r["x0_in"] for r in doors)
            assert any(max(p[0] for p in poly) - min(p[0] for p in poly) > leaf_w + 0.25
                       for poly in polys), (
                f"premise: face {face} draws no sash member wider than its leaf, so the width "
                f"reading this re-cut replaces would have been right here too")
