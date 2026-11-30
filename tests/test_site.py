"""Pins WP-2.4, the site layer -- see docs/site.md and PLAN-OF-ACTION.md's own acceptance
criterion: 'A brief with a 30 ft lot never receives a five-bay candidate; the Charleston piazza
constraint is evaluated; the render shows the lot.'

Each class below maps to one clause of that criterion, plus the mechanism it rests on
(schema, derive_constraint_vars, and the kit-slot consumption the brief separately asks for).
"""
import json
import os
import subprocess

import pytest

from conftest import ROOT, load_plan, minimal_plan

BRIEFS = os.path.join(ROOT, "briefs")


def _brief(name):
    with open(os.path.join(BRIEFS, f"{name}.json")) as f:
        return json.load(f)


class TestSiteSchema:
    """schema/plan.schema.json and schema/brief.schema.json both gained a `site` object
    (WP-2.4) additive to, not replacing, the pre-existing context.lot_width_ft/lot_depth_ft/
    entrance_faces -- see the `site` property's own description for why."""

    def test_plan_with_full_site_object_validates(self):
        plan = minimal_plan([{"id": "r1", "type": "living-room", "width_ft": 14, "length_ft": 16}])
        plan["site"] = {
            "street_bearing_deg": 158, "setback_front_ft": 25, "setback_side_ft": 5,
            "setback_rear_ft": 15, "slope_direction_deg": 90, "cross_slope_pct": 4.0,
            "prevailing_summer_wind_deg": 210, "piazza_bearing_deg": 225,
            "party_wall_condition": "freestanding", "note": "test",
        }
        proc = subprocess.run(
            ["python3", "-c",
             "import json, jsonschema\n"
             "schema = json.load(open('schema/plan.schema.json'))\n"
             "plan = json.load(open('/dev/stdin'))\n"
             "jsonschema.validate(plan, schema)\n"
             "print('OK')\n"],
            cwd=ROOT, input=json.dumps(plan), capture_output=True, text=True,
        )
        assert proc.returncode == 0 and proc.stdout.strip() == "OK", proc.stdout + proc.stderr

    def test_unknown_site_property_is_rejected(self):
        plan = minimal_plan([{"id": "r1", "type": "living-room", "width_ft": 14, "length_ft": 16}])
        plan["site"] = {"lot_width_ft": 40}  # belongs in context, not site -- see the description
        proc = subprocess.run(
            ["python3", "-c",
             "import json, jsonschema, sys\n"
             "schema = json.load(open('schema/plan.schema.json'))\n"
             "plan = json.load(open('/dev/stdin'))\n"
             "try:\n"
             "    jsonschema.validate(plan, schema)\n"
             "    print('VALID')\n"
             "except Exception:\n"
             "    print('REJECTED')\n"],
            cwd=ROOT, input=json.dumps(plan), capture_output=True, text=True,
        )
        assert proc.stdout.strip() == "REJECTED", proc.stdout + proc.stderr

    def test_brief_schema_also_has_a_site_object(self):
        schema = json.load(open(os.path.join(ROOT, "schema", "brief.schema.json")))
        assert "site" in schema["properties"]
        assert schema["properties"]["site"]["additionalProperties"] is False

    def test_party_wall_condition_enum_matches_plan_of_action_wording(self):
        """'freestanding / party wall / row' (PLAN-OF-ACTION.md, WP-2.4) -- the enum spells
        the middle case out as one-side/both-sides rather than collapsing it, which is a
        refinement, not a contradiction; pin that 'freestanding' and 'row' at least are
        exactly as named."""
        schema = json.load(open(os.path.join(ROOT, "schema", "plan.schema.json")))
        enum = schema["properties"]["site"]["properties"]["party_wall_condition"]["enum"]
        assert "freestanding" in enum and "row" in enum


class TestConstraintVocabularyAndDerivation:
    """build/constraint_vocabulary.py's site scope gained the fields WP-2.4's brief names that
    weren't already there (setback_side_ft, setback_rear_ft, slope_direction_deg,
    prevailing_summer_wind_deg); build/plan_check.py's derive_constraint_vars now reads all of
    `plan.site` straight through, the same unjudged-unless-stated discipline context already
    got in WP-1.2."""

    def test_new_site_vocabulary_entries_present(self, constraint_vocabulary_module):
        for name in ("setback_side_ft", "setback_rear_ft", "slope_direction_deg", "prevailing_summer_wind_deg"):
            assert name in constraint_vocabulary_module.VOCABULARY
            assert constraint_vocabulary_module.VOCABULARY[name]["scope"] == "site"

    def test_derive_constraint_vars_reads_plan_site(self, plan_check_module):
        plan = minimal_plan([{"id": "r1", "type": "living-room", "width_ft": 14, "length_ft": 16}])
        plan["site"] = {"piazza_bearing_deg": 210, "cross_slope_pct": 13.0}
        v = plan_check_module.derive_constraint_vars(plan)
        assert v["piazza_bearing_deg"] == 210
        assert v["cross_slope_pct"] == 13.0

    def test_site_note_field_is_not_smuggled_in_as_a_variable(self, plan_check_module):
        """`site.note` is free text, not a constraint variable -- it must not leak into the
        namespace a test.expression evaluates against."""
        plan = minimal_plan([{"id": "r1", "type": "living-room", "width_ft": 14, "length_ft": 16}])
        plan["site"] = {"note": "some prose", "cross_slope_pct": 5.0}
        v = plan_check_module.derive_constraint_vars(plan)
        assert "note" not in v


class TestSiteScopeConstraintsEvaluate:
    """The acceptance criterion's own example: 'the Charleston piazza constraint is evaluated.'
    charleston-georgian.c01 and pennsylvania-bank-house.c01 are the two site-scope constraints
    the corpus has actually migrated (WP-1.1) with a `test` -- both were unjudged before this
    package because nothing fed `context`/`site` data into the namespace derive_constraint_vars
    builds. Now they are judged, in both directions (present and clear)."""

    def test_charleston_piazza_bearing_clears_when_within_45_degrees_of_southwest(self, plan_check_module, corpus):
        plan = minimal_plan([{"id": "r1", "type": "living-room", "width_ft": 14, "length_ft": 16}],
                             style="charleston-georgian")
        plan["site"] = {"piazza_bearing_deg": 210}  # 15 degrees off 225 (SW) -- within the 45-degree band
        result = plan_check_module.check(plan, corpus)
        assert result["constraint_summary"]["clear"] >= 1
        ids = [f.get("rule") for f in result["findings"]]
        assert "charleston-georgian.c01" not in ids

    def test_charleston_piazza_bearing_fails_when_facing_away_from_southwest(self, plan_check_module, corpus):
        plan = minimal_plan([{"id": "r1", "type": "living-room", "width_ft": 14, "length_ft": 16}],
                             style="charleston-georgian")
        plan["site"] = {"piazza_bearing_deg": 45}  # due northeast -- 180 degrees off SW
        result = plan_check_module.check(plan, corpus)
        hit = [f for f in result["findings"] if f.get("rule") == "charleston-georgian.c01"]
        assert hit, "the piazza-bearing constraint should fire when the piazza faces away from southwest"
        assert hit[0]["severity"] == "serious"  # hard constraint -> CONSTRAINT_SEV["hard"]

    def test_bank_house_cross_slope_evaluates_from_site(self, plan_check_module, corpus):
        plan = minimal_plan([{"id": "r1", "type": "living-room", "width_ft": 14, "length_ft": 16}],
                             style="pennsylvania-bank-house")
        plan["site"] = {"cross_slope_pct": 5.0}  # well under the required 12.5%
        result = plan_check_module.check(plan, corpus)
        hit = [f for f in result["findings"] if f.get("rule") == "pennsylvania-bank-house.c01"]
        assert hit, "a bank house on a nearly flat lot should fail its own defining constraint"

    def test_bank_house_with_no_site_data_stays_unjudged_not_passed(self, plan_check_module, corpus):
        plan = minimal_plan([{"id": "r1", "type": "living-room", "width_ft": 14, "length_ft": 16}],
                             style="pennsylvania-bank-house")
        result = plan_check_module.check(plan, corpus)
        assert result["constraint_summary"]["unjudged"] >= 1


class TestComposerHonoursLotWidth:
    """PLAN-OF-ACTION.md's own example: 'a 24 ft town-house parti for a 30 ft lot; not a
    five-bay Georgian on a 40 ft lot.' family-georgian's brief already carries a 120 ft lot
    (unconstraining); these tests override it with a genuinely narrow one."""

    def test_lot_usable_width_subtracts_side_setbacks(self, compose_module):
        plan = {"site": {"lot_width_ft": 40, "setback_side_ft": 5}}
        assert compose_module.lot_usable_width_ft(plan) == 30

    def test_lot_usable_width_falls_back_to_context_when_site_absent(self, compose_module):
        plan = {"context": {"lot_width_ft": 50}}
        assert compose_module.lot_usable_width_ft(plan) == 50

    def test_lot_usable_width_is_none_when_no_lot_stated(self, compose_module):
        assert compose_module.lot_usable_width_ft({}) is None

    def test_no_candidate_exceeds_the_lots_usable_width(self, compose_module):
        """The direct acceptance test: every candidate compose() actually returns must fit
        inside lot_width_ft minus side setbacks -- never merely score worse."""
        brief = _brief("family-georgian")
        brief["site"] = {"lot_width_ft": 40, "setback_side_ft": 5}
        usable = 30
        result = compose_module.compose(brief, revise=False)
        assert result["candidates"], "expected at least one candidate to still fit a 30 ft usable lot"
        for c in result["candidates"]:
            assert c["footprint"]["footprint_ft"][0] <= usable + 1e-6, \
                f"{c['parti_name']} footprint {c['footprint']['footprint_ft'][0]} ft exceeds the 30 ft usable lot"

    def test_five_part_palladian_never_reaches_its_usual_seven_bays_on_this_lot(self, compose_module):
        brief = _brief("family-georgian")
        brief["site"] = {"lot_width_ft": 40, "setback_side_ft": 5}
        # RE-CUT 17 Sep 2026, ON THIS TEST'S OWN INSTRUCTION. Its presence guard fired -- the
        # ranking stopped returning this parti in the default four -- and the guard's message
        # says "re-pick the parti or the lot rather than leaving it green". Neither was needed:
        # the property under test is the LOT CAP and the guard was failing on the RANKING, so
        # the fix is to stop the subject depending on a stage that is not the subject. Both
        # NEIGHBOURS in this class already pass `candidates=8` for exactly that reason; this one
        # took the default 4 and was the only lot test whose reachability rode on the score.
        # Measured at 8: five-part-palladian is returned, capped to 3 bays and 27 ft, which is
        # the assertion below unchanged. NOTHING IS WEAKENED -- the presence guard stays, and at
        # `candidates=4` on this same lot the set is still led by `centre-passage-double-pile`,
        # so this is not a wide-lot ranking defect reaching a narrow-lot test.
        result = compose_module.compose(brief, candidates=8, revise=False)
        five_part = [c for c in result["candidates"] if c["parti"] == "five-part-palladian"]
        assert five_part, (
            "five-part-palladian is no longer returned for this brief even at candidates=8, so "
            "this test is asserting nothing. Re-pick the parti or the lot rather than leaving "
            "it green.")
        for c in five_part:
            assert c["footprint"]["bays"] <= 3, "9 ft bays x 3 = 27 ft is the most this 30 ft usable lot can hold"

    def test_a_parti_that_cannot_reach_even_three_bays_is_dropped_not_merely_outscored(self, compose_module):
        """foursquare-quadrant's bay module is 13 ft; 3 bays needs 39 ft, which a 30 ft usable
        lot cannot hold at all -- it must not appear anywhere in candidates, and must be named
        in dropped_lot_infeasible so the drop is not silent."""
        brief = _brief("family-georgian")
        brief["site"] = {"lot_width_ft": 40, "setback_side_ft": 5}
        result = compose_module.compose(brief, candidates=8, revise=False)
        assert all(c["parti"] != "foursquare-quadrant" for c in result["candidates"])
        dropped_ids = [d["parti"] for d in result.get("dropped_lot_infeasible", [])]
        assert "foursquare-quadrant" in dropped_ids

    def test_side_hall_townhouse_fits_a_30_ft_lot_at_its_natural_three_bays(self, compose_module):
        """The brief's own illustrative case: an 8 ft bay module x 3 = 24 ft, comfortably
        inside a 30 ft usable lot with no capping needed at all."""
        brief = _brief("family-georgian")
        brief["site"] = {"lot_width_ft": 40, "setback_side_ft": 5}
        result = compose_module.compose(brief, candidates=8, revise=False)
        townhouse = [c for c in result["candidates"] if c["parti"] == "side-hall-townhouse"]
        assert townhouse, "expected the side-hall townhouse to survive a 30 ft usable lot"
        assert townhouse[0]["footprint"]["footprint_ft"][0] == 24

    def test_wide_lot_is_unconstrained_exactly_as_before_this_package(self, compose_module):
        """family-georgian's own brief already carries a 120 ft lot -- confirms the lot-width
        package did not change behaviour when the lot was never the binding constraint (no
        candidate is dropped as lot-infeasible). Which parti ranks first is a SEPARATE question
        this test does not pin -- WP-3.2's elevation layer changed that answer for reasons that
        have nothing to do with lot width (see tests/test_composer.py's own module docstring for
        the trace); re-pinning it here would duplicate that test and tie an unrelated finding to
        the wrong package."""
        result = compose_module.compose(_brief("family-georgian"), revise=False)
        assert not result.get("dropped_lot_infeasible")


class TestGeometrySolverHonoursLotWidth:
    """compose.py's own footprint() is a quick estimate; build/geometry.py's solve() is the
    placement that actually gets rendered, and it derives bay count independently from the
    massing's pile depth -- so it needs its own lot cap, or a plan that 'fit the lot' in
    compose.py's estimate could still be solved wider than its own lot right here."""

    def test_solved_footprint_never_exceeds_lot_usable_width(self, geometry_module, compose_module):
        brief = _brief("family-georgian")
        brief["site"] = {"lot_width_ft": 40, "setback_side_ft": 5}
        result = compose_module.compose(brief, candidates=8, revise=False)
        townhouse = next(c for c in result["candidates"] if c["parti"] == "side-hall-townhouse")
        parti = compose_module.PARTIS["side-hall-townhouse"]
        out = geometry_module.solve(townhouse["plan"], parti, candidates=40, engine="heuristic")
        assert "error" not in out
        assert out["footprint"]["width_ft"] <= 30 + 1e-6

    def test_unchanged_when_plan_has_no_site_data(self, geometry_module):
        """The shipped Tidewater plan carries no `site` object (WP-2.4 added `site`; this plan
        predates it), only a generously wide context.lot_width_ft (140 ft) that this parti was
        never going to reach anyway -- solve() must behave exactly as it did before this
        package (test_geometry.py's own relaxation-count pin depends on this)."""
        plan = load_plan("tidewater-georgian-careful")
        assert plan.get("site") is None
        # engine pinned: these are the slicer's own numbers (the relaxation pin
        # below, which has read 11, then 9, then 7 as three packages moved it) — on
        # hardware fast enough for CP-SAT to finish inside the default budget, the
        # default engine would return CP's different count
        result = geometry_module.solve(plan, engine="heuristic")
        assert result["geometry_report"]["lot_capped"] is False
        # 8, moved from 9 by WP-11.8, and the cause is the search's ACCEPTANCE rather than its generation: the proportion band a room's own record states is the first key of the candidate ranking now and the score is the second, so a candidate leaving fewer rooms outside their band beats one that scores better. Corpus-wide that took rooms drawn outside their own band 77 of 219 to 28, serious findings 745 -> 695 and minor 1031 -> 1006, at a cost of 16 more fatal ones -- every one `unreachable`, and every one carrying `adjacent_placed`, so the revision loop answers all of them with `add-the-grammar-door` while a room drawn too long has no move at all. Previously: 9, moved from 7 by WP-11.6, and the cause is a RECORD edit rather than a code one: `plans/tidewater-georgian-careful.json` now declares the two stacking claims its own parti has always made (`landing.stacks_over = "stair"`, `upperpassage.stacks_over = "passage"`). `geometry.bias()` reads `stacks_over` to steer CANDIDATE GENERATION, not only the ranking, so two more claims change which layouts are produced -- the search keeps all three claims it can reach (1 of 3 -> 3 of 5) and pays 2 more relaxations and 5 more transfer beams for them. Serious findings 62 -> 55, fatal 3 -> 4; the fatal is `unreachable: chamber3` and it is NAMED rather than absorbed (see docs/reports/wp-11.6-*.md). Previously: 7, moved from 9 by WP-7.4. The span term charges an over-capacity clear span, and the only way the slicer can create a bearing line is to cut ON the bay module -- so a term aimed at structure pulls cuts onto the grid, and a cut on the grid is not a relaxation. Measured on this plan with the two terms off and on: 9 -> 7 here and 7 -> 4 on spec-builder-colonial. It is an improvement and it is still a number that must not move BY ACCIDENT. Previously: 9, moved from 11 by WP-7.1 (OQ 95). The upper level is now sliced against the ground layout instead of blind, so an upper cut lands on a wall below where one is within tolerance — and a cut that lands on a wall below is not a compromise, because a relaxation is defined in geometry.py's own prose as a joist run that does not land on a bearing wall. The code had approximated that as 'misses the bay module', and 18 of 30 ground wall lines are themselves off the bay grid. Measured corpus-wide on 14 composed plans: relaxations 96 -> 76, transfer beams 166 -> 109.
        # 7 AT THE MERGE OF THE TWO PHASE 11s (8 Sep 2026): this branch 8, main 5, merged 7,
        # measured on `git archive` checkouts of both parents and deterministic on repeat.
        # `tests/test_measurement_honesty.py` carries the same number and the reasoning; the
        # two are the SAME quantity on the same plan and must move together, which is why both
        # went red on this merge and neither was bumped without the other.
        # 5 AT WP-11.16, from 7, AND THE CAUSE IS A RECORD EDIT RATHER THAN A CODE ONE.
        # `plans/tidewater-georgian-careful.json` declares 617 sf of service programme as a west
        # dependency with a hyphen, so the main block is 45 x 37.24 with 5 bays instead of
        # 63 x 38.17 with 7 -- fewer rooms to slice into a smaller pile, and fewer cuts taken off
        # the bay line. Separated from the other half of that edit by measurement: a stripped
        # copy of the same record returns to exactly 7, so the dropped `butlers`-`kitchen` door
        # is not what moved this (it moves the SCORE, 775.2 -> 761.2, and not this count).
        #
        # NOT AN IMPROVEMENT TO CLAIM. A relaxation is a joist run that does not land on a
        # bearing line, and a smaller box holding fewer rooms has fewer cuts to take off the
        # grid in the first place. The same quantity is pinned in `test_measurement_honesty.py`,
        # `test_site.py` and `test_geometry.py` and all three moved in one commit.
        # AND 5 -> 6 AT WP-11.17, WHICH STATES THE ENTRANCE FRONT. The entry porch is placed
        # against the S face as an anchor rather than left to the guillotine, so the cuts the
        # slicer is free to choose are the ones behind it -- one more of them lands off the bay
        # grid. MORE IS THE WORSE DIRECTION and it is reported rather than netted off against
        # what the package buys (serious 60 -> 55, minor 111 -> 105 on this record). All three
        # copies of this number moved together, which is what the sentence above asks of them.
        # 6 -> 5 AT WP-11.18: `partition`'s stated share stops at the closer side, so a group
        # no longer overshoots the rectangle it must fill and one compromise the slicer used
        # to need is not needed. An improvement, named rather than absorbed.
        # 5 -> 1 AT THE 17 SEP MERGE, AND THE CONTROL IS WHAT MAKES IT A MEASUREMENT.
        # A count that falls by four fifths is what a meter going blind looks like, so the
        # sweep was run over all sixteen plans on `git archive` checkouts of both parents and
        # on the merged tree: FIFTEEN OF SIXTEEN ARE IDENTICAL TO MAIN'S FIGURES and the meter
        # still reads 1 through 9 across the corpus (total 85 main / 86 ours / 81 merged). The
        # ONE mover is this plan -- the only one of the sixteen whose placement the merge
        # changes, because it is the only one carrying a container. FEWER relaxations is the
        # better direction: each is a joist run that does not land on a bearing line. It is
        # paid for, and that is published rather than netted off -- the same placement carries
        # three more `unreachable` fatals, which is
        # `oq/a-withdrawn-claim-still-steers-the-placer`.
        # 1 -> 6 AT PHASE 17 (29 Oct 2026, WP-17.4, ruling 4), AND MORE IS THE WORSE DIRECTION. The derived
        # service wing is stated on the whole-foot grid (27 x 23 ft where the allowance made it 27 x 26.68),
        # which re-places this plan on the search and no other: per plan against a worktree of `6fcc665`,
        # fifteen of sixteen unmoved, corpus total 81 -> 86, the whole movement this record's. Reported
        # rather than netted off against what the same placement buys (fatal 10 -> 6, the hearth HELD).
        # `test_geometry` and `test_measurement_honesty` carry the same quantity and move with it.
        #
        # WP-19.1 (30 Nov 2026): 6 -> 1. The entry porch is appended outside the block, so the
        # main block is sliced without it (45 x 36.02 ft where it was 45 x 37.24) and the
        # passage is laid as a strip from the front wall to the rear before the guillotine
        # runs. Five fewer cuts are taken off the bay line. A count that falls this far is
        # what a meter going blind looks like, so it was swept over all sixteen plans on the
        # search against a worktree of the parent `32de6a2`: the five plans with no
        # entry-porch room are identical (4, 2, 4, 7, 4), the eleven that moved are exactly
        # the eleven with one, the meter still reads 1 to 10 across the corpus, and three of
        # the eleven read MORE than before (bad-02 9 -> 10, bad-07 7 -> 9, good-06 2 -> 3).
        # Corpus total 86 -> 68. Fewer is the better direction. `test_geometry` and
        # `test_measurement_honesty` carry the same quantity and must move with it.
        # WP-19.1, round two (30 Nov 2026): 1 -> 5, against the control's 6, and more is the
        # worse direction. The slab beside the through passage is filled to what it can hold:
        # the dining room is 16.5 x 24.02 on the W and N walls with the pantry and stair hall
        # south of it, and the drawing room and library share the east slab at y 21.42. Those
        # cuts are placed by what the rooms hold, not by the bay line, and four more of them
        # stand off it than in round one. Swept per plan on the search against a `git archive`
        # of `4f09b7a` (round one) and the worktree of `32de6a2`: this record is the only one
        # of sixteen that moved since round one, the corpus total reads 86 -> 68 -> 72, and
        # the five plans with no entry-porch room are identical on all three trees. The count
        # of cuts in the round-one paragraph above describes a placement that has moved.
        # `test_geometry` and `test_measurement_honesty` carry the same quantity.
        # WP-19.1, round three (30 Nov 2026): 5 -> 4, against the control's 6, and fewer is the
        # better direction. The through passage is laid in the centre on every candidate, a
        # different candidate wins on this record, and its wing and its upper floor are re-placed
        # (the main block's ground floor is round two's). The four cuts off the bay grid are the
        # wall between the drawing room and the library (y = 21.42), one in the service wing
        # (y = 20.58, where round two had two) and two on the upper floor (x = 32.09 and
        # x = 23.36). Swept per plan on the search on three trees, the worktree of `32de6a2`, a
        # `git archive` of the round-two tree `5f8a1e2` and this tree: this record reads 6, 5
        # and 4, the other fifteen read here what they read in round two, the five plans with no
        # entry-porch room read the same on all three (4, 2, 4, 7, 4), and the corpus total
        # goes 86 -> 72 -> 71.
        # `test_geometry` and `test_measurement_honesty` carry the same quantity.
        assert result["geometry_report"]["relaxations"]["count"] == 4

    def test_lot_too_narrow_for_even_two_bays_errors_honestly(self, geometry_module):
        plan = {
            "id": "impossible", "name": "Impossible", "style": "tidewater-georgian",
            "massing": "centre-passage-single-pile", "context": {}, "site": {"lot_width_ft": 12},
            "levels": [{"id": "ground", "index": 0, "rooms": [
                {"id": "lr", "type": "living-room", "width_ft": 14, "length_ft": 16}]}],
        }
        parti = {"scaling": {"bay_module_ft": 10, "max_bay_count": 5}}
        out = geometry_module.solve(plan, parti, engine="heuristic")
        assert "error" in out and "too narrow" in out["error"]


class TestRenderShowsTheLot:
    """PLAN-OF-ACTION.md's third acceptance clause: 'the render shows the lot.'"""

    def test_svg_includes_lot_boundary_and_dimensions_when_site_present(self, geometry_module, compose_module):
        brief = _brief("family-georgian")
        brief["site"] = {"lot_width_ft": 40, "lot_depth_ft": 140, "setback_side_ft": 5,
                          "setback_front_ft": 25, "setback_rear_ft": 15, "street_bearing_deg": 158}
        result = compose_module.compose(brief, candidates=8, revise=False)
        townhouse = next(c for c in result["candidates"] if c["parti"] == "side-hall-townhouse")
        parti = compose_module.PARTIS["side-hall-townhouse"]
        out = geometry_module.solve(townhouse["plan"], parti, candidates=40, engine="heuristic")
        import importlib.util
        spec = importlib.util.spec_from_file_location("render_plan", os.path.join(ROOT, "build", "render_plan.py"))
        rp = importlib.util.module_from_spec(spec); spec.loader.exec_module(rp)
        path = rp.render(out, "/tmp/wp24_render_test.svg")
        svg = open(path).read()
        assert "LOT 40" in svg
        assert "STREET BEARS 158" in svg

    def test_svg_has_no_lot_markup_when_no_site_data(self, geometry_module):
        """Backward compatibility: a plan with no lot data renders exactly as it did before
        this package -- no lot rectangle, no street-bearing caption."""
        plan = load_plan("tidewater-georgian-careful")
        out = geometry_module.solve(plan, engine="heuristic")
        import importlib.util
        spec = importlib.util.spec_from_file_location("render_plan", os.path.join(ROOT, "build", "render_plan.py"))
        rp = importlib.util.module_from_spec(spec); spec.loader.exec_module(rp)
        path = rp.render(out, "/tmp/wp24_render_test_no_site.svg")
        svg = open(path).read()
        assert "LOT " not in svg
        assert "STREET BEARS" not in svg
        assert "NORTH IS UP" in svg


class TestSiteAndSettlementSlotConsumption:
    """'Consume the seven site-and-settlement slots where a kit specifies them.' Five of the
    seven are `binding: specified` variant slots and canonical_choices() -- generic across
    every slot group, predating this package -- already folds a single canonical variant into
    plan['declared']; this package added site_kit_log() for the two that are not variant-
    shaped (orientation_rule's editorial parameters, and setback_rule's deliberate `open`),
    which would otherwise leave the kit's own site data with no trace in the composer's output
    at all."""

    def test_canonical_choices_already_covers_five_of_seven_site_slots(self, compose_module):
        d = compose_module.canonical_choices("georgian-colonial-american")
        for sid in ("street_relationship", "outbuilding_types", "fence_wall",
                    "landscape_idiom", "grade_relationship"):
            assert sid in d, f"{sid} should have a canonical value for georgian-colonial-american"

    def test_site_kit_log_surfaces_orientation_rule_prose(self, compose_module):
        log = compose_module.site_kit_log("georgian-colonial-american")
        assert any("orientation_rule" in line for line in log)

    def test_site_kit_log_surfaces_open_setback_rule(self, compose_module):
        log = compose_module.site_kit_log("georgian-colonial-american")
        assert any("setback_rule" in line and "open" in line for line in log)

    def test_site_kit_log_is_empty_for_a_style_with_no_site_slot_data(self, compose_module):
        """Most styles' kits specify nothing under the site group at all yet (only
        georgian-colonial-american does, with tidewater-georgian inheriting two of the seven
        via `extends`) -- site_kit_log must not invent anything for the rest."""
        log = compose_module.site_kit_log("greek-revival-american")
        assert log == []

    def test_instantiate_includes_site_kit_log_in_the_decision_log(self, compose_module):
        brief = _brief("family-georgian")  # style: tidewater-georgian, inherits grade_relationship/orientation_rule
        plan, log, parti = compose_module.instantiate("centre-passage-single-pile", brief)
        assert any("orientation_rule" in line for line in log)
