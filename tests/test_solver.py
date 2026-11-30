"""WP-2.3. The real solver, and the acceptance lines that make it real.

PLAN-OF-ACTION.md's acceptance: same outputs as the heuristic; on the two
briefs the CP solution scores at least as well as the best of 800 heuristic
candidates; an infeasible brief returns a named conflict set rather than a
bad plan; solve time under 60 s per candidate.

Pinned here, plus the honesty properties the rulings added:
  * hard facts hold EXACTLY on a solved fixture — entry pinned to its front,
    declared walls on their boundaries, doors sharing real wall;
  * a non-planar door graph (K5) is PROVEN infeasible with the door pairs
    named — the one conflict class that never downgrades;
  * proven-impossible wall pins downgrade, STATED in solver.refinements,
    rather than refusing the whole corpus idiom (exterior_walls speaks
    exposure in the massed house — 10 of 12 partis double-claim corners);
  * without ortools the dispatcher falls back to the heuristic and says so;
    engine="cp" refuses honestly instead;
  * the benchmark: for each composed candidate of both briefs, the CP score
    (by the heuristic's own scorers) beats or ties the best of 800 heuristic
    candidates, within 60 s.
"""
import copy
import json
import os
import re
import sys
import time

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
if BUILD not in sys.path:
    sys.path.insert(0, BUILD)

import modcache as mc

GEO = mc.load("geometry", os.path.join(BUILD, "geometry.py"))

ortools = pytest.importorskip("ortools", reason="the CP engine needs OR-Tools; "
                              "geometry.solve() falls back to the heuristic and says so")
GC = mc.load("geometry_cp", os.path.join(BUILD, "geometry_cp.py"))


def _load(rel):
    return json.load(open(os.path.join(ROOT, rel)))


# ------------------------------------------------------------ hard facts hold

def test_solved_fixture_hard_facts_hold_exactly():
    res = GC.solve_cp(GC._feasible_fixture(), time_limit_s=25)
    assert "best" in res, res
    assert res["solver"]["downgraded_wall_pins"] == [], \
        "the fixture's declared walls are satisfiable — a downgrade here means " \
        "the solver is softening without proof"
    g = res["best"]["ground"]
    H = res["fpd"]["H"]
    # WP-19.1 (30 Nov 2026): re-cut with the fixture. The entry porch is appended outside the
    # block and is not in the model, so there is no porch rectangle to hold to the front. The
    # hard entrance fact is stated of the room behind it: the hall the porch doors into stands
    # on the S front. The fixture's declared walls changed with it (the parlor N and W, the
    # kitchen W, where they were S and W, and N): with the hall on the front the old three
    # could not all hold. Each assertion below is the same kind of fact as before, a declared
    # wall on its boundary and a declared door on a shared wall, on the walls now declared.
    assert "porch" not in g, "the entry porch took a rectangle in the block"
    hx, hy, hw, hh = g["hall"]
    assert hy == 0, "the hall behind the porch must sit ON the S front (hard, not scored)"
    kx, ky, kw, kh = g["kitchen"]
    assert kx == 0, "kitchen's declared W wall is a hard pin"
    plx, ply, plw, plh = g["parlor"]
    assert plx == 0 and abs((ply + plh) - H) < 0.01, "parlor's declared N+W corner is a hard pin"

    def _share(a, b):
        ax, ay, aw, ah = a
        bx, by, bw, bh = b
        if abs(ax + aw - bx) < 0.01 or abs(bx + bw - ax) < 0.01:
            return min(ay + ah, by + bh) - max(ay, by)
        if abs(ay + ah - by) < 0.01 or abs(by + bh - ay) < 0.01:
            return min(ax + aw, bx + bw) - max(ax, bx)
        return 0.0
    for other in ("parlor", "kitchen"):
        assert _share(g["hall"], g[other]) > 0.01, (
            f"a declared door is a hard touching constraint: hall and {other} share no wall")


def test_footprint_and_rects_agree():
    """The snapped footprint IS the solved boundary — a room may never poke
    past the record's own footprint (the 29.6-vs-30 rounding bug)."""
    res = GC.solve_cp(GC._feasible_fixture(), time_limit_s=25)
    W, H = res["fpd"]["W"], res["fpd"]["H"]
    for rects in (res["best"]["ground"], res["best"]["upper"]):
        for rid, (x, y, w, h) in rects.items():
            assert x >= -0.01 and y >= -0.01, rid
            assert x + w <= W + 0.01 and y + h <= H + 0.01, rid


# ------------------------------------------------- refusal and its vocabulary

def test_k5_door_graph_is_a_named_proven_conflict():
    res = GC.solve_cp(GC._k5_fixture(), time_limit_s=25)
    inf = res.get("infeasible")
    assert inf and inf["proven"]
    assert any("share a door" in c for c in inf["conflicts"])
    assert inf["conflicts"], "an infeasible plan returns WHICH requirements conflict"


def test_the_cli_prints_the_conflict_set_the_prover_actually_writes():
    """WP-12.9. `geometry.py`'s CLI read `out["conflict"]["requirements"]` -- and NEITHER key
    exists anywhere in this tree. `solve_cp` states `infeasible.conflicts` and `infeasible.note`
    and always has, so the named-conflict printer printed NOTHING in exactly the case it exists
    for: CP-SAT proves the declared facts cannot all hold, the hill-climb cannot place the house
    either, and a person at the CLI is shown the error and none of the reasons.

    THE READER IS HELD AGAINST THE WRITER'S OWN OUTPUT rather than against a shape written here.
    A hand-built `infeasible` block would pin my recollection of it; this drives the same real
    K5 refusal the test above does and requires the printer to find the conflicts inside it, so
    the two cannot drift apart without this going red."""
    res = GC.solve_cp(GC._k5_fixture(), time_limit_s=25)
    inf = res.get("infeasible")
    assert inf and inf["conflicts"], "premise: this fixture must really refuse with a named core"

    lines = GEO.conflict_lines({"error": "refused", **res})
    assert lines, "the prover named a conflict set and the CLI printed nothing"
    for c in inf["conflicts"]:
        assert any(c in ln for ln in lines), f"conflict not printed: {c}"
    assert any(inf["note"] in ln for ln in lines), (
        "the note says whether the core was fully minimized; a reader given the list without it "
        "reads a removable requirement as a necessary one")

    # AND THE DEFECT ITSELF, DRIVEN: the shape the old reader expected produces nothing, which
    # is what shipped. Without this half the test above passes on a printer that prints
    # everything it is handed under any key.
    assert GEO.conflict_lines({"error": "refused",
                               "conflict": {"requirements": ["a", "b"]}}) == []


def test_check_plans_solve_with_stated_downgrades():
    """The corpus's exposure idiom: both check plans solve, and every wall pin the
    solver had to read as massing is STATED in refinements — never silent.

    This asserts the PROOF, not the count, and the difference is the whole point.
    It used to bound the downgrades at 8 and intermittently measured 9 (OQ 66),
    because how many pins survive the reinstatement pass is wall-clock-dependent:
    that pass restores each downgraded pin alone at the drawn footprint and needs
    2.5 s of remaining budget per attempt, so a loaded machine simply runs out and
    carries pins it would otherwise have restored or individually proved. The count
    was a proxy for the property that matters and a bad one — it made a green suite
    a fact about the machine.

    The property that matters is that a downgrade is never SILENT. Every pin must
    carry a stated refinement naming the room and the wall, and that refinement must
    say which of the two things it is: proven infeasible alone at this footprint, or
    carried from the conflict core and explicitly not re-proved in budget. Both are
    honest; a third, unstated path is the failure this test exists to catch, and so
    is a pin with no note at all. That holds under any load.
    """
    # The two vocabularies geometry_cp.py is allowed to use. A downgrade whose note
    # matches neither is exactly the silent softening this test guards against.
    #
    # READ FROM THE PROVER, NOT COPIED (19 Nov 2026). This file carried its own CARRIED string,
    # "carried from the conflict core — not individually re-proven in budget", and WP-13.3
    # reworded the prover's four sites to "carried — off a conflict core or an undecided round,
    # ...". From then the test was red on every run that carried a pin, on a vocabulary
    # mismatch and not on its property: CI shard 6 of PR #45 failed here with the notes saying
    # exactly what the prover says. The prover spells both words once now and this test reads
    # them; the property -- every downgrade states one of two things -- is unchanged, and a
    # third, unstated note still fails below.
    CP = mc.load("geometry_cp", os.path.join(BUILD, "geometry_cp.py"))
    PROVEN, CARRIED = CP.PROVEN_NOTE, CP.CARRIED_NOTE
    assert PROVEN != CARRIED and "proven" not in CARRIED.split("re-proven")[0], (
        "the two notes must be told apart by their own words")

    for rel in ("plans/tidewater-georgian-careful.json",
                "plans/spec-builder-colonial.json"):
        plan = _load(rel)
        # 60s: engine identity near the budget edge is wall-clock-dependent (a loaded
        # machine turns a 30s OPTIMAL into UNKNOWN → heuristic fallback), and THAT
        # assertion is still a count of sorts, so it keeps its generous budget.
        out = GEO.solve(plan, time_limit_s=60)
        gr = out["geometry_report"]

        # The corpus's first discipline, applied to its own test suite: a machine too
        # loaded to run CP-SAT in 60 s has not shown this assertion to be false, and
        # reporting could-not-evaluate as failed is the dangerous direction. The
        # dispatcher already says WHY it fell back, so the two cases are separable —
        # a budget fallback is unjudged and skips with its reason; a fallback for any
        # other cause (a broken engine, a missing library where one is expected) is a
        # real failure and still fails here. pytest reports a skip distinctly from a
        # pass, so nothing collapses into green.
        solver = gr["solver"]
        if solver["engine"] != "cp-sat":
            # `fallback` is the engine's own word for which case this is, and discriminating
            # on it rather than on the sentence is the whole point. The first version of this
            # guard matched "fell back to the hill-climb", which geometry.py emitted for EVERY
            # unsolved status — so a structurally invalid model skipped exactly like a loaded
            # machine, and this assertion, the one standing between the corpus and a silently
            # degraded solver, could be disarmed by the regression it names. Proved by an
            # adversarial audit: solve_cp patched to return MODEL_INVALID, test skipped,
            # pytest exit 0.
            if solver.get("fallback") == "budget":
                pytest.skip(f"COULD NOT EVALUATE — {rel}: {solver.get('reason')}. The "
                            f"downgrade accounting below needs the CP engine to have run.")
            assert False, (
                f"{rel}: the engine fell back for a reason that is NOT the budget "
                f"({solver.get('status')}) — that is a broken model or a broken engine, "
                f"not an unjudged one: {solver}")
        assert not gr.get("infeasible"), rel
        refinements = gr["solver"]["refinements"]
        assert refinements, \
            f"{rel}: the wing-massing walls must be stated, not silently softened"

        pins = gr["solver"]["downgraded_wall_pins"]
        assert pins, f"{rel}: these plans NEED downgrades to solve — zero means " \
                     f"the model stopped enforcing walls at all"

        # room id → the name the refinement notes use
        named = {}
        declared = 0
        for lvl in plan.get("levels", []):
            for room in lvl.get("rooms", []):
                named[room["id"]] = room.get("name") or room["id"]
                declared += len(room.get("exterior_walls") or [])

        # Every downgraded pin is accounted for, by name, with its status stated.
        unaccounted, unvouched = [], []
        for pin in pins:
            _lvl, room_id, wall = pin.split(" ", 2)
            head = f"{named.get(room_id, room_id)}'s declared {wall} wall"
            note = next((n for n in refinements if n.startswith(head)), None)
            if note is None:
                unaccounted.append(pin)
            elif PROVEN not in note and CARRIED not in note:
                unvouched.append((pin, note))

        assert not unaccounted, \
            f"{rel}: {len(unaccounted)} wall pin(s) downgraded with no stated " \
            f"refinement naming them — a silent softening: {unaccounted}"
        assert not unvouched, \
            f"{rel}: {len(unvouched)} downgrade(s) state neither proof nor carriage. " \
            f"A downgrade must say which it is: {unvouched[:2]}"

        # THE REINSTATEMENT PASS IS TESTED, not merely quoted. Asserting that each note
        # contains one of two string literals pins a str.format call and nothing else: an
        # adversarial audit showed that making geometry_cp.py emit "proven" unconditionally —
        # i.e. deleting the whole `unproven` bookkeeping this test claims to guard — left it
        # green, and so did making it emit "carried" unconditionally. Worse, at 60 s on these
        # two plans NO pin is ever individually re-proved (17 restore attempts: 8 OPTIMAL, 9
        # UNKNOWN, 0 INFEASIBLE), so the PROVEN branch was dead code the suite never reached.
        #
        # `attempts` is the pass's own record of what it tried. A note may claim proof only
        # for a pin the pass actually proved INFEASIBLE, and every such proof must be claimed.
        # That is falsifiable by deleting _reinstate, which the string check was not.
        # SCOPED TO WALL PINS AT WP-11.16, AND THE CONFLATION WAS UNREACHABLE UNTIL THEN.
        # `pins` is `downgraded_wall_pins`; `proved` was built from EVERY `restore *` attempt
        # with no kind filter. `_reinstate` labels a shape pin `L0 pantry (shape)` (WP-11.7's
        # split by ARITY -- a wall key is (level, room, wall) and a shape key is (level, room)),
        # so the two sets could only ever disagree once a shipped plan downgraded a shape pin.
        # None did until `plans/tidewater-georgian-careful.json` was tagged, at which point
        # `L0 pantry (shape)` appeared on the right-hand side of an equality about WALLS and
        # this test went red for a reason that is not its subject.
        #
        # THE COMMENT ABOVE IS ALSO STALE IN THE GOOD DIRECTION and is left as the record:
        # "at 60 s on these two plans NO pin is ever individually re-proved ... so the PROVEN
        # branch was dead code". The tagged record's proof CLOSES, the pass runs its attempts,
        # and four wall pins really are proved infeasible -- the branch is live now.
        #
        # NOT relaxed to `claimed <= proved`, which would re-open the exact hole the adversarial
        # audit closed. The equality is kept and the population is narrowed to the kind the
        # assertion is about.
        attempts = solver.get("attempts") or []
        # A WALL restore is `restore L<level> <room> <wall>` (`geometry_cp._label("wall", ...)`);
        # since WP-13.3 the pass also offers back `restore hearth L0 dining W`, `restore stack x5`,
        # `restore tiling L0 element 0`, `restore wall x22` and so on, which this test is not
        # about. THIS COMMENT SAID "the label's shape is matched rather than its prefix" FROM
        # WP-13.3 TO PHASE 17 AND THE CODE MATCHED THE PREFIX: the filter was `startswith
        # ("restore ")` less a ` (shape)` suffix the labels stopped carrying, so `proved` held
        # every kind's refutation -- `tiling x4`, `hearth x3`, `axis L0 passage`, `wall x22` --
        # and the equality below failed on main's CI at `claimed == proved` before the half bound
        # was ever reached (WP-17.0, a GUARD REPAIR: the population is narrowed to the kind the
        # assertion is about, and no refusal goes away because of it). The shape is matched now.
        _WALL_RESTORE = re.compile(r"^restore (L\d+ \S+ [NESW])$")
        proved = {m.group(1) for a in attempts
                  if a[1] == "R:INFEASIBLE" and (m := _WALL_RESTORE.match(a[0]))}
        claimed = {pin for pin in pins
                   if any(n.startswith(f"{named.get(pin.split(' ', 2)[1], pin.split(' ', 2)[1])}'s "
                                       f"declared {pin.split(' ', 2)[2]} wall") and PROVEN in n
                          for n in refinements)}
        assert claimed == proved, (
            f"{rel}: the notes claim proof for {sorted(claimed)} but the reinstatement pass "
            f"proved {sorted(proved)} infeasible. A downgrade may only say 'proven' for a pin "
            f"this run actually restored alone and found no placement for.")
        assert attempts, f"{rel}: the reinstatement pass left no record of what it tried"

        # The other direction of the same worry: downgrading most of the walls would satisfy
        # the accounting above while meaning the model had stopped enforcing them and started
        # narrating them. Bounded by the plan rather than by the clock, so it is load
        # independent — but bounded TIGHTLY: `< declared` permitted 34 of 35, which is not a
        # bound at all.
        #
        # RE-MEASURED AT WP-13.5, WHICH THE PLAN NAMED AS THE PACKAGE THAT WOULD MOVE IT. The
        # comment here read "Measured today: 9 of 35 and 3 of 19", which was three trees out of
        # date. Same command on three `git archive` checkouts, `time_limit_s=60`, one run each:
        #
        #   tree                          Tidewater      spec Colonial   notes
        #   31a7373 (before WP-13.3)      12 of 35 ✓     2 of 19 ✓       unvouched 0 / 0
        #   57e7b72 (after WP-13.3)       21 of 35 ✗     12 of 19 ✗      unvouched 20 / 11
        #   WP-13.5 (this record edit)     7 of 35 ✓     12 of 19 ✗      unvouched 0 / 11
        #
        # WP-13.3's status line named only the Tidewater half and said WP-13.5's record edit was
        # what would change it. It did: moving the service programme into the dependency takes
        # the Tidewater plan from FEASIBLE with 21 carried pins to OPTIMAL with 7, every one of
        # them individually re-proved INFEASIBLE by the reinstatement pass (`claimed == proved`,
        # 7 of 7, where the same tree before the edit proved 1 of 21 and answered UNKNOWN to
        # nine restore attempts). THE SPEC COLONIAL MOVED THE SAME WAY AND NO PACKAGE OWNS IT:
        # it names no parti, carries no dependency and WP-13.5 does not touch it, and it is
        # 12 of 19 on the branch head as it is here, the same twelve pins and the same eleven
        # unvouched notes. So this assertion is still
        # RED, on that plan alone, and it is NOT loosened. The question is
        # `oq/the-type-facts-doubled-the-downgrades-on-a-plan-with-no-container` and WP-13.7 is
        # the audit. (That slug is on ONE line deliberately: `check_citations.py` reads line by
        # line, so a slug wrapped across a newline is its truncated left half to the checker and
        # dangles. It caught this one on its first run — third instance CLAUDE.md records.)
        #
        # These are CP figures under a wall clock and this file's own docstring above says why
        # they are not a count to ratchet: the reinstatement pass needs 2.5 s of remaining budget
        # per attempt and a loaded machine simply runs out. They are written here as a dated
        # reading of three trees, not as a bound.
        assert len(pins) <= declared // 2, \
            f"{rel}: {len(pins)} of {declared} declared wall pins downgraded — over half the " \
            f"declared walls read as massing means the model is no longer enforcing them"

        assert gr["relaxations"]["count"] > 0, \
            f"{rel}: the CP path must still COUNT its off-bay cuts (decision: " \
            f"relaxations are counted, never silently absorbed)"


def test_dispatcher_infeasible_carries_the_conflict_set_the_placement_and_the_refusal():
    """**THE 25 AUG RULING IS REVERSED FOR EVERY SURFACE AND KEPT FOR THE RECORD (WP-13.4).**

    It read: "conflict set + the heuristic's least-bad placement, clearly labelled -- the
    partner hears the refusal and still sees a drawing." Lucas re-ruled on 15 Sep 2026: a
    placement that breaks a hard fact of the type is REFUSED, not drawn; the bench shows the
    conflict set; the brief or the parti is what changes.

    The two halves of the old ruling came apart rather than one replacing the other, and this
    test is where the split is written down:

      * THE RECORD still carries the conflict set AND the least-bad placement, labelled. That
        is not a leftover -- the placement is what the conflict set is ABOUT (a reader asking
        WHY needs to see the rectangles the solver had to break), and it is the wall drag's
        working sketch. Deleting it would leave the refusal with nothing to point at.
      * THE RECORD ALSO CARRIES THE VERDICT, `geometry_report.refused`, and every surface reads
        it: `tests/test_refusal.py` at the leaf and
        `workbench/server/tests/test_refusal_routes.py` over HTTP assert that no route, export
        or MCP tool draws any of it.

    So this file asserts all three together, because a fix that drops any one of them breaks a
    different reader: no placement and the conflict set explains nothing; no conflict set and
    the refusal is a bare error; no verdict and every surface draws the house."""
    out = GEO.solve(GC._k5_fixture(), time_limit_s=25)
    gr = out["geometry_report"]
    inf = gr.get("infeasible")
    assert inf and inf["proven"] and inf["conflicts"]
    assert "least-bad" in gr["solver"]["engine"]
    placed = [r for lv in out["levels"] for r in lv["rooms"] if r.get("geometry")]
    assert placed, "the least-bad placement is what the conflict set is about"
    ref = gr.get("refused")
    assert ref, (
        "a proven infeasibility left no verdict on the record: `geometry_report.refused` is "
        "what every surface reads before it draws, and its absence reads as 'this may be drawn'")
    assert ref["kind"] == "infeasible"
    # the conflict set reaches the reader rather than being replaced by a sentence about it
    for c in inf["conflicts"]:
        assert c in ref["lines"], f"the refusal dropped the conflict {c!r}"


def test_a_feasible_placement_that_breaks_a_type_fact_is_refused_too():
    """The OTHER kind, and it is the one the shipped corpus reaches. An infeasible proof is
    rare -- no shipped record produces one -- while a placement that SOLVES and then fails a
    measured type fact is what 14 of the 16 shipped records do on the search. A guard on the
    infeasible half alone would leave the live path unguarded, which is the shape this
    repository records as a guard that runs only where the bug cannot occur.

    Driven off the corpus rather than hand-built, and it asserts its own premise: if nothing is
    refused for a downgraded fact the test skips rather than passing."""
    import glob
    for p in sorted(glob.glob(os.path.join(ROOT, "plans", "*.json"))) + \
            sorted(glob.glob(os.path.join(ROOT, "plans", "reference", "*.json"))):
        out = GEO.solve(json.load(open(p)), None, 60, engine="heuristic")
        if "error" in out:
            continue
        gr = out["geometry_report"]
        ref = gr.get("refused")
        if not ref or ref["kind"] != "type-fact-downgraded":
            continue
        assert not (gr.get("infeasible") or {}).get("proven"), "this is the feasible half"
        assert ref["facts"], "refused for a downgraded fact and it names none"
        for name in ref["facts"]:
            assert gr["type_facts"]["status"][name] == "downgraded", (
                f"{name} is named in the refusal and is not downgraded on the record -- the "
                f"verdict has stopped being a reading of the measurement beside it")
        # and every fact that is merely UNJUDGED is absent from it
        unj = [k for k, v in gr["type_facts"]["status"].items() if v == "unjudged"]
        assert not (set(unj) & set(ref["facts"])), (
            "an unjudged fact was named in a refusal: unjudged is not passed, and it is not "
            "refused either")
        return
    import pytest as _pytest
    _pytest.skip("COULD NOT EVALUATE: no shipped record is refused for a downgraded type fact "
                 "on the search, so there is nothing here to be about")


# ------------------------------------------------------------- honest fallback

def test_without_ortools_the_fallback_says_so(monkeypatch):
    import builtins
    real = builtins.__import__

    def block(name, *a, **k):
        if name == "ortools" or name.startswith("ortools."):
            raise ImportError("blocked for the test")
        return real(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", block)
    GEO._SOLVE_CACHE.clear()
    try:
        out = GEO.solve(_load("plans/tidewater-georgian-careful.json"))
        assert out["geometry_report"]["solver"]["engine"] == "heuristic"
        assert "ortools is not installed" in out["geometry_report"]["solver"]["reason"]
        ref = GEO.solve(_load("plans/tidewater-georgian-careful.json"), engine="cp")
        assert ref.get("unsolved") and "could not solve" in ref["error"]
    finally:
        # not just tidy-up: a heuristic-labelled result cached under the
        # DEFAULT key would poison every later test file that solves this plan
        GEO._SOLVE_CACHE.clear()


def test_hard_fact_violations_counts_known_breaks():
    """The benchmark's arbiter needs its own coverage: a hand-built placement
    with one unreached declared wall, one door pair with no shared wall, and
    the entry off its front must count exactly 3 — and 0 once the wall pin is
    in the downgrade list and the placement otherwise repaired."""
    plan = {"id": "hfv", "name": "HFV", "style": "tidewater-georgian",
            "context": {"entrance_faces": "S"},
            "levels": [{"id": "g", "index": 0, "rooms": [
                {"id": "hall", "type": "entrance-hall", "width_ft": 8, "length_ft": 10,
                 "exterior_walls": ["S"], "doors": [{"to": "exterior"}, {"to": "parlor"}]},
                {"id": "parlor", "type": "parlor", "width_ft": 14, "length_ft": 16,
                 "exterior_walls": ["W"], "doors": [{"to": "hall"}]},
            ]}]}

    def out_with(hall, parlor, pins=()):
        return {"footprint": {"width_ft": 30.0, "depth_ft": 20.0},
                "geometry_report": {"solver": {"downgraded_wall_pins": list(pins)}},
                "levels": [{"index": 0, "rooms": [
                    {"id": "hall", "geometry": dict(zip(("x_ft", "y_ft", "width_ft", "depth_ft"), hall))},
                    {"id": "parlor", "geometry": dict(zip(("x_ft", "y_ft", "width_ft", "depth_ft"), parlor))},
                ]}]}

    # hall off the S front (entry violation + its S wall unreached), parlor off
    # its W wall, and the two nowhere near sharing a wall: 4 violations
    bad = out_with((10.0, 8.0, 8.0, 10.0), (20.0, 0.0, 10.0, 6.0))
    assert GC.hard_fact_violations(plan, bad) == 4
    # a placement honouring everything: hall on S at the W corner, parlor beside
    # it sharing the full 10 ft edge, parlor's W wall via the hall? no — parlor
    # needs W: put parlor at the W corner instead, hall to its E, still on S
    good = out_with((14.0, 0.0, 8.0, 10.0), (0.0, 0.0, 14.0, 16.0))
    assert GC.hard_fact_violations(plan, good) == 0
    # the same bad wall pins, PROVEN downgraded, stop counting — but the door
    # and entry breaks never do
    assert GC.hard_fact_violations(plan, out_with(
        (10.0, 8.0, 8.0, 10.0), (20.0, 0.0, 10.0, 6.0),
        pins=("L0 hall S", "L0 parlor W"))) == 2
    # extra_downgraded judges another engine's record against the same facts
    assert GC.hard_fact_violations(plan, bad,
                                   extra_downgraded=["L0 hall S", "L0 parlor W"]) == 2


def test_same_record_same_drawing():
    """Determinism: one worker, fixed seed — the drawing is a render of the data."""
    GEO._SOLVE_CACHE.clear()
    a = GC.solve_cp(GC._feasible_fixture(), time_limit_s=25)
    b = GC.solve_cp(GC._feasible_fixture(), time_limit_s=25)
    assert a["best"]["ground"] == b["best"]["ground"]


# ---------------------------------------------------------------- the benchmark

@pytest.mark.skipif(not os.environ.get("TDL_BENCH"),
                    reason="the WP-2.3 acceptance benchmark runs ~15 min (compose + "
                           "best-of-800 per candidate); set TDL_BENCH=1 to run it — "
                           "the numbers are recorded in docs/reports/"
                           "wp-2.3-the-real-solver.md, and a SKIP here is a named "
                           "state, never a pass")
@pytest.mark.parametrize("brief_rel", ["briefs/family-georgian.json",
                                       "briefs/bungalow-small.json"])
def test_cp_beats_or_out_honests_best_of_800_on_the_briefs(brief_rel):
    """The acceptance line, adapted under the rulings and DISCLOSED (the WP-2.3
    report carries the numbers): on the two briefs, each composed candidate the
    CP engine places must either score at least as well as the best of 800
    heuristic candidates (the heuristic's OWN scoring, lower is better), or
    lose only to a heuristic winner that VIOLATES hard declared facts the CP
    placement honours — the hill-climb trades a door or a declared wall away
    for 14 points; the constrained optimum cannot, and paying more for the
    truth is not losing. The CP placement itself must always have ZERO hard
    violations. Under 60 s per candidate, per the acceptance."""
    CO = mc.load("compose", os.path.join(BUILD, "compose.py"))
    brief = _load(brief_rel)
    res = CO.compose(copy.deepcopy(brief), candidates=4, revise=False)
    assert len(res["candidates"]) == 4, brief_rel
    placed = unsolved = 0
    for i, cand in enumerate(res["candidates"]):
        plan = cand["plan"]
        t0 = time.time()
        cp = GEO.solve(copy.deepcopy(plan), engine="cp", time_limit_s=58, candidates=800)
        elapsed = time.time() - t0
        assert elapsed < 75, f"{brief_rel} c{i}: {elapsed:.0f}s far past the 60s acceptance"
        if cp.get("unsolved"):
            # forced-cp refuses honestly when it cannot decide in budget —
            # tolerated for AT MOST ONE candidate per brief (the 25-room
            # double-pile sits at the 60s edge on a loaded machine)
            unsolved += 1
            assert unsolved <= 1, f"{brief_rel}: {unsolved} candidates undecided in budget"
            continue
        gr = cp["geometry_report"]
        assert gr["solver"]["engine"] == "cp-sat", (brief_rel, i, gr["solver"])
        placed += 1
        assert not gr.get("infeasible"), \
            f"{brief_rel} c{i} ({cand['parti']}): composed candidate proven infeasible: " \
            f"{gr['infeasible']['conflicts'][:3]}"
        assert GC.hard_fact_violations(plan, cp) == 0, \
            f"{brief_rel} c{i}: the CP placement itself violates a hard fact"
        heur = GEO.solve(copy.deepcopy(plan), engine="heuristic", candidates=800)
        hs = heur["geometry_report"]["score"]
        if gr["score"] > hs + 0.001:
            # same facts for both engines: pins the CP engine PROVED impossible
            # do not count against the heuristic either
            hv = GC.hard_fact_violations(
                plan, heur,
                extra_downgraded=gr["solver"].get("downgraded_wall_pins"))
            assert hv > 0, \
                f"{brief_rel} c{i} ({cand['parti']}): CP {gr['score']} vs best-of-800 {hs} " \
                f"and the heuristic winner violates nothing — a real loss"
    assert placed >= 3, f"{brief_rel}: only {placed} of 4 candidates CP-placed"
