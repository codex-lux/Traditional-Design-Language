"""The envelope dressed (WP-12.6).

THE TWO ASSERTIONS THIS FILE EXISTS FOR ARE THE ONES THE CORPUS CANNOT REACH. A chimney whose
plan size is NOT a judgment, and a dormer the roof cannot carry, are both states the shipped
plans never produce — so both are driven by hand, on WP-8.11's rule, and each asserts its own
premise so the day a record reaches one the suite says so rather than the fixture quietly
becoming redundant.

AND THE DEFECT THIS PACKAGE ALMOST SHIPPED WAS FOUND BY A COUNT AND BY NOTHING ELSE.
`shutters_carried` is set per STOREY WINDOW (`elevation.py` 1843) and not on the elevation; the
first draft read it off `elev`, got `None` on every house, and drew no shutter anywhere. The sash
bars appeared, the picture looked dressed, and a whole class was simply absent — visible only in
a census of solid classes before and against after. So this file counts classes rather than
asserting that some solid exists.
"""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))

import importlib.util  # noqa: E402


def _mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "build", name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SC = _mod("scene")


def _build(pid):
    G, ST, RF, EL = _mod("geometry"), _mod("structure"), _mod("roof"), _mod("elevation")
    plan = json.load(open(os.path.join(ROOT, "plans", pid + ".json")))
    sol = G.solve(json.loads(json.dumps(plan)), engine="heuristic")
    sec = ST.build_section(sol, None, geometry_result=sol)
    rf = RF.build_roof(sol, None, section=sec)
    ev = EL.build_elevation(sol, None, section=sec, roof=rf)
    return sol, sec, rf, (None if "error" in ev else ev)


@pytest.fixture(scope="module")
def tidewater():
    sol, sec, rf, ev = _build("tidewater-georgian-careful")
    return SC.build_scene(sol, sec, rf, ev), ev


@pytest.fixture(scope="module")
def spec():
    sol, sec, rf, ev = _build("spec-builder-colonial")
    return SC.build_scene(sol, sec, rf, ev), ev


def _storey_of(sid):
    """`opening_rects` names a rectangle `{face}-{bay}-{storey}` (or `{face}-{bay}-door`), and
    every solid dressing it prefixes that name — so the storey is the third field, for a frame
    and for a sash bar alike.

    THIS USED TO BE `"-ground-" in sid`, WHICH READ A SEPARATOR AND NOT A FIELD. It worked only
    while `_openings` rebuilt the frame's id as `{face}-{bay}-{storey}-{kind}`; the moment the
    frame took the rect's own name — which is the fix for one opening having two names — a frame
    id ended at `ground` and the selector silently matched nothing. A guard that reads a
    separator is a guard that goes blind on the next rename.
    """
    return sid.split("-")[2]


def _classes(scene):
    out = {}
    for s in scene["solids"]:
        out[s["class"]] = out.get(s["class"], 0) + 1
    return out


# ------------------------------------------------------------------ the sash


def test_the_bar_count_is_the_light_count_the_record_states(tidewater):
    """Six sash members a window and each sash's own muntins (WP-14.3 step 3: until then
    `across - 1` verticals ran the whole opening and `2 x high - 1` horizontals stood in for
    the meeting rail, a division of the opening where the record states a sash).

    RE-CUT AT WP-14.3: THE LIGHT COUNT IS EACH WINDOW'S OWN. It was the storey's, and this test
    summed it per storey; `opening_rects` now carries the light count `sash_at` gives at the width
    each window is drawn, which on a placed plan is not the storey's width. The storey-level sum
    is the defect this test would have ratified. `tests/test_opening_sash.py` holds the per-window
    count to the pack's own expression and asserts the premise that the two differ."""
    scene, ev = tidewater
    EL = _mod("elevation")
    rects = [r for f in "SNEW" for r in EL.opening_rects(ev, f)["rects"] if r["kind"] == "window"]
    assert rects, "the elevation draws no window and this test is about nothing"
    c = _classes(scene)
    # one meeting rail per drawn window
    frames = [s for s in scene["solids"] if s["class"] == "opening-frame"]
    win_frames = [s for s in frames if not s["id"].endswith("-door")]
    assert len(win_frames) == len(rects), (len(win_frames), len(rects))
    # THE SCHEMA'S OWN WORDS. A glazing bar is a `muntin`; the stiles and rails are the `sash`.
    # The first draft of WP-12.6 invented `sash-bar` and `meeting-rail` and the schema check
    # refused all 350 at once.
    # WP-14.3 step 3: a sash is its members -- two stiles, a top rail, a bottom rail and each
    # sash's meeting rail, SIX `sash` solids a window -- and each sash's glass is divided by its
    # own muntins, `across - 1` vertical and `high - 1` horizontal in EACH of the two sashes.
    assert c["sash"] == 6 * len(win_frames), (
        f"{c['sash']} sash members against {len(win_frames)} windows — a double-hung sash "
        "is two stiles, a top rail, a bottom rail and two meeting rails")
    want = sum(2 * (r["lights_across"] - 1) + 2 * (r["lights_high_per_sash"] - 1) for r in rects)
    assert c["muntin"] == want, f"{c['muntin']} muntins against {want} implied by {len(rects)} windows"


def test_a_window_with_no_light_count_is_refused_and_not_drawn_bare():
    """Driven: no shipped record omits the light count, and a window drawn with no bars would
    read as a fixed sheet of glass — which is a statement about the house."""
    states = SC._States()
    rects = {"S": [{"id": "S-0-ground", "kind": "window", "storey": "ground",
                    "x0_in": 0.0, "x1_in": 36.0, "sill_in": 30.0, "head_in": 100.0,
                    "record": {"lights_across": None, "lights_high_per_sash": None,
                               "muntin_width_in": None}}]}
    out = SC._dress_openings({}, states, rects, 0, 0, 40, 30, 1.0)
    assert out == []
    assert any("sash bars" in n["what"] for n in states.not_modelled)


# ------------------------------------------------------------------ the shutters


def test_shutters_are_drawn_iff_the_storey_window_carries_them(spec, tidewater):
    """TWO LEAVES A WINDOW, and the pair is what makes this a real assertion: the spec Colonial
    carries shutters and the Tidewater house does not, so a change that drew them everywhere or
    nowhere fails on one of the two."""
    s_scene, s_ev = spec
    t_scene, t_ev = tidewater
    assert all(w["shutters_carried"] for w in s_ev["storey_windows"])
    assert not any(w["shutters_carried"] for w in t_ev["storey_windows"])

    sc = _classes(s_scene)
    tc = _classes(t_scene)
    win = len([s for s in s_scene["solids"]
               if s["class"] == "opening-frame" and not s["id"].endswith("-door")])
    # TWO LEAVES A WINDOW THE WALL CAN CARRY THEM ON (WP-14.6). `opening_rects` refuses a pair
    # that would lie over a neighbour or its leaves; each refusal is said in `not_modelled`, and
    # the three counts must account for every window.
    EL = _mod("elevation")
    rects = [r for f in "SNEW" for r in EL.opening_rects(s_ev, f)["rects"] if r["kind"] == "window"]
    leaved = [r for r in rects if r.get("shutter_leaf_width_in")]
    refused = [r for r in rects if r.get("shutters_refused")]
    assert len(leaved) + len(refused) == win == len(rects), (len(leaved), len(refused), win, len(rects))
    assert sc["shutter"] == 2 * len(leaved), f"{sc['shutter']} leaves against {len(leaved)} windows"
    said = [n for n in s_scene["not_modelled"] if n.get("class") == "shutter"]
    assert sorted(n["what"] for n in said) == sorted(f"the shutters of {r['id']}" for r in refused), (
        "a window whose leaves the wall cannot carry stands bare with no reason in the record")
    assert "shutter" not in tc, (
        "the Tidewater house draws shutters. Its own kit makes `none` CANONICAL — 'NO EXTERIOR "
        "SHUTTERS on the solid-masonry Tidewater house', adjudicated in WP-5.13 against four "
        "independent records")


def test_a_window_refused_its_leaves_is_said_in_the_model():
    """DRIVEN, BECAUSE THE CORPUS STOPPED REACHING IT (WP-16.6). The test above holds the
    refused windows to `not_modelled` one for one, and on the shipped spec Colonial that equality
    is now `[] == []`. R5 seats two windows at least 1.0 x the wider apart, and a wall that wide
    holds both neighbours' half-width leaves, so the spec Colonial refuses no leaves on any face
    (it refused them on seven windows before). The family room's two south sashes are driven back
    a foot apart, where the placer seated them before WP-16.6, so their leaves lie over one another
    in the pier; the model must draw neither window's leaves and say both, in the record's words."""
    import copy
    sol, sec, rf, ev = _build("spec-builder-colonial")
    EL = _mod("elevation")
    # WP-19.1 (30 Nov 2026): the premise is narrowed to what is driven, and the pair is the
    # family room's first two sashes. With the porch outside the block this plan is re-placed:
    # the family room takes the south-east corner and seats three south sashes where it seated
    # two, and the easternmost (cx 587.3 in on a 616 in face) is refused its leaves by the
    # shipped placement itself, "a leaf would hang past the corner of the face". So the plan
    # refuses one window's leaves as shipped, where it refused none, and "refuses no leaves"
    # is false. What the drive below produces is a different refusal, a leaf against a
    # neighbour's leaf, and the shipped plan still has none of that kind: the one shipped
    # refusal names the corner and no neighbour.
    shipped = [r for f in "SNEW" for r in EL.opening_rects(ev, f)["rects"]
               if r.get("shutters_refused")]
    assert all("corner" in r["shutters_refused"] for r in shipped), (
        "the premise: the shipped spec Colonial refuses no leaves for a neighbour's leaves, "
        f"so that refusal is driven: {[(r['id'], r['shutters_refused']) for r in shipped]}")
    ev = copy.deepcopy(ev)
    front = ev["faces"]["S"]
    sgn = -1.0 if front.get("mirrored") else 1.0
    pair = sorted((p for p in front["placed"] if p["kind"] == "window" and p["room"] == "family"
                   and p["storey"] == "ground"), key=lambda p: p["cx_in"])[:2]
    assert len(pair) == 2 and pair[0]["width_in"] == pair[1]["width_in"], pair
    before = {r["id"] for r in shipped}
    mid, half = (pair[0]["cx_in"] + pair[1]["cx_in"]) / 2.0, (pair[0]["width_in"] + 12.0) / 2.0
    for p, want in zip(pair, (mid - half, mid + half)):
        d_in = want - p["cx_in"]
        p["cx_in"], p["u_ft"] = want, round(p["u_ft"] + d_in / 12.0, 4)
        p["along_ft"] += sgn * d_in / 12.0
    refused = [r for r in EL.opening_rects(ev, "S")["rects"] if r.get("shutters_refused")]
    driven = [r for r in refused if r["id"] not in before]
    assert sorted(r["room"] for r in driven) == ["family", "family"], (
        f"the drive landed: {[(r['id'], r['shutters_refused']) for r in refused]}")
    assert not any("corner" in r["shutters_refused"] for r in driven), (
        "the driven pair is refused for the corner and not for each other's leaves")
    scene = SC.build_scene(sol, sec, rf, ev)
    said = sorted(n["what"] for n in scene["not_modelled"] if n.get("class") == "shutter")
    assert said == sorted(f"the shutters of {r['id']}" for r in refused), said
    drawn = {s["id"].rsplit("-shutter-", 1)[0] for s in scene["solids"] if s["class"] == "shutter"}
    assert not drawn & {r["id"] for r in refused}, "a refused window's leaves were drawn"


def test_it_is_shutters_carried_that_decides_and_not_the_leaf_width(spec):
    """DRIVEN, BECAUSE THE CORPUS CANNOT TELL THE TWO APART (WP-12.8).

    The gate is `rec.get("shutters_carried") and lw_in`, and on both shipped plans those two
    are perfectly coextensive — the Tidewater windows carry `False` with a `None` width, the
    spec Colonial's carry `True` with 14.011 and 11.605. So the width alone does all the work,
    and the mutation audit found that **removing the `shutters_carried` half of the gate
    outright leaves the whole suite green**: a test over the corpus cannot say which condition
    is holding. That is WP-11.15's own rule, that a fixture where both branches return the same
    number guards neither, met in a boolean.

    A record stating a leaf width and declining to carry shutters is the discriminator, and it
    is exactly the record WP-5.13's adjudication describes: the width resolves from the kit
    cascade whether or not the style carries the member.
    """
    states = SC._States()
    # WP-14.3: the light count and the leaf are the OPENING's and ride on the rect;
    # `shutters_carried` and the muntin's width are the storey's and ride on its record.
    rec = {"muntin_width_in": 0.875, "shutters_carried": False}
    # and the sash is `opening_rects`' own layout of it, which is what the scene draws from
    rect = {"id": "S-0-ground", "kind": "window", "storey": "ground", "record": rec,
            "lights_across": 3, "lights_high_per_sash": 3, "shutter_leaf_width_in": 14.0,
            "shutter_panel_count": 2,
            "sash": _mod("elevation").sash_layout(24.0, 60.0, 36.0, 96.0, 3, 3, 0.875),
            "x0_in": 24.0, "x1_in": 60.0, "sill_in": 36.0, "head_in": 96.0}
    out = SC._dress_openings({}, states, {"S": [rect]}, -1.0, -1.0, 40.0, 30.0, 1.0)
    assert not [o for o in out if o["class"] == "shutter"], (
        "a window stating a leaf width and NOT carrying shutters was dressed with two of them "
        "— the gate is reading the width and not the carrying")
    assert [o for o in out if o["class"] in ("muntin", "sash")], (
        "no bars were drawn either, so the fixture never reached the dressing at all and the "
        "assertion above is about nothing")
    # and the same record carrying them does draw two, so the refusal is not unconditional
    rec2 = dict(rec, shutters_carried=True)
    rect2 = dict(rect, record=rec2)
    out2 = SC._dress_openings({}, SC._States(), {"S": [rect2]}, -1.0, -1.0, 40.0, 30.0, 1.0)
    assert len([o for o in out2 if o["class"] == "shutter"]) == 2, (
        "the same window carrying shutters draws no pair, so this test would pass on a "
        "function that never draws one")


def test_a_sash_that_cannot_be_laid_out_is_said_and_keeps_its_shutters():
    """DRIVEN (WP-14.3): no shipped window is too small for its frame, so the refused branch is
    unreachable from the corpus. A refused layout, and a rect carrying none, each file a reason
    naming the sash -- and neither takes the leaves with it, because a shutter's width is the
    record's whether or not the glass between them could be divided."""
    EL = _mod("elevation")
    rec = {"muntin_width_in": 0.875, "shutters_carried": True}
    base = {"id": "S-0-ground", "kind": "window", "storey": "ground", "record": rec,
            "lights_across": 3, "lights_high_per_sash": 3, "shutter_leaf_width_in": 3.0,
            "shutter_panel_count": 2, "x0_in": 24.0, "x1_in": 30.0, "sill_in": 36.0,
            "head_in": 96.0}
    refused = EL.sash_layout(24.0, 30.0, 36.0, 96.0, 3, 3, 0.875)
    assert refused.get("refused"), "the premise: a 6 in opening leaves no glass for 3 lights"
    for rect in (dict(base, sash=refused), dict(base)):
        states = SC._States()
        out = SC._dress_openings({}, states, {"S": [rect]}, -1.0, -1.0, 40.0, 30.0, 1.0)
        assert not [o for o in out if o["class"] in ("sash", "muntin")]
        assert [c for c in states.not_modelled if c["what"] == "the sash in S-0-ground"], (
            "a sash nobody could lay out was left undrawn and unsaid")
        assert len([o for o in out if o["class"] == "shutter"]) == 2, (
            "the shutters went with the sash, which is a second silence")


def test_a_leaf_is_the_width_the_record_states(spec):
    """RE-CUT AT WP-14.3: the leaf is its OWN window's -- sash-light's `(opening - 1) / 2` at the
    width that window is drawn, which `opening_rects` carries -- and no longer the storey's, which
    was taken at another width and left leaves covering 78 to 117 per cent of their window."""
    s_scene, s_ev = spec
    EL = _mod("elevation")
    # a window whose leaves are refused carries none (WP-14.6), and draws none -- held above
    want = {r["id"]: r["shutter_leaf_width_in"] / 12.0
            for f in "SNEW" for r in EL.opening_rects(s_ev, f)["rects"]
            if r["kind"] == "window" and r.get("shutter_leaf_width_in")}
    seen = 0
    for s in s_scene["solids"]:
        if s["class"] != "shutter":
            continue
        rid = s["id"].rsplit("-shutter-", 1)[0]
        xs = [p[0] for p in s["geometry"]["outline"]]
        assert abs((max(xs) - min(xs)) - want[rid]) < 0.01, (
            f"{s['id']} is {max(xs) - min(xs):.3f} ft wide against a stated "
            f"{want[rid]:.3f}")
        seen += 1
    assert seen > 0, "no shutter was measured, so this asserts nothing"


# ------------------------------------------------------------------ the sill


def test_the_sill_is_refused_and_the_reason_names_the_band(tidewater):
    """`window_sill.projection_in` is a BAND on the node this corpus draws, which is
    `oq/a-child-band-replaces-an-ancestor-derivation` reaching its first consumer."""
    scene, _ = tidewater
    sills = [n for n in scene["not_modelled"] if "sill" in n["what"]]
    assert len(sills) == 1, f"{len(sills)} sill refusals"
    assert "band" in sills[0]["why"].lower()
    assert sills[0]["source"] == "kit.window_sill.projection_in"
    assert not [s for s in scene["solids"] if s["class"] == "sill"]


# ------------------------------------------------------------------ the chimney


def test_a_judged_stack_is_an_axis_and_a_named_judgment_and_never_a_solid(tidewater):
    scene, ev = tidewater
    assert ev.get("chimney_stack_plan_judgment"), (
        "the Tidewater stack's plan size is no longer a judgment, so this test now asserts "
        "nothing about the branch it was written for")
    axes = [s for s in scene["solids"] if s["class"] == "chimney"
            and s["geometry"]["type"] == "plane"]
    assert axes, "no axis was drawn for a stack the record places"
    assert not [s for s in scene["solids"] if s["class"] == "chimney"
                and s["geometry"]["type"] == "box"], (
        "a solid stack was drawn at a plan size the corpus declines to settle")
    # ONE JUDGMENT PER AXIS, COUNTED AMONG THE STACKS' OWN (WP-14.3). The transom over the
    # Tidewater door is a second judgment on the same scene -- its height is `judgment: true` --
    # so the census is of the chimney entries, named, and the transom is asserted to be there
    # too, so a filter that matched nothing cannot pass for one that matched the stacks.
    stacks = [j for j in scene["judgment"] if j["what"].startswith("chimney stack")]
    assert len(stacks) == len(axes)
    assert [j for j in scene["judgment"] if j["what"] == "the transom over the entrance door"]
    assert len(scene["judgment"]) == len(axes) + 1
    assert all(s["kind"] == "judgment" for s in axes)
    assert any("mason will build 18 or 27" in j["why"] for j in stacks)


def test_a_judged_stacks_axis_stands_at_the_centre_of_the_square_the_placement_seats():
    """DRIVEN (WP-14.6). The axis is what the shipped corpus draws -- every stack's plan size is a
    judgment -- and nothing pinned WHERE it stands: moving it back onto the flue's point on the
    gable wall's outside face, where it stood until WP-14.6, left every test green. The seat is
    the roof record's `plan_rect_ft`, one wall thickness from the scene's clear frame; with the
    old point the axis stands 1 ft east of the seat's centre, inside the wall."""
    states = SC._States()
    roof = {"chimneys": {"applicable": True, "positions": [
                {"x_ft": 0.0, "y_ft": 5.0, "grade_to_ridge_ft": 28.0,
                 "height_above_ridge_ft": 8.0, "total_height_grade_ft": 36.0,
                 "plan_rect_ft": [-2.0, 4.0, 0.0, 6.0], "side": "exterior"}]},
            "main": {"ridge": {"grade_to_ridge_ft": 28.0}}}
    section = {"footprint": {"width_ft": 40, "depth_ft": 30}, "wall": {"exterior_in": 12}}
    out = SC._chimneys(roof, {"chimney_stack_plan_in": 24.0,
                              "chimney_stack_plan_judgment": True}, section, states)
    assert [s["geometry"]["type"] for s in out] == ["plane"], out
    verts = out[0]["geometry"]["vertices"]
    # the seat's centre is (-1, 5) in the roof's frame, so (-2, 4) in this one
    assert [v[:2] for v in verts] == [[-2.0, 4.0], [-2.0, 4.0]], verts
    assert [v[2] for v in verts] == [0.0, 36.0], "from grade to the record's own height"


def test_a_stack_the_placement_seated_no_square_for_is_refused_and_not_centred():
    """DRIVEN, as the solid branch above is. A box needs a seat: which side of its gable wall a
    stack stands on is the plan's fact, written by `threshold._stack_rect` and carried by
    `roof.py` as `plan_rect_ft`. With none the old code centred the box on the flue's point on
    the wall's outside face -- half of it inside the wall. It is refused by name now."""
    states = SC._States()
    roof = {"chimneys": {"applicable": True, "positions": [
                {"x_ft": 0.0, "y_ft": 5.0, "grade_to_ridge_ft": 28.0,
                 "height_above_ridge_ft": 8.0, "total_height_grade_ft": 36.0}]},
            "main": {"ridge": {"grade_to_ridge_ft": 28.0}}}
    section = {"footprint": {"width_ft": 40, "depth_ft": 30}, "wall": {"exterior_in": 12}}
    out = SC._chimneys(roof, {"chimney_stack_plan_in": 24.0,
                              "chimney_stack_plan_judgment": False}, section, states)
    assert out == [], out
    said = [n for n in states.not_modelled if n.get("class") == "chimney"]
    assert len(said) == 1 and "seats no square" in said[0]["why"], said
    assert said[0]["source"] == "roof.chimneys.positions[0].plan_rect_ft"


def test_a_stack_whose_plan_size_is_stated_is_a_solid():
    """DRIVEN. No node in this corpus states a chimney plan size that is not a judgment, so the
    solid branch is unreachable and a guard over the shipped plans would pass with it deleted."""
    states = SC._States()
    # `total_height_grade_ft` is the key `roof.py` writes and `_chimneys` reads. The first
    # version of this fixture omitted it and the function fell back onto an editorial 2 ft
    # above the ridge -- so the test drove the branch and asserted the PLAN size while nothing
    # anywhere read the stack's HEIGHT, which is how a stack six feet short of its own record
    # shipped through a suite written for exactly this function.
    # THE SQUARE THE PLACEMENT SEATS (WP-14.6): an exterior stack on the W gable, wholly
    # outboard of its outside face (x = 0 in the roof's frame), 2 ft square about y = 5.
    roof = {"chimneys": {"applicable": True, "positions": [
                {"x_ft": 0.0, "y_ft": 5.0, "grade_to_ridge_ft": 28.0,
                 "height_above_ridge_ft": 8.0, "total_height_grade_ft": 36.0,
                 "plan_rect_ft": [-2.0, 4.0, 0.0, 6.0], "side": "exterior"}]},
            "main": {"ridge": {"grade_to_ridge_ft": 28.0}}}
    section = {"footprint": {"width_ft": 40, "depth_ft": 30}, "wall": {"exterior_in": 12}}
    out = SC._chimneys(roof, {"chimney_stack_plan_in": 24.0,
                              "chimney_stack_plan_judgment": False}, section, states)
    assert [s["class"] for s in out] == ["chimney"]
    assert out[0]["geometry"]["type"] == "box"
    assert abs(out[0]["geometry"]["size"][0] - 2.0) < 1e-9, "24 in is 2 ft"
    # ON THE SEAT, one wall thickness (1 ft) into this frame: wholly outboard of the wall's
    # outside face at x = -1, where the old box straddled the face, half inside the wall
    assert out[0]["geometry"]["origin"][:2] == [-3.0, 3.0], out[0]["geometry"]
    # AND THE HEIGHT IS THE RECORD'S, WHICH NOTHING ASSERTED (WP-12.8). `_chimneys` read
    # `grade_to_cap_ft` -- a key nothing in this repository writes -- so the `or` fell through
    # to an editorial 2.0 ft above the ridge on every stack on every plan. On the Tidewater
    # record that is 41.03 ft drawn against a stated 47.03, BELOW the 6 ft minimum the same
    # roof record judges `ok: True`, and six feet away from where `render_elevation` puts the
    # same stack. Every test here read the plan size and none read the height.
    assert abs(out[0]["geometry"]["size"][2] - 36.0) < 1e-9, (
        f'the stack rises to {out[0]["geometry"]["size"][2]} against a stated '
        "total_height_grade_ft of 36.0")
    assert states.judgment == [], "a stated size is not a judgment"


def test_a_stack_the_roof_cannot_carry_is_refused(spec):
    """The spec Colonial's massing calls for gable-end stacks and its roof judges no ridge to
    measure one against — and the refusal must SAY that rather than a stack silently not
    appearing.

    THE FIRST VERSION OF THIS TEST ASSERTED ONLY THE ABSENCE, which is the whole finding
    (WP-12.8). Its body was one negative assertion; deleting the refusal outright, and deleting
    `_chimneys` entirely, both left it green and the whole file green. And the refusal it named
    was not even the one this record takes: `_chimneys` returned `[]` on empty `positions`
    before reaching any refusal at all, so a four-over-four whose hearth is `gable-end-paired`
    read as a house that simply has no fires. The roof record had the reason in full and the
    scene dropped it.
    """
    scene, _ev = spec
    assert not [s for s in scene["solids"] if s["class"] == "chimney"]
    said = [n for n in scene["not_modelled"] if n.get("class") == "chimney"]
    assert len(said) == 1, (
        f"{len(said)} chimney refusals — a house whose massing calls for stacks and draws none "
        "owes the reader exactly one reason")
    # the reason is the ROOF's own sentence, republished rather than composed here
    assert said[0]["source"] == "roof.chimneys.note"
    assert "ridge" in said[0]["why"], said[0]["why"]
    # AND THE PREMISE, so this cannot go quiet the day the spec Colonial judges a ridge:
    # the reason must name a stack the record ASKED FOR, not merely a house without one.
    assert "chimney" in said[0]["why"].lower(), said[0]["why"]


# ------------------------------------------------------------------ the dormers


def test_a_dormer_the_roof_cannot_carry_is_named_with_the_records_own_reason():
    """DRIVEN, and the field names are the point. `PLAN-OF-ACTION.md` says this package must not
    read `placeable` or `not_drawn_reason` because they do not exist. They do — `elevation.py`
    1971-1980 — and `render_elevation.py` has read them since they landed."""
    states = SC._States()
    out = SC._dormers({"dormers": {"stated": True, "refused": False, "count": 3, "placeable": False,
                                   "not_drawn_reason": "the roof record could not judge a pitch"}},
                      states)
    assert out == []
    named = [n for n in states.not_modelled if n["source"] == "elevation.dormers.not_drawn_reason"]
    assert len(named) == 1
    assert "could not judge a pitch" in named[0]["why"]


def test_a_record_that_states_no_dormer_says_nothing_at_all():
    """Not a reassuring zero: a house that states no dormers has none to refuse."""
    states = SC._States()
    assert SC._dormers({"dormers": {"stated": False}}, states) == []
    assert states.not_modelled == []


def test_a_stated_count_of_zero_is_a_house_with_no_dormers_and_not_a_refusal(tidewater, spec):
    """BOTH SHIPPED PLANS ARE THIS CASE, so it is asserted on the real records rather than driven.

    `stated: True, count: 0` is a MEASURED ZERO — the record considered dormers and says the
    house has none. The first version of `_dormers` gated on `stated` and filed a `not_modelled`
    entry against both, which says this layer failed to model something that is not there. That
    is the fake-unjudged collapse in the direction nobody looks for, and it moved the shipped
    corpus's disclosure counts by one apiece before it was caught.

    `elevation.py` 1954 is the authority and the assertion below states it: `placeable` and
    `not_drawn_reason` are written only where the count is truthy, so a zero-count record cannot
    reach the branch that refuses.
    """
    for scene, ev in (tidewater, spec):
        d = ev["dormers"]
        assert d.get("stated") and not d.get("count"), (
            "a shipped plan has grown dormers, so this test is no longer about the case it was "
            "written for — re-derive it rather than re-pinning it")
        assert d.get("placeable") is None and d.get("not_drawn_reason") is None, (
            "the elevation wrote a placement verdict for a house with no dormers")
        assert not [n for n in scene["not_modelled"] if "dormer" in n["source"]], (
            f"{[n['source'] for n in scene['not_modelled']]} — a house with no dormers has "
            "nothing for this layer to refuse")


def test_a_shortfall_is_named_separately_from_an_unplaceable_roof():
    states = SC._States()
    SC._dormers({"dormers": {"stated": True, "count": 4, "placeable": True,
                             "placement_shortfall_note": "4 declared, 3 bays free"}}, states)
    srcs = {n["source"] for n in states.not_modelled}
    assert "elevation.dormers.placement_shortfall_note" in srcs
    assert "elevation.dormers.not_drawn_reason" not in srcs, (
        "a shortfall and an unplaceable roof are different findings")


# ------------------------------------------------------------------ one spelling


def test_the_face_mapping_is_spelled_once():
    """`_face_extrude` was lifted out of `_openings` because WP-12.6 needed it forty more times
    per plan. A second copy is how the north and east openings came to stand proud of their own
    walls in WP-12.1 — a defect no number in the record disagreed with."""
    src = open(os.path.join(ROOT, "build", "scene.py")).read()
    body = src[src.index("def _face_extrude"):]
    body = body[body.index("\n"):]
    # the mapping's own tell: choosing the plane from the face letter
    assert body.count('"xz", (oy if face ==') == 1, (
        "the face-to-plane mapping is spelled more than once in scene.py")
    assert src.count('"yz", (ox if face ==') == 1


def test_the_key_this_function_reads_is_the_key_the_elevation_writes(tidewater, spec):
    """THE DEFECT THIS PACKAGE SHIPPED AND ITS OWN THREE TESTS COULD NOT SEE.

    `build_elevation` writes `dormers` — plural, `elevation.py` 2012 — and `render_elevation.py`
    reads `elev.get("dormers")` in both of its readers. `scene._dormers` read `dormer`, so it
    took `{}` on every record in the corpus: no dormer drawn, no refusal recorded, no
    disclosure. Nothing failed, because a house that states no dormers and a function that
    cannot find the block it would read are the same empty answer.

    **The three tests above could not catch it and would never have caught it**, because every
    one of them drives `_dormers` with a hand-built dict — and that dict was written from the
    same wrong key as the code, so the fixture and the defect corroborated each other. A driven
    test proves the branch runs; it says nothing about whether anything reaches the branch.

    So this one takes the name off a REAL elevation and hands the function the real block. It is
    deliberately not a source-text grep for the string `dormers`: the property is that the two
    modules agree about where the record lives, and the only way to assert that is to route one
    into the other.
    """
    for scene, ev in (tidewater, spec):
        assert "dormers" in ev, (
            "build_elevation no longer writes a `dormers` block; scene._dormers reads one, and "
            "a reader of a key nobody writes is silent rather than wrong")
        assert "dormer" not in ev, (
            "the elevation has grown a SINGULAR `dormer` key beside its plural one — two names "
            "for one record is how this defect happened in the first place")

    # and the function really does consume that block rather than falling through on shape
    scene, ev = spec
    states = SC._States()
    SC._dormers({"dormers": dict(ev["dormers"], stated=True, refused=False, count=3, placeable=False,
                                 not_drawn_reason="driven")}, states)
    assert any(n["source"] == "elevation.dormers.not_drawn_reason"
               for n in states.not_modelled), (
        "the real record's own block, with one field driven, reaches no branch — so the key "
        "matches and something else about the shape does not")
