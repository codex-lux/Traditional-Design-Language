"""WP-13.3, the one-bay-system slice: the elevation draws the openings the plan PLACED, where
it placed them, and the three bay systems that lived on one face state one datum.

Measured on 840c7f1 before this: `elevation._face_bays` divided the face's OUTSIDE width evenly
by the plan's bay count and `opening_rects` drew one rectangle per bay per storey off those
centres, never reading a placed window -- 0 of 9 plan windows on the S front fell within 3 in
of an elevation bay centre on the prover, the elevation drew 13 openings on a front the plan
had placed 9 on, and `elevation.py` HARD-CODED the storey-over-storey alignment as a constant
(`bays["count"]` matching, offset 0.0, misaligned False) on a front whose upper windows stand
132 in from the ground's. Three bay systems on one face: the sheet's grid at 9/18/27 (clear),
`facade.rhythm()` at 4.5.. (clear, 9.0 pitch), `_face_bays` at 4.684.. (outside, 9.369 pitch).

The gate row this slice owns is `tests/test_sheet_coherence.py::
test_the_elevations_openings_are_the_plans_placed_openings`, on both engines and both sheets.
These are the guards on HOW it went green -- the datum, the refusals, the measurements that
stopped being constants -- each driven where the shipped corpus cannot reach the branch.

Every elevation here is built on the HEURISTIC, which is deterministic; the prover's placement
is not reproducible under a budget (two runs of the Tidewater record on 15 Sep 2026 gave two
placements, digests 916dabffd3c090e5 and 4bec762c97e72f2e, both OPTIMAL (hard-only)), and the
gate row is where the prover is read.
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


def _b(name):
    return modcache.load(name, os.path.join(ROOT, "build", name + ".py"))


G, ST, RF, EL, RP, FA, AX, RE = (_b(n) for n in
                                 ("geometry", "structure", "roof", "elevation", "render_plan",
                                  "facade", "axis", "render_elevation"))
PLANS = ("tidewater-georgian-careful", "spec-builder-colonial")


# ---------------------------------------------------------------- WP-13.5, the container
#
# THESE FIXTURES READ THE TIDEWATER RECORD AS THE ONE-ELEMENT HOUSE IT WAS UNTIL WP-13.5.
# That package moved the service programme into the dependency the record declares, and this
# file's whole subject is the ELEVATION -- which is drawn for the MAIN BLOCK. With a wing in
# the plan, openings the placer seats in the wing are on no face this elevation has, and the
# layer says so by name ("it stands on the S face of another massing element ... and this
# elevation is of the main block"). That refusal is correct, it is the cost WP-13.5 publishes
# as `oq/the-facade-layer-counts-a-dependencys-windows-as-bays-of-the-front`, and it is
# asserted on the SHIPPED record by the gate (`tests/test_sheet_coherence.py`, whose
# `test_the_elevations_openings_are_the_plans_placed_openings` rows are RED on purpose and are
# NOT re-baselined). What this file measures is the bay system on a house the elevation can
# draw whole, so it strips the container and says so.
def _one_element(plan):
    for lv in plan.get("levels", []):
        for r in lv.get("rooms", []):
            r.pop("block", None)
            r.pop("hyphen", None)
    return plan


def _build(pid):
    plan = _one_element(json.load(open(os.path.join(ROOT, "plans", f"{pid}.json"))))
    G._SOLVE_CACHE.clear()
    res = G.solve(plan, None, engine="heuristic")
    section = ST.build_section(res, None, geometry_result=res)
    roof = RF.build_roof(res, None, section=section)
    return res, section, roof, EL.build_elevation(res, None, section=section, roof=roof)


@pytest.fixture(scope="module")
def built():
    return {pid: _build(pid) for pid in PLANS}


def _fresh(built, pid):
    """A deep copy of one plan's elevation, safe to drive."""
    res, section, roof, elev = built[pid]
    return copy.deepcopy(res), copy.deepcopy(elev)


# ------------------------------------------------------------------ one datum

class TestOneDatum:
    def test_the_face_datum_is_stated_once_and_is_the_outside_face(self, built):
        for pid, (res, section, roof, elev) in built.items():
            d = elev["datum"]
            assert d["x"] == EL.X_DATUM == "outside face"
            assert d["wall_thickness_ft"] == round(section["wall"]["exterior_in"] / 12.0, 4)
            assert d["mirrored"] == EL.FACE_MIRRORED == {"S": False, "E": False, "N": True, "W": True}
            for f in "SNEW":
                assert elev["faces"][f]["datum"] == "outside face", (pid, f)
                assert elev["faces"][f]["mirrored"] is EL.FACE_MIRRORED[f]

    def test_the_conversion_is_one_wall_thickness_on_every_face_and_the_mirror_is_a_stated_switch(self):
        """A plan coordinate along a wall reaches the face by adding the exterior wall, and on the
        north and west faces -- drawn AS SEEN FROM OUTSIDE since WP-16.3 (R2, ruled 29 Sep 2026) --
        it is then measured from the far end: a north elevation seen from the north has east on
        the left, a west one seen from the west has north on the left.

        FROM WP-13.3 UNTIL WP-16.3 THIS TEST ASSERTED THE OPPOSITE, and said why: the first version
        of that slice mirrored N and W and the Round put the spec Colonial's placed front door
        44.0 ft from where the plan seats it, because `scene._face_extrude` laid every face out
        unmirrored. The ruling flipped the switch AND every reader with it (the scene, the stack
        axes and outlines, the roof's per-face profiles, the DXF, the entrance tie-break), and
        this asserts the switch's ruled value so that flipping it back is a visible decision and
        not a drift."""
        W, D, t = 63.0, 38.17, 1.2917
        assert EL.FACE_MIRRORED == {"S": False, "E": False, "N": True, "W": True}
        assert EL.face_u_ft("S", 9.0, W, D, t) == pytest.approx(9.0 + t)
        assert EL.face_u_ft("E", 6.689, W, D, t) == pytest.approx(6.689 + t)
        # the outside width is W + 2t and the point stands at 9.5 + t from the west end of it, so
        # from the east end, which is the north face's left as seen, it is W + t - 9.5
        assert EL.face_u_ft("N", 9.5, W, D, t) == pytest.approx(W + t - 9.5)
        assert EL.face_u_ft("W", 2.264, W, D, t) == pytest.approx(D + t - 2.264)
        with pytest.raises(ValueError):
            EL.face_u_ft("X", 0.0, W, D, t)
        # the inverse is the one `scene._entrance_agreement` reads, and it is an inverse
        for f, a in (("S", 9.0), ("E", 6.689), ("N", 9.5), ("W", 2.264)):
            assert EL.face_along_ft(f, EL.face_u_ft(f, a, W, D, t), W, D, t) == pytest.approx(a)
        # and the switch is live: flipped back by hand, the same function measures from the near
        # end, so the conversion is the switch's and not a second spelling of the direction
        saved = dict(EL.FACE_MIRRORED)
        try:
            EL.FACE_MIRRORED["N"] = False
            assert EL.face_u_ft("N", 9.5, W, D, t) == pytest.approx(9.5 + t)
        finally:
            EL.FACE_MIRRORED.clear()
            EL.FACE_MIRRORED.update(saved)

    def test_the_three_bay_systems_agree_on_where_bay_one_is(self, built):
        """The sheet's grid (the module repeated from the clear face), `facade.rhythm()`'s
        centres (clear) and `_face_bays`' centres (outside) are ONE system: the rhythm's centre
        is the midpoint of the grid's bay and the face's centre is the rhythm's plus one wall.
        Until WP-13.3 the face divided its OUTSIDE width by the count instead, 9.369 ft against
        the plan's 9.0, so bay 1 stood at 4.684 ft outside against 4.5 clear -- 13.3 in apart
        at the far end of the front."""
        res, section, roof, elev = built["tidewater-georgian-careful"]
        rh = FA.rhythm(res)
        assert rh["verdict"] == "derived", rh
        fp = res["footprint"]
        module, bays = fp["bay_module_ft"], fp["bays"]
        assert fp["width_ft"] == pytest.approx(module * bays), \
            "the premise: the plan's width is its bays times its module, so the grid and the rhythm can agree"
        t = section["wall"]["exterior_in"] / 12.0
        face = elev["faces"]["S"]
        assert face["spacing_source"] == "facade.rhythm()"
        assert face["clear_centres_ft"] == [o["centre_ft"] for o in rh["bays_out"]]
        for i, (c_clear, c_out) in enumerate(zip(face["clear_centres_ft"], face["centres_ft"])):
            assert c_clear == pytest.approx((i + 0.5) * module, abs=1e-3), "the rhythm's bay is the grid's bay"
            assert c_out == pytest.approx(c_clear + t, abs=1e-3), "the face's centre is the rhythm's plus one wall"
        assert face["actual_bay_width_in"] == pytest.approx(module * 12.0)
        # and the N face is the same system seen from the other side (R2, WP-16.3): each centre is
        # the S face's reflected about the face's DRAWN width, so its CLEAR centres run east to west
        # -- the pairing of a face `u` with its plan coordinate is what the mirror must not break.
        # A rhythm symmetric about the house's centre line gives the S face's numbers again, less
        # the footprint's own rounding: the drawn width is the stated 47.58 ft and the exact span
        # 47.5833, so the N face, which is measured from the drawn EAST end, reads every centre
        # 0.0033 ft less -- the same end-of-the-house rounding the S face carries at its right.
        n = elev["faces"]["N"]
        assert n["mirrored"] is EL.FACE_MIRRORED["N"] is True
        assert n["clear_centres_ft"] == sorted(face["clear_centres_ft"], reverse=True)
        Wc = section["footprint"]["clear_width_ft"]
        Dc = section["footprint"]["clear_depth_ft"]
        wide = section["footprint"]["width_ft"]     # the face's drawn width, the mirror's axis
        for u, c in zip(n["centres_ft"], n["clear_centres_ft"]):
            assert u == pytest.approx(EL.face_u_ft("N", c, Wc, Dc, t, outside_ft=wide), abs=1e-3), (u, c)
        eps = wide - (Wc + 2.0 * t)
        assert n["centres_ft"] == pytest.approx([c + eps for c in face["centres_ft"]], abs=1e-3)

    def test_a_gable_end_and_a_plan_with_no_rhythm_keep_the_formula_and_say_so(self, built):
        res, section, roof, elev = built["tidewater-georgian-careful"]
        for f in "EW":
            assert elev["faces"][f]["spacing_source"] != "facade.rhythm()"
            assert elev["faces"][f]["clear_centres_ft"] is None
        _r, _s, _rf, spec = built["spec-builder-colonial"]
        assert FA.rhythm(_r)["verdict"] == "could-not-evaluate"
        assert all(spec["faces"][f]["spacing_source"] != "facade.rhythm()" for f in "SNEW")


# ------------------------------------------------------------------ the openings are the plan's

class TestTheOpeningsAreThePlans:
    def test_every_drawn_opening_is_a_placed_opening_and_every_placed_one_is_drawn_or_refused(self, built):
        for pid, (res, section, roof, elev) in built.items():
            for f in "SNEW":
                got = EL.opening_rects(elev, f)
                placed = elev["faces"][f]["placed"]
                drawn = {(r["room"], r["storey"], r["along_ft"]) for r in got["rects"]}
                assert len(drawn) == len(got["rects"]), "two rects for one placed opening"
                stack_refused = {(x["room"], x["storey"]) for x in got["refused"]
                                 if x["source"].endswith(".stack_axes_ft")}
                for p in placed:
                    key = (p["room"], p["storey"], p["along_ft"])
                    assert key in drawn or (p["room"], p["storey"]) in stack_refused, (pid, f, key)
                assert len(got["rects"]) <= len(placed), (pid, f, "a rect with no placed opening")
            # AND THE RHYTHM IS NOT DRAWN, which is the whole subject: the Tidewater upper front
            # places FIVE windows against a seven-bay rhythm. It was four until the 17 Sep merge
            # of Phase 13 into the second Phase 11 line -- main's WP-11.17 entrance front and
            # WP-11.18 partition share re-place this ground floor and the upper with it, and
            # `primary` gains a sash. The INEQUALITY is what the test is about and the figure is
            # asserted beside it so a rhythm that started being drawn fails here either way.
        elev = built["tidewater-georgian-careful"][3]
        up = [r for r in EL.opening_rects(elev, "S")["rects"] if r["storey"] == "upper"]
        assert elev["faces"]["S"]["count"] == 7
        assert len(up) < elev["faces"]["S"]["count"], "the upper front is drawn from the rhythm"
        # FOUR AGAIN AT WP-16.6 (1 Oct 2026), BY A REFUSAL AND NOT A RE-PLACEMENT. R6 (ruled
        # 29 Sep 2026) seats an upper window on the axis of the opening below it, or refuses it
        # by name where its room cannot take it there. `chamber3` stands over the drawing room's
        # second window and the library's: the first axis is at 51.401 ft, 0.111 ft inside the
        # chamber's own west wall, where a 3.5 ft sash cannot stand, so that sash is refused
        # (`rule: alignment`) and the other four stand exactly on openings below.
        # WP-19.1 (30 Nov 2026): five. The porch is outside the block and the passage is laid as
        # a strip behind it, so this one-element fixture is re-placed: the search lays the strip
        # at the east end of the 63 ft front. `chamber3` stands over that end with one opening
        # below its run, the front door at 57.0 ft. One of its two sashes takes that axis; the
        # other has no opening below it and is seated by the pier rule (R6a), where the old
        # placement gave it an axis its room could not take and R6 refused it. The inequality
        # above is the subject and still holds, 5 < 7.
        # WP-19.1, round three (30 Nov 2026): four, and the paragraph above is of rounds one and
        # two. The through passage is laid in the centre on every candidate now, so this
        # fixture's strip is at x = 25.5 to 37.5 and its front door at 31.5 ft, the centre bay.
        # `chamber3` stands over the library at the east end, 54 to 63 ft, with one opening
        # below its run, the library's window at 59.802 ft. Its inner sash is seated first, by
        # the pier rule at 57.0 ft, and the unit that would take the window's axis is then
        # refused by name (`rule: alignment`: the wall beside the seated sash would fall below
        # 1 x the wider window). The other three upper sashes are the principal chamber's two
        # and the upper passage's. The inequality is the subject and holds, 4 < 7.
        assert len(up) == 4, (
            "four before the 17 Sep merge, five after it, four at WP-16.6, five at WP-19.1 and "
            "four again once the passage was centred; re-derive per plan and name the placement "
            "that moved rather than re-pinning")

    def test_an_empty_bay_is_stated_empty_and_not_filled_from_the_rhythm(self, built):
        """The ruling's trap: *"the window that gets invented to complete a rhythm is this
        ruling's version of the invented measurement OQ 52 swept out"*. On the Tidewater
        front the plan places no upper window in the two bays either side of the centre; no
        rect stands within half a bay of those centres at the upper storey."""
        res, section, roof, elev = built["tidewater-georgian-careful"]
        face = elev["faces"]["S"]
        up = [r["cx_in"] / 12.0 for r in EL.opening_rects(elev, "S")["rects"] if r["storey"] == "upper"]
        half_bay = face["actual_bay_width_in"] / 24.0
        empty = [c for c in face["centres_ft"] if not any(abs(c - u) < half_bay for u in up)]
        assert len(empty) >= 2, f"the premise: the plan leaves upper bays empty ({empty})"
        placed_up = [p["u_ft"] for p in face["placed"] if p["storey"] == "upper"]
        for c in empty:
            assert not any(abs(c - u) < half_bay for u in placed_up), "the plan placed something there after all"

    def test_a_placer_refusal_reaches_the_refused_list_by_name(self, built):
        """A window the placer declined is named in `placed_refused` with the placer's own
        reason, republished by `opening_rects` so every caller reports it, and the count of
        units is the record's own `count` less what was placed."""
        res, section, roof, elev = built["tidewater-georgian-careful"]
        want = {}
        for i, lv in enumerate(res["levels"]):
            for r in lv["rooms"]:
                for w in r.get("windows") or []:
                    if w.get("unplaced"):
                        n = int(w.get("count") or 1) - len(w.get("positions_ft") or [])
                        if n > 0:
                            want[(w["wall"].upper(), r["id"], i == 1)] = (n, w["unplaced"]["reason"])
        assert want, "the premise: the placer refused something on this plan"
        seen = {}
        for f in "SNEW":
            for x in EL.opening_rects(elev, f)["refused"]:
                if x.get("kind") == "window" and "placer refused" in x["why"]:
                    seen[(f, x["room"], x["storey"] == "upper")] = (x["units"], x["why"])
        assert set(seen) == set(want), (set(seen) ^ set(want))
        for k, (n, reason) in want.items():
            assert seen[k][0] == n and reason in seen[k][1], k

    def test_an_opening_on_another_elements_face_is_refused_by_name(self, built, monkeypatch):
        """The elevation is of the main block. A dependency's window at x = -14 is not on the
        main block's south wall, and a window whose across-the-wall coordinate is not the
        block's face is refused with both coordinates named. Driven, because no shipped plan
        carries a `block` tag (WP-11.14)."""
        res, elev = _fresh(built, "tidewater-georgian-careful")
        section = elev["section"]
        real = RP.openings_of_level

        def off_face(plan, lv, i=None):
            op = real(plan, lv, i)
            if op["windows"]:
                op["windows"][0] = dict(op["windows"][0], edge_ft=5.0)
            return op
        monkeypatch.setattr(RP, "openings_of_level", off_face)
        po = EL.placed_openings(section["geometry"], section, elev["entrance_face"], elev["faces"])
        hit = [x for f in "SNEW" for x in po["faces"][f]["refused"]
               if "another massing element" in x["why"]]
        assert len(hit) == 2, [x["why"] for x in hit]        # one per placed level
        assert all("5.0 ft" in x["why"] for x in hit)

    def test_an_opening_on_a_third_level_is_refused_by_name(self, built):
        res, elev = _fresh(built, "tidewater-georgian-careful")
        section = elev["section"]
        placed = copy.deepcopy(section["geometry"])
        third = copy.deepcopy(placed["levels"][0])
        third["index"] = 2
        third["rooms"] = [r for r in third["rooms"] if r["id"] == "drawing"]
        placed["levels"].append(third)
        po = EL.placed_openings(placed, section, elev["entrance_face"], elev["faces"])
        hit = [x for f in "SNEW" for x in po["faces"][f]["refused"] if "level 2" in x["why"]]
        assert hit and all(x["level_index"] == 2 for x in hit)
        assert all(x["storey"] is None for x in hit)

    def test_the_entrance_is_the_widest_door_and_agrees_with_axis_door_bay(self, built):
        """`axis.door_bay`'s rule -- the widest door on the front is the front door -- restated
        in `placed_openings` because that function returns no door on an even bay count and
        the elevation still has to dress one. Held to it wherever both answer.

        **AND ON ONE READING THEY DISAGREE, BECAUSE THE RULE IS APPLIED TO A NUMBER THE RECORD
        NEED NOT STATE (found at the 17 Sep merge).** `plans/tidewater-georgian-careful.json`
        writes the porch's front door as `{"to": "exterior"}` with no `width_ft`.
        `openings.place` supplies 3.5 ft (`openings.py:494`'s `or 3.5`) and the elevation ranks
        on that; `axis.front_openings` copies `d.get("width_ft")` off the record and
        `door_bay`'s `max(..., key=width or 0)` therefore scores that door **ZERO**. On the
        one-element reading of that record the front carries two doors -- the porch's at 31.5 ft
        (3.5 ft supplied, the CENTRE bay of seven) and the kitchen's at 6.78 (3.0 ft stated,
        bay 0) -- so the elevation dresses the porch and `door_bay` returns
        `off-the-centre-bay` naming the KITCHEN. `plan_check` emits
        `drawn-door-off-the-centre-bay` off `door_bay`, so the corpus convicts a placement whose
        widest front door stands dead on the centre line: the OQ 52 family.

        **IT WAS INERT UNTIL THE MERGE AND IS STILL RIGHT ON EVERY SHIPPED RECORD, BOTH
        MEASURED.** Swept over the sixteen shipped plans, exactly ONE places more than one door
        on the main block's front -- the tagged Tidewater record -- and there the door with a
        stated width is the real entrance, so the answer is correct by luck rather than by rule.
        Before the merge the one-element front carried ONE door, and `max` over one element
        cannot be wrong. **Not fixed here**: what a door record stating no width means to a rule
        that ranks widths is a question with a checker's verdict behind it, and spending that
        inside a merge resolution is how a merge stops being one thing --
        `oq/the-front-door-is-chosen-by-a-width-the-record-need-not-state`. The disagreement is
        asserted by NAME so it cannot go quiet, and so a SECOND one fails here."""
        # (plan id, the elevation's entrance room, door_bay's room) -- the known divergence.
        # WP-19.1 (30 Nov 2026): the set is empty on both fixtures. The porch is outside the
        # block, so the front door is the door of the room behind it (`outward`), and the record
        # states that door's width: 3.5 ft on the Tidewater passage, 3 ft on the spec Colonial's
        # foyer. The porch's own `{"to": "exterior"}` door, the one with no width, is an open side
        # now and stands on no wall. Both readers name one door on each plan. The disagreement
        # itself is not closed, so it is driven below on a record that still commits it.
        KNOWN = set()
        seen = set()
        for pid, (res, section, roof, elev) in built.items():
            face = elev["entrance_face"]
            ents = [p for p in elev["faces"][face]["placed"] if p.get("entrance")]
            assert len(ents) == 1, pid
            rects = [r for r in EL.opening_rects(elev, face)["rects"] if r["entrance"]]
            assert len(rects) == 1 and rects[0]["room"] == ents[0]["room"]
            db = AX.door_bay(res)
            if not db.get("room"):
                continue
            if db["room"] == ents[0]["room"]:
                assert ents[0]["along_ft"] == pytest.approx(db["position_ft"]), pid
                continue
            seen.add((pid, ents[0]["room"], db["room"]))
            # The cause is asserted, not assumed: some door on this front must state no width.
            doors = [o for o in AX.front_openings(res, 0)["openings"] if o["kind"] == "door"]
            assert len(doors) > 1 and any(o.get("width_ft") is None for o in doors), (
                f"{pid}: the two readers disagree about the entrance and it is NOT the "
                f"unstated-width cause this test knows about: {doors}")
        assert seen == KNOWN, (
            f"the set of plans where the elevation's entrance and `axis.door_bay` disagree has "
            f"moved: {seen} against {KNOWN}. Re-derive both readers' door widths before "
            f"touching this -- and if the two should be ONE reader, that is "
            f"`oq/the-front-door-is-chosen-by-a-width-the-record-need-not-state`, not a pin.")
        # WP-19.1 (30 Nov 2026): driven, because no shipped front carries two doors of which one
        # states no width any more. The Tidewater passage's front door loses its stated width
        # and the library gains a 3 ft door on the same front. The placer's 3.5 ft is what the
        # elevation ranks the passage door on, and `door_bay` scores it zero and names the
        # library: the same cause, on a hand-built record, so the question cannot go quiet.
        # WP-19.1, round three (30 Nov 2026): the driven door is 3.25 ft where it was 3.0. With
        # the passage centred the kitchen is on this fixture's front again with its own outside
        # door (3 ft, stated, at 6.94 ft), so the front carries two doors as placed; both state
        # a width and both readers name the passage, which the loop above holds. Once the
        # passage door's width is taken off, a 3.0 ft library door would tie the kitchen's and
        # `door_bay` would name whichever comes first. At 3.25 ft the library's is the widest
        # stated door and the narrower than the placer's 3.5 ft, so each reader's answer is
        # decided by the rule under test and not by the order of the rooms.
        res, _e = _fresh(built, "tidewater-georgian-careful")
        rooms = {r["id"]: r for r in res["levels"][0]["rooms"]}
        front = next(d for d in rooms["passage"]["doors"] if d.get("outward"))
        assert front["wall"] == "S" and front.pop("width_ft") == 3.5
        g = rooms["library"]["geometry"]
        assert g["y_ft"] == 0, "the library has left the front; pick another front room"
        rooms["library"].setdefault("doors", []).append(
            {"to": "exterior", "width_ft": 3.25, "wall": "S", "hinge": "low",
             "position_ft": g["x_ft"] + g["width_ft"] / 2, "swing_into": "library"})
        e2 = EL.build_elevation(res, None, section=ST.build_section(res, None, geometry_result=res))
        ents = [p for p in e2["faces"]["S"]["placed"] if p.get("entrance")]
        assert [p["room"] for p in ents] == ["passage"]
        assert AX.door_bay(res)["room"] == "library", (
            "`door_bay` no longer scores an unstated width zero: the two readers agree on the "
            "driven record, and the open question may be closed rather than driven here")

    def test_with_two_front_doors_the_wider_is_the_entrance_whichever_comes_first(self, built, monkeypatch):
        """Driven, because a first-door rule and a widest-door rule agree wherever the corpus
        seats only one. The prover seats two on this front (measured 15 Sep 2026: 36 in at
        7.79 ft and 42 in at 57.79 ft), so the rule matters on the sheet the bench draws; here
        a NARROWER door is added west of the widest real one and the entrance must stay on the
        wider.

        **THE REAL DOOR COUNT IS READ RATHER THAN ASSUMED, AND IT WAS ONE UNTIL THE 17 SEP
        MERGE.** The one-element front now carries two of its own (kitchen 3.0 ft at 6.78,
        porch 3.5 at 31.5), so `len(doors) == 2` was a statement about the placement rather
        than about the rule -- WP-11.17's own lesson, a guard that named what the placer
        happened to produce. The driven door is now placed relative to the WIDEST real door and
        the assertion is that it comes FIRST and is not the entrance, whatever else is there."""
        res, elev = _fresh(built, "tidewater-georgian-careful")
        section = elev["section"]
        real = RP.openings_of_level
        face = elev["entrance_face"]
        before = [p for p in elev["faces"][face]["placed"] if p["kind"] == "door"]
        assert before, "the fixture seats no front door at all, so nothing is driven"
        widest = max(before, key=lambda p: p.get("width_ft") or 0)

        def two_doors(plan, lv, i=None):
            op = real(plan, lv, i)
            front = [d for d in op["exterior"] if d["wall"] == face]
            wide = max(front, key=lambda d: d["width_ft"]) if front else None
            if wide is not None:
                d = dict(wide, room="drivenroom", at_ft=min(x["at_ft"] for x in front) - 4.0,
                         width_ft=wide["width_ft"] - 0.5)
                op["exterior"].insert(0, d)
            return op
        monkeypatch.setattr(RP, "openings_of_level", two_doors)
        po = EL.placed_openings(section["geometry"], section, face, elev["faces"])
        doors = [p for p in po["faces"][face]["placed"] if p["kind"] == "door"]
        assert len(doors) == len(before) + 1, (
            f"the drive did not land: {len(before)} real door(s) before, {len(doors)} after")
        assert doors[0]["room"] == "drivenroom", "the narrower door must come first"
        ents = [p for p in doors if p["entrance"]]
        assert len(ents) == 1 and ents[0]["room"] != "drivenroom", (
            "the entrance is the widest door, not the first")
        assert ents[0]["room"] == widest["room"], (
            "the entrance moved off the widest real door when a narrower one was added")

    def test_the_alignment_tolerance_is_read_from_the_fault_and_moves_with_it(self, tmp_path):
        """A transcribed 2.0 would agree with the record today and stop agreeing the day the
        fault moved; the loader is handed a fault stating 3.5 and must say 3.5, and one
        stating no at-most figure and must refuse by name."""
        rec = json.load(open(os.path.join(ROOT, "faults", "storeys-out-of-vertical-alignment.json")))
        rec["test"]["threshold"] = 3.5
        p = tmp_path / "f.json"
        p.write_text(json.dumps(rec))
        tol, src = EL._load_alignment_tolerance(str(p))
        assert tol == 3.5 and src.endswith("f.json#test.threshold"), (tol, src)
        assert EL.ALIGNMENT_TOL_SOURCE == "faults/storeys-out-of-vertical-alignment.json#test.threshold"
        rec["test"]["direction"] = "at-least"
        p.write_text(json.dumps(rec))
        tol, why = EL._load_alignment_tolerance(str(p))
        assert tol is None and "no at-most figure" in why
        assert EL._load_alignment_tolerance(str(tmp_path / "missing.json"))[0] is None

    def test_build_elevation_reads_the_placement_it_is_handed_and_does_not_re_solve(self, built):
        """THE FINDING OF THE GATE'S FIRST RUN. `build_section`'s default re-solves whatever it
        is handed on the heuristic, so `build_elevation(cp_placed)` with no section drew the
        SEARCH's seven front openings over the prover's three -- WP-12.0's own defect at this
        function's door, invisible while the elevation drew a rhythm. Driven here by moving
        one placed window and handing the record over bare: the elevation follows the record,
        and a re-solve would have put the sash back."""
        res, _elev = _fresh(built, "tidewater-georgian-careful")
        room = next(r for r in res["levels"][0]["rooms"] if r["id"] == "drawing")
        win = next(w for w in room["windows"] if (w.get("wall") or "").upper() == "S")
        old = float(win["positions_ft"][0])
        win["positions_ft"][0] = old + 3.0
        assert EL.carries_a_placement(res)
        elev = EL.build_elevation(res)
        t = elev["section"]["wall"]["exterior_in"] / 12.0
        got = [r["cx_in"] / 12.0 for r in EL.opening_rects(elev, "S")["rects"]
               if r["room"] == "drawing" and r["storey"] == "ground"]
        assert any(abs(u - (old + 3.0 + t)) < 1e-6 for u in got), (got, old + 3.0 + t)
        assert not any(abs(u - (old + t)) < 1e-6 for u in got), "the sash went back: the record was re-solved"
        assert elev["section"]["geometry"] is res, "the section was built on some other record"

    def test_a_secondary_door_carries_no_entrance_and_the_scene_agreement_holds(self, built):
        """A door on a face that is not the entrance front carries no `entrance` block, so no
        surface dresses a back door as a doorcase. The COUNT moved 3 -> 1 at the 17 Sep merge
        (main's WP-11.17 re-places this ground floor and the back hall keeps the only N door);
        what the test is about is the population being non-empty and every member unentranced,
        so the premise is asserted and the figure named beside it."""
        res, section, roof, elev = built["tidewater-georgian-careful"]
        assert elev["entrance_face"] != "N", "N is the entrance front; this test has no subject"
        n = [r for r in EL.opening_rects(elev, "N")["rects"] if r["kind"] == "door"]
        assert n, "no door is drawn on the N face, so nothing is checked"
        assert all(r["entrance"] is None for r in n), [r["room"] for r in n if r["entrance"]]
        # WP-19.1 (30 Nov 2026): three again. On the re-placed fixture the passage runs from the
        # front wall to the rear and its rear door is seated on N, the back hall keeps its N
        # door, and the kitchen stands on the rear wall with its outside door there.
        # WP-19.1, round three (30 Nov 2026): two. The passage is centred on this fixture now
        # and the kitchen is in the south-west corner, so its outside door is on the S front
        # and no longer on the rear wall. The passage's rear door and the back hall's N door
        # are the two on N, and neither carries an entrance.
        assert sorted(r["room"] for r in n) == ["backhall", "passage"], (
            "three before the 17 Sep merge, one after it, three at WP-19.1 and two once the "
            "passage was centred; re-derive and name the placement that moved")


# ------------------------------------------------------------------ the measurements

class TestTheMeasurementsStoppedBeingConstants:
    def test_the_storey_alignment_is_measured_and_its_tolerance_is_the_faults_own(self, built):
        res, section, roof, elev = built["tidewater-georgian-careful"]
        fault = json.load(open(os.path.join(ROOT, "faults", "storeys-out-of-vertical-alignment.json")))
        assert EL.ALIGNMENT_TOL_IN == fault["test"]["threshold"] == 2.0
        assert EL.ALIGNMENT_TOL_SOURCE.endswith("#test.threshold")
        al = elev["front"]["alignment"]
        rects = EL.opening_rects(elev, elev["entrance_face"])["rects"]
        lo = sorted(r["cx_in"] for r in rects if r["storey"] == "ground")
        up = sorted(r["cx_in"] for r in rects if r["storey"] == "upper")
        # recomputed independently of `storey_alignment`
        want_max = max(min(abs(u - l) for l in lo) for u in up)
        assert al["max_abs_offset_in"] == pytest.approx(want_max, abs=1e-3)
        # THE FIGURE LUCAS READ WAS 48.396 IN, 32.316 AFTER THE 17 SEP MERGE, AND IT IS 0.0 SINCE
        # WP-16.6 (1 Oct 2026) -- MEASURED, AND THAT IS THE DIFFERENCE FROM THE CONSTANT IT
        # REPLACED. `elevation.py:1286` used to state the offset as a constant zero whatever the
        # placement did. Now the placer seats every upper window it can on the axis of the
        # opening below it (R6, ruled 29 Sep 2026) and refuses by name the one it cannot, so all
        # four upper sashes on this front stand exactly over a ground opening: the primary
        # chamber's over the kitchen door and the back hall's window, the upper passage's over
        # the porch door, the third chamber's over the library's window. The figure is
        # re-derived above from the drawn rects; the DRIVE below moves one placed sash and
        # watches it move, which a constant could not do.
        # WP-19.1 (30 Nov 2026): 0.0 -> 56.424 in, by one sash, and the rule is unchanged. The
        # fixture is re-placed behind its porch (the passage strip stands at the east end of this
        # one-element front). Four of the five upper sashes stand exactly over a ground opening.
        # The fifth is the third chamber's second sash: the only opening below that room's run is
        # the front door at 57.0 ft, which its first sash takes, so the second has no axis to
        # take and is seated by the pier rule (R6a, `openings._assign_axes`). What R6 promises is
        # asserted: every upper sash whose room has an opening left below it stands on one, and
        # the one off its axis is that room's and no other.
        # WP-19.1, round three (30 Nov 2026): 56.424 -> 33.624 in, still by one sash of the
        # third chamber, and the paragraph above is of rounds one and two. The passage is
        # centred on this fixture now and the front door is at 31.5 ft, not 57.0. Three of the
        # four upper sashes stand exactly over a ground opening: the principal chamber's two
        # over the kitchen door and the back hall's window, the upper passage's over the front
        # door. The third chamber is over the library, whose one seated window is the only
        # opening below the chamber's run, at 59.802 ft. The chamber declares two sashes and
        # there is one axis. The placer's one queue (WP-16.8, R5a) seats the unit nearer the
        # centre first, and that unit has no axis of its own, so it is seated by the pier rule
        # at 57.0 ft, 33.624 in from the library's window. The unit whose axis that window is
        # comes second and is refused by name: beside the seated sash the wall would fall below
        # 1 x the wider window. The same order gives the same outcome on the control `32de6a2`
        # (the spec Colonial's `primary`: seated at 9.0, the unit on the axis at 6.745 refused).
        # So what is asserted is what the record says: one sash off its axis, the third
        # chamber's, and the axis no sash took named on that window's own refusal.
        off = [p for p in al["pairs"] if p["offset_in"] != 0.0]
        assert len(off) == 1 and al["max_abs_offset_in"] == pytest.approx(33.624, abs=1e-3), al["pairs"]
        c3 = next(r for lv in res["levels"] if lv.get("index") == 1 for r in lv["rooms"]
                  if r["id"] == "chamber3")["geometry"]
        t_in = elev["datum"]["wall_thickness_ft"] * 12.0
        run = (c3["x_ft"] * 12.0 + t_in, (c3["x_ft"] + c3["width_ft"]) * 12.0 + t_in)
        assert run[0] <= off[0]["upper_in"] <= run[1], "the sash off its axis is not the third chamber's"
        below = [l for l in lo if run[0] <= l <= run[1]]
        # WP-19.1, round three (30 Nov 2026): one opening below and ONE sash drawn over it,
        # where rounds one and two drew two. The second is not left off its axis in silence:
        # the chamber's window record keeps its declared count of two, seats one, and carries
        # an `alignment` refusal whose one axis is the opening below, to the thousandth.
        assert len(below) == 1 and sum(1 for u in up if run[0] <= u <= run[1]) == 1, below
        c3w = next(w for lv in res["levels"] if lv.get("index") == 1 for r in lv["rooms"]
                   if r["id"] == "chamber3" for w in (r.get("windows") or [])
                   if w.get("wall") == elev["entrance_face"])
        ref = c3w.get("unplaced") or {}
        assert c3w["count"] == 2 and len(c3w.get("positions_ft") or []) == 1, c3w
        assert ref.get("rule") == "alignment" and len(ref.get("axes") or []) == 1, (
            "the third chamber has an opening below it that no sash took and the record does "
            "not say why: that is a sash the placer left off its axis", ref)
        assert ref["axes"][0]["axis_ft"] * 12.0 + t_in == pytest.approx(below[0], abs=0.02), (
            ref["axes"], below)
        # three matching (four in rounds one and two): the third chamber's one sash is the one
        # that is off. Five ground openings have no sash over them (two before): the kitchen's
        # two windows, the drawing room's two and the library's.
        assert al["matching"] == sum(1 for u in up if min(abs(u - l) for l in lo) <= 2.0) == 3
        assert al["missing_or_off"] == sum(1 for l in lo if not any(abs(u - l) <= 2.0 for u in up)) == 5
        # THE DRIVE: the primary chamber's first upper sash moved one foot east in the PLACED
        # record, and the elevation rebuilt from it. Its nearest opening below is still the
        # kitchen door (the next is 4.0 ft away), so the worst offset is exactly the move.
        res3 = copy.deepcopy(res)
        moved = next(w for lv in res3["levels"] if lv.get("index") == 1 for r in lv["rooms"]
                     if r["id"] == "primary" for w in (r.get("windows") or [])
                     if w.get("wall") == elev["entrance_face"] and w.get("positions_ft"))
        moved["positions_ft"][0] = round(moved["positions_ft"][0] + 1.0, 3)
        e3 = EL.build_elevation(res3, None, section=ST.build_section(res3, None, geometry_result=res3))
        # WP-19.1 (30 Nov 2026): the worst offset on this front is the third chamber's 56.424 in
        # now, so the drive is read off the moved sash's own pair: it was 0.0 and is exactly the
        # one-foot move (the next opening below is 7 ft away).
        was = {round(p["upper_in"], 3): p["offset_in"] for p in al["pairs"]}
        now = [p for p in e3["front"]["alignment"]["pairs"] if round(p["upper_in"], 3) not in was]
        assert len(now) == 1 and now[0]["offset_in"] == pytest.approx(12.0, abs=1e-3), now
        assert was[round(now[0]["upper_in"] - 12.0, 3)] == 0.0
        # WP-19.1, round three (30 Nov 2026): 3 -> 2, one fewer than the undriven front's three
        # as it was one fewer than four. On this placement the moved sash is the principal
        # chamber's over the kitchen door at 6.94 ft; the next opening below is the kitchen's
        # east window, 3 ft from the moved sash, and not 7 ft away as the comment above says of
        # the earlier placement, so the nearest is still the door and the offset the move.
        assert e3["front"]["alignment"]["matching"] == 2
        # THE ALIGNMENT IS STILL MEASURED AND STILL ON THE RECORD; WHAT MOVED AT WP-16.1 IS
        # WHETHER IT IS HANDED TO THE FAULTS. On this file's one-element fixture the front
        # declares four window units the placement did not draw, all on the ground storey (the
        # SHIPPED, tagged record draws five, one of them upper -- a different placement), and
        # R12 (ruled 29 Sep 2026) makes an incomplete front unjudged for symmetry and alignment
        # everywhere -- so the three figures are WITHHELD, each with the elevation's reason, and
        # the fault reads could-not-evaluate rather than a verdict about a front the record does
        # not describe.
        m = elev["measurements"]
        assert elev["front"]["complete"]["complete"] is False
        # {0: 4, 1: 0} until WP-16.6: the third chamber's second sash is refused under R6 now,
        # and the ground's four are the same four rooms (two of them refused by the pier floor
        # where the placer refused them before, `rule: pier`).
        # WP-19.1 (30 Nov 2026): {0: 5, 1: 0}. Five ground units are undrawn on the re-placed
        # front (the passage's beside its doorcase, one of the back hall's by the pier floor, the
        # kitchen's two and the breakfast room's one on rooms that do not reach the front) and
        # no upper one: the third chamber's second sash is seated, as said above.
        # WP-19.1, round three (30 Nov 2026): {0: 4, 1: 1}, and the paragraph above is of rounds
        # one and two. With the passage centred, four ground units are undrawn (the passage's
        # beside its doorcase, one of the library's and one of the back hall's by the pier
        # floor, and the breakfast room's on a room that does not reach the front) and one upper
        # unit, the third chamber's second sash, refused for the axis of the library's window.
        assert elev["front"]["complete"]["undrawn"] == {0: 4, 1: 1}
        for k in EL._ALIGNMENT_FIGURES:
            assert k not in m, k
            assert "not drawn" in elev["front"]["withheld"][k], elev["front"]["withheld"][k]
        # AND THE SAME FRONT, DRIVEN COMPLETE, HANDS THE FAULTS EXACTLY THE FIGURES MEASURED
        # ABOVE: the gate withholds and does nothing else.
        res2, elev2 = _fresh(built, "tidewater-georgian-careful")
        elev2["front"]["complete"] = {"complete": True, "why": None}
        m2 = EL._derive_measurements(elev2)
        assert m2["max_abs_offset_between_upper_and_lower_opening_centrelines_in"] == al["max_abs_offset_in"]
        # WP-19.1 (30 Nov 2026): 4 / 4 / 4 / 12 -> 4 / 2 / 5 / 11, the counts of the rects read
        # above on the re-placed front: six ground openings and five upper ones.
        # WP-19.1, round three (30 Nov 2026): 4 / 2 / 5 / 11 -> 3 / 5 / 4 / 12, the counts of
        # the rects read above with the passage centred: eight ground openings and four upper.
        assert m2["upper_storey_opening_centres_matching_lower"] == 3
        assert m2["upper_storey_windows_missing_or_off_alignment_over_a_lower_bay"] == 5
        assert m["upper_floor_opening_count"] == m["total_upper_storey_openings"] == 4 == len(up)
        assert m["openings_on_the_front_elevation"] == 12 == len(lo) + len(up)

    def test_the_front_counts_are_the_drawn_openings_not_the_bays(self, built):
        for pid, (res, section, roof, elev) in built.items():
            rects = EL.opening_rects(elev, elev["entrance_face"])["rects"]
            m = elev["measurements"]
            assert m["openings_on_the_front_elevation"] == len(rects)
            assert m["upper_floor_opening_count"] == sum(1 for r in rects if r["storey"] == "upper")
            assert m["bay_count"] == elev["front"]["count"], "a bay is still a rhythm fact"
            glazed = sum(r["width_in"] * r["height_in"] for r in rects if r["kind"] == "window") / 144.0
            assert m["glazed_area"] == pytest.approx(glazed, abs=0.01)

    def test_a_one_storey_section_withholds_the_alignment_trio_and_the_upper_count(self, built):
        res, elev = _fresh(built, "tidewater-georgian-careful")
        elev["section"]["storeys"] = [s for s in elev["section"]["storeys"] if s.get("index") == 0]
        elev["front"]["alignment"] = {"why": "driven: one storey"}
        m = EL._derive_measurements(elev)
        for k in ("upper_storey_opening_centres_matching_lower",
                  "max_abs_offset_between_upper_and_lower_opening_centrelines_in",
                  "upper_storey_windows_missing_or_off_alignment_over_a_lower_bay",
                  "upper_floor_opening_count", "total_upper_storey_openings"):
            assert k not in m, k
        assert "openings_on_the_front_elevation" in m

    def test_a_two_storey_front_with_no_upper_opening_withholds_the_parity_count(self, built):
        """A count of zero handed to `even-bay-front`'s `% 2` would convict a house of an
        even-bay front for having no upper opening at all -- zero dormers is not an even
        number of dormers (WP-5.13). Withheld, with the reason on the record, because the two
        faults that read it carry no `applies_when` and are not this slice's files."""
        res, elev = _fresh(built, "tidewater-georgian-careful")
        face = elev["entrance_face"]
        elev["faces"][face]["placed"] = [p for p in elev["faces"][face]["placed"] if p["storey"] != "upper"]
        rects = EL.opening_rects(elev, face)["rects"]
        assert rects and not any(r["storey"] == "upper" for r in rects)
        al = EL.storey_alignment(sorted(r["cx_in"] for r in rects), [], EL.ALIGNMENT_TOL_IN)
        assert al["max_abs_offset_in"] is None and al["matching"] == 0 and al["missing_or_off"] == len(rects)
        elev["front"]["alignment"] = al
        # This test's subject is the PARITY count, so the front is driven complete: on the
        # shipped front R12 withholds the alignment trio for a different reason (WP-16.1), and
        # leaving that gate closed would test it instead of this.
        elev["front"]["complete"] = {"complete": True, "why": None}
        m = EL._derive_measurements(elev)
        assert "upper_floor_opening_count" not in m and "total_upper_storey_openings" not in m
        assert m["upper_storey_windows_missing_or_off_alignment_over_a_lower_bay"] == len(rects)
        assert "max_abs_offset_between_upper_and_lower_opening_centrelines_in" not in m

    def test_the_withheld_names_are_stated_on_the_record(self, built):
        """What each record withholds, and why, is on the record rather than left to an
        absence; a driven one-storey record names the counts it withholds and why.

        RE-CUT AT WP-16.1 (29 Sep 2026). This asserted that both shipped plans withhold
        NOTHING, which was true of the storey counts it was written for. Both fronts are
        incomplete -- on this file's one-element fixture four undrawn window units on the
        Tidewater S front and three on the spec Colonial's N -- and R12 (ruled 29 Sep 2026)
        withholds the five symmetry and alignment
        figures on every incomplete front, so each record now names exactly those five, each
        with the reason `axis.front_complete` gives. The storey counts are still withheld on
        neither plan, which is the half of the old assertion that still holds."""
        five = set(EL._MIRROR_FIGURES) | set(EL._ALIGNMENT_FIGURES)
        extras = {}
        for pid, (res, section, roof, elev) in built.items():
            fc = elev["front"]["complete"]
            assert fc["complete"] is False and fc["total_undrawn"] > 0, (pid, fc)
            # the five, and since WP-16.8 the two pier figures (U8), each with the front's reason;
            # anything else withheld is a per-house reason, each from its own one reader: the
            # rake's (`rake_withheld`), and since the audit of WP-16.8's own diff (3 Oct 2026) the
            # return's (`return_withheld`, D1) and an undated house's lights (`undated_lights`, U16)
            r12 = five | set(EL._PIER_FIGURES)
            w = elev["front"]["withheld"]
            assert {k for k, v in w.items() if v == fc["why"]} == r12, (pid, w)
            own = {**EL.rake_withheld(elev), **EL.return_withheld(elev)}
            if elev.get("date_of_representation") is None:
                own.update({k: EL.undated_lights(elev) for k in EL.DATED_LIGHT_FIGURES})
            extra = {k: v for k, v in w.items() if k not in r12}
            assert all(own.get(k) == v for k, v in extra.items()), (
                pid, sorted(k for k, v in extra.items() if own.get(k) != v))
            extras[pid] = sorted(extra)
            assert f"{fc['total_undrawn']} declared window unit(s)" in fc["why"], fc["why"]
        assert any(extras.values()), ("the premise: a plan withholds for a reason of its own", extras)
        one = copy.deepcopy(built["tidewater-georgian-careful"][0])
        one["levels"] = one["levels"][:1]
        section = ST.build_section(one, None, geometry_result=one)
        assert not any(s.get("index") == 1 for s in section["storeys"]), "the premise: one storey"
        elev = EL.build_elevation(one, None, section=section)
        assert set(elev["front"]["withheld"]) >= {"upper_floor_opening_count", "total_upper_storey_openings"}
        assert "one storey" in elev["front"]["withheld"]["upper_floor_opening_count"]
        assert "upper_floor_opening_count" not in elev["measurements"]
        # A one-storey record names its alignment trio and its three second-floor figures for
        # the storey count, which is the more fundamental reason; before WP-16.1 the trio was
        # left out of the measurements with nothing on the record saying why.
        for k in tuple(EL._ALIGNMENT_FIGURES) + ("second_floor_sash_height_in",
                                                 "second_floor_sill_height_in",
                                                 "second_storey_floor_to_floor_in"):
            assert elev["front"]["withheld"].get(k) == "the section states one storey", k
            assert k not in elev["measurements"], k

    def test_the_mirror_is_axis_mirrors(self, built):
        """The mirror pair is `axis.mirror`'s reading and nothing else -- asserted on each
        front DRIVEN COMPLETE, because the shipped fronts are incomplete and R12 (WP-16.1)
        withholds the pair there. The gate's own half is asserted in the test above."""
        for pid, (res, section, roof, elev) in built.items():
            mi = AX.mirror(res)
            assert "count_of_openings_without_a_mirror_twin_about_the_facade_centreline" not in elev["measurements"]
            _r, e2 = _fresh(built, pid)
            e2["front"]["complete"] = {"complete": True, "why": None}
            m = EL._derive_measurements(e2)
            if mi["verdict"] in ("mirrored", "not-mirrored"):
                assert m["count_of_openings_without_a_mirror_twin_about_the_facade_centreline"] == len(mi["unmatched"])
                widest = max((o.get("width_ft") or 0) for o in mi["unmatched"]) * 12.0 if mi["unmatched"] else 0.0
                assert m["width_of_the_largest_asymmetric_element_in"] == pytest.approx(widest)
            else:
                assert "count_of_openings_without_a_mirror_twin_about_the_facade_centreline" not in m
        # and the Tidewater front is not mirrored: three of its ground openings have no twin.
        # FIVE UNTIL WP-16.6 (1 Oct 2026), and the fall is a measurement and not an achievement.
        # R5 seats the windows from the centre out at the pier floor and its aim, which moves
        # the drawing room's second sash 48.5 -> 51.401 ft and the library's 57.0 -> 59.802 (its
        # second is refused by the floor); each now stands within `axis.mirror`'s 1.0 ft of a
        # kitchen sash's reflection about the 31.5 ft centre line, while the kitchen door loses
        # the twin the library's old sash gave it. Nothing in the placer reads the mirror.
        _r, e2 = _fresh(built, "tidewater-georgian-careful")
        e2["front"]["complete"] = {"complete": True, "why": None}
        m = EL._derive_measurements(e2)
        # WP-19.1 (30 Nov 2026): six, which is every opening on this ground front. The re-placed
        # fixture has its passage strip and front door at the east end, 25.5 ft off the 31.5 ft
        # centre line, and no opening has a twin within `axis.mirror`'s 1.0 ft. The shipped,
        # tagged record centres its passage; this one-element fixture does not.
        # WP-19.1, round three (30 Nov 2026): three of eight, and the paragraph above is of
        # rounds one and two. The passage is centred on this fixture now, so the front door is
        # on the 31.5 ft centre line and is its own twin. The three with no twin are the
        # kitchen's outside door (6.94 ft), the back hall's window (18.027 ft) and the drawing
        # room's west window (43.0 ft). The kitchen's two windows answer the drawing room's
        # east window and the library's within `axis.mirror`'s 1.0 ft.
        assert m["count_of_openings_without_a_mirror_twin_about_the_facade_centreline"] == 3

    def test_a_window_a_stack_stands_on_is_not_counted_as_glass_and_a_door_is_counted(self, built):
        res, elev = _fresh(built, "tidewater-georgian-careful")
        face = elev["entrance_face"]
        win = next(p for p in elev["faces"][face]["placed"] if p["kind"] == "window" and p["storey"] == "ground")
        elev["faces"][face]["stack_axes_ft"] = [win["u_ft"]]
        before = built["tidewater-georgian-careful"][3]["measurements"]["glazed_area"]
        m = EL._derive_measurements(elev)
        assert m["glazed_area"] < before
        assert m["count_of_openings_on_the_axis_of_a_chimney_stack"] == 0, "a refused window is not an opening on the axis"


# ------------------------------------------------------------------ the dormers and the plate

class TestTheDormersAndThePlate:
    def test_a_dormer_centres_on_a_placed_upper_window_and_a_shortfall_is_named(self, built):
        res, elev = _fresh(built, "tidewater-georgian-careful")
        face = elev["entrance_face"]
        ups = sorted(p["u_ft"] for p in elev["faces"][face]["placed"]
                     if p["kind"] == "window" and p["storey"] == "upper")
        # THE PREMISE IS THAT THERE ARE FEWER UPPER WINDOWS THAN THE RECORD'S LARGER DORMER
        # COUNT, so the shortfall branch below has something to be short of. Four before the
        # 17 Sep merge, five after it, and four since WP-16.6 (R6 refuses the third chamber's
        # second sash, whose axis below its room cannot take); the figure is named and the
        # RELATION is what the two drives depend on.
        # WP-19.1 (30 Nov 2026): five. The fixture is re-placed behind its porch and the third
        # chamber's second sash is seated where it was refused. The premise holds: five is fewer
        # than the six dormers the shortfall drive asks for.
        # WP-19.1, round three (30 Nov 2026): four. The passage is centred on this fixture now
        # and the third chamber, over the library, seats one of its two sashes; the other is
        # refused by name for the axis of the library's window (`rule: alignment`). The premise
        # holds: four is fewer than the six dormers the shortfall drive asks for.
        assert len(ups) == 4 < 6, (
            "four before the 17 Sep merge, five after it, four at WP-16.6, five at WP-19.1 and "
            "four once the passage was centred; re-derive and name the placement that moved")
        plan = copy.deepcopy(res)
        plan.setdefault("declared", {})["dormer"] = {"count": 2, "face": face}
        section = ST.build_section(plan, None, geometry_result=plan)
        e2 = EL.build_elevation(plan, None, section=section)
        d = e2["dormers"]
        assert d.get("stated") and d.get("count") == 2 and not d.get("refused"), d
        assert d["positions_source"].startswith(f"elevation.faces.{face}.placed")
        assert len(d["positions_ft"]) == 2 and all(p in ups for p in d["positions_ft"]), (d["positions_ft"], ups)
        assert d["positions_short_why"] is None
        plan["declared"]["dormer"] = {"count": 6, "face": face}
        e3 = EL.build_elevation(plan, None, section=ST.build_section(plan, None, geometry_result=plan))
        d3 = e3["dormers"]
        assert len(d3["positions_ft"]) == len(ups), (
            "a dormer was invented over no window, which is the whole refusal")
        assert f"{6 - len(ups)} without a window below" in d3["positions_short_why"], (
            d3["positions_short_why"])

    def test_the_plate_names_what_is_not_drawn(self, built, tmp_path):
        res, section, roof, elev = built["tidewater-georgian-careful"]
        face = elev["entrance_face"]
        refused = [x for x in EL.opening_rects(elev, face)["refused"] if x.get("room")]
        assert refused, "the premise: something on the front was refused"
        p = tmp_path / "front.svg"
        RE.render_elevation(elev, str(p), face=face)
        svg = p.read_text()
        # THE OPENINGS' LINE, NAMED, and not any line saying NOT DRAWN. RE-CUT AT WP-14.3: the
        # plate says two things are not drawn now -- these openings, and the window surround the
        # kit's slot leaves undecided -- and a selector reading the two words alone counted both.
        said = "OPENING(S) ON THIS FACE NOT DRAWN"
        line = [t for t in re.findall(r'<text class="dm"[^>]*>([^<]*)</text>', svg) if said in t]
        assert len(line) == 1, line
        units = sum(int(x.get("units") or 1) for x in refused)
        assert line[0].startswith(f"{units} OPENING(S) ON THIS FACE NOT DRAWN")
        for room in {x["room"] for x in refused}:
            assert room.upper() in line[0], room
        # and a face with nothing refused prints no such line
        clean = next((f for f in "SNEW" if not [x for x in EL.opening_rects(elev, f)["refused"] if x.get("room")]), None)
        if clean is not None:
            RE.render_elevation(elev, str(p), face=clean)
            assert said not in p.read_text()
