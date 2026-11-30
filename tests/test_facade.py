"""WP-11.7 — the facade as a RESULT (`oq/the-facade-is-a-result-not-an-input`, ruled 4 Sep 2026).

The bay rhythm follows the plan's organising move; it is derived from `footprint.bays` and
compared against what the front carries, and the difference is REPORTED. Nothing here composes a
facade, and that is the ruling's own trap written down: *"a derived facade is a facade the
generator can be WRONG about with confidence ... the window that gets invented to complete a
rhythm is this ruling's version of the invented measurement OQ 52 swept out of the elevation."*

So the tests come in two halves. The first holds what the layer DERIVES; the second holds what it
must never do — invent a bay, overwrite a declared count, or pass where it cannot judge.
"""
import copy
import glob
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))

import modcache  # noqa: E402

GEO = modcache.load("geometry", os.path.join(ROOT, "build", "geometry.py"))
FA = modcache.load("facade", os.path.join(ROOT, "build", "facade.py"))
PC = modcache.load("plan_check", os.path.join(ROOT, "build", "plan_check.py"))
AX = modcache.load("axis", os.path.join(ROOT, "build", "axis.py"))


def _placed(name="tidewater-georgian-careful"):
    GEO._SOLVE_CACHE.clear()
    p = json.load(open(os.path.join(ROOT, "plans", f"{name}.json")))
    return GEO.solve(p, engine="heuristic")


@pytest.fixture(scope="module")
def tidewater():
    return _placed()


class TestTheRhythmIsDerivedFromThePlansOwnBays:
    def test_every_bay_is_traceable_to_footprint_bays(self, tidewater):
        """The ruling's own condition: *"every bay it states must be traceable to a bay the plan
        states."* The count is the plan's, not a pack formula's — which is the whole inversion.
        `elevation._face_bays` derives an odd count from `facade-classical.json`'s
        `window_grouping_rule` against the face's outside width and never reads this number."""
        r = FA.rhythm(tidewater)
        assert r["verdict"] == "derived", r
        assert len(r["bays_out"]) == tidewater["footprint"]["bays"] == r["bays"]
        assert r["centre_bay"] == r["bays"] // 2
        assert [b["bay"] for b in r["bays_out"]] == list(range(r["bays"]))

    def test_the_door_is_in_the_middle_bay_and_only_there(self, tidewater):
        r = FA.rhythm(tidewater)
        kinds = [b["kind"] for b in r["bays_out"]]
        assert kinds.count("door") == 1, kinds
        assert kinds[r["centre_bay"]] == "door"

    def test_the_bay_centres_span_the_blocks_own_width(self, tidewater):
        r = FA.rhythm(tidewater)
        W = tidewater["footprint"]["width_ft"]
        assert abs(r["realised_bay_width_ft"] * r["bays"] - W) < 0.01
        assert 0 < r["bays_out"][0]["centre_ft"] < r["bays_out"][-1]["centre_ft"] < W


class TestItRefusesRatherThanComposingSomethingPlausible:
    """Five stated grounds, each naming what a reader would have to author. A refusal whose one
    message serves several causes has stopped being a refusal (WP-11.4)."""

    def test_a_plan_that_names_no_parti(self):
        p = _placed()
        p.pop("parti", None)
        r = FA.rhythm(p)
        assert r["verdict"] == "could-not-evaluate"
        assert "names no parti" in r["why"], r["why"]

    def test_a_diagram_that_is_not_a_centre_door_one_IS_NAMED(self, monkeypatch):
        """The ruling is stated for `center-hall` and says the generalisation is NOT made. The
        refusal must name the parti it declined — "side-hall is not center-hall" is a useful
        sentence and "not applicable" is not."""
        p = _placed()
        monkeypatch.setattr(FA, "circulation_parti", lambda plan, C=None: ("side-hall", None))
        r = FA.rhythm(p)
        assert r["verdict"] == "could-not-evaluate"
        assert "side-hall" in r["why"] and "center-hall" in r["why"], r["why"]
        assert "that parti's own to state" in r["why"], r["why"]

    def test_an_even_bay_count_is_a_refusal_and_not_a_pass(self):
        p = _placed()
        p["footprint"]["bays"] = 6
        r = FA.rhythm(p)
        assert r["verdict"] == "could-not-evaluate"
        assert "even count" in r["why"] and "no middle bay" in r["why"], r["why"]

    def test_no_bay_count_and_no_module_give_DIFFERENT_reasons(self):
        p = _placed()
        p["footprint"].pop("bays", None)
        assert "bay count" in FA.rhythm(p)["why"]
        q = _placed()
        q["footprint"].pop("bay_module_ft", None)
        assert "bay module" in FA.rhythm(q)["why"]

    def test_FIFTEEN_OF_SIXTEEN_PLAN_RECORDS_NAME_NO_PARTI(self):
        """The disclosure, measured rather than asserted, and the sibling of WP-11.4's
        `oq/fourteen-of-sixteen-plans-name-no-massing`. The layer is SILENT on 94% of this
        corpus, and silence has to be countable or it reads as agreement."""
        derived, refused = [], []
        for f in sorted(glob.glob(os.path.join(ROOT, "plans", "**", "*.json"), recursive=True)):
            plan = json.load(open(f))
            if "levels" not in plan:
                continue
            GEO._SOLVE_CACHE.clear()
            out = GEO.solve(plan, engine="heuristic")
            (derived if FA.rhythm(out)["verdict"] == "derived" else refused).append(
                os.path.basename(f))
        assert len(derived) == 1 and derived == ["tidewater-georgian-careful.json"], derived
        assert len(refused) == 15, refused


class TestItReportsAndNeverWrites:
    def test_check_does_not_touch_a_single_declared_window_count(self, tidewater):
        """WP-6.2's rule stands: *"the DECLARED count is still never overwritten ... where the two
        disagree the record says so, which is a finding and not a silent correction."* Six rooms
        on this plan disagree with the rhythm; not one of their records may move."""
        before = copy.deepcopy(tidewater)
        PC.check(tidewater)
        for lv_b, lv_a in zip(before["levels"], tidewater["levels"]):
            for rb, ra in zip(lv_b["rooms"], lv_a["rooms"]):
                assert [w.get("count") for w in (rb.get("windows") or [])] == \
                       [w.get("count") for w in (ra.get("windows") or [])], rb["id"]

    def test_the_disagreements_are_REAL_on_this_plan(self, tidewater):
        """The control for the test above: if nothing disagreed it would pass vacuously.

        RE-CUT AT THE MERGE OF THE TWO PHASE 11s (8 Sep 2026). This named `chamber2` and
        `primary` and pinned `chamber2`'s bays as `[4, 5]` -- WHICH ROOM LANDS ON WHICH BAY IS
        THE PLACER'S TO CHANGE, and main's WP-11.2 changed it: this house is 63 ft on 7 bays of
        9 now, and the upper front is `primary` (agrees), `dressing` (2 bays, 0 declared),
        `cl2` (1 bay, 0 declared) and `chamber3` (agrees). The property the control asserts is
        that BOTH STATES REALLY OCCUR on this plan -- at least one room with front-wall bays
        declaring no window, and at least one that agrees -- which is what makes the test above
        non-vacuous. Pinning the room ids asserted a placement instead.

        AND THE SILENT STATE RAN OUT AT WP-11.17, SO IT IS DRIVEN. Stating the entrance front
        re-places this house and its upper front is now `upperpassage` (2 bays, 1 declared),
        `primary` (2 bays, 2) and `chamber3` (1 bay, 2) -- every one of them declares glass, so
        there is no room on this placement with front-wall bays and nothing declared. That is
        the corpus improving and the control losing its specimen at the same time, which is the
        shape this file already records one test below. Waiting for the corpus to produce it
        again is what makes a control go quiet, so the state is stated: one judged room's
        declared window count is zeroed by hand, and the OTHER rooms are asserted untouched so
        the drive cannot be mistaken for the reading collapsing."""
        import copy
        d = FA.room_front_bays(tidewater, 1)
        assert d["verdict"] == "read"
        judged = [x for x in d["rooms"] if not x["spans_no_bay"]]
        assert judged, "no upper room spans a bay at all; the control cannot run"
        # ...a room that agrees, so the reading is not simply convicting everything
        assert [x for x in judged if x["agrees"] is True], (
            f"every judged room disagrees, which reads as a broken instrument: {judged}")

        # AND AT THE 17 SEP MERGE THE DRIVE STOPPED BEING THE ONLY SOURCE OF SILENCE, which
        # broke the assertion and not the reading. The merged placement's upper front is
        # `primary` (2 bays, 2 declared), `primarybath` (1 bay, **0** declared) and `chamber3`
        # (2 bays, 2) -- so one room is ALREADY silent before anything is driven, and an
        # assertion that the silent set is exactly `[victim]` convicts the fixture for the
        # corpus having produced the state on its own. What the drive is for is that the state
        # occurs AT ALL and occurs BECAUSE the declared count is zero; that is the DIFFERENCE
        # between the two readings, not the whole set. The victim is also chosen from the rooms
        # that DECLARE something, because zeroing a room that already declares nothing drives
        # no state at all and the old selector -- alphabetically first with bays -- would have
        # picked exactly such a room the day one appeared.
        candidates = sorted(x["room"] for x in judged if x["bays"] and x["declares"])
        assert candidates, (
            "no upper room both spans a bay and declares a window, so zeroing one drives "
            "nothing -- the control has lost its specimen and must be re-cut, not skipped")
        # WP-19.1, round two (30 Nov 2026): the victim is the first candidate that leaves
        # another judged room agreeing. The slab fill re-placed this house and its upper front is
        # `upperpassage` (2 bays, 1 declared), `primary` (2 bays, 2, the only room that agrees)
        # and `primarybath` (1 bay, 0). `candidates[0]` is `primary` there, and zeroing the one
        # agreeing room leaves the last assertion below nothing to read. On the control the
        # first candidate was `chamber3` with `primary` agreeing beside it, and this rule picks
        # `chamber3` there too. The last assertion is unchanged.
        keeps_an_agreement = [c for c in candidates
                              if any(x["agrees"] is True and x["room"] != c for x in judged)]
        assert keeps_an_agreement, (
            f"every room that could be zeroed is the only room that agrees, so the drive would "
            f"remove the control it is read against: {judged}")
        victim = keeps_an_agreement[0]
        silent_before = {x["room"] for x in d["rooms"] if x["bays"] and x["declares"] == 0}
        q = copy.deepcopy(tidewater)
        for lv in q["levels"]:
            for r in lv["rooms"]:
                if r["id"] == victim:
                    r["windows"] = []
        d2 = FA.room_front_bays(q, 1)
        silent = [x for x in d2["rooms"] if x["bays"] and x["declares"] == 0]
        assert {x["room"] for x in silent} - silent_before == {victim}, (
            f"zeroing {victim}'s declared glass did not produce the silent state the test "
            f"above reads: {[(x['room'], x['bays'], x['declares']) for x in d2['rooms']]} "
            f"(already silent before the drive: {sorted(silent_before)})")
        assert all(x["agrees"] is False for x in silent), silent
        assert [x for x in d2["rooms"] if x["room"] != victim and x["agrees"] is True], (
            f"the untouched rooms stopped agreeing too, so this is the reading moving rather "
            f"than one room's record: {d2['rooms']}")

    def test_a_room_spanning_NO_bay_is_its_own_state_and_not_an_agreement(self, tidewater):
        """`wants 0, declares 0, agrees` would be a trivial pass hiding a room whose front wall
        the rhythm cannot account for. `agrees` is None there and `spans_no_bay` says why.

        DRIVEN SINCE WP-11.16, BECAUSE THE SPECIMEN RAN OUT. This read the shipped placement and
        picked whichever front rooms happened to span no bay. That record's main block is 45 ft
        with five bays now (617 sf of service programme left it for a west dependency), and all
        four of its remaining ground-front rooms span at least one -- so `none_` came back empty
        and the loop below had nothing to run.

        AND WP-11.17 SHOWED THAT NAMING THE DRIVEN ROOM IS THE SAME MISTAKE ONE STEP LATER. It
        named `butlers`, and stating the entrance front takes that room OFF the front entirely
        (it is drawn at x 28.5, y 27.0, the rear), so moving it changed nothing and `none_` was
        empty again. The room to drive is chosen FROM THE READING -- whichever ground-front room
        currently spans the fewest bays -- so the test states its case on whatever the placer
        produces rather than on a room that happens to be where it was.

        DELETING THE `assert none_` WAS THE AVAILABLE REPAIR AND IS THE WRONG ONE: the loop is
        `for x in none_`, so an empty list makes every assertion in this test vacuously true and
        it would stay green on a corpus with no example at all. A state that exists only when
        the corpus happens to produce it is not tested by waiting for the corpus. One room's
        front wall is moved clear of the facade instead, which is the exact condition the state
        is FOR, and the untouched rooms are asserted alongside so the move cannot be mistaken
        for the rhythm collapsing."""
        import copy
        d0 = FA.room_front_bays(tidewater, 0)
        assert not [x for x in d0["rooms"] if x["spans_no_bay"]], (
            "a ground-front room already spans no bay, so the drive below is not the only way "
            f"into this state and the assertion after it is not about the drive: {d0['rooms']}")
        victim = sorted((len(x["bays"]), x["room"]) for x in d0["rooms"] if x["bays"])[0][1]
        q = copy.deepcopy(tidewater)
        for lv in q["levels"]:
            for r in lv["rooms"]:
                if r["id"] == victim and r.get("geometry"):
                    r["geometry"]["x_ft"] = -20.0
                    r["geometry"]["width_ft"] = 4.0
        d = FA.room_front_bays(q, 0)
        none_ = [x for x in d["rooms"] if x["spans_no_bay"]]
        assert [x["room"] for x in none_] == [victim], [x["room"] for x in d["rooms"]]
        # the control: the other front rooms are untouched and still span their bays, so
        # this is one room moved off the facade and not the rhythm failing to derive
        assert all(x["bays"] for x in d["rooms"] if x["room"] != victim), d["rooms"]
        for x in none_:
            assert x["agrees"] is None and x["bays"] == [], x
        assert all(x["room"] not in {y["room"] for y in d["disagreements"]} or x["agrees"] is False
                   for x in none_)


    def test_an_empty_bay_is_reported_and_never_filled(self, tidewater):
        c = FA.compare(tidewater, 0)
        empty = [f for f in c["findings"] if f["kind"] == "front-bay-with-no-opening"]
        assert empty, c
        for f in empty:
            assert "NOT a" in f["statement"] and "instruction to add a window" in f["statement"]

    def test_the_door_finding_is_emitted_ONCE_across_the_whole_critic(self, tidewater):
        """It was emitted twice for one commit — WP-11.3's axis layer owns this question and the
        first draft of `facade.compare` added a second, in ZERO-based numbering against the
        existing one-based, so a sheet would have given one door two bay numbers. It was invisible
        in the totals because the inverted facade-share test removed a `serious` at the same time
        and 63 stayed 63."""
        # AND AT THE 17 SEP MERGE THE TIDEWATER DOOR MOVED INTO THE CENTRE BAY, so this plan
        # emits NOTHING and a bare `== 1` convicted the fixture for the house getting better.
        # Measured: `axis.door_bay` reads `in-the-centre-bay`, bay 2 of 5, on the Tidewater
        # plan (main's WP-11.17 lays the entrance room against the front) and
        # `off-the-centre-bay`, bay 4 of 5, on the spec Colonial. The finding is tied to that
        # VERDICT now rather than to a plan, so it cannot go quiet in either direction: a
        # centred door that still emits, or an off-centre door that stops emitting, both fail.
        # The `ONCE` in this test's name is the point and is asserted for every plan.
        for pid in ("tidewater-georgian-careful", "spec-builder-colonial"):
            placed = _placed(pid) if pid != "tidewater-georgian-careful" else tidewater
            c = PC.check(placed)
            door = [f for f in c["findings"]
                    if "centre bay" in (f.get("statement") or "")
                    or "centre-bay" in (f.get("kind") or "")]
            assert len(door) <= 1, (
                pid, [(f.get("kind"), f["statement"][:60]) for f in door],
                "two findings for one door, which is the defect this test was written for")
            verdict = (AX.door_bay(placed) or {}).get("verdict")
            if verdict == "off-the-centre-bay":
                assert len(door) == 1, (
                    pid, verdict, "the reader says the door is off the centre bay and the "
                    "critic emits nothing -- the finding has gone blind")
                assert door[0]["kind"] == "drawn-door-off-the-centre-bay", door[0]
            elif verdict == "in-the-centre-bay":
                assert not door, (
                    pid, verdict, "the reader says the door IS in the centre bay and the critic "
                    "convicts it anyway")


class TestTheDataTheRulingCommittedTo:
    def test_the_facade_share_rule_is_a_REPORT_and_no_longer_a_HARD_TEST(self):
        """The ruling's first commitment and *"the one place the ruling makes a currently-
        executable rule less executable, and it is deliberate"*. Sizing the passage FROM the
        facade is backwards; the passage takes a bay and its share follows."""
        g = json.load(open(os.path.join(ROOT, "groupings", "centre-passage-core.json")))
        rule = [r for r in g["internal_rules"]
                if (r.get("measures") or {}).get("quantity") == "passage_width_to_facade_width"]
        assert len(rule) == 1, rule
        r = rule[0]
        assert "test" not in r, "the share is reported, not required"
        assert r["severity"] != "hard", r["severity"]
        assert r["measures"]["advisory_band"] == [0.18, 0.27]
        assert "CONSEQUENCE" in r["statement"] and "reported rather than required" in r["statement"]
        # and the 8 ft floor is a DIFFERENT rule and stays executable
        floor = [x for x in g["internal_rules"]
                 if (x.get("test") or "").startswith("passage_width_ft between")]
        assert floor and floor[0]["severity"] == "hard", floor

    def test_the_fault_no_longer_tells_the_reader_to_size_from_the_facade(self):
        f = json.load(open(os.path.join(ROOT, "faults",
                                        "passage-that-is-a-corridor.json")))
        cp = f["correct_practice"]
        assert not cp.startswith("Size the passage from the facade")
        assert cp.startswith("Take the passage's width from the BAY")
        assert "runs the dependency backwards" in cp
        # the observation itself is kept -- the ruling calls it real
        assert "fifth to a quarter" in cp

    def test_the_share_is_reported_with_its_band_as_an_advisory(self, tidewater):
        """WP-11.16 MOVED THIS PLAN INTO THE BAND, AND THAT COSTS THE TEST ITS SUBJECT unless
        the out-of-band half is driven. The share was 0.1359 on a 63 ft facade; the main block
        is 45 ft now (617 sf of service programme left it for a west dependency) and the same
        9.12 ft passage reads 0.2027, which is inside [0.18, 0.27].

        So the shipped record proves the band is READ and the verdict is `reported`; it can no
        longer prove the thing this test exists for -- that a plan OUTSIDE the band is reported
        and not convicted, which is the whole of the 5 Sep ruling that took `facade_share`'s
        hard test away. Flipping the assertion to `is True` would have left a green test that
        had quietly stopped asking the question."""
        import copy
        # AND AT THE 17 SEP MERGE THE SHIPPED RECORD CHANGED SIDES: the passage is drawn
        # 12.62 ft on a 45 ft front, a share of 0.2804, which is just ABOVE [0.18, 0.27]. It was
        # 0.2027 and inside. So the record now supplies the out-of-band specimen and the
        # IN-band state is the one that has to be driven -- the exact inverse of what this
        # docstring describes, and the reason all three states are driven explicitly below
        # rather than one of them being left to whatever the placer happens to produce. What
        # the ruling asserts is the same in every state: `reported`, with the band carried.
        s = FA.facade_share(tidewater)
        assert s["verdict"] == "reported"
        assert s["advisory_band"] == [0.18, 0.27]
        assert "not required" in s["note"]
        assert s["within_advisory"] is (0.18 <= s["share"] <= 0.27), (
            "the verdict and the arithmetic disagree about the same band", s)

        # PHASE 17 (29 Oct 2026): the gridded service wing (ruling 4) re-places this record on the
        # search engine and the passage is drawn ACROSS the house now, 38 x 12 ft, so its short side
        # is its depth and setting `width_ft` alone left the share at 12/45 whatever was asked. The
        # share reads the passage's SHORT side (`facade_share`), so the drive sets that side,
        # whichever axis it lies on, and keeps the long side long.
        def _with_passage(width):
            q = copy.deepcopy(tidewater)
            for lv in q["levels"]:
                for r in lv["rooms"]:
                    if r["id"] == "passage" and r.get("geometry"):
                        g = r["geometry"]
                        long_side = max(g["width_ft"], g["depth_ft"], width + 1.0)
                        if g["width_ft"] <= g["depth_ft"]:
                            g["width_ft"], g["depth_ft"] = width, long_side
                        else:
                            g["depth_ft"], g["width_ft"] = width, long_side
            got = FA.facade_share(q)
            assert got["passage_width_ft"] == width, ("the drive did not reach the share's side", got)
            return got

        # All three states, DRIVEN, so none depends on the placement: below the band, inside it,
        # and above it. A 45 ft front puts [0.18, 0.27] at 8.1 to 12.15 ft of passage.
        below, inside, above = _with_passage(6.0), _with_passage(10.0), _with_passage(14.0)
        assert below["share"] < 0.18 and below["within_advisory"] is False, below
        assert 0.18 <= inside["share"] <= 0.27 and inside["within_advisory"] is True, inside
        assert above["share"] > 0.27 and above["within_advisory"] is False, above
        for out in (below, inside, above):
            assert out["verdict"] == "reported", (
                "a plan outside the advisory band is CONVICTED again; the 5 Sep ruling makes "
                "the facade a result that is reported, and `centre-passage-core`'s hard test "
                "was removed for exactly this", out)
            assert "not required" in out["note"]


class TestTheCriticCarriesIt:
    def test_a_plan_that_cannot_be_judged_says_so_as_INFO_and_never_passes(self):
        out = _placed("spec-builder-colonial")
        c = PC.check(out)
        rows = [f for f in c["findings"] if f.get("kind") == "facade-rhythm-unjudged"]
        assert len(rows) == 1, rows
        assert rows[0]["severity"] == "info"
        assert "Not a pass" in rows[0]["statement"]

    def test_the_findings_land_on_the_DRAWN_layer(self, tidewater):
        """Everything here reads the placement, so it belongs to the only layer permitted to
        (OQ 54) — and `drawn` is already mapped in `compose.SCORE_LAYERS`, which is what WP-11.4
        pushed without doing."""
        c = PC.check(tidewater)
        rows = [f for f in c["findings"] if (f.get("kind") or "").startswith("front-")]
        assert rows
        assert {f.get("layer") for f in rows} == {"drawn"}, {f.get("layer") for f in rows}


EL = modcache.load("elevation", os.path.join(ROOT, "build", "elevation.py"))


class TestTheElevationReadsThePlansBayCount:
    """Item 3 of the ruling — *"the bay rhythm becomes derived"* — at the layer that DRAWS it.

    `_face_bays` took its count from `facade-classical.json`'s `window_grouping_rule` against the
    face's outside width and had never read `footprint.bays`. **The two agree on both shipped
    plans** (7 against 7, 5 against 5), which is why nothing noticed and why this change is
    byte-identical on the corpus: it removes the second rule rather than giving a new answer. It
    is OQ 85's shape exactly — two records built from different rules with nothing comparing them
    — four hundred lines from where OQ 85 itself was fixed."""

    def test_the_front_and_rear_take_the_plans_count_and_say_so(self, tidewater):
        e = EL.build_elevation(tidewater)
        for f in ("S", "N"):
            assert e["faces"][f]["count_from_the_plan"] is True, e["faces"][f]
            assert e["faces"][f]["count"] == tidewater["footprint"]["bays"]
            assert "the PLAN's own footprint.bays" in e["faces"][f]["note"]

    def test_a_GABLE_END_does_not_because_its_span_is_the_depth(self, tidewater):
        """`footprint.bays` counts bays across the WIDTH. Handing it to a face spanning the depth
        would be the OQ 48 error in a new place — one number meaning two quantities."""
        e = EL.build_elevation(tidewater)
        for f in ("E", "W"):
            assert e["faces"][f]["count_from_the_plan"] is False, e["faces"][f]
            assert e["faces"][f]["count"] != tidewater["footprint"]["bays"]

    def test_a_plan_the_facade_layer_REFUSES_keeps_the_pack_formula(self):
        """Fifteen of sixteen records name no parti. The formula stays their reader, and the
        facade layer says the rhythm is unjudged rather than this quietly asserting one."""
        out = _placed("spec-builder-colonial")
        e = EL.build_elevation(out)
        assert all(e["faces"][f]["count_from_the_plan"] is False for f in "SNEW")
        assert FA.rhythm(out)["verdict"] == "could-not-evaluate"

    def test_DRIVEN_the_elevation_FOLLOWS_the_plan_when_the_two_would_disagree(self):
        """**The guard that matters, and the corpus cannot supply it**: the pack formula and the
        plan agree on both shipped plans, so a mutation deleting this join leaves every assertion
        above green. Driving the plan to a bay count the formula would never pick is the only
        way to see the join at all. WP-8.11's rule.

        AND THE CORPUS GOT WEAKER FOR THIS JOIN AT WP-11.16, WHICH IS WORTH SAYING PLAINLY. The
        measurement in the sentence above was "7 and 5 either way" -- the two shipped plans
        agreeing at two DIFFERENT values, which is at least two independent coincidences. That
        package took the Tidewater's main block from 63 ft to 45 (617 sf of service programme
        left it for a west dependency) and its front from seven bays to five, so BOTH shipped
        plans now read 5 and the agreement is at a single value across the whole corpus. Nothing
        holds the two derivations to each other; the driven half below is the only thing that
        does, and it matters more than it did."""
        out = _placed()
        formula_count = EL.build_elevation(out)["faces"]["S"]["count"]
        assert formula_count == out["footprint"]["bays"] == 5
        out["footprint"]["bays"] = 9
        e = EL.build_elevation(out)
        assert e["faces"]["S"]["count"] == 9, (
            "the front did not follow the plan's bay count — the elevation is composing its own")
        assert e["faces"]["S"]["kinds"][4] == "door", e["faces"]["S"]["kinds"]
        assert e["faces"]["E"]["count"] == 3, "the gable end must not follow the width's count"


class TestTheBandIsSpelledONCE:
    """Found by `check_rooms.py` rejecting the schema change, and the code half fell out of
    chasing it: `facade_share` had `[0.18, 0.27]` written into it beside the grouping rule that
    states the same pair — one rule in two places, committed inside the package whose subject is
    one rule in two places."""

    def test_the_reader_takes_the_band_from_the_grouping_record(self, tidewater):
        g = json.load(open(os.path.join(ROOT, "groupings", "centre-passage-core.json")))
        rule = next(r for r in g["internal_rules"]
                    if (r.get("measures") or {}).get("quantity") == "passage_width_to_facade_width")
        assert FA.facade_share(tidewater)["advisory_band"] == rule["measures"]["advisory_band"]

    def test_MOVING_the_record_moves_the_reader(self, tidewater, monkeypatch):
        """The control. Both sides reading a hardcoded `[0.18, 0.27]` would pass the test above
        for the wrong reason, which is this repository's own most-repeated shape of blind guard."""
        # THE PATCHED BAND IS CHOSEN TO STRADDLE THE CURRENT SHARE, AND IT HAD TO BE RE-CHOSEN.
        # It was [0.10, 0.20] against a share of 0.1359: outside the record's own [0.18, 0.27]
        # and inside the patch, so the verdict flipped False -> True. WP-11.16 took the share to
        # 0.2027 -- inside the record's band -- so [0.10, 0.20] no longer separates anything and
        # the differential ran the other way by accident. [0.30, 0.40] excludes 0.2027, so the
        # flip is True -> False and the test still proves what it says: the reader takes the
        # band from the record rather than from a constant of its own.
        # AND AT THE 17 SEP MERGE IT RAN THE OTHER WAY AGAIN, which is the third time and is why
        # the premise is asserted rather than the band chosen once. The share is 0.2804 now (a
        # 12.62 ft passage on a 45 ft front), just ABOVE the record's own [0.18, 0.27] -- so the
        # record REFUSES it and a patch must ADMIT it for the flip to mean anything. [0.25, 0.35]
        # straddles it the right way: False under the record, True under the patch.
        # AND AT PHASE 17 (29 Oct 2026) IT RAN BACK AGAIN, the fourth time: the gridded service wing
        # (ruling 4) re-places this record and the passage's short side is 12.0 ft on a 45 ft
        # front, a share of 0.2667, INSIDE the record's band. So the patch is chosen from the
        # share's side of the record's verdict, as this comment said it would have to be: where
        # the record admits the share the patch refuses it, and where it refuses the patch
        # admits, and the flip is asserted either way.
        base = FA.facade_share(tidewater)
        sh = base["share"]
        patched = [sh + 0.03, sh + 0.13] if base["within_advisory"] else [sh - 0.05, sh + 0.05]
        patched = [round(patched[0], 4), round(patched[1], 4)]
        monkeypatch.setattr(FA, "_advisory_band", lambda *a, **k: list(patched))
        s = FA.facade_share(tidewater)
        assert s["advisory_band"] == patched
        assert s["within_advisory"] is (not base["within_advisory"]), (
            f"the share {sh} reads the same under the record's band and under the patch {patched}: "
            f"the reader is not taking the band from the record", base, s)

    def test_an_unreadable_band_reports_None_and_never_a_default(self, tidewater, monkeypatch):
        monkeypatch.setattr(FA, "_advisory_band", lambda *a, **k: None)
        s = FA.facade_share(tidewater)
        assert s["advisory_band"] is None
        assert s["within_advisory"] is None, "a share judged against a band nobody could read"
        assert s["advisory_band_source"] == "COULD NOT BE READ"

    def test_no_second_transcription_of_the_band_in_the_tree(self):
        """A source-reading guard, in the shape `test_parti_confinement.py` uses for the parti
        join. **The first version of this test was a bad instrument and is worth recording**: it
        flagged any file containing both "0.18" and "0.27" anywhere, which matched three unrelated
        files' own constants and `facade.py`'s own PROSE about the band. A crude meter that
        convicts prose is the shape `check_grouping_rules.py`'s own note warns about, met while
        writing a guard against a different defect.

        The transcription this is actually about has a shape: the band written as a literal pair
        in code. That is what is searched for."""
        import glob
        import re
        pat = re.compile(r"\[\s*0\.18\s*,\s*0\.27\s*\]")
        hits = [os.path.basename(f) for f in sorted(glob.glob(os.path.join(ROOT, "build", "*.py")))
                if pat.search(open(f).read())]
        assert hits == [], hits


class TestEveryDrawnFindingCarriesItsEngine:
    """The general form of a defect WP-11.7 introduced and `test_evaluate_matches_cli` caught.

    WP-9.1 set the engine once in `drawn_layer` and passed it through one wrapper *"so no call
    site can omit it"* — and the facade block's two `info` findings called `F.add` directly and
    omitted it. Every finding of that layer is a finding about a PLACEMENT, and on the workbench
    the drag path places with the search by name while everything else takes the proof: a fatal
    that appears mid-drag and clears on the proof must not read as the house changing.

    The parity test that caught it lives in `workbench/server/tests` and is SKIPPED where fastapi
    is absent, which is a named unjudged state and not a pass. This one reads the source and runs
    everywhere."""

    def test_the_drawn_layer_uses_the_wrapper_and_not_F_add(self):
        src = open(os.path.join(ROOT, "build", "plan_check.py")).read()
        i = src.index("def drawn_layer(")
        body = src[i:src.index("\ndef check(", i)]
        # exactly one `F.add(` -- the wrapper's own definition line
        assert body.count("F.add(") == 1, [
            l.strip() for l in body.splitlines() if "F.add(" in l]
        assert "F.add(severity, layer, statement, engine=engine, **kw)" in body

    def test_and_every_finding_the_layer_emits_carries_an_engine(self, tidewater):
        """The behavioural half: a source guard alone would pass if the wrapper stopped setting
        the key. Measured on the plan that produces the most drawn findings in this corpus."""
        c = PC.check(tidewater)
        drawn = [f for f in c["findings"] if f.get("layer") == "drawn"]
        assert len(drawn) > 20, len(drawn)
        missing = [f.get("kind") for f in drawn if not f.get("engine")]
        assert missing == [], missing

    def test_a_REPORTED_grouping_rule_is_not_silent(self, tidewater):
        """A rule that lost its `test` to become a report must not read like a rule nobody
        executes. `measures.reported_by` exists for that and the first version of WP-11.7 wired
        it nowhere, so `centre-passage-core`'s facade-share rule went silent in the grouping
        layer — no evaluation, no unjudged note, nothing. Caught by `test_arrangement.py`."""
        c = PC.check(tidewater)
        rows = [f for f in c["findings"]
                if f.get("layer") == "grouping" and "REPORTED, not required" in f["statement"]]
        assert len(rows) == 1, [f["statement"][:70] for f in c["findings"]
                                if f.get("layer") == "grouping"]
        assert "build/facade.py::facade_share" in rows[0]["statement"]
        assert "one fifth to one quarter" in rows[0]["statement"]
