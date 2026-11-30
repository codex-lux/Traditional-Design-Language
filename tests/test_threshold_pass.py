"""WP-11.4 — the stoop at the entrance door and the stack at the gable end.

Every guard here was mutation-checked: the fix reverted, the test watched go red. WP-11.1
found three guards that would have passed vacuously and WP-11.2 a fourth; the assumption is
always that there is a fifth.
"""
import json
import os
import re
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))
import modcache  # noqa: E402

TH = modcache.load("threshold", os.path.join(ROOT, "build", "threshold.py"))
GEOM = modcache.load("geometry", os.path.join(ROOT, "build", "geometry.py"))
ROOF = modcache.load("roof", os.path.join(ROOT, "build", "roof.py"))
PC = modcache.load("plan_check", os.path.join(ROOT, "build", "plan_check.py"))
C = PC.load_corpus()

TIDEWATER = os.path.join(ROOT, "plans", "tidewater-georgian-careful.json")


def _placed(path=TIDEWATER):
    """The heuristic engine, deliberately: CP-SAT under a time budget is not deterministic
    under load and every figure pinned here would drift by a few tenths (CLAUDE.md, WP-9.6).

    AND THE RECORD IS READ AS ONE ELEMENT (WP-13.5). That package moved the service programme
    into the dependency this record declares; the threshold pass's subject is the stoop, the
    doorcase and the stacks on their flues, and on the search engine a 45 ft main block draws
    the two west fires 4.95 ft inboard of its own west face, so neither has a flue and the west
    stack is not drawn. The refusal is correct and is asserted on the SHIPPED record in
    `tests/test_hearths_on_flue.py`; a file that measures where a stack STANDS needs a house
    that draws one."""
    # WP-19.1 (30 Nov 2026): the record is read as shipped, container and all. The strip
    # described above stopped doing what it was for. With the porch outside the block and the
    # passage laid front to rear, the stripped reading draws one stack (the drawing room's, on
    # the west face) and refuses the dining room's and the library's fires. The shipped record
    # draws a stack at each gable: the dining room's fire on the west face and the library's
    # on the east (the drawing room held the west face before the slab beside the passage was
    # filled, and an earlier form of this comment said so). The shipped record is the house
    # "that draws one" this file needs, and `tests/test_hearths_on_flue.py` retires its own
    # strip for the same reason.
    plan = json.load(open(path, encoding="utf-8"))
    return GEOM.solve(plan, engine="heuristic")


# `_proved()` IS GONE, AND ITS REMOVAL IS THE POINT (WP-11.17). WP-11.16 introduced it because
# tagging this record's service programme into a west dependency cost the SEARCH its entrance
# while costing the PROVER nothing -- the porch landed at y = 31.51 on the rear wall under the
# hill-climb and at y = 0.0 on the S front under CP -- so the four tests below whose subject is
# the ENTRANCE SEQUENCE ran on the engine that draws rather than being re-pointed at the broken
# sequence. WP-11.17 states the entrance front as an anchor and both engines hold it, measured
# 250 of 250 candidates on this record, so the four run on the deterministic engine again and
# the helper has no callers. Its own docstring asked for exactly this. What the search still
# gets wrong is pinned below, re-pointed rather than deleted.


class TestTheStoop(unittest.TestCase):
    def test_the_entrance_door_gets_a_flight_and_the_other_three_doors_get_a_reason(self):
        pl = _placed()
        th = pl["threshold"]
        self.assertEqual(len(th["steps"]), 1, "one door on the entrance face, one flight")
        st = th["steps"][0]
        self.assertEqual(st["wall"], "S")
        self.assertEqual(st["room"], "porch")
        named = [u["what"] for u in th["unplaced"] if u["rule"] == "th-only-the-entrance-door"]
        # 3 -> 2 AT WP-11.17, AND THE MISSING ONE IS NOT A REFUSAL THAT STOPPED BEING MADE. The
        # count is of exterior doors the PLACEMENT seated and this rule then declined to give a
        # stoop; under the search the centre passage's own exterior door is not seated at all
        # (`test_appendages.py` reports it undrawable), so it never reaches this rule. The two
        # that do are the kitchen's -- on the S ENTRANCE face, a service door, which is the case
        # the next test drives by hand -- and the back hall's on the N.
        # 2 -> 3 AT WP-11.18, AND THE ONE THAT RETURNED IS THE PASSAGE'S. That package places
        # the butler's pantry against the hyphen's own band instead of leaving it at the east
        # end, so the west slab is laid differently and the centre passage's own exterior door
        # is SEATED again -- it reaches this rule and is correctly refused a stoop on the E wall.
        # The three are the kitchen's on S, the passage's on E and the back hall's on N.
        # 3 -> 2 AT THE 17 SEP MERGE, AND THE THREE WAS MEASURED ON A DIFFERENT HOUSE. Main's
        # `_placed()` reads the SHIPPED record; this branch's strips the container first, with
        # the reason in its own docstring, and the merge kept the stripping. So main's 3 is a
        # count over the tagged house and this fixture builds the one-rectangle one. Measured on
        # `git archive` checkouts, the STRIPPED record reads 2 on main and 2 here -- the same two
        # doors, the kitchen's on S and the back hall's on N -- against 3 on this branch's
        # parent, all three of them on N, which is a differently-placed house again. The rule
        # under test is unmoved: every seated exterior door that is not the entrance is refused
        # a stoop and SAYS SO. The doors are named rather than counted for that reason.
        # WP-19.1 (30 Nov 2026): three, on the shipped record this fixture reads now. The
        # passage runs from the front wall to the rear, so its own outside door is seated on
        # the N wall on the house's centre line and is refused a stoop by name. The back hall's
        # on N and the kitchen's on the wing's own S face are the other two. The entrance door
        # is the passage's door onto the porch, and its flight is recorded against the porch.
        self.assertEqual(st["from_room"], "passage")
        self.assertEqual(
            sorted(named),
            ["steps at the N door of backhall", "steps at the N door of passage",
             "steps at the S door of kitchen"],
            "the seated exterior doors besides the entrance have moved; each must still be "
            "refused a stoop BY NAME, and a bare count cannot say which door changed")
        for u in th["unplaced"]:
            self.assertTrue(u.get("reason"), "a refusal that does not say why is a silence")
            self.assertTrue(u.get("rule"), "a refusal must name the rule refusing it")

    def test_a_service_door_on_the_entrance_front_is_named_and_not_given_a_stoop(self):
        """The engine decides whether this fires, which is why it is worth a test rather than
        a comment. On the search engine the Tidewater plan puts one exterior door on the S
        front; CP-SAT puts the KITCHEN's there too, legal by the record and a service door on
        the entrance front all the same. A door carries no `rank` on any record in this
        corpus, so the room's own `function_class` is the discriminator."""
        pl = _placed()
        C_ = C
        # DRIVEN, AND SINCE WP-11.17 THE SHIPPED PLACEMENT ALSO REACHES IT. The search now seats
        # the kitchen's own exterior door on the S ENTRANCE face unaided, so the branch is live
        # on the corpus; the hand-moved door is KEPT because a test whose subject exists only
        # while one placement happens to produce it goes quiet the next time the placer moves.
        # WP-19.1 (30 Nov 2026): the door driven is the butler's pantry's. This fixture reads
        # the shipped record now (see `_placed`), where the kitchen is in the west dependency
        # and its S wall is the wing's own face, 7 ft behind the front. A door there is not on
        # the entrance front (`tests/test_second_occurrences.py` holds that). The service room
        # that does stand on the main block's S front is the butler's pantry, so it is given an
        # outside door on that wall by hand. The kitchen's own S door is left where the placer
        # seated it and is the control: it must not be named as on the entrance face.
        kit_s = pan = 0
        for lv in pl["levels"][:1]:
            for r in lv["rooms"]:
                if r["id"] == "kitchen":
                    kit_s += sum(1 for d in r["doors"]
                                 if d.get("to") == "exterior" and d.get("wall") == "S")
                if r["id"] == "butlers":
                    g = r["geometry"]
                    self.assertEqual(g["y_ft"], 0.0, "the premise: the pantry stands on the S front")
                    self.assertEqual(C_["rooms"][r["type"]]["function_class"], "service")
                    r.setdefault("doors", []).append(
                        {"to": "exterior", "width_ft": 3.0, "wall": "S",
                         "position_ft": g["x_ft"] + g["width_ft"] / 2.0})
                    pan += 1
        self.assertEqual((kit_s, pan), (1, 1),
                         "the premise: the kitchen's own door is on the wing's S face, and the "
                         "pantry was given one on the front")
        out = TH.entrance_pass(pl, C_, {})
        named = [u for u in out["unplaced"] if "ENTRANCE face" in u["reason"]]
        self.assertEqual(len(named), 1)
        self.assertIn("butlers", named[0]["what"])
        self.assertEqual([st["room"] for st in out["steps"]], ["porch"],
                         "the porch keeps its stoop and the kitchen does not get one")

    def test_STATING_THE_BAND_KEEPS_BOTH_ANCHORS_AND_COSTS_FOUR_DRAWS_IN_TWO_FIFTY(self):
        """RE-POINTED A SECOND TIME AT WP-11.18, WHICH IS AGAIN WHAT THE OLD MESSAGE ASKED FOR.

        WP-11.16 pinned that tagging this record cost the SEARCH its entrance. WP-11.17 stated
        the front and the test was re-pointed at what the search got wrong next -- the OTHER
        anchor, the butler's pantry, pre-empted because the loop took the first anchor that laid.
        Its message said that if the pantry were ever reachable again, one of the three reverted
        approaches had been made to work and this should be re-pointed rather than deleted.
        WP-11.18 did that, and this is that.

        WHAT MADE IT WORK IS THE BAND. `hyphen_anchors` had the neighbouring element's whole
        rectangle in hand when it chose the face and returned the FACE ALONE, so the anchor knew
        the pantry belonged on the west wall and not that it belonged OPPOSITE THE HYPHEN. Over
        the three positions `_partial_flank` drew on that 37.24 ft face for a 12 ft run the
        overlaps with the hyphen's 9.62-27.62 band are 2.38, 12.00 and 2.38 ft against the
        3.50 ft `openings.required_wall_ft` asks -- ONE POSITION IN THREE could ever place the
        door. `anchor_span` carries the band, `_band_off` derives the position from it, and the
        entrance anchor is CHAINED into a rest-rectangle instead of pre-empting the hyphen one.

        WHAT THE SEARCH GETS WRONG NEXT IS THE HOSTED ANCHOR'S FALL-BACK. A host rectangle holds
        two or three rooms rather than the element's seven, so the cuts a partial lay needs are
        not always there; where they are not, the host is sliced ordinarily and the entrance can
        leave the front. Measured over 250 single-candidate draws on this record:
        **246 of 250**, against WP-11.17's 250 of 250. Two ways of closing those four were built
        and reverted -- making the chain atomic restores the census and LOSES THE DOOR (fatal
        7 -> 9, unplaced doors 20 -> 32), and falling back to the full-face strip restores it and
        the winner then takes a 45 x 4.95 = 222.8 sf veranda (serious 57 -> 65). Both numbers are
        in `geometry._partial_flank`'s docstring and in the WP-11.18 report.
        """
        pl = _placed()
        st = pl["threshold"]["steps"][0]
        self.assertEqual(st["room"], "porch",
                         "the search has stopped holding the entrance front; WP-11.17 states it")
        # WP-19.1 (30 Nov 2026): the porch is not a room in the block any more. It is appended
        # outside the entrance wall, on `plan.appendages`, and the room it doors into is the one
        # held on the front. So "the search holds the entrance front" is read as both halves:
        # the porch hangs on the S face with its inner edge on the wall, and the passage behind
        # it stands on that wall.
        porch = next(r for lv in pl["levels"] for r in lv["rooms"] if r["id"] == "porch")
        self.assertNotIn("geometry", porch, "the placer gave the porch a rectangle in the block")
        (ap,) = [a for a in pl["appendages"]["placed"] if a["room"] == "porch"]
        self.assertEqual((ap["kind"], ap["wall"], ap["serves"]), ("porch", "S", ["passage"]))
        self.assertAlmostEqual(ap["rect"]["y_ft"] + ap["rect"]["depth_ft"], 0.0, places=6)
        behind = next(r for lv in pl["levels"] for r in lv["rooms"] if r["id"] == "passage")
        self.assertLessEqual(behind["geometry"]["y_ft"], 0.6)

        # THE FIX, pinned as the thing it is: the pantry is reachable, because it stands on the
        # main block's west face inside the hyphen's own band and both its doors place.
        unreach = [f for f in PC.check(pl)["findings"]
                   if f.get("kind") == "unreachable" and f.get("room") == "butlers"]
        self.assertEqual(
            len(unreach), 0,
            "the butler's pantry is unreachable again. WP-11.18 puts it on the main block's west "
            "face opposite the hyphen by STATING the band, so this is the band being lost -- "
            "check `geometry.anchor_span` and `_band_off` -- and not a cost to be re-pinned.")
        # WP-19.1 (30 Nov 2026): the porch is drawn smaller than its declared 6 x 12 now, by a
        # stated rule and not by the placer squeezing it. `tidewater-georgian`'s one canonical
        # porch type is `stoop-only`, so `ap-the-kit-sizes-a-stoop` draws the platform at the
        # kit's stoop figures, 10.2 x 4.0 ft. What is held is that the smaller size is said:
        # the rectangle is exactly the two figures the record carries, each names that rule,
        # and each keeps the declared figure it replaced beside it.
        g, figs = ap["rect"], ap["figures"]
        self.assertEqual((g["width_ft"], g["depth_ft"]),
                         (figs["run_ft"]["value"], figs["depth_ft"]["value"]))
        self.assertEqual((g["width_ft"], g["depth_ft"]), (10.2, 4.0))
        for k, declared in (("run_ft", 12), ("depth_ft", 6)):
            self.assertEqual(figs[k]["rule"], "ap-the-kit-sizes-a-stoop")
            self.assertEqual(figs[k]["declared"], declared,
                             "the porch is drawn off its declared size and the record does not "
                             "keep the declared figure beside the drawn one")

        # AND THE COST, AS A CENSUS AND NOT AS THIS WINNER -- a winner can be right by the luck
        # of one draw, which is the whole reason WP-11.17 measured a census at all. 2 s.
        hits = 0
        for seed in range(250):
            GEOM._SOLVE_CACHE.clear()
            r = GEOM.solve(json.load(open(TIDEWATER, encoding="utf-8")),
                           engine="heuristic", candidates=1, seed=seed)
            # WP-19.1 (30 Nov 2026): a draw counts where the porch is appended on the S face
            # and the passage behind it stands on the S wall, which is what the porch's own
            # y <= 0.6 said while the porch was a room in the block.
            py = next(rm["geometry"] for lv in r["levels"] if (lv.get("index") or 0) == 0
                      for rm in lv["rooms"] if rm["id"] == "passage")["y_ft"]
            on_s = [a for a in r["appendages"]["placed"]
                    if a["room"] == "porch" and a["wall"] == "S"]
            hits += int(py <= 0.6 and len(on_s) == 1)
        # WP-19.1 (30 Nov 2026): 250 of 250, from 246, and the floor is raised as the message
        # asked. Re-derived per draw. The change that did it is the entrance anchor: the passage
        # declares the front and the rear, so it is laid first as a strip across the whole
        # depth of the block, and the hyphen's anchor is hosted in the slab beside it. The
        # entrance is no longer the hosted anchor, so it has no fall-back to an ordinary
        # slicing. The "four draws in two fifty" of this test's name is the cost WP-11.18
        # measured; it is nought on this tree.
        self.assertEqual(
            hits, 250,
            f"porch-on-the-entrance-front is {hits} of 250 against WP-19.1's measured 250. A "
            "FALL is a regression in the entrance anchor -- re-derive per draw and say which "
            "change did it.")

    def test_the_flight_is_outside_the_block_and_never_inside_a_room(self):
        pl = _placed()
        t_ft = pl["footprint"]["wall"]["exterior_in"] / 12.0
        f = pl["threshold"]["steps"][0]["flight"]
        # 0.01 ft of tolerance because the record's coordinates are rounded to three
        # decimals, which is 0.012 in -- and a tolerance stated as a number beats a test that
        # passes on a coincidence of rounding.
        self.assertLess(f["y_ft"] + f["depth_ft"], -t_ft + 0.01,
                        "the flight must lie beyond the entrance wall's OUTSIDE face; the block "
                        "edge is the wall's inside face (WP-11.1)")
        for lv in pl["levels"]:
            for r in lv["rooms"]:
                g = r.get("geometry")
                if not g:
                    continue
                self.assertFalse(f["x_ft"] < g["x_ft"] + g["width_ft"]
                                 and g["x_ft"] < f["x_ft"] + f["width_ft"]
                                 and f["y_ft"] < g["y_ft"] + g["depth_ft"]
                                 and g["y_ft"] < f["y_ft"] + f["depth_ft"],
                                 f"the flight overlaps room {r['id']}")

    def test_an_entry_porch_is_the_platform_and_no_second_one_is_drawn(self):
        """The record's own reading: an entry-porch room IS the raised platform, already
        placed and dimensioned. Drawing a second one in front of it puts two thresholds on
        one house."""
        pl = _placed()
        st = pl["threshold"]["steps"][0]
        self.assertTrue(st["platform_is_the_room"])
        self.assertNotIn("platform", st)

    def test_the_flight_is_centred_on_the_door_and_clamped_to_the_room_behind_it(self):
        pl = _placed()
        st = pl["threshold"]["steps"][0]
        f = st["flight"]
        # WP-19.1 (30 Nov 2026): the room the flight is clamped to is the appended porch. The
        # flight descends from the porch's outer edge within the porch's own run, and the
        # porch's rectangle is on `plan.appendages`, not on the room. The door it is centred on
        # is the passage's door onto the porch.
        self.assertEqual((st["room"], st["from_room"]), ("porch", "passage"))
        (ap,) = [a for a in pl["appendages"]["placed"] if a["room"] == "porch"]
        g = ap["rect"]
        self.assertAlmostEqual(f["y_ft"] + f["depth_ft"], g["y_ft"], places=3,
                               msg="the flight does not start at the porch's outer edge")
        door = next(d for lv in pl["levels"] for r in lv["rooms"] if r["id"] == "passage"
                    for d in r["doors"] if d.get("outward"))
        self.assertEqual(st["door_position_ft"], door["position_ft"])
        self.assertGreaterEqual(f["x_ft"], g["x_ft"] - 1e-6)
        self.assertLessEqual(f["x_ft"] + f["width_ft"], g["x_ft"] + g["width_ft"] + 1e-6)
        self.assertAlmostEqual(f["x_ft"] + f["width_ft"] / 2.0, st["door_position_ft"], places=1)

    def test_the_nosings_are_the_treads_less_one_and_lie_inside_the_flight(self):
        """treads - 1, because the flight rectangle's own two edges ARE the top and bottom
        nosings. The first draft drew `treads` of them and put a second line on the bottom
        edge; nothing but looking at the sheet would have found it."""
        pl = _placed()
        st = pl["threshold"]["steps"][0]
        f = st["flight"]
        treads = max(st["riser_count"] - 1, 1)
        self.assertEqual(len(st["nosings"]), max(treads - 1, 0))
        for n in st["nosings"]:
            x1, y1, x2, y2 = n["line"]
            self.assertGreater(y1, f["y_ft"] + 1e-9)
            self.assertLess(y1, f["y_ft"] + f["depth_ft"] - 1e-9)
            self.assertAlmostEqual(y1, y2)

    def test_a_figure_the_record_gives_keeps_the_record_s_own_kind(self):
        """THE SAFE-LOOKING ERROR IS TO CALL EVERY FIGURE EDITORIAL, and it is still an error.
        `federal-style` resolves `riser_count_from_grade` as a DERIVED 4 from
        `storey-graduation`; `tidewater-georgian` states a band and this pass reduces it, which
        is a judgment and says so. Both must be legible from the record."""
        tw = TH.resolved_slots("tidewater-georgian")
        fed = TH.resolved_slots("federal-style")
        a = TH._figure(tw, "riser_count_from_grade", "th-riser-count", band="low")
        self.assertEqual((a["value"], a["kind"], a["reduced_from_a_band"]), (3, "editorial", "low"))
        b = TH._figure(fed, "riser_count_from_grade", "th-riser-count", band="low")
        self.assertEqual((b["value"], b["kind"]), (4, "derived"))
        self.assertNotIn("reduced_from_a_band", b)
        c = TH._figure(tw, "platform_width_in", "th-platform-width")
        self.assertEqual((c["value"], c["kind"]), (122.4, "derived"))

    def test_the_stoop_depth_is_the_one_value_all_three_statements_admit(self):
        """48 in: the low end of `stoop_depth_ft` [4, 6] ft, the midpoint of
        `platform_depth_in` [36, 60] in, and `stoop_min_depth_in` exactly. Not a midpoint of
        anything, and the arithmetic is the intersection rather than an average."""
        slots = TH.resolved_slots("tidewater-georgian")
        d = TH._stoop_depth_ft(slots)
        self.assertEqual(d["value"], 4.0)
        self.assertEqual(len(d["stated"]), 3)

    def test_an_empty_intersection_is_unjudged_and_never_averaged(self):
        """The mutation this guard exists for: make the three statements disagree and the
        pass must refuse, not split the difference."""
        slots = json.loads(json.dumps(TH.resolved_slots("tidewater-georgian")))
        slots["porch_depth"]["parameters"]["stoop_min_depth_in"]["value"] = 999
        d = TH._stoop_depth_ft(slots)
        self.assertIsNone(d["value"])
        self.assertIn("do not intersect", d["reason"])

    def test_the_pass_never_writes_a_dimension(self):
        """docs/model.md's direction of authority: a room's size comes from its programme and
        its band. This pass arranges into the house it is given."""
        before = _placed()
        sizes = {r["id"]: (r.get("width_ft"), r.get("length_ft"), json.dumps(r.get("geometry")))
                 for lv in before["levels"] for r in lv["rooms"]}
        after = _placed()
        for lv in after["levels"]:
            for r in lv["rooms"]:
                self.assertEqual(sizes[r["id"]],
                                 (r.get("width_ft"), r.get("length_ft"), json.dumps(r.get("geometry"))))


class TestTheStacks(unittest.TestCase):
    def test_two_stacks_at_the_gable_ends_on_the_face_the_record_names(self):
        pl = _placed()
        h = pl["hearths"]
        self.assertEqual(h["side"], "exterior",
                         "tidewater-georgian's own hearth_position makes `exterior-end` "
                         "canonical -- and its `chimney` slot makes BOTH a paired-interior and "
                         "an exterior gable-end stack canonical, so the roof-expression slot "
                         "cannot decide this and the plan slot does")
        # WP-19.1 (30 Nov 2026): read on the shipped record (see `_placed`). The slab beside
        # the through passage is filled now, so the dining room stands on the W and N walls
        # and the drawing room and the library are east of the passage. The west stack serves
        # the dining room's fire and the east the library's. The drawing room's fire is stated
        # on its W wall, which is the passage's side, 28.5 ft inboard: it is refused and takes
        # no stack. An earlier comment here had the drawing room on the west stack and the
        # dining room refused 7.0 ft inboard, which was the placement before the slab fill.
        self.assertEqual([s["wall"] for s in h["stacks"]], ["W", "E"])
        self.assertEqual([s["serves"] for s in h["stacks"]], [["dining"], ["library"]])
        self.assertEqual([u["room"] for u in h["unplaced"]], ["drawing"])
        W = pl["footprint"]["width_ft"]
        t = pl["footprint"]["wall"]["exterior_in"] / 12.0
        s = 22.0 / 12.0
        self.assertAlmostEqual(h["stacks"][0]["x_ft"], -t - s, places=3)
        self.assertAlmostEqual(h["stacks"][1]["x_ft"], W + t, places=3)
        for sk in h["stacks"]:
            self.assertAlmostEqual(sk["width_ft"], s, places=3)
            self.assertAlmostEqual(sk["depth_ft"], s, places=3)
            self.assertEqual(sk["stack_plan_in"], 22.0)

    def test_the_stack_is_centred_on_the_mid_depth_of_its_end_wall(self):
        """RE-CUT AT THE MERGE OF THE TWO PHASE 11s (8 Sep 2026). `places=3` asserted the
        centring to a thousandth of a foot, and BOTH terms of the sum are written to exactly
        three decimals by `threshold.py`'s own record writer -- so the assertion demanded more
        precision than the record can carry, and held only while the arithmetic happened to
        land. Main's WP-11.2 made this house 38.17 ft deep: the stack is written y 18.168,
        depth 1.833, summing to 19.0845 against a mid-depth of 19.085, out by half a
        thousandth and by nothing else. The tolerance is DERIVED -- one rounding step on each
        of the two written terms -- rather than loosened to whatever passes.

        RE-CUT AGAIN AT WP-13.2, AND THE SUBJECT NARROWED. The centre line is the rule for a
        plan that STATES NO HEARTH; the shipped record states three, and its squares now stand
        on the stated flues (`tests/test_hearths_on_flue.py` holds those figures). So the
        centre-line pin is driven on the record with its hearths stripped, and the shipped
        record is asserted OFF the centre line, so that a regression to the rectangle rule
        cannot pass by the fixture happening to be centred."""
        base = json.load(open(TIDEWATER, encoding="utf-8"))
        for lv in base["levels"]:
            for r in lv["rooms"]:
                r.pop("hearth", None)
        GEOM._SOLVE_CACHE.clear()
        pl = GEOM.solve(base, engine="heuristic")
        self.assertEqual(pl["hearths"]["placed_from"], "centre-line")
        D = pl["footprint"]["depth_ft"]
        tol = 2 * 0.0005 + 1e-9      # y_ft and depth_ft are each round(v, 3)
        self.assertEqual(len(pl["hearths"]["stacks"]), 2)
        for sk in pl["hearths"]["stacks"]:
            self.assertAlmostEqual(sk["y_ft"] + sk["depth_ft"] / 2.0, D / 2.0, delta=tol)
        shipped = _placed()
        self.assertEqual(shipped["hearths"]["placed_from"], "stated-hearths")
        for sk in shipped["hearths"]["stacks"]:
            self.assertGreater(abs(sk["y_ft"] + sk["depth_ft"] / 2.0 - D / 2.0), 4.0,
                               "the shipped record's square is back on the centre line")

    def test_the_size_is_read_and_never_defaulted(self):
        """A stack drawn at an invented size is an invented measurement. Take the figure away
        and the pass must refuse."""
        plan = json.load(open(TIDEWATER, encoding="utf-8"))
        plan["style"] = "tidewater-georgian"
        pl = _placed()
        cache = TH._RESOLVED
        saved = json.loads(json.dumps(cache["tidewater-georgian"]))
        try:
            del cache["tidewater-georgian"]["chimney"]["parameters"]["stack_plan_in"]
            out = TH.hearth_pass(pl, C, {})
            self.assertEqual(out["stacks"], [])
            # RE-CUT AT THE 17 SEP MERGE: this read `out["unplaced"][0]` and the refusal it
            # looks for is at index 1 now, behind a hearth refused for having no exterior flue
            # on the merged placement. The refusal was never missing -- its POSITION moved, and
            # a test that reads position where it means identity reports the wrong thing when
            # a neighbour appears. Same class as reading `list[0]` for a rank, which CLAUDE.md
            # records; the whole list is searched now and the premise is asserted first.
            self.assertTrue(out["unplaced"], "nothing was refused at all, so the pass did not "
                                             "run or the fixture no longer removes the figure")
            self.assertTrue(
                any("stack_plan_in" in (u.get("reason") or "") for u in out["unplaced"]),
                f"no refusal names the figure that was taken away: "
                f"{[str(u.get('reason'))[:80] for u in out['unplaced']]}")
        finally:
            cache["tidewater-georgian"] = saved

    def test_the_judgment_travels_from_the_kit_onto_the_stack(self):
        """WP-12.9. `brick-course`'s chimney rule is flagged `judgment: true` -- 22 in on the
        default coursing is between sizes and a mason will build 18 or 27 -- and the baked
        snapshot of it in the kit carried NO flag, so this pass read a settled measurement out
        of a deferred decision and the plan sheet published it as one. The elevation plate has
        disclosed it since WP-5.11 and the scene refuses a solid over it (WP-12.6); the plan
        was the third surface and the only one that said nothing.

        THE BASIS IS ASSERTED AND NOT ONLY THE BOOLEAN. A judgment with no basis named is what
        this corpus forbids one step further than a figure with no source."""
        pl = _placed()
        stacks = pl["hearths"]["stacks"]
        self.assertTrue(stacks, "the fixture draws no stack, so this guard is about nothing")
        for sk in stacks:
            self.assertIs(sk["stack_plan_judgment"], True,
                          "the kit flags this figure a judgment and the stack does not carry it")
            self.assertTrue((sk.get("stack_plan_basis") or "").strip(),
                            "the flag arrived with no basis, which is a bare `judgment`")

    def test_a_figure_the_corpus_HAS_settled_carries_no_judgment(self):
        """The other half, without which the flag above could be unconditional -- and this
        corpus has shipped a refusal filed about nothing before (WP-12.6's dormers)."""
        pl = _placed()
        cache = TH._RESOLVED
        saved = json.loads(json.dumps(cache["tidewater-georgian"]))
        try:
            par = cache["tidewater-georgian"]["chimney"]["parameters"]["stack_plan_in"]
            par.pop("judgment", None)
            out = TH.hearth_pass(_placed(), C, {})
            self.assertTrue(out["stacks"], "no stack placed, so nothing was tested")
            for sk in out["stacks"]:
                self.assertIs(sk["stack_plan_judgment"], False)
                self.assertIsNone(sk["stack_plan_basis"],
                                  "a basis with no judgment to explain is prose nobody asked for")
        finally:
            cache["tidewater-georgian"] = saved

    def test_the_side_comes_from_the_node_s_own_kit_and_never_the_cascade(self):
        """`colonial-revival` is the case: its `hearth_position` is bound `open`, so the
        cascade hands it `central-open-hearth` from `english-gothic`, seven steps up and
        date-gated 1180-1450. The massing's own field is the fallback and it names no side,
        so nothing is drawn and the reason says which words failed to decide it."""
        pl = _placed(os.path.join(ROOT, "plans", "spec-builder-colonial.json"))
        h = pl["hearths"]
        self.assertEqual(h["stacks"], [])
        self.assertIsNone(h["side"])
        self.assertIn("massing", h["source"])
        self.assertIn("gable-end-paired", h["unplaced"][0]["reason"])

    def test_which_rooms_take_a_hearth_is_not_read(self):
        """PLAN-OF-ACTION.md's own words for this package: raise it, do not read it."""
        pl = _placed()
        self.assertIsNone(pl["hearths"]["hearth_rooms"])
        self.assertIn("oq/which-rooms-take-the-hearth", pl["hearths"]["hearth_rooms_note"])

    def test_two_canonical_sides_are_a_contradiction_and_not_a_choice(self):
        side, why = TH.stack_side(["exterior-end", "interior-paired-flanking-ridge"])
        self.assertIsNone(side)
        self.assertIn("BOTH", why)

    def test_the_massing_vocabulary_is_read_from_its_own_table(self):
        """The two vocabularies are not the same vocabulary, and reading a massing value
        through the kit table would answer UNJUDGED for a token that is really in the
        massing's own list."""
        self.assertIn("gable-end-paired", TH.MASSING_HEARTH)
        self.assertNotIn("gable-end or corner", TH.SIDE_OF)
        ok, _why = TH.at_gable_end(["gable-end or corner"], from_massing=True)
        self.assertIsNone(ok, "a disjunction names two positions and chooses neither")
        ok, _why = TH.at_gable_end(["gable-end-paired"], from_massing=True)
        self.assertTrue(ok)


class TestTheColumnThatCannotBeDrawn(unittest.TestCase):
    def test_a_portico_bays_on_a_stoop_only_node_is_not_read(self):
        """The precondition is the first clause of the slot's own rule -- 'WHERE A PORTICO
        OCCURS it is one bay wide'. Read without it, this puts a portico on a shipped
        reference plan whose kit calls one atypical there."""
        pl = _placed()
        r = next(u for u in pl["threshold"]["unplaced"]
                 if u["rule"] == "th-a-portico-only-where-one-is-canonical")
        self.assertIn("stoop-only", r["reason"])
        self.assertIn("portico_bays", r["reason"])

    def test_no_node_in_the_corpus_has_all_three_facts_a_drawn_column_needs(self):
        """A canonical portico, a bay count, and a diameter in inches. 23, 8 and 1 nodes
        respectively; the intersection is empty. Re-derived here rather than quoted, so the
        refusal stops being true the moment the corpus moves."""
        rk = modcache.load("resolve_kit", os.path.join(ROOT, "build", "resolve_kit.py"))
        g = rk.load_graph()
        portico = bays = dia = both = 0
        for nid in sorted(C["kits"]):
            try:
                slots, _ = rk.resolve_slots(g, rk.chain_for(g, nid), rk.scope_for(g, nid))
            except SystemExit:
                continue
            pt = slots.get("porch_type") or {}
            can = [v["id"] for v in (pt.get("variants") or []) if v.get("status") == "canonical"]
            is_p = any("portico" in v for v in can)
            b = ((pt.get("parameters") or {}).get("portico_bays") or {}).get("value")
            d = (((slots.get("porch_support") or {}).get("parameters") or {}).get("base_diameter_in")
                 or ((slots.get("column") or {}).get("parameters") or {}).get("base_diameter_in"))
            portico += bool(is_p)
            bays += b is not None
            dia += bool(d)
            both += bool(is_p and b is not None and d)
        self.assertEqual((portico, bays, dia, both), (23, 8, 1, 0),
                         "the three-fact measurement threshold/grammar.json's refusal rules "
                         "quote in their own notes")


class TestTheMoveOutOfRoof(unittest.TestCase):
    def test_roof_still_answers_the_same_for_every_plan_and_every_style(self):
        """`roof_form_for`, the ridge axis and the two gable-end points moved into
        build/threshold.py so the placement layer could read them without a second spelling.
        This is the pin that says the move changed nothing: both shipped plans, all fourteen
        reference plans, and the Tidewater block swept over all 164 styles.

        IT HASHES THE ROOF'S OWN ANSWER AND NOT `build_roof`'s WHOLE RETURN, and the reason is
        worth carrying: that return embeds `section`, which embeds the PLACED plan, so a hash
        of it is a hash of the placement too. The first version pinned the raw return, went
        green across the move, and then went red on a later commit in this same package that
        added two keys to the placed record and touched no roof code at all -- a pin that
        reads "the roof changed" when the roof did not is worse than no pin, because the next
        reader believes it."""
        import glob
        keep = ("main", "chimneys", "checks", "outline", "elevation_profiles", "footprint",
                "style", "plan_id")

        def prune(r):
            return {k: r[k] for k in keep if k in r} if isinstance(r, dict) else r

        out = {}
        for pf in sorted(glob.glob(os.path.join(ROOT, "plans", "*.json"))) + \
                sorted(glob.glob(os.path.join(ROOT, "plans", "reference", "*.json"))):
            key = os.path.relpath(pf, ROOT).replace(os.sep, "/")
            p = json.load(open(pf, encoding="utf-8"))
            try:
                out[key] = prune(ROOF.build_roof(p))
            except Exception as e:  # noqa: BLE001 -- the sweep records the failure, not raises
                out[key] = "ERR " + repr(e)
        base = json.load(open(TIDEWATER, encoding="utf-8"))
        for sid in sorted(C["styles"]):
            p = json.loads(json.dumps(base))
            p["style"] = sid
            try:
                out["sweep:" + sid] = prune(ROOF.build_roof(p))
            except Exception as e:  # noqa: BLE001
                out["sweep:" + sid] = "ERR " + repr(e)
        import hashlib
        blob = json.dumps(out, sort_keys=True, default=str)
        self.assertEqual(len(out), 180)
        self.assertEqual(hashlib.sha256(blob.encode()).hexdigest(),
                         # RE-DERIVED AT THE MERGE OF THE TWO PHASE 11s (8 Sep 2026). The
                         # pin includes `footprint`, deliberately (WP-11.4 pruned this hash
                         # precisely so it reads the roof and not the placement, and the
                         # footprint IS a roof input -- a ridge spans it). Main's WP-11.2
                         # reads the massing's own bay count, which takes the Tidewater from
                         # 60.0 x 40.08 to 63 x 38.17 and the spec Colonial from 40.0 x 38.44
                         # to 50.0 x 30.75, so 178 of the 180 sweep entries move with the
                         # base plan they are built on. `build/roof.py` is byte-identical
                         # across this merge.
                         # RE-DERIVED AT WP-11.16 AGAINST A PRISTINE CHECKOUT, WHICH IS WHAT
                         # THE ASSERTION MESSAGE BELOW DEMANDS. `plans/tidewater-georgian-
                         # careful.json` was tagged -- 617 sf of service programme into a west
                         # dependency -- and the same sweep was run on a `git worktree` of
                         # `7cc02f8^` and diffed PER ENTRY rather than compared as one number.
                         #
                         # 165 of 180 entries moved, AND THAT IS THE EXPECTED SHAPE rather than
                         # an alarming one: 1 is the tagged plan itself and 164 are the style
                         # sweep, every one of which is built on that plan as its base. The 15
                         # that did NOT move are `spec-builder-colonial` and all fourteen
                         # reference plans -- the entries with a base of their own.
                         #
                         # AND `build/roof.py` AND `build/threshold.py` ARE BYTE-IDENTICAL
                         # across this whole package (`git diff 7cc02f8^ -- build/roof.py
                         # build/threshold.py` is empty). So the roof did not change and its
                         # INPUT did, which is the one thing this pin exists to tell apart and
                         # the reason WP-11.4 pruned it to `footprint` and five siblings.
                         # RE-DERIVED AT WP-14.6, PER ENTRY, ON A HARNESS FIRST PROVED TO
                         # REPRODUCE `4a06aa83...` TO THE CHARACTER ON A `git worktree` OF
                         # `6144ce0`. `build_roof` read the fires off the record it was handed;
                         # every caller hands it the declared record beside a section built on
                         # the placement, so a declared record's stacks fell back to the gable's
                         # centre line under a note saying the plan "carries no placement". It
                         # reads the section's placement now. 49 of 180 entries moved and ALL 49
                         # IN `chimneys` ALONE -- main, checks, outline, profiles and footprint
                         # are byte-identical in every entry: the Tidewater plan and 48 sweep
                         # styles built on it, each now over the plan's two stated flues at
                         # y = 32.22 ft (12.3 ft off the centre line) with the placed-hearths
                         # note. 2 carry the placement's seated square (`plan_rect_ft`); the
                         # other 47 carry none, because for 43 of them no canonical hearth
                         # position says which face of the end wall the stack stands on and the
                         # placement refuses to seat one -- which the elevation now says. The
                         # 131 unmoved are the fourteen reference plans, the spec Colonial and
                         # 116 sweep styles, none of which places a stack at all.
                         # RE-DERIVED AT WP-16.9 (1 Oct 2026), PER ENTRY, ON THE SAME HARNESS PROVED
                         # TO REPRODUCE `22fa18ed...` TO THE CHARACTER ON A WORKTREE OF `54f7e33`.
                         # This time the roof's own code moved (B1, B9), and the pin says what it
                         # did. 14 of 180 entries moved, and they are the fourteen reference plans,
                         # which declare no roof form; the two shipped plans and all 164 sweep
                         # entries (built on the Tidewater record, which declares side-gable) are
                         # byte-identical. 11 move in `main.form_note` alone: the note reads the
                         # style's kit now and no longer names a massing 'None'. good-03 moves its
                         # ridge (B9: entered on the west, so a side-gable ridge runs on y). good-05
                         # is hipped by italian-renaissance-revival's own kit (B1), and good-01
                         # takes shingle-style's gambrel, with its checks, at roof.py's family-wide
                         # default slopes, the difference of which is unjudged now (16.9n).
                         # RE-DERIVED AT WP-16.8 (2 Oct 2026), PER ENTRY, ON A HARNESS PROVED TO
                         # REPRODUCE `9a33eb41...` TO THE CHARACTER ON A WORKTREE OF `e604955`. One
                         # entry of 180 moved, good-03, in `main` and `elevation_profiles` alone
                         # (auditor C, C1): B9 turned its side-gable ridge to run on y and the ridge
                         # was still raised over min(W, D), the 34.57 ft depth, so its gable ends
                         # sloped at 2.42:12 under a 5:12 label. It rises over the span across the
                         # ridge now (`threshold.ridge_span`, 71.33 ft): ridge 21.48 -> 29.14 ft.
                         # RE-DERIVED 3 OCT 2026 (the audit of WP-16.8's own diff), PER ENTRY, ON A
                         # HARNESS PROVED TO REPRODUCE `c2415c8c...` TO THE CHARACTER ON A WORKTREE OF
                         # `6873f91`. One entry of 180 moved, good-01, in `elevation_profiles` alone
                         # (auditor A, F6): a gambrel's two shapes had been swapped since WP-3.3, its
                         # gable end drawn as a single-pitch triangle and its long face as a trapezoid
                         # to the break. The gable end is the two-slope outline through the break now,
                         # and the long face the band from the eave to the ridge. The hip ridge read
                         # along the longer dimension (B12, F5) moves no entry: no hip in the sweep is
                         # deeper than it is wide.
                         # RE-DERIVED AT PHASE 17 (29 Oct 2026), PER ENTRY, ON A HARNESS PROVED TO
                         # REPRODUCE `a5972be8...` TO THE CHARACTER ON A WORKTREE OF `6fcc665`. 49 of
                         # 180 entries moved, ALL 49 IN `chimneys` ALONE -- main, checks, outline,
                         # profiles and footprint byte-identical in every entry: the Tidewater plan
                         # and the 48 sweep styles built on it that place a stack. `build/roof.py` and
                         # `build/threshold.py` are untouched by the tranche; the INPUT moved. The
                         # gridded service wing (ruling 4, WP-17.4) re-places that record so the
                         # drawing room reaches the west gable again, its fire is drawn, and the west
                         # stack stands at the mean of its two fires' axes, y = 32.22 -> 20.10 ft;
                         # the east stack moves 32.22 -> 32.41 with the library's fire.
                         # WP-19.1 (30 Nov 2026): re-derived per entry, on a harness that first
                         # reproduced `2037068f...` to the character on a worktree of `32de6a2`.
                         # 175 of 180 entries moved. Of the sixteen plans, the eleven that moved
                         # are exactly the eleven with an `entry-porch` room; bad-03, bad-06,
                         # good-03, good-05 and good-07 have none and are byte-identical. All 164
                         # sweep entries moved, because each is built on the Tidewater record,
                         # which has a porch. `build/roof.py` is untouched by the package; the
                         # input moved. The porch takes no rectangle in the block, so its area
                         # leaves the footprint: the Tidewater block is 45 x 36.02 ft clear where
                         # it was 45 x 37.24, and the spec Colonial 50 x 30.27 where it was
                         # 50 x 30.75. Every moved entry moves in `footprint`, `main`, `outline`
                         # and `elevation_profiles`, which all follow the depth; `checks` moves in
                         # none. `chimneys` moves in 49: the Tidewater plan and the 48 sweep
                         # styles that place a stack, whose flues follow the re-placed rooms.
                         # WP-19.1 (30 Nov 2026), second derivation, on the same harness, which
                         # again reproduced `2037068f...` on the worktree of `32de6a2`. The slab
                         # beside the through passage was filled after the first derivation, and
                         # the Tidewater rooms moved again: the dining room holds the W wall and
                         # the library the N end of the E wall. Against the first derivation
                         # (`54892eb8...`) 49 of 180 entries move, all 49 in `chimneys` alone:
                         # the Tidewater plan and the 48 sweep styles that place a stack. The
                         # figures against the control in the paragraph above are unchanged:
                         # 175 of 180, the five plans with no porch byte-identical.
                         "d1fabd6abee4fb7bfe0d0b5e9876c696e036ea5b65ff30e415c2e733dfee7893",
                         "build/roof.py's own answer changed. Measured on a `git archive HEAD` "
                         "checkout of the pristine tree and again here; if a later package "
                         "means to move it, re-measure against a pristine checkout the same "
                         "way and say what moved and why.")
        # WP-11.6 EARNED THIS PRUNING, AND IT IS WORTH THE FOUR LINES TO SAY SO. That package
        # moved the placement of the Tidewater plan -- two authored `stacks_over` claims change
        # what `geometry.bias()` generates, and the upper floor comes out differently. Measured
        # both ways across it: the PRUNED hash above is UNCHANGED at 0d94e0cd..., and the RAW
        # `build_roof` return goes 4335d9e1... -> d8107962... So the pin said "the roof did not
        # change" about a commit that changed the placement, which is exactly the question it
        # was rewritten to answer and the reason it must not be un-pruned.

    def test_the_default_roof_form_is_spelled_once(self):
        src = open(os.path.join(ROOT, "build", "roof.py"), encoding="utf-8").read()
        self.assertNotIn('DEFAULT_ROOF_FORM = "', src,
                         "a second copy of a default is how two files come to disagree about "
                         "the same building")
        self.assertEqual(TH.DEFAULT_ROOF_FORM, "side-gable")


class TestTheModuleGraph(unittest.TestCase):
    def test_threshold_is_not_a_leaf_and_the_sibling_it_loads_cannot_reach_geometry(self):
        """build/threshold.py loads `resolve_kit`, which build/storeys.py, assemblies.py and
        furniture.py are all forbidden to do -- `structure.py` loads `geometry.py`, which
        calls `openings.py`, so a sibling import there closes a cycle. This walks the import
        graph rather than trusting the docstring that says it is safe."""
        seen, stack = set(), ["resolve_kit"]
        # BOTH ways a build/ module reaches a sibling: modcache.load by path, and a plain
        # `import x` after build/ is put on sys.path -- resolve_kit reaches proportion_engine
        # by the second, and the first version of this walk saw only the first and reported an
        # import graph of two modules. The vacuity assertion at the foot is what caught it.
        pat = re.compile(r'(?:modcache|_mc|mc)\.load\(\s*"([a-z_]+)"'
                         r'|^import ([a-z_]+)(?: as \w+)?$'
                         r'|^from ([a-z_]+) import', re.M)
        while stack:
            name = stack.pop()
            if name in seen:
                continue
            seen.add(name)
            path = os.path.join(ROOT, "build", name + ".py")
            if not os.path.exists(path):
                continue
            src = open(path, encoding="utf-8").read()
            for groups in pat.findall(src):
                stack.extend(g for g in groups if g)
        self.assertNotIn("geometry", seen,
                         "resolve_kit's transitive loads now reach geometry, so loading it "
                         "from the placement path closes an import cycle")
        self.assertNotIn("openings", seen)
        self.assertNotIn("structure", seen)
        self.assertIn("proportion_engine", seen,
                      "the walk found nothing, which would make the assertions above vacuous")


class TestTheDrawing(unittest.TestCase):
    def test_both_renderers_are_told_about_the_stoop_and_the_stack(self):
        core = open(os.path.join(ROOT, "mcp_server", "core.py"), encoding="utf-8").read()
        # THE WHOLE FUNCTION, to the next definition -- not a 3,000-character window, which
        # WP-14.4 overran by adding the walls to the same return: the lines this guards were
        # still there and the window stopped short of them (WP-14.6)
        i = core.index("def placement_summary")
        body = core[i:]
        body = body[:body.index("\ndef ", 1)]
        self.assertIn('"threshold": out.get("threshold")', body,
                      "omitted here, the browser sheet draws neither while the Python sheet "
                      "draws both -- the defect WP-11.3 found in this same return")
        self.assertIn('"hearths": out.get("hearths")', body)
        jsx = open(os.path.join(ROOT, "workbench", "app", "src", "sheet", "Sheet.jsx"),
                   encoding="utf-8").read()
        self.assertIn("placement?.hearths?.stacks", jsx)
        self.assertIn("placement?.threshold?.steps", jsx)

    def test_the_plate_is_wide_enough_to_hold_what_stands_outside_the_house(self):
        """The stoop and an exterior stack are at a negative coordinate or past `width_ft`.
        A plate sized to the rooms cuts them off with no error anywhere."""
        rp = modcache.load("render_plan", os.path.join(ROOT, "build", "render_plan.py"))
        pl = _placed()
        rects = rp.threshold_rects(pl)
        self.assertGreaterEqual(len(rects), 3, "one flight and two stacks at least")
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "s.svg")
            rp.render(pl, out, register="presentation")
            svg = open(out, encoding="utf-8").read()
        m = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)"', svg)
        self.assertIsNotNone(m)
        self.assertEqual(svg.count("data-stack"), 4, "two stacks on each of two plates")
        # READS THE RECORD RATHER THAN A LITERAL (WP-11.16). This asserted
        # `data-threshold="porch"`, and the subject of this test is that the PLATE IS WIDE
        # ENOUGH -- not which room the flight belongs to. The search gives the flight to
        # `passage` on the tagged record (see
        # `test_THE_SEARCH_LOSES_THE_ENTRANCE_AND_THAT_IS_A_MEASURED_COST`), so a hardcoded
        # "porch" made a test about canvas width fail for a reason that is not its own -- and
        # hardcoding "passage" instead would have asserted the broken sequence here too.
        # The room comes from the record the plate was drawn from, so this survives the next
        # placement move in either direction.
        room = pl["threshold"]["steps"][0]["room"]
        self.assertEqual(svg.count(f'data-threshold="{room}"'), 1,
                         "the flight, on the ground plate only -- the stoop is at grade -- and "
                         "`data-threshold` names the ROOM in both renderers, so one selector "
                         "finds it in either")
        self.assertEqual(svg.count('data-part="flight"'), 1)
        # AND THE PLATFORM IS DERIVED FROM THE RULE, NOT PINNED AT ZERO (WP-11.16). The old
        # literal 0 encoded "the entry porch IS the platform", which is true only when the
        # flight lands in an entry-porch room. On the search's placement of the tagged record
        # the flight lands in the PASSAGE, which is not a raised platform, so the layer
        # correctly draws one -- and a pinned 0 made correct behaviour look like a regression.
        # `platform_is_the_room` is the record's own statement of which case this is.
        st0 = pl["threshold"]["steps"][0]
        self.assertEqual(svg.count('data-part="platform"'),
                         0 if st0.get("platform_is_the_room") else 1,
                         "an entry-porch room IS the platform and no second one may be drawn; "
                         "any other room needs one drawn in front of it")

    def test_the_plate_grows_to_hold_what_stands_outside_the_house(self):
        """A DIFFERENTIAL, because the obvious form of this guard CANNOT FAIL. The first
        version asserted every `.st` rect lies inside the viewBox — and it passed with the
        widening deleted, because the sheet's own margin is deeper than the 3 ft a stack
        projects, so a stack drawn off the plate is still comfortably inside the SHEET. What
        actually breaks is that the drawing runs into its own border. So: render the plan,
        then render it again with the stoop and the stacks stripped off the record, and the
        canvas must be WIDER with them than without."""
        rp = modcache.load("render_plan", os.path.join(ROOT, "build", "render_plan.py"))
        import tempfile

        def canvas(pl):
            with tempfile.TemporaryDirectory() as d:
                out = os.path.join(d, "s.svg")
                rp.render(pl, out, register="working")
                svg = open(out, encoding="utf-8").read()
            m = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)"', svg)
            return tuple(float(g) for g in m.groups())

        with_it = _placed()
        without = _placed()
        without["threshold"] = {"steps": [], "supports": [], "unplaced": [], "figures": {}}
        without["hearths"] = {"stacks": [], "unplaced": [], "source": None, "side": None,
                              "hearth_rooms": None, "hearth_rooms_note": ""}
        a, b = canvas(with_it), canvas(without)
        self.assertGreater(a[2], b[2], "the west and east stacks stand outside the block and "
                                       "the plate must be wider for them")
        self.assertGreater(a[3], b[3], "the flight stands outside the entrance wall and the "
                                       "plate must be taller for it")


class TestThePlacedRecordValidates(unittest.TestCase):
    def test_every_shipped_plan_validates_against_its_own_schema_once_placed(self):
        """TWO OF THE FOURTEEN REFERENCE PLANS DID NOT, and had not since OQ 55: geometry.py
        writes {"heated": false, ...} into `geometry.void` and the schema forbade it. Nothing
        noticed, because nothing validates a PLACED plan except the API's own gate and a
        reference plan never goes through it."""
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema absent -- COULD NOT EVALUATE, never a pass")
        import glob
        sch = json.load(open(os.path.join(ROOT, "schema", "plan.schema.json"), encoding="utf-8"))
        v = jsonschema.Draft202012Validator(sch)
        bad = []
        for pf in sorted(glob.glob(os.path.join(ROOT, "plans", "*.json"))) + \
                sorted(glob.glob(os.path.join(ROOT, "plans", "reference", "*.json"))):
            pl = GEOM.solve(json.load(open(pf, encoding="utf-8")), engine="heuristic")
            errs = [e.message for e in v.iter_errors(pl)]
            if errs:
                bad.append((os.path.basename(pf), errs[:2]))
        self.assertEqual(bad, [], "a placed plan invalid against the contract it was placed from")


if __name__ == "__main__":
    unittest.main()
