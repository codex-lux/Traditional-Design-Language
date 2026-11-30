"""Pins the plan validator's behaviour — see docs/plans.md.

Live counts as of 23 Aug 2026 (verified by running plan_check.py directly, not
copied from docs/plans.md's table, which had itself drifted by one 'serious'
finding on each shipped plan — 54 vs the actual 49 on Spec Builder Colonial,
19 vs the actual 18 on the careful Tidewater plan. If one of the exact counts
below needs to change because a rule legitimately changed, update docs/plans.md
in the same commit — that table drifting silently is exactly the failure mode
this suite exists to catch.

RE-PINNED for WP-3.2 (the elevation generator, docs/reports/wp-3.2-elevation-generator.md): build/plan_check.py's
new ELEVATION LAYER folds build/elevation.py's own bay/window/cornice/roof measurements into
every check() call for a style within its scope (both shipped plans qualify -- colonial-revival
and tidewater-georgian are both in opening-proportion.json's and facade-classical.json's own
applies_to lists). That is a large amount of previously could_not_judge coverage becoming
evaluable for the first time, which is why serious/minor rose sharply on both plans, and why Spec
Builder Colonial picked up a fourth, genuine fatal: it declares window_opening_width_in (36 in)
but never declared a height, so window-squarer-than-the-style-permits could not evaluate before
-- the elevation layer now supplies a real generated height (setdefault, the plan's own width
still wins), and the resulting ratio (1.693) is honestly below the style's own 1.85 floor. Not a
new bug planted by this WP; an old one this WP made visible for the first time.
"""
from conftest import load_plan, minimal_plan


class TestShippedPlans:
    def test_spec_builder_colonial_counts(self, plan_check_module, corpus):
        plan = load_plan("spec-builder-colonial")
        result = plan_check_module.check(plan, corpus)
        # 4 -> 5 on 15 Sep 2026 (WP-13.3, the one-bay-system slice): the elevation draws the
        # PLAN's placed openings now and `storeys-out-of-vertical-alignment` reads a measured
        # 174.0 in offset between the upper and lower front windows where it read a constant
        # 0.0 -- "Windows That Do Not Stand On Each Other: 174.0 against at-most 2.0". The
        # four named fatals below are unmoved; this is the fifth. Attributed row by row
        # against a `git archive a9f7f77` checkout, not reasoned.
        # 5 -> 4 AT WP-16.1 (29 Sep 2026), AND IT IS THAT FIFTH LEAVING FOR A RULING, NOT A FIX.
        # This record's N front declares three window units the placement did not draw (two
        # ground, one upper), and R12 (ruled 29 Sep 2026) makes an incomplete front unjudged for
        # symmetry and alignment everywhere: the elevation WITHHOLDS the offset, and under R4 a
        # fault whose governing test could not run is could-not-evaluate. So the 174.0 in is no
        # longer a verdict about this house -- it was measured against a front that is not the
        # one the record describes. `storeys-out-of-vertical-alignment` is in `fault_unjudged`
        # with the elevation's own reason; the other four fatals are unmoved.
        assert result["counts"]["fatal"] == 4
        # 70 -> 66 on 26 Aug 2026 (OQ 52): four serious findings were being adjudicated from
        # measurements build/elevation.py stated as constants and never took -- a dormer count
        # over roof.py's explicit refusal, a chimney's plan dimensions, a raking-cornice member
        # count and a gutter's outlets. They are could-not-judge now, which is what the corpus
        # actually knows. This number going DOWN is the fix working: it is four fewer convictions
        # on evidence that did not exist, not four fewer defects in the house.
        # 66 -> 65 on 26 Aug 2026: the GROUPING layer's "requires a X and the plan has none"
        # check asked whether the exact room type was present, while every other layer in
        # plan_check.py asks the substitution table whether something the plan HAS would
        # answer the rule (OQ 43). So a centre-passage plan was convicted of having no
        # entrance hall, and a plan with a drawing room of having no parlor -- one serious
        # finding manufactured by a table this file already carries and already trusts.
        # Found by an adversarial audit of the candidate-score work. Fatal is unmoved, which
        # is what says this removed noise rather than signal.
        # 65 -> 54 and 58 -> 62 on 27 Aug 2026, two packages moving them together and in
        # opposite directions, so they are stated apart:
        #   WP-7.1 made the upper level slice against the ground layout, which changes
        #     which candidate wins and therefore where every room lands.
        #   WP-7.2 authored `placement` on all 278 furniture items and deleted the regex
        #     that had guessed it from the item's NAME. The regex called 84 items
        #     against-wall where the data calls 159, so a sideboard, a nightstand and a
        #     console table were each being asked for clearance on BOTH sides. Furniture
        #     findings across the two shipped plans: 44 -> 34, all of them removed
        #     accusations rather than removed checks.
        # 54 -> 53 on 27 Aug 2026 (WP-7.4). The two score terms pulled a cut onto the bay line
        # and THE PORCH CAME OUT 6.00 FT INSTEAD OF 5.71, which clears `porch-nobody-can-sit-on`
        # outright (it wants at least 6.0) and leaves `four-foot-porch` failing from 6.00 rather
        # than 5.71 against its 7.0. One fault removed because the house got better, not because
        # a check stopped looking: the finding that remains still fires, with a better number.
        # That a span-capacity charge produces a sittable porch is a coincidence of this plan's
        # geometry and not a claim about the term.
        # 53 -> 57 on 1 Sep 2026 (WP-9.1, the arrangement line), and every one of the four is
        # a fault that could not be judged before because nothing supplied its measurement.
        # THREE come from the fault layer, newly fed by build/arrangement.py:
        # `closet-depth-taken-from-the-room` (The Depth Tax, 9.5 ft against an 11 ft floor),
        # `front-door-into-the-living-room` (The Door With No Room Behind It, a 24 sf entry
        # against 30), and `ceremonial-front-door` (The Front Door Nobody Uses, no daily route
        # through the formal entry). The FOURTH is a grouping rule that carried a machine test
        # and was never run: contemporary-service-core's mudroom clear width, 4 ft against its
        # own 5 ft floor.
        #
        # 53 -> 52 on 1 Sep 2026 (WP-9.1, the CRITIQUE line, in parallel -- two Phase 9s, see
        # PLAN-OF-ACTION.md's header). `wing-pitch-drift`'s near-miss secondary -- "the
        # difference between distinct slope angles is at least 8 degrees" -- was running on a
        # house with ONE roof slope, where build/elevation.py states that difference as 0.0,
        # and convicting it of "Every Wing Its Own Pitch" on a roof with no wing. The secondary
        # now carries an `applies_when` on the slope COUNT (the dormer-off-the-bay pattern:
        # zero dormers is not an even number of dormers).
        #
        # THE MERGED FIGURE IS MEASURED, NOT ADDED UP -- AND THE FIRST MEASUREMENT OF IT WAS
        # TAKEN TOO EARLY. This read 57 with a note saying it had been re-derived on the merged
        # tree; re-derived again on the FINISHED merge it is 56, twice, deterministically. The
        # earlier reading was taken while `geometry.py`'s candidate acceptance was still being
        # reconciled, which is a mid-merge tree and not a tree. Measured on `git archive`
        # checkouts of both parents and on the merged tree, all `plan_check.check` with no
        # placement argument:
        #
        #     this branch  serious 56, minor 74, info 17
        #     main         serious 57, minor 80, info 25
        #     merged       serious 56, minor 80, info 25
        #
        # So SERIOUS is this branch's figure and MINOR and INFO are main's, which is what a
        # merge that dropped neither side should look like: main's extra minor and info
        # findings are checks this branch does not have, and the one serious finding between
        # 56 and 57 is a difference in HOW a grouping failure is reported, not whether it is --
        # `grouping:contemporary-service-core#2` on this branch against main's generic
        # `grouping-rule-failed`, the same defect under two kinds. **Measure the finished tree,
        # and measure it twice.**
        # 56 -> 57 at WP-11.17, AND IT IS THE SAME FAULT PAIR THAT MOVED THE TIDEWATER PLAN THE
        # OTHER WAY. That package states the entrance front: the entry porch is placed against
        # the entrance face at its OWN DECLARED AREA rather than left to the guillotine. This
        # record declares a 4 x 6 ft stoop -- 24 sf -- and `_partial_flank` draws it 5.5 x 5.5,
        # clamped up to the grid's own `module * 0.55` floor. It was drawn 6.0 deep before, by
        # the guillotine's luck, and 6.0 is exactly what `porch-nobody-can-sit-on` asks for.
        # SO THE RECORD ALREADY COMMITTED THIS FAULT AND THE PLACEMENT WAS HIDING IT: a 4 ft
        # stoop fails an at-least-6.0 ft rule as declared. Drawing a room the size its record
        # states is what surfaced it, and the number is NOT to be recovered by loosening
        # `floor_` -- that would be tuning a constant until a fault goes green.
        # 57 -> 60 AT THE 17 SEP MERGE, and it is a THIRD VALUE: main 57, this branch 59.
        # Diffed finding by finding against this branch rather than counted -- ONE row is added
        # and none is removed, `The Porch Nobody Can Sit On: 5.5 against at-least 6.0`. That is
        # main's WP-11.17 cost arriving: `_partial_flank` draws this record's declared 4 x 6 ft
        # stoop at 5.5 x 5.5, clamped up to `module * 0.55`, where the guillotine's luck used to
        # draw it 6.0 deep -- so the record's own 4 ft stoop stops being hidden by a placement.
        # THE NUMBER IS NOT TO BE RECOVERED by loosening that floor, which is this same block's
        # standing instruction two paragraphs up. Three more faults are the SAME rows with moved
        # figures and net to nothing: `The Blank Wall On The Public Side` 0.0365 -> 0.0235, `The
        # Four-Foot Porch` 6.0 -> 5.5, and `The Front With No Centre` 0 against equals 1 -> 1
        # against between 3 and 7, which is WP-13.3's placed openings reaching the fault corpus.
        # `fatal` at 5 and `minor` at 80 are UNMOVED, which is what says the declared layers did
        # not churn underneath this.
        # 60 -> 58 AT WP-16.1 (29 Sep 2026), both R12 by name against a worktree of a4abb85:
        # `one-bay-symmetry-break` (serious at colonial-revival; "The Bay That Broke the
        # Symmetry: 2 against at-most 0") and `closet-on-the-exterior-wall`, whose governing
        # test reads `upper_storey_windows_missing_or_off_alignment_over_a_lower_bay` -- one of
        # the alignment figures the elevation withholds on this incomplete front. Both are
        # unjudged with the elevation's reason attached; nothing was cleared.
        # 58 -> 57 AT WP-16.5 (30 Sep 2026): `The Cardboard Gable` (flush-rake), "8.612 against
        # between 4 and 8" -- the cornice's own projection published as `rake_overhang_in`, on a roof
        # record that models no rake overhang. Withheld now, so the fault could-not-evaluate. The
        # one row out of 168, diffed finding by finding against a worktree of 9dd0fbf.
        # 57 -> 56 AT THE AUDIT OF WP-16.8's OWN DIFF (3 Oct 2026), U16: `lite-count-wrong-for-the-
        # date`, "A Light Count The Glasshouse Could Not Have Supplied: 0.7871 against at-least
        # 1.05". This record states no date, so the module's light figures are withheld and the
        # fault could-not-evaluate. Diffed finding by finding against a worktree of 6873f91: two
        # rows out (this and the minor below), none in. THE WHOLE BUILD FOUND THIS PIN: the
        # package re-pinned this plan's finding digest and missed this neighbour.
        assert result["counts"]["serious"] == 56
        # 59 -> 57 on 24 Aug 2026 (OQ 59): centre-passage joined the entrance-hall EQUIVALENT
        # group, so two rooms opening off the passage stopped being reported as wanting an
        # entrance hall the plan does not model. It models one; it calls it a passage. Fatal
        # and serious are unmoved, which is what says this removed noise and not signal.
        # 57 -> 56 the same day (OQ 63): one more finding came from a secondary test written
        # for another style, and is no longer run against this one.
        # 56 -> 59 (OQ 43): substitution became directional, so a room the plan models under an
        # equivalent name now produces a real adjacency finding at the rule's own severity
        # instead of one minor "treats as equivalent" note. Fatal is unmoved at 4.
        # 59 -> 58 (OQ 52): 'The Chimney With No Hat' was decided from an invented count of the
        # shadow lines in the top 18 in of a stack this corpus does not model.
        # BOTH SIDES OF THE 28 AUG MERGE MOVED THIS NUMBER IN OPPOSITE DIRECTIONS, so it is
        # re-measured here rather than reconciled on paper. WP-7.1/7.2 pushed it UP (58 -> 62):
        # the drawn layer sees a different placement, and a stated wall run is now measured
        # against the placed openings. WP-5.13 pushed it DOWN (58 -> 56): `shutter-panel-scale`
        # stops firing on both storeys, because the two panel-field figures it read were
        # leaf-width ratios with no author and are refused now, and
        # `muntin-wider-than-its-date` stops firing too -- see the Tidewater note below.
        # The combined figure is 60 -- neither 62 nor 56, and not predictable from either.
        # 60 -> 62 on 1 Sep 2026 (WP-9.1): primary-suite's own share-of-the-sleeping-floor rule,
        # which carried a test nothing evaluated, and the mud room at 4 x 9 ft -- 2.25 to 1
        # against the 1.0-2.2 band its record states. 54 of the 60 room records declare a
        # `proportion` band and no line of code had ever read one.
        # 62 -> 74 on 2 Sep 2026 (WP-9.6): the furniture check's `elif` became two independent
        # checks. The long axis was tested only where the short axis had PASSED, so a room
        # failing both was told about one of them -- 41 shortfalls across the sixteen plans that
        # the check had already computed and discarded, twelve of them here. **Serious 57 and
        # fatal 4 are UNMOVED**, which is the evidence that this surfaced dropped facts rather
        # than changing any judgement: every long-axis finding is minor, and nothing was
        # re-graded.
        # 74 -> 75 on 4 Sep 2026 (WP-11.4): the hearth. This plan is massed `gable-end-paired`
        # and its roof draws paired end stacks, and its dining room states no fire while
        # `rooms/dining-room.json` says "Historically a fireplace on the interior wall opposite
        # the sideboard". One finding, on the DECLARED record -- nothing `hearth_report` reads
        # is a placement. **WP-11.4 measured this movement on the PLACED key (89-98 -> 90-99)
        # and did not run this suite, so the commit went out with this pin red.** Fatal and
        # serious are unmoved, which is what says the hearth layer surfaced a fact rather than
        # re-grading anything.
        # 75 -> 80 on 6 Sep 2026 (WP-11.9): the aspect. Five rooms whose declared window walls
        # disagree with what their own room record says about the compass -- four taking none of
        # the light the record asks for, one glazed on a wall the record rules out. All five are
        # DECLARED facts (a window's `wall` is authored; a door's is solver output), which is why
        # this reads on a record with no placement, and every one of them prints the plan-north
        # assumption it was judged under. **Serious 57 and fatal 4 are UNMOVED** for the third
        # package running, which is what says a new layer surfaced facts rather than re-graded
        # anything. `info` also moves, 17 -> 25, and that is a SEPARATE change in the same
        # package: the grouping layer's no-test branch read `elif hard`, so 28 of the corpus's
        # 86 internal rules emitted nothing at all.
        # 80 -> 79 AT THE AUDIT OF WP-16.8's OWN DIFF (3 Oct 2026), U16, with the serious row above:
        # `equal-lite-grid-where-the-period-graduated`, "The Uniform Grid: 0.7871 against between
        # 1.15 and 1.4", unjudged on an undated house for the same reason.
        assert result["counts"]["minor"] == 79

    def test_spec_builder_colonial_four_named_fatals(self, plan_check_module, corpus):
        """The three fatals docs/plans.md names (the powder-room door off the dining room, the
        primary bedroom over the garage, and the half-width shutter) plus a fourth WP-3.2 made
        newly evaluable: the plan's own declared window width (36 in, no declared height) against
        the elevation layer's own generated height -- ratio 1.693, below the style's 1.85 floor."""
        plan = load_plan("spec-builder-colonial")
        result = plan_check_module.check(plan, corpus)
        fatals = [f["statement"] for f in result["findings"] if f["severity"] == "fatal"]
        # 4 -> 5 at WP-13.3: the fifth is the storey alignment the elevation now MEASURES off
        # the placed front windows (174.0 in on this plan) where it used to state 0.0
        # 5 -> 4 at WP-16.1: that fifth is UNJUDGED now, because this front is incomplete (R12)
        # and the offset is withheld rather than measured on a front the record does not
        # describe. Asserted from the unjudged bucket, with the reason, not left to the count.
        assert len(fatals) == 4
        assert not any("Do Not Stand On Each Other" in s for s in fatals)
        unj = {u["fault"]: u for u in result["fault_unjudged"]}
        held = unj["storeys-out-of-vertical-alignment"].get("withheld") or []
        assert held and all("not drawn" in w["why"] for w in held), held
        assert any("Dining Room" in s and "Powder Room" in s for s in fatals)
        assert any("Garage" in s and "Primary Bedroom" in s for s in fatals)
        assert any("Half-Width Shutter" in s or "half-width" in s.lower() for s in fatals)
        assert any("Square Window" in s for s in fatals)

    def test_tidewater_georgian_careful_counts(self, plan_check_module, corpus):
        plan = load_plan("tidewater-georgian-careful")
        result = plan_check_module.check(plan, corpus)
        # 0 -> 3 on 15 Sep 2026 (WP-13.3, the one-bay-system slice), and every one is the
        # front Lucas read: the elevation draws the plan's PLACED openings and three fault
        # measurements that were constants derived from the rhythm are read off them --
        # `even-bay-front` (four upper openings, an even count), `one-bay-symmetry-break`
        # (five of seven ground openings with no mirror twin) and
        # `storeys-out-of-vertical-alignment` (48.396 in against at-most 2.0). Attributed row
        # by row against a `git archive a9f7f77` checkout: +3 fatal, +2 serious, nothing
        # removed, minor and info unmoved. The fatals are the PLACEMENT's, which is the other
        # slice of WP-13.3; a fatal from any other measurement is still a defect here.
        # 3 -> 1 AT WP-16.1 (29 Sep 2026). `even-bay-front` stands; `one-bay-symmetry-break`
        # and `storeys-out-of-vertical-alignment` are UNJUDGED. This front declares five window
        # units the placement did not draw (four ground, one upper), and R12 (ruled 29 Sep
        # 2026) makes an incomplete front unjudged for symmetry and alignment everywhere: WP-15.8
        # measured exactly this fix and refused it, because under the old `_judge` withholding
        # the figures ACQUITTED the alignment fault on `bay_count >= 3`. R4 (the governing test
        # decides) is what makes the withholding an unjudged instead of a clear. Neither fault
        # is cleared; both carry the elevation's reason in `fault_unjudged`.
        # 1 -> 0 AT WP-16.6 (1 Oct 2026), AND IT IS THE DRAWN PARITY THAT MOVED. R6 (ruled 29 Sep
        # 2026) refuses the primary chamber's second upper sash -- the axis it matched below is
        # the passage door's, on the chamber's own east wall -- so the drawn upper storey counts
        # three openings where it counted four, and `even-bay-front` clears on an odd count of a
        # front that still declares five and still draws six units short. Both the conviction
        # and the clear are parities of what was drawn on an incomplete front:
        # `oq/the-even-bay-fault-judges-the-drawn-parity-of-an-incomplete-front`. `The Blank Wall
        # On The Public Side` is the same row re-measured, 0.0955 -> 0.077, one sash less glass.
        # Diffed finding by finding against a worktree of `bb3c6de`; serious 28 is unmoved.
        # 0 -> 1 AT WP-19.1 (30 Nov 2026), and it is the drawn parity again. The entry porch is
        # appended outside the block and the passage runs from the front wall to the rear, so
        # the front is re-placed and its upper storey counts an even number of placed windows:
        # `even-bay-front` reads "0 against equals 1" where it cleared on an odd count. It is
        # the same parity of an incomplete front the paragraph above names, read the other
        # way, and WP-19.1's report records it as the one new fatal on this record. Diffed
        # finding by finding against a worktree of the parent `32de6a2`: one fatal added (this
        # one), one serious removed (`The Porch That Darkens The House`, 0.9716 against
        # at-most 0.9: the porch is a 4 ft stoop now), `The Blank Wall On The Public Side`
        # re-measured 0.0982 -> 0.1168 and still serious, and minor 76 and info 29 unmoved.
        # A fatal from any other measurement is still a defect here.
        # 1 -> 0 AT WP-19.1, ROUND TWO (30 Nov 2026), and this is the control's assertion again.
        # The slab beside the through passage is filled to what it can hold, which re-places
        # this record once more, and the upper front counts an odd number of placed windows
        # again: `even-bay-front` does not fire. The paragraph above describes round one's
        # placement and its fatal is gone. Diffed finding by finding against the worktree of
        # `32de6a2` on this tree: no fatal on either, ONE row differs (`The Porch That Darkens
        # The House`, serious, 0.9716 against at-most 0.9, present on the parent and absent
        # here), `The Blank Wall On The Public Side` reads 0.0982 on both, and minor 76 and
        # info 29 are unmoved. That porch fault is not cleared. It is unjudged, with `The Porch
        # Nobody Can Sit On` and `The Four-Foot Porch`, which were clear on the parent at a
        # 6 ft porch: the kit sizes this porch as a stoop and `elevation.py` does not measure a
        # stoop as a porch, so `porch_depth` and `porch_clear_depth_ft` are not supplied. Three
        # faults moved from judged to could-not-evaluate, asserted below so the serious count
        # falling by one is not read as a pass.
        fatal = [f for f in result["findings"] if f["severity"] == "fatal"]
        assert fatal == [], [f["statement"] for f in fatal]
        assert result["counts"].get("fatal", 0) == 0
        _unjudged = {u["fault"]: u for u in result["fault_unjudged"]}
        for fid in ("porch-without-the-height-to-pay-for-it", "porch-as-a-stage-set",
                    "porch-too-shallow-to-inhabit"):
            assert fid in _unjudged and set(_unjudged[fid].get("needs") or []) & {
                "porch_depth", "porch_clear_depth_ft"}, (fid, _unjudged.get(fid))
        unj = {u["fault"]: u for u in result["fault_unjudged"]}
        for fid in ("one-bay-symmetry-break", "storeys-out-of-vertical-alignment"):
            held = (unj.get(fid) or {}).get("withheld") or []
            assert held and all("not drawn" in w["why"] for w in held), (fid, held)
        # 39 -> 38 on 24 Aug 2026 (OQ 63): a secondary test written for another style is no
        # longer run against this one. A test that is not for this house says nothing about it.
        # 38 -> 40 (OQ 43): two findings that were held at minor while substitution was
        # symmetric are now reported at the severity their own rule carries. Fatal stays 0.
        # 40 -> 36 on 26 Aug 2026 (OQ 52), same four as the spec Colonial above and for the same
        # reason. The flagship: "Dormers Off the Rhythm: 0 against equals 1" fired on a house with
        # no dormers modelled, because roof.py refuses to judge dormers and elevation.py wrote
        # dormer_count: 0 over that refusal.
        # 36 -> 34 on 26 Aug 2026: the GROUPING layer's "requires a X and the plan has none"
        # check asked whether the exact room type was present, while every other layer in
        # plan_check.py asks the substitution table whether something the plan HAS would
        # answer the rule (OQ 43). So a centre-passage plan was convicted of having no
        # entrance hall, and a plan with a drawing room of having no parlor -- two serious
        # findings manufactured by a table this file already carries and already trusts.
        # Found by an adversarial audit of the candidate-score work. Fatal is unmoved, which
        # is what says this removed noise rather than signal.
        # AGAIN BOTH SIDES MOVED IT, and this is the one worth reading. WP-7.1/7.2 took it
        # 34 -> 31 (placement moved; three furniture false accusations removed). WP-5.13 took it
        # 34 -> 33, and its reason is the sharper one: BOTH REFERENCE HOUSES WERE BEING CONVICTED
        # OF A SERIOUS FAULT ON A FABRICATED NUMBER. `muntin-wider-than-its-date` reads
        # sash_stile_width_in in its secondary test, and elevation.py was supplying
        # `muntin_width_in * 4` = 3.5 in -- against the 2 in the corpus's own sash-light.json
        # states in as many words ("2 in top rail, 3 in bottom rail and 1 1/4 in meeting rail
        # ... near-constant from 1700 to 1900"). The ratio existed in no pack, kit or element
        # file. Read from the corpus instead of invented, the fault stops firing, on this plan
        # and on the spec Colonial. `shutter-panel-scale` (minor) likewise: it was judging panel
        # proportion on shutter_panel_field_height_in / _width_in, both leaf-width ratios (0.4,
        # 0.8) with no author. Those are refused now, so the fault is could-not-judge rather
        # than answered from fiction. This is the OQ 52 class, in the half NOT_MODELLED never
        # covered: a test that guards a refusal filter cannot see a supplied number that was
        # never refused. Measured on the merged tree, not carried from either side.
        # 30 -> 29 on 1 Sep 2026 (WP-9.1): the same `wing-pitch-drift` near-miss secondary,
        # declining on this one-slope roof instead of convicting it. See the spec plan's pin.
        # 29 -> 28 at WP-11.17, the other half of the spec Colonial's pair above and the good
        # direction: this record's porch is declared 6 x 12 and the tagged placement drew it
        # 12.93 x 5.73, a hair under `porch-nobody-can-sit-on`'s at-least 6.0. Stating the
        # entrance front draws it at exactly 12.00 x 6.00 and the fault clears -- the same fault
        # WP-7.4 cleared and the WP-11.16 tagging re-broke.
        # 28 -> 30 AT THE 17 SEP MERGE, a THIRD VALUE (main 28, this branch 31) and the
        # only count here that MOVES THE GOOD WAY across the merge. Diffed row by row against
        # this branch: TWO fault rows cleared and one appeared, net -1. Cleared: `The Four-Foot
        # Porch` and `The Porch Nobody Can Sit On`, both at 5.73 -- main's WP-11.17 draws this
        # record's porch at its declared 6 x 12 instead of the 12.93 x 5.73 the guillotine
        # produced, which is exactly the pair the spec Colonial above pays for the same package.
        # One plan's stoop stops being flattered and the other's porch stops being shrunk, by
        # one rule. Appeared: `The Porch That Darkens The House`, 0.9716 against at-most 0.9.
        # Two more are the same rows re-measured -- `The Blank Wall On The Public Side`
        # 0.122 -> 0.0955 and `The Closet That Blinds A Bay` 5 -> 3. `minor` is UNMOVED at 76.
        # 30 -> 29 AT WP-16.1 (29 Sep 2026): `The Closet That Blinds A Bay` itself, whose
        # governing test reads `upper_storey_windows_missing_or_off_alignment_over_a_lower_bay`
        # -- an alignment figure the elevation withholds on this incomplete front (R12). It is
        # unjudged with the elevation's reason, not cleared. Attributed by name against a
        # worktree of a4abb85.
        # 29 -> 28 AT WP-16.5 (30 Sep 2026): `The Cardboard Gable` (flush-rake), "10.525 against
        # between 4 and 8". That 10.525 in was the CORNICE's projection, the envelope's figure,
        # published as `rake_overhang_in`, and the roof record models no rake overhang at all. It is
        # withheld now (`NOT_MODELLED`), so the fault could-not-evaluate. The one row out of 135,
        # diffed finding by finding against a worktree of 9dd0fbf; nothing else moved.
        # 28 -> 27 AT WP-19.1 (30 Nov 2026): `The Porch That Darkens The House` no longer fires
        # (see the head of this test for the whole diff against the parent). Unmoved in round
        # two, and the fault is unjudged, not cleared: the head of this test asserts that.
        assert result["counts"]["serious"] == 27
        # 67 -> 64 on 24 Aug 2026, same cause as the spec Colonial above (OQ 59).
        # 64 -> 62 (OQ 43): two of the minors were the substitution running backwards -- a
        # general room offered where a specific one was asked for -- and are now reported as the
        # absence they are, or promoted to the severity their rule carries. Fatal stays 0.
        # 62 -> 61 (OQ 52): the same invented stack-shadow-line count as the spec Colonial.
        # 61 -> 60 on 27 Aug 2026 (WP-5.13): `shutter-panel-scale`, which was reading two
        # fabricated leaf-width ratios -- see the serious-count note above.
        # 60 -> 61 on 1 Sep 2026 (WP-9.1): the linen press runs 5 ft against the 2.5-4 ft band
        # its own record states. ONE new minor and NO new serious, on the plan written to see
        # whether the validator stays quiet on a house that respects the corpus -- against four
        # new serious on the spec Colonial. A check that convicts the careful plan and the
        # ordinary one alike is measuring something other than quality, and this one does not.
        # 61 -> 65 on 2 Sep 2026 (WP-9.6), the same `elif` split as the spec Colonial above and
        # for the same reason -- four long-axis shortfalls this house was already failing and was
        # never told about. **Serious 30 and fatal 0 are UNMOVED.** The careful plan takes four
        # new minors where the ordinary one takes twelve, which is the ratio this pair of tests
        # exists to watch.
        # 65 -> 74 on 6 Sep 2026 (WP-11.9): the aspect, nine rooms. Six take none of the light
        # their record asks for and three are glazed on a wall it rules out -- the library on the
        # south among them, which is the Tidewater diagnosis's own C4. **Serious 29 and fatal 0
        # are UNMOVED.** The careful plan takes nine new minors against the ordinary one's five,
        # and that is the ratio inverting for the first time in this pair of tests: it is not the
        # careful plan being worse. Twenty-five rooms against twenty-one is not the whole of it
        # either: the aspect check reads the rooms whose TYPE states one, and this house is built
        # of period rooms that nearly all do (library, drawing room, dining room, breakfast room,
        # chambers) where the spec plan's family room, great room and mudroom answer the compass
        # question with "whatever the lot gives".
        # **And the WP-9.6 note above says "Serious 30" where the measured figure is 29** --
        # nothing pins the serious count on this plan, so the prose drifted and nobody could
        # notice. It is 29 before this package and 29 after. The sentence is left as written
        # because it records what that package measured; this is the correction beside it.
        # 74 -> 76 on 15 Sep 2026 (WP-11.16), AND ALL OF IT IS THE DROPPED DOOR RATHER THAN
        # THE TAGGING. That package tagged this record's service programme into a west
        # dependency AND dropped the redundant direct `butlers`-`kitchen` door; the counts here
        # are DECLARED-record counts, so the tags -- which are a placement fact -- do not reach
        # them and the door does. Diffed row by row rather than counted, because a net of +2 can
        # hide substitutions and here it hid two:
        #   -1 / +1  `Kitchen (Dependency) is entered from ...` -- the same adjacency finding
        #            reworded, the butler's pantry dropping out of the list. Net zero.
        #   +2       `Butler's Pantry is a wet room with no other wet room adjacent or below it`
        #            and the same for the Kitchen.
        # THE +2 ARE NAMED RATHER THAN ABSORBED, because they are the corpus telling the truth
        # for the first time: with that door in the record, the servicing layer called those two
        # rooms a wet pair, and on the tagged plan that is a shared plumbing chase between two
        # detached buildings 27 ft apart. The layer reads the declared door graph and is
        # element-blind -- `oq/the-servicing-layer-does-not-know-about-massing-elements`.
        # FATAL 0 AND SERIOUS 29 WERE BOTH UNMOVED across WP-11.16, which is what said that
        # package's movement was one rule speaking and not a house getting worse.
        # SERIOUS IS 28 SINCE WP-11.17 and fatal is still 0: stating the entrance front draws
        # this record's porch at its declared 12.00 x 6.00 instead of 12.93 x 5.73, and
        # `porch-nobody-can-sit-on` (at-least 6.0) clears. One fault, named -- see the pin at the
        # head of this test, whose spec-Colonial twin moved the OTHER way for the same reason.
        # AND THE SECOND COPY OF THIS COUNT, 28 -> 30 at the 17 Sep merge. It is the same number
        # asserted twice in one test; the accounting is at the head of the test and both move
        # together. `fatal` is still 0 here, which is the half this paragraph is about.
        # 30 -> 29 at WP-16.1, with its twin at the head of this test and for the same reason.
        # 29 -> 28 at WP-16.5, with its twin: `The Cardboard Gable`, on a rake overhang that was
        # the cornice's projection under another name, withheld now.
        assert result["counts"].get("serious", 0) == 27, (
            "serious moved on this plan; the 17 Sep merge measured it at 30 (main 28, this "
            "branch 31), WP-16.1 at 29 (the closet fault unjudged on an incomplete front) and "
            "WP-16.5 at 28 (flush-rake unjudged: the roof models no rake overhang), "
            "and the note above records that nothing pinned it before, which is how the prose "
            "drifted last time")
        assert result["counts"]["minor"] == 76


class TestAdjacencyMechanics:
    """The two subtleties docs/plans.md says 'earned their place by producing
    false positives on a correct plan': connection checked two hops through a
    hall, and circulation being rank-transparent."""

    def test_two_hop_through_circulation_satisfies_must_adjoin(self, plan_check_module, corpus):
        """powder-room's must_adjoin(entrance-hall, same-floor) is not a direct-door
        rule, so it is checked via types_near(), which reaches one hop further
        through a circulation room. A centre passage standing between the two
        satisfies it with no direct door."""
        rooms = [
            {"id": "pr", "type": "powder-room", "name": "Powder Room",
             "width_ft": 4, "length_ft": 6, "exterior_walls": [], "windows": [],
             "doors": [{"to": "cp", "width_ft": 2.5}]},
            {"id": "cp", "type": "centre-passage", "name": "Centre Passage",
             "width_ft": 10, "length_ft": 14, "exterior_walls": ["S"],
             "windows": [{"wall": "S", "width_ft": 3, "height_ft": 5, "count": 1}],
             "doors": [{"to": "pr", "width_ft": 2.5}, {"to": "eh", "width_ft": 3.5}]},
            {"id": "eh", "type": "entrance-hall", "name": "Entrance Hall",
             "width_ft": 10, "length_ft": 12, "exterior_walls": ["N"], "windows": [],
             "doors": [{"to": "cp", "width_ft": 3.5}, {"to": "exterior"}]},
        ]
        result = plan_check_module.check(minimal_plan(rooms), corpus)
        bad = [f for f in result["findings"]
               if f.get("room") == "pr" and "entrance hall" in f["statement"].lower()
               and f["layer"] in ("adjacency", "completeness")]
        assert bad == [], f"two-hop-through-circulation should satisfy the rule, got: {bad}"

    def test_room_present_but_unreachable_is_an_adjacency_defect(self, plan_check_module, corpus):
        """Contrast case for the above: the target room exists in the plan but
        is not within two hops, so this must be a genuine 'adjacency' failure —
        not silently passed, and not folded into 'completeness' (which is only
        for a room type the plan doesn't model at all)."""
        rooms = [
            {"id": "pr", "type": "powder-room", "name": "Powder Room",
             "width_ft": 4, "length_ft": 6, "exterior_walls": [], "windows": [],
             "doors": [{"to": "cp", "width_ft": 2.5}]},
            # RE-PINNED 24 Aug 2026 (OQ 59): this was a centre-passage, chosen as a room that
            # is emphatically not an entrance hall. It is one -- the front door opens into it
            # and every principal room opens off it -- and it joined plan_check's EQUIVALENT
            # group, so the fixture stopped testing what it was written to test. A back hall is
            # circulation and is genuinely not the entrance sequence, which is the property
            # these two tests actually need. The assertions are unchanged.
            {"id": "cp", "type": "back-hall", "name": "Back Hall",
             "width_ft": 10, "length_ft": 14, "exterior_walls": ["S"],
             "windows": [{"wall": "S", "width_ft": 3, "height_ft": 5, "count": 1}],
             "doors": [{"to": "pr", "width_ft": 2.5}, {"to": "exterior", "width_ft": 3.5}]},
            {"id": "eh", "type": "entrance-hall", "name": "Entrance Hall (unreachable)",
             "width_ft": 10, "length_ft": 12, "exterior_walls": ["N"], "windows": [],
             "doors": [{"to": "exterior", "width_ft": 3.5}]},
        ]
        result = plan_check_module.check(minimal_plan(rooms), corpus)
        hit = [f for f in result["findings"]
               if f.get("room") == "pr" and "does not reach a entrance hall" in f["statement"].lower()]
        assert len(hit) == 1
        assert hit[0]["layer"] == "adjacency"
        assert hit[0]["severity"] == "serious"

    def test_absent_room_type_is_completeness_not_adjacency(self, plan_check_module, corpus):
        """A plan that simply doesn't model a room type ('absence is not
        failure', docs/plans.md) must not be scored the same as a plan that
        models the room and gets the connection wrong."""
        rooms = [
            {"id": "pr", "type": "powder-room", "name": "Powder Room",
             "width_ft": 4, "length_ft": 6, "exterior_walls": [], "windows": [],
             "doors": [{"to": "cp", "width_ft": 2.5}]},
            # RE-PINNED 24 Aug 2026 (OQ 59): this was a centre-passage, chosen as a room that
            # is emphatically not an entrance hall. It is one -- the front door opens into it
            # and every principal room opens off it -- and it joined plan_check's EQUIVALENT
            # group, so the fixture stopped testing what it was written to test. A back hall is
            # circulation and is genuinely not the entrance sequence, which is the property
            # these two tests actually need. The assertions are unchanged.
            {"id": "cp", "type": "back-hall", "name": "Back Hall",
             "width_ft": 10, "length_ft": 14, "exterior_walls": ["S"],
             "windows": [{"wall": "S", "width_ft": 3, "height_ft": 5, "count": 1}],
             "doors": [{"to": "pr", "width_ft": 2.5}, {"to": "exterior", "width_ft": 3.5}]},
        ]
        result = plan_check_module.check(minimal_plan(rooms), corpus)
        hit = [f for f in result["findings"]
               if f.get("room") == "pr" and "entrance hall" in f["statement"].lower()]
        assert len(hit) == 1
        assert hit[0]["layer"] == "completeness"
        assert hit[0]["severity"] == "minor", "an absence must never outrank a genuine defect"

    def test_circulation_is_rank_transparent(self, plan_check_module, corpus):
        """entrance-hall (privacy rank 1, function_class threshold) directly
        door-connected to primary-bedroom (rank 5) must NOT trip the privacy
        gradient rule — a threshold/circulation room IS the buffer."""
        rooms = [
            {"id": "eh", "type": "entrance-hall", "name": "Entrance Hall",
             "width_ft": 8, "length_ft": 12, "exterior_walls": ["S"], "windows": [],
             "doors": [{"to": "pb", "width_ft": 3}, {"to": "exterior"}]},
            {"id": "pb", "type": "primary-bedroom", "name": "Primary Bedroom",
             "width_ft": 14, "length_ft": 16, "exterior_walls": ["N"],
             "windows": [{"wall": "N", "width_ft": 3, "height_ft": 5, "count": 2}],
             "doors": [{"to": "eh", "width_ft": 3}]},
        ]
        result = plan_check_module.check(minimal_plan(rooms), corpus)
        privacy_findings = [f for f in result["findings"] if f["layer"] == "privacy"]
        assert privacy_findings == []

    def test_non_circulation_direct_privacy_jump_is_flagged(self, plan_check_module, corpus):
        """Contrast case: dining-room (rank 2, non-circulation) direct-doored to
        primary-bedroom (rank 5) is a genuine 3-rank jump and must be flagged."""
        rooms = [
            {"id": "dr", "type": "dining-room", "name": "Dining Room",
             "width_ft": 14, "length_ft": 16, "exterior_walls": ["S"],
             "windows": [{"wall": "S", "width_ft": 3, "height_ft": 5, "count": 2}],
             "doors": [{"to": "pb", "width_ft": 3}]},
            {"id": "pb", "type": "primary-bedroom", "name": "Primary Bedroom",
             "width_ft": 14, "length_ft": 16, "exterior_walls": ["N"],
             "windows": [{"wall": "N", "width_ft": 3, "height_ft": 5, "count": 2}],
             "doors": [{"to": "dr", "width_ft": 3}]},
        ]
        result = plan_check_module.check(minimal_plan(rooms), corpus)
        privacy_findings = [f for f in result["findings"] if f["layer"] == "privacy"]
        assert len(privacy_findings) == 1
        assert "jumping 3 ranks" in privacy_findings[0]["statement"]

    def test_via_intermediary_satisfies_kitchen_dining_rule(self, plan_check_module, corpus):
        """The butler's pantry is not a failure to connect the kitchen to the
        dining room; it IS the connection — 'via' on the adjacency rule."""
        rooms = [
            {"id": "kit", "type": "kitchen", "name": "Kitchen", "width_ft": 14, "length_ft": 16,
             "exterior_walls": ["S"], "windows": [{"wall": "S", "width_ft": 3, "height_ft": 5, "count": 2}],
             "doors": [{"to": "bp", "width_ft": 3}]},
            {"id": "dr", "type": "dining-room", "name": "Dining Room", "width_ft": 14, "length_ft": 16,
             "exterior_walls": ["N"], "windows": [{"wall": "N", "width_ft": 3, "height_ft": 5, "count": 2}],
             "doors": [{"to": "bp", "width_ft": 3}]},
            {"id": "bp", "type": "butlers-pantry", "name": "Butlers Pantry", "width_ft": 6, "length_ft": 8,
             "exterior_walls": [], "windows": [],
             "doors": [{"to": "kit", "width_ft": 3}, {"to": "dr", "width_ft": 3}]},
        ]
        result = plan_check_module.check(minimal_plan(rooms), corpus)
        bad = [f for f in result["findings"]
               if f.get("room") == "kit" and "does not reach a dining room" in f["statement"].lower()]
        assert bad == []

    def test_no_via_intermediary_fails_kitchen_dining_rule(self, plan_check_module, corpus):
        """Contrast case: no butler's pantry, no direct door — the rule must fire."""
        rooms = [
            {"id": "kit", "type": "kitchen", "name": "Kitchen", "width_ft": 14, "length_ft": 16,
             "exterior_walls": ["S"], "windows": [{"wall": "S", "width_ft": 3, "height_ft": 5, "count": 2}],
             "doors": [{"to": "exterior", "width_ft": 3}]},
            {"id": "dr", "type": "dining-room", "name": "Dining Room", "width_ft": 14, "length_ft": 16,
             "exterior_walls": ["N"], "windows": [{"wall": "N", "width_ft": 3, "height_ft": 5, "count": 2}],
             "doors": [{"to": "exterior", "width_ft": 3}]},
        ]
        result = plan_check_module.check(minimal_plan(rooms), corpus)
        bad = [f for f in result["findings"]
               if f.get("room") == "kit" and "does not reach a dining room" in f["statement"].lower()]
        assert len(bad) == 1


class TestDaylight:
    """docs/plans.md: 'a room with glass on two opposite walls is lit from both
    ends and is only half as deep as it measures.' Without the correction, a
    correctly planned Georgian drawing room with windows on two walls fails
    its own rule."""

    def _room(self, two_ended):
        windows = [{"wall": "S", "width_ft": 4, "height_ft": 6, "count": 2}]
        if two_ended:
            windows.append({"wall": "N", "width_ft": 4, "height_ft": 6, "count": 2})
        return {
            "id": "dr", "type": "drawing-room", "name": "Drawing Room",
            "width_ft": 18, "length_ft": 30,
            "exterior_walls": ["S", "N"] if two_ended else ["S"],
            "window_head_ft": 9.33,
            "windows": windows,
            "doors": [{"to": "exterior", "width_ft": 3.5}],
        }

    def test_single_sided_deep_room_fails_its_own_daylight_rule(self, plan_check_module, corpus):
        result = plan_check_module.check(minimal_plan([self._room(two_ended=False)]), corpus)
        hits = [f for f in result["findings"] if f.get("room") == "dr" and f["layer"] == "daylight"]
        assert any("lit from one side" in f["statement"] for f in hits)

    def test_two_ended_room_is_halved_and_passes(self, plan_check_module, corpus):
        result = plan_check_module.check(minimal_plan([self._room(two_ended=True)]), corpus)
        hits = [f for f in result["findings"] if f.get("room") == "dr" and f["layer"] == "daylight"]
        assert hits == [], f"two-ended correction should clear the same room, got: {hits}"


class TestCompleteness:
    def test_completeness_findings_are_separated_from_defects(self, plan_check_module, corpus):
        plan = load_plan("spec-builder-colonial")
        result = plan_check_module.check(plan, corpus)
        completeness = [f for f in result["findings"] if f["layer"] == "completeness"]
        assert completeness, "expected at least one completeness finding on the spec-builder plan"
        assert all(f["severity"] == "minor" for f in completeness), \
            "completeness findings must never outrank a genuine defect by default (non-strict mode)"


class TestConstraintEvaluation:
    """WP-1.2: the STYLE LAYER now evaluates a migrated constraint's `test` object against
    plan.measurements (plus a small set of values derived from unambiguous plan structure,
    see plan_check.derive_constraint_vars) instead of only ever saying 'check by hand'.

    All exercised against georgian-colonial-american, whose 5 constraints (styles/
    georgian-colonial-american.json) are real WP-1.1 migration output: c01 bay_count
    one-of, c02 roof_pitch_rise_per_12 between 8-10 (hard), c03 no test (scope: judgment),
    c04 shutter_leaf_to_sash_ratio equals 0.5, c05 water_table_height_in between 24-36
    (soft) -- not synthetic fixtures.
    """

    def _plan(self, measurements=None):
        p = minimal_plan([])
        p["measurements"] = measurements or {}
        return p

    def test_constraint_summary_present_in_result(self, plan_check_module, corpus):
        result = plan_check_module.check(self._plan(), corpus)
        assert "constraint_summary" in result
        assert set(result["constraint_summary"]) == {"present", "clear", "unjudged"}

    def test_no_measurements_leaves_testable_constraints_unjudged(self, plan_check_module, corpus):
        result = plan_check_module.check(self._plan(), corpus)
        # c01, c02, c04, c05 all have a test and none of their variables are derivable from an
        # empty room list -- 'unjudged is not passed' means none of these may show as clear.
        assert result["constraint_summary"]["unjudged"] == 4
        assert result["constraint_summary"]["clear"] == 0
        assert result["constraint_summary"]["present"] == 0
        unjudged_msgs = [f["statement"] for f in result["findings"]
                          if f["layer"] == "style" and f["statement"].startswith("Cannot evaluate")]
        assert len(unjudged_msgs) == 4

    def test_hard_constraint_without_test_still_gets_check_by_hand(self, plan_check_module, corpus):
        """c03 (scope: judgment) has no test object at all -- pre-WP-1.2 behaviour for this
        case must be unchanged."""
        result = plan_check_module.check(self._plan(), corpus)
        hits = [f for f in result["findings"] if f.get("rule") == "georgian-colonial-american.c03"]
        assert len(hits) == 1
        assert hits[0]["severity"] == "info"
        assert hits[0]["statement"].startswith("Check by hand:")

    def test_hard_constraint_passes_within_range(self, plan_check_module, corpus):
        result = plan_check_module.check(self._plan({"roof_pitch_rise_per_12": 9}), corpus)
        hits = [f for f in result["findings"] if f.get("rule") == "georgian-colonial-american.c02"]
        assert hits == [], f"9:12 is within c02's 8-10 band and should clear silently, got: {hits}"
        assert result["constraint_summary"]["clear"] >= 1

    def test_hard_constraint_fails_outside_range_as_serious(self, plan_check_module, corpus):
        result = plan_check_module.check(self._plan({"roof_pitch_rise_per_12": 6}), corpus)
        hits = [f for f in result["findings"] if f.get("rule") == "georgian-colonial-american.c02"]
        assert len(hits) == 1
        assert hits[0]["severity"] == "serious"
        assert "8 and 10" in hits[0]["statement"] or "between 8" in hits[0]["statement"]
        assert result["constraint_summary"]["present"] >= 1

    def test_soft_constraint_maps_to_minor_not_serious(self, plan_check_module, corpus):
        """c05 is severity: soft. CONSTRAINT_SEV maps soft -> minor, distinct from the hard ->
        serious mapping c02 exercises above."""
        result = plan_check_module.check(self._plan({"water_table_height_in": 40}), corpus)
        hits = [f for f in result["findings"] if f.get("rule") == "georgian-colonial-american.c05"]
        assert len(hits) == 1
        assert hits[0]["severity"] == "minor"

    def test_one_of_constraint_evaluates(self, plan_check_module, corpus):
        result = plan_check_module.check(self._plan({"bay_count": 4}), corpus)
        hits = [f for f in result["findings"] if f.get("rule") == "georgian-colonial-american.c01"]
        assert len(hits) == 1 and hits[0]["severity"] == "serious"
        result_ok = plan_check_module.check(self._plan({"bay_count": 5}), corpus)
        assert not [f for f in result_ok["findings"] if f.get("rule") == "georgian-colonial-american.c01"]

    def test_centre_passage_width_is_derived_from_plan_structure(self, plan_check_module, corpus):
        """tidewater-georgian.c03 needs centre_passage_width_ft, which derive_constraint_vars
        reads directly off a ground-floor room of type centre-passage -- no plan.measurements
        entry required, unlike every other case in this class."""
        plan = load_plan("tidewater-georgian-careful")
        result = plan_check_module.check(plan, corpus)
        hits = [f for f in result["findings"] if f.get("rule") == "tidewater-georgian.c03"]
        assert hits == [], f"the shipped plan's 12ft passage is within c03's 10-14ft band: {hits}"
        assert result["constraint_summary"]["clear"] >= 1

    def test_deliberately_wrong_tidewater_pitch_fails_as_wp_1_2_acceptance_names_it(self, plan_check_module, corpus):
        """PLAN-OF-ACTION.md's own WP-1.2 acceptance criterion, verbatim: 'a deliberately wrong
        variant (pitch 12:12 on Tidewater) fails the pitch constraint.'"""
        plan = load_plan("tidewater-georgian-careful")
        plan["measurements"] = {"roof_pitch_rise_per_12": 12}
        result = plan_check_module.check(plan, corpus)
        hits = [f for f in result["findings"] if f.get("rule") == "tidewater-georgian.c02"]
        assert len(hits) == 1 and hits[0]["severity"] == "serious"

    def test_compose_score_already_counts_a_failed_hard_constraint(self, plan_check_module, corpus, compose_module):
        """PLAN-OF-ACTION.md asks WP-1.2 to 'teach compose.py to score constraint findings
        (fatal on a hard constraint present, the same 100/8/1 weights)'. compose.score() sums
        SEV_W over plan_check.check()'s own findings list with no constraint-specific code at
        all -- so a failed hard constraint (CONSTRAINT_SEV maps hard -> serious, SEV_W['serious']
        == 8) already moves the score the moment plan_check.py evaluates it. Nothing to add."""
        plan = {"id": "t", "name": "T", "style": "georgian-colonial-american",
                "massing": "centre-passage-single-pile", "groupings": [], "context": {},
                "levels": [{"id": "ground", "index": 0, "floor_to_ceiling_ft": 9, "rooms": []}],
                "adjacencies": [], "declared": {}}
        plan["measurements"] = {"roof_pitch_rise_per_12": 6}
        bad = compose_module.score(plan_check_module.check(plan, corpus))
        plan["measurements"] = {"roof_pitch_rise_per_12": 9}
        ok = compose_module.score(plan_check_module.check(plan, corpus))
        assert bad - ok == 8, "the failed roof-pitch constraint should cost exactly SEV_W['serious']"

    def test_derive_constraint_vars_ground_floor_only(self, plan_check_module):
        plan = load_plan("tidewater-georgian-careful")
        v = plan_check_module.derive_constraint_vars(plan)
        assert v["storey_count"] == 2
        assert v["centre_passage_width_ft"] == 12
        assert v["room_count_ground_floor"] == 14
        assert v["ceiling_height_ground_in"] == 132  # 11 ft ground-floor ceiling


class TestVerticalAdjacency:
    """OQ 57, ruled 24 Aug 2026. Adjacency was evaluated within a level only, which made two real
    arrangements unstateable and forced two workarounds that this change removes."""

    def _two_level(self, plan_check_module, upper_type, lower_type, relation_room):
        return {
            "id": "t", "name": "t", "style": "tudor", "massing": "h-plan-manor",
            "groupings": [], "context": {}, "adjacencies": [], "declared": {},
            "levels": [
                {"id": "ground", "index": 0, "floor_to_ceiling_ft": 10, "rooms": [
                    {"id": "low", "type": lower_type, "name": "Lower", "width_ft": 16,
                     "length_ft": 20, "doors": []}]},
                {"id": "upper", "index": 1, "floor_to_ceiling_ft": 9, "rooms": [
                    {"id": "up", "type": upper_type, "name": "Upper", "width_ft": 6,
                     "length_ft": 20, "doors": []}]},
            ]}

    def test_an_overlook_is_satisfied_by_the_hall_on_the_storey_below(self, plan_check_module, corpus):
        """The rule could never pass before: an overlook's defining relationship is that it is
        open to a double-height room BENEATH it, and adjacency did not span levels. It was held
        at 'preferred' with an apology on it so a right answer was not reported as a defect."""
        plan = self._two_level(plan_check_module, "overlook", "hall", "hall")
        res = plan_check_module.check(plan, corpus)
        assert not [f for f in res["findings"]
                    if "open to a hall" in f["statement"] and f["room"] == "up"]

    def test_an_overlook_with_nothing_below_it_is_reported(self, plan_check_module, corpus):
        plan = self._two_level(plan_check_module, "overlook", "bedroom", "hall")
        res = plan_check_module.check(plan, corpus)
        assert [f for f in res["findings"]
                if "storey below" in f["statement"] and f["room"] == "up"]

    def test_a_great_chamber_over_the_parlour_no_longer_trips_a_fatal(self, plan_check_module, corpus):
        """drawing-room's hard must_adjoin dining-room is a GROUND-FLOOR rule, and the great
        chamber of a Tudor house is a drawing room on the first floor whose dining room is a
        storey down. It used to be typed `library` purely to dodge this."""
        plan = self._two_level(plan_check_module, "drawing-room", "dining-room", "dining-room")
        res = plan_check_module.check(plan, corpus)
        assert not [f for f in res["findings"]
                    if f["severity"] == "fatal" and f["room"] == "up"
                    and "dining room" in f["statement"]]

    def test_the_h_plan_parti_types_its_great_chamber_as_what_it_is(self):
        import json, os
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        p = json.load(open(os.path.join(root, "partis", "great-hall-h-plan.json")))
        gc = next(r for r in p["rooms"] if r["id"] == "greatchamber")
        assert gc["type"] == "drawing-room", "the library workaround should be gone"


class TestTheAliasGroupsAreDocumented:
    """OQ 26, ruled 24 Aug 2026. The substitution table is validator data in the same sense a
    fault is — it changes results, and WP-0.3 found a fixture passing for the wrong reason
    through it — but it existed only as an unexplained list in the source. It is documented in
    docs/plans.md now, and this pins the documentation to the code so the table cannot quietly
    go stale. Renamed from EQUIVALENT to SUBSTITUTES by OQ 43, when it stopped being a set of
    flat groups and became a directed map."""

    def test_every_room_in_the_substitution_table_appears_in_the_docs(self, plan_check_module):
        import os
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        doc = open(os.path.join(root, "docs", "plans.md")).read()
        assert "`SUBSTITUTES`" in doc, "docs/plans.md should describe the substitution table"
        for have, wants in plan_check_module.SUBSTITUTES.items():
            for room_type in {have} | set(wants):
                assert f"`{room_type}`" in doc, (
                    f"{room_type} is in plan_check.SUBSTITUTES but appears nowhere in "
                    f"docs/plans.md's table")

    def test_gallery_corridor_is_documented_as_an_entrance_hall_alias(self, plan_check_module):
        import os
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        doc = open(os.path.join(root, "docs", "plans.md")).read()
        assert "gallery-corridor" in doc and "entrance hall" in doc.lower()


class TestEquivalentRoomIsNotAbsent:
    """OQ 42 then OQ 43. OQ 42 corrected the SENTENCE and held the severity, because a symmetric
    substitution table would have turned 170 of these fatal across 87 styles. OQ 43 gave each
    pairing a direction, which is what made promoting them safe: of 542 such findings, 294 were
    the substitution running backwards -- a general room offered where a specific one was asked
    for -- and those return to honest absence. The 214 that remain are real, and they now land
    at the severity their own rule carries."""

    def test_an_equivalent_room_the_plan_models_is_reported_as_not_reached(self, plan_check_module, corpus):
        rooms = [
            {"id": "pr", "type": "powder-room", "name": "Powder Room",
             "width_ft": 4, "length_ft": 6, "exterior_walls": [], "windows": [],
             "doors": [{"to": "bh", "width_ft": 2.5}]},
            {"id": "bh", "type": "back-hall", "name": "Back Hall",
             "width_ft": 6, "length_ft": 12, "exterior_walls": [], "windows": [],
             "doors": [{"to": "pr", "width_ft": 2.5}]},
            {"id": "cp", "type": "centre-passage", "name": "Centre Passage",
             "width_ft": 10, "length_ft": 20, "exterior_walls": ["S"],
             "windows": [{"wall": "S", "width_ft": 3, "height_ft": 5, "count": 1}],
             "doors": [{"to": "exterior", "width_ft": 3.5}]},
        ]
        hits = [f for f in plan_check_module.check(minimal_plan(rooms), corpus)["findings"]
                if f.get("room") == "pr" and "entrance hall" in f["statement"].lower()]
        assert len(hits) == 1
        assert "the plan models none" not in hits[0]["statement"], hits[0]["statement"]
        assert hits[0]["layer"] == "adjacency"
        assert "models it as centre passage" in hits[0]["statement"], hits[0]["statement"]

    def test_the_substitution_running_backwards_is_absence_again(self, plan_check_module, corpus):
        """The half of OQ 43 that REMOVES findings. A plan with a plain bathroom does not model a
        primary bathroom, and telling a primary bedroom it fails to reach one it has is worse
        than telling it none is modelled."""
        rooms = [
            {"id": "pb", "type": "primary-bedroom", "name": "Primary Bedroom",
             "width_ft": 14, "length_ft": 16, "exterior_walls": ["N"],
             "windows": [{"wall": "N", "width_ft": 3, "height_ft": 5, "count": 2}],
             "doors": [{"to": "lg", "width_ft": 3}]},
            {"id": "ba", "type": "bathroom", "name": "Hall Bath",
             "width_ft": 6, "length_ft": 9, "exterior_walls": [], "windows": [],
             "doors": [{"to": "lg", "width_ft": 2.5}]},
            {"id": "lg", "type": "landing", "name": "Landing",
             "width_ft": 6, "length_ft": 10, "exterior_walls": [], "windows": [],
             "doors": [{"to": "pb", "width_ft": 3}, {"to": "ba", "width_ft": 2.5}]},
        ]
        hits = [f for f in plan_check_module.check(minimal_plan(rooms), corpus)["findings"]
                if f.get("room") == "pb" and "primary bathroom" in f["statement"].lower()]
        assert hits, "the rule should still fire"
        assert "the plan models none" in hits[0]["statement"], hits[0]["statement"]
        assert hits[0]["layer"] == "completeness"

    def test_substitution_runs_one_way_and_the_table_says_which(self, plan_check_module):
        m = plan_check_module
        assert m.satisfies("primary-bathroom", "bathroom")
        assert not m.satisfies("bathroom", "primary-bathroom")
        assert m.satisfies("walk-in-closet", "closet")
        assert not m.satisfies("closet", "walk-in-closet")
        # and the entrance-hall family is mutual on purpose, because whichever of them a plan
        # calls its entry, the front door opens into it
        assert m.satisfies("centre-passage", "entrance-hall")
        assert m.satisfies("entrance-hall", "centre-passage")

    def test_a_room_cannot_satisfy_its_own_rule_through_its_own_alias_group(self, plan_check_module, corpus):
        """Without this the kitchen's rule to adjoin a scullery was answered by the kitchen
        being a kitchen -- true of the alias group, nonsense as a statement about the plan."""
        rooms = [
            {"id": "k", "type": "kitchen", "name": "Kitchen",
             "width_ft": 12, "length_ft": 14, "exterior_walls": ["N"],
             "windows": [{"wall": "N", "width_ft": 3, "height_ft": 4, "count": 1}],
             "doors": [{"to": "exterior", "width_ft": 3}]},
        ]
        hits = [f for f in plan_check_module.check(minimal_plan(rooms), corpus)["findings"]
                if f.get("room") == "k" and "scullery" in f["statement"].lower()]
        if hits:
            assert "the plan models none" in hits[0]["statement"], hits[0]["statement"]

    def test_a_genuinely_absent_room_still_says_so(self, plan_check_module, corpus):
        rooms = [
            {"id": "pr", "type": "powder-room", "name": "Powder Room",
             "width_ft": 4, "length_ft": 6, "exterior_walls": [], "windows": [],
             "doors": [{"to": "bh", "width_ft": 2.5}]},
            {"id": "bh", "type": "back-hall", "name": "Back Hall",
             "width_ft": 6, "length_ft": 12, "exterior_walls": ["S"],
             "windows": [{"wall": "S", "width_ft": 3, "height_ft": 5, "count": 1}],
             "doors": [{"to": "pr", "width_ft": 2.5}, {"to": "exterior", "width_ft": 3.5}]},
        ]
        hit = next(f for f in plan_check_module.check(minimal_plan(rooms), corpus)["findings"]
                   if f.get("room") == "pr" and "entrance hall" in f["statement"].lower())
        assert "the plan models none" in hit["statement"]
