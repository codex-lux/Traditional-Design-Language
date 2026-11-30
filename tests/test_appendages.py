"""WP-11.10 — the terrace at grade.

`PLAN-OF-ACTION.md` gated this package on
`oq/the-proving-engine-cannot-place-a-second-massing-element`, on the assumption that an
at-grade unroofed thing on the wall of the room it serves is a third massing ROLE. Ruled
7 September 2026: it is not. An at-grade appendage is a plan-level record on
`plan.threshold`'s precedent -- derived after the solve, drawn outside the block by both
renderers, read by no structural layer, carrying no `block` tag. So the CP refusal (which
keys on the tag) never fires, no plan trades its proof for a search, and the question stays
open and untouched.

**THE GUARANTEE THIS FILE HOLDS IS THE INVERSE OF WP-11.9'S.** That package held the
placement AND the openings byte-identical, because it taught six layers a concept no plan
exercises. This one holds the PLACEMENT byte-identical and moves the OPENINGS on purpose,
on the five plans that declare a terrace and on no others -- one refused door becoming a
placed door is the whole deliverable.
"""
import glob
import hashlib
import json
import re
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _mod(name, sub="build"):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, ROOT / sub / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


A = _mod("appendages")
G = _mod("geometry")
PC = _mod("plan_check")
OP = _mod("openings")


def _plans():
    return (sorted(glob.glob(str(ROOT / "plans" / "*.json")))
            + sorted(glob.glob(str(ROOT / "plans" / "reference" / "*.json"))))


_SOLVED = {}


def _solved(pf):
    if pf not in _SOLVED:
        d = json.loads(pathlib.Path(pf).read_text())
        G._SOLVE_CACHE.clear()
        _SOLVED[pf] = G.solve(json.loads(json.dumps(d)), engine="heuristic")
    return _SOLVED[pf]


def _all():
    for pf in _plans():
        d = json.loads(pathlib.Path(pf).read_text())
        if "levels" not in d:
            continue
        yield pathlib.Path(pf).name, _solved(pf)


# --------------------------------------------------------------- the reading itself

def test_only_a_room_whose_own_record_puts_it_outside_the_block_is_an_appendage():
    """`void.within_footprint: false` is the field OQ 55 authored for this question and the
    only one that answers it. A room with NO `void` block defaults to that value in
    `geometry.void_spec`, and the default deliberately does NOT make it an appendage: the
    default means nobody has judged the room, and promoting an unjudged room to a drawn
    rectangle outside the house is OQ 55's own silent promotion from the other side."""
    rooms = {}
    for rf in sorted(glob.glob(str(ROOT / "rooms" / "*.json"))):
        r = json.loads(pathlib.Path(rf).read_text())
        rooms[r["id"]] = r
    got = sorted(t for t in rooms if A.is_at_grade_appendage(t, rooms))
    assert got == ["terrace"], f"the corpus's at-grade appendages are {got}"
    # every OTHER outdoor room is a reserved void inside the block, and must not be one
    outdoor = sorted(t for t, r in rooms.items() if r.get("function_class") == "outdoor")
    assert outdoor == ["courtyard", "loggia", "piazza", "terrace"]
    # and a room with no `void` block at all is not promoted
    assert not A.is_at_grade_appendage("kitchen", rooms)
    assert not A.is_at_grade_appendage(
        "x", {"x": {"function_class": "outdoor"}}), "an unjudged outdoor room was promoted"


def test_the_face_is_the_one_both_readings_of_exterior_walls_admit():
    """THE MEASUREMENT THAT FORCED THE INTERSECTION. `exterior_walls` means two different
    things across the six terrace records in this corpus: `tidewater-georgian-careful`
    declares E, N and S, which can only be *the free faces* (a rectangle cannot be attached
    on three sides), while `good-02`, `good-04` and `good-07` each declare exactly one,
    which reads as *the side of the house it is on*. Measured: neither reading resolves the
    six on its own -- the free-face reading turns one declared wall into three candidates,
    the side-of-the-house reading turns three declared walls into three. Both admit `w`
    exactly when `w` is declared and its opposite is not, and that is what is taken."""
    # three free faces: only E survives, because N and S are opposite each other
    assert A.served_face({"exterior_walls": ["E", "N", "S"]}, [{"E": (0, 1), "N": (0, 1)}]) == "E"
    # one declared face, and the served room is on two boundaries: the field decides
    assert A.served_face({"exterior_walls": ["W"]}, [{"N": (0, 1), "W": (0, 1)}]) == "W"
    # BOTH readings on their own get this wrong, and that is the point
    assert A.served_face({"exterior_walls": ["E", "N"]}, [{"E": (0, 1), "N": (0, 1)}]) is None, (
        "two candidates is UNJUDGED; taking the first would be a guess"
    )
    # a face the placement did not put outside is not a candidate however it is declared
    assert A.served_face({"exterior_walls": ["E"]}, [{"N": (0, 1)}]) is None
    # nothing declared says nothing
    assert A.served_face({"exterior_walls": []}, [{"N": (0, 1)}]) is None
    # opposite pairs cancel: a rectangle attached on neither of two opposite faces
    assert A.served_face({"exterior_walls": ["N", "S"]}, [{"N": (0, 1), "S": (0, 1)}]) is None


def test_the_rules_quote_the_records_they_name():
    """Reused rather than rewritten: `check_openings.check_basis` already verifies that a
    basis names a record that exists, quotes something that record really says, AND that the
    quote lives under the key path cited. `build/check_furniture.py` calls it for the same
    reason. A second copy of that machinery is the thing this corpus keeps being bitten by."""
    CO = _mod("check_openings")

    class _Rep:
        def __init__(self):
            self.errs, self.unj = [], []

        def err(self, where, msg):
            self.errs.append((where, msg))

        def unjudged(self, where, msg):
            self.unj.append((where, msg))

    rep = _Rep()
    for rule in A.RULES:
        assert rule["grade"] in ("reading", "editorial-from-prose", "editorial")
        CO.check_basis(rep, rule, source="build/appendages.py")
    assert not rep.errs, rep.errs
    assert not rep.unj, rep.unj


# --------------------------------------------------------------- what the corpus does

# RE-DERIVED AT WP-11.16, AND THE MOVEMENT IS ONE PLAN. Tagging the Tidewater service
# programme into a west dependency puts `breakfast` in that wing, so its EAST face stops being
# outside -- it looks back across the gap at the main block, which `openings.faces_across_a_gap`
# calls "exterior to the weather and interior to the view". The terrace declares E, N and S, the
# both-readings rule admits only E (N and S each have their opposite declared too), and the
# intersection with the faces the placement put outside is empty. So it is UNJUDGED and named,
# which is the refusal working.
#
# AND THE HEURISTIC HAS ONLY NOW CAUGHT UP WITH THE PROVER: measured on the record as it stood
# BEFORE the tagging, `engine="cp"` already refused this terrace with this same code, and only
# the hill-climb placed it. WP-11.10's published "4 placed, 2 refused" was one engine's figure.
# So this package did not lose a placement the shipped sheet had -- `auto` draws the proof --
# it made the two engines agree. Re-authoring the terrace's `exterior_walls` to fit the new
# placement was available and is exactly the edit this corpus forbids.
# `oq/the-terraces-declared-faces-were-written-for-a-house-its-room-has-left`.
PLACED, REFUSED = 3, 3


def test_the_corpus_places_three_appendages_and_refuses_three_by_name():
    placed, refused = [], []
    for name, sol in _all():
        ap = sol.get("appendages") or {}
        # WP-19.1: the pass places entry porches too. This census is of the at-grade
        # appendages it was written for; tests/test_porch_outside.py counts the porches.
        placed += [(name, e["room"], e["wall"]) for e in ap.get("placed", [])
                   if e.get("type") != "entry-porch"]
        refused += [(name, e["room"], e["code"]) for e in ap.get("unplaced", [])
                    if e.get("type") != "entry-porch"]
    assert len(placed) == PLACED, placed
    assert len(refused) == REFUSED, refused
    assert sorted(placed) == [
        ("good-02-portico-library-house.json", "terrace", "W"),
        ("good-04-rambling-porch-farmhouse.json", "terrace", "N"),
        ("good-07-diamond-plan-house.json", "terrace", "N"),
    ]
    # The third refusal is WP-13.5's and is named here so it cannot be read as a loss: the
    # Tidewater terrace, `no-face-both-readings-admit`, because the breakfast room it serves
    # moved into the west dependency and the terrace's one admissible face now looks at the
    # house. The other three placements are UNMOVED, which is what says this is one plan's
    # arrangement and not a change to the pass.
    assert ("tidewater-georgian-careful.json", "terrace",
            "no-face-both-readings-admit") in refused, refused
    # THE REFUSALS ARE THE HONEST HALF and none is patched into a placement:
    # `wood-deck-w` declares no door at all, `wood-deck-e` declares two rooms whose
    # boundary faces leave E and N both admissible, and the Tidewater terrace's one
    # admissible face is the one that looks back at the house. Reading `should_adjoin` for
    # the first, taking the first candidate for the second, or re-declaring the third's
    # exposures would each be a guess wearing a figure.
    assert sorted(refused) == [
        ("bad-07-octagon-dinette-colonial.json", "wood-deck-e", "no-face-both-readings-admit"),
        ("bad-07-octagon-dinette-colonial.json", "wood-deck-w", "no-door"),
        ("tidewater-georgian-careful.json", "terrace", "no-face-both-readings-admit"),
    ]


def test_a_roofed_appendage_is_refused_rather_than_placed():
    """NO RECORD IN THIS CORPUS TAKES THIS BRANCH, and a first mutation pass found it could
    not fire: deleting the refusal left the suite green. It is kept, and tested here on a
    synthetic catalogue, because the moment a record says `within_footprint: false` and
    `roofed: true` -- an appended roofed porch -- it is a mass with a roof over it and belongs
    to `oq/the-proving-engine-cannot-place-a-second-massing-element`, not to this pass. A
    branch that cannot fire is worse than no branch; a branch that cannot fire on the SHIPPED
    corpus and is proved to bite on a fixture is a guard."""
    cat = {"deck": {"function_class": "outdoor",
                    "void": {"within_footprint": False, "roofed": True}},
           "kitchen": {"function_class": "service"}}
    plan = {"levels": [{"index": 0, "rooms": [
        {"id": "deck", "type": "deck", "name": "Deck", "width_ft": 10, "length_ft": 12,
         "exterior_walls": ["N"], "doors": [{"to": "kit"}]},
        {"id": "kit", "type": "kitchen", "name": "Kitchen",
         "geometry": {"x_ft": 0, "y_ft": 0, "width_ft": 20, "depth_ft": 20}}]}]}
    rep = {}
    rects = A.appendage_pass(plan, cat, rep, lambda p, rooms: {"kit": (0.0, 0.0, 20.0, 20.0)},
                             lambda rect, bounds: {"N": (0.0, 20.0)})
    assert rects == {}
    assert [e["code"] for e in plan["appendages"]["unplaced"]] == ["roofed"]
    assert rep["appendages_placed"] == 0 and rep["appendages_unplaced"] == 1
    # and with the SAME record unroofed it places, so the fixture proves the branch and not
    # some other refusal standing in front of it
    cat["deck"]["void"]["roofed"] = False
    plan2 = json.loads(json.dumps(plan))
    for lv in plan2["levels"]:
        for r in lv["rooms"]:
            r.pop("geometry", None) if r["id"] == "deck" else None
    A.appendage_pass(plan2, cat, {}, lambda p, rooms: {"kit": (0.0, 0.0, 20.0, 20.0)},
                     lambda rect, bounds: {"N": (0.0, 20.0)})
    assert [e["room"] for e in plan2["appendages"]["placed"]] == ["deck"]
    assert plan2["appendages"]["placed"][0]["wall"] == "N"


def _synthetic(**over):
    """One served room 20 x 20 at the origin, its N face on the element boundary, and one
    appendage hanging off it. The shipped corpus exercises neither the missing-figure refusal
    nor the clamp -- every terrace record states both figures and none asks for more run than
    its face has -- so both are proved here rather than left as branches nothing can reach."""
    room = {"id": "deck", "type": "deck", "name": "Deck", "width_ft": 10, "length_ft": 12,
            "exterior_walls": ["N"], "doors": [{"to": "kit"}]}
    room.update(over)
    plan = {"levels": [{"index": 0, "rooms": [room,
            {"id": "kit", "type": "kitchen", "name": "Kitchen",
             "geometry": {"x_ft": 0, "y_ft": 0, "width_ft": 20, "depth_ft": 20}}]}]}
    cat = {"deck": {"function_class": "outdoor",
                    "void": {"within_footprint": False, "roofed": False}},
           "kitchen": {"function_class": "service"}}
    A.appendage_pass(plan, cat, {}, lambda p, rooms: {"kit": (0.0, 0.0, 20.0, 20.0)},
                     lambda rect, bounds: {"N": (0.0, 20.0)})
    return plan["appendages"]


def test_a_figure_the_record_does_not_state_is_a_refusal_and_never_a_band_midpoint():
    """`rooms/terrace.json` bands `width_ft [10, 30]`, and taking an end or a midpoint of that
    band for a record that states no width is exactly the laundering this corpus refuses."""
    assert [e["code"] for e in _synthetic(width_ft=None)["unplaced"]] == ["no-depth"]
    assert [e["code"] for e in _synthetic(length_ft=None)["unplaced"]] == ["no-run"]
    assert not _synthetic(width_ft=None)["placed"]


def test_a_run_longer_than_the_face_is_clamped_and_the_clamp_is_disclosed():
    """A terrace may run past the room it opens from -- along the garden front, which is what
    a terrace does -- but not past the element it is appended to. The clamp is a `need`/`have`
    on the record, in the shape every other refusal in this corpus takes, so a reader sees the
    figure the record asked for beside the one the placement could give."""
    ap = _synthetic(length_ft=40)["placed"][0]
    assert ap["rect"]["width_ft"] == 20.0, "the run was not clamped to the element's face"
    clamp = ap["figures"]["run_ft"]["clamped"]
    assert clamp["need"] == 40.0 and clamp["have"] == 20.0
    # and an unclamped run carries no clamp block at all
    assert "clamped" not in _synthetic()["placed"][0]["figures"]["run_ft"]


def test_every_refusal_code_is_in_the_closed_set_and_carries_its_reason():
    """build/construction_vocabulary.py's precedent: a table that is CLOSED, and a reason
    per entry. A refusal outside the set is a silence with a name on it."""
    for name, sol in _all():
        for e in ((sol.get("appendages") or {}).get("unplaced") or []):
            assert e["code"] in A.REFUSALS, (name, e["code"])
            assert e["reason"] == A.REFUSALS[e["code"]]
    # AND EVERY ENTRY CARRIES THE ROOM'S DECLARED NAME, because both renderers draw it and
    # neither may look it up: an appendage has no `room.geometry`, so the label loop that
    # names every other room never reaches it. `bad-07` is the case that proves it -- its
    # decks are named "Wood Deck (west)" and "Wood Deck (east)" against ids that are neither,
    # so a renderer falling back to the id would be visibly wrong there and invisibly right
    # on every plan whose terrace is called "Terrace".
    sol = _solved(str(ROOT / "plans" / "reference" / "bad-07-octagon-dinette-colonial.json"))
    got = {e["room"]: e["name"] for e in sol["appendages"]["unplaced"]}
    assert got == {"wood-deck-w": "Wood Deck (west)", "wood-deck-e": "Wood Deck (east)"}, got


def test_no_appendage_room_is_given_a_rectangle_and_that_is_what_keeps_six_layers_blind():
    """THE MECHANISM OF THE RULING. `structure.wall_lines` filters `r.get("geometry")`,
    `plan_check`'s `rooms_unplaced` filters `takes_a_rectangle`, and
    `geometry._record_prep`/`blocks_record` filter `is_placed` -- so long as the appendage's
    room carries no `geometry`, all three are blind to it BY CONSTRUCTION and WP-11.9's six
    taught layers are not reopened. Writing a rectangle onto the room would be the whole
    package's one real defect, and it would be invisible: the drawing would look right."""
    for name, sol in _all():
        ids = {e["room"] for e in ((sol.get("appendages") or {}).get("placed") or [])}
        for lv in sol["levels"]:
            for r in lv["rooms"]:
                if r["id"] in ids:
                    assert not r.get("geometry"), (
                        f"{name}: {r['id']} was given a rectangle; six layers can now see it")
    # and the block record still holds no appendage
    for name, sol in _all():
        ids = {e["room"] for e in ((sol.get("appendages") or {}).get("placed") or [])}
        for b in ((sol.get("footprint") or {}).get("blocks") or []):
            assert not (set(b.get("rooms") or []) & ids), f"{name}: an appendage entered a block"


def test_a_plan_with_no_appendage_gets_no_key_written_into_any_room():
    for name, sol in _all():
        ap = sol.get("appendages") or {}
        if ap.get("placed") or ap.get("unplaced"):
            continue
        assert ap["note"] == "No at-grade appendage on this plan."


def test_strip_placement_removes_the_appendages():
    """The DXF round trip must return the AUTHORED record. `appendages` is solver output in
    exactly the sense `threshold` and `hearths` are."""
    assert "appendages" in OP.PLACEMENT_PLAN_KEYS
    sol = json.loads(json.dumps(_solved(str(ROOT / "plans" / "tidewater-georgian-careful.json"))))
    assert sol.get("appendages")
    OP.strip_placement(sol)
    assert "appendages" not in sol


# ---------------------------------------------------------------- WP-13.5, the container
_ONE = {}


def _one_rectangle_solved(name="tidewater-georgian-careful"):
    """The Tidewater record solved as the ONE-ELEMENT house it was until WP-13.5.

    Every test below whose subject is *an appendage that PLACES* used the shipped record,
    because until WP-13.5 that record's terrace was the corpus's only placed appendage on a
    plan this file also uses for the door, the plate and the census. WP-13.5 moved the
    breakfast room the terrace serves into the west service dependency, and the terrace's one
    admissible face -- E, because it declares E/N/S and N and S cancel -- is now the face that
    looks back at the house across the gap, so the pass refuses it BY NAME
    (`no-face-both-readings-admit`, `declared ["E","N","S"] outside ["S","W"]`).

    The refusal is correct and is asserted on the SHIPPED record in the census above. What
    these tests are about is the PASS -- that a placed appendage seats its door, is drawn open,
    and lands inside the plate -- and a one-element record is what demonstrates it. Stripping
    keeps them on the same house rather than moving them to another plan whose every figure
    would have to be re-pinned. `test_the_shipped_terrace_really_is_refused_now` is the
    premise, so these cannot quietly become the old tests again."""
    if name not in _ONE:
        d = json.loads((ROOT / "plans" / (name + ".json")).read_text())
        for lv in d.get("levels", []):
            for r in lv.get("rooms", []):
                r.pop("block", None)
                r.pop("hyphen", None)
        G._SOLVE_CACHE.clear()
        _ONE[name] = G.solve(d, engine="heuristic")
    return json.loads(json.dumps(_ONE[name]))


def test_the_shipped_terrace_really_is_refused_now():
    """The premise of every `_one_rectangle_solved()` call below. A strip that strips nothing
    would leave those fixtures identical to the shipped record and every one of them would be
    passing for a reason that has stopped being true."""
    sol = _solved(str(ROOT / "plans" / "tidewater-georgian-careful.json"))
    ap = sol.get("appendages") or {}
    # WP-19.1 places this house's entry porch through the same pass; the terrace is the subject
    assert [e["room"] for e in ap.get("placed", []) if e.get("kind") != "porch"] == []
    ref = {e["room"]: e for e in ap.get("unplaced", [])}
    assert ref["terrace"]["code"] == "no-face-both-readings-admit"
    assert sorted(ref["terrace"]["declared"]) == ["E", "N", "S"]
    # `["S", "W"]` until Phase 17: the gridded wing (ruling 4) is 3.68 ft shallower and centred on
    # the main block, so the breakfast room in it reaches only the S boundary now
    # WP-19.1 (30 Nov 2026): `["S"]` -> `["N", "W"]`. The house is re-placed behind its porch, the
    # main block is 36.02 ft deep where it was 37.24, and the breakfast room is drawn in the
    # wing's north-west corner where it stood on the wing's south side. The property is unmoved
    # and is asserted first: E, the one face both readings admit, is not a face the placement
    # puts outside, so the terrace is still refused by name.
    # WP-19.1, round three (30 Nov 2026): `["N", "W"]` -> `["N"]`. The through passage is laid in
    # the centre on every candidate now, so a different candidate wins and the wing's three rooms
    # are re-placed with it (the main block's ground floor is the round-two one). The kitchen is
    # on the wing's south-west (22.05 x 13.58 at (-34, 7)), the pantry is in the north-west corner
    # and the breakfast room is beside it at (-27, 20.58), 15.05 x 9.42, reaching the wing's north
    # face alone. The sentence above that puts it in the north-west corner describes round one's house.
    assert "E" not in ref["terrace"]["outside"]
    assert sorted(ref["terrace"]["outside"]) == ["N"]
    # AND THE STRIP NO LONGER PUTS IT BACK, WHICH IS A FINDING AND NOT A BROKEN FIXTURE.
    # Measured on the merged tree, the one-rectangle reading refuses the terrace TOO, and by a
    # different route: it declares E/N/S, so WP-11.10's both-readings rule admits E alone (N and
    # S cancel), and the placement's `outside` is `['N']` here against `['S', 'W']` on the
    # container -- E is on neither, so the intersection is empty either way. On this branch's
    # parent the one-rectangle reading placed it. Main's WP-11.17 entrance anchor re-places that
    # house and the breakfast room stops reaching the east boundary. So the terrace is now
    # unplaceable on EVERY reading of this record, which is
    # `oq/the-terraces-declared-faces-were-written-for-a-house-its-room-has-left` reaching its
    # second reading -- and re-authoring the declared faces to place it is what that entry
    # forbids.
    one = _one_rectangle_solved()
    # WP-19.1 (30 Nov 2026): the one-rectangle reading places its entry porch through this pass
    # as the shipped one does; the terrace is the subject.
    # WP-19.1, round three (30 Nov 2026): the strip puts the terrace back, so the paragraph above
    # ("unplaceable on every reading of this record") is true of the trees up to round two and
    # false of this one. With the passage centred on the 63 ft front (x = 25.5 to 37.5) the
    # breakfast room is drawn in the north-east corner, at (54, 23.51), 9.0 x 13.52, and reaches
    # the east boundary. E is the one face both readings admit, so the terrace is placed on it.
    # Measured on the worktree of `32de6a2` and on a `git archive` of the round-two tree
    # `5f8a1e2`, the same reading refuses it (`outside` `["N"]` and `[]`). Nothing in the pass
    # changed between those trees and this one; the placement did. The shipped record still
    # refuses it, which is asserted above, so the two readings differ in the terrace as well as
    # in the footprint.
    _placed = {e["room"]: e for e in (one.get("appendages") or {}).get("placed", [])
               if e.get("kind") != "porch"}
    assert sorted(_placed) == ["terrace"] and _placed["terrace"]["wall"] == "E"
    assert (one.get("appendages") or {}).get("unplaced", []) == []
    # THE PREMISE THIS CONTROL IS ACTUALLY FOR: the strip must not be a no-op. It was asserted
    # through the terrace and cannot be any more, so it is asserted directly -- the stripped
    # record really is a different house from the shipped one.
    assert one["footprint"]["width_ft"] != sol["footprint"]["width_ft"], (
        "stripping the container left the same footprint, so every `_one_rectangle_solved()` "
        f"fixture below is a copy of the shipped record: {one['footprint']['width_ft']}")


# --------------------------------------------------------------- the door, which is the point

def test_the_terrace_door_is_placed_on_both_sides_of_the_record():
    """THE SPECIMEN MOVED AT WP-11.16 AND THE SUBJECT DID NOT. This read
    `tidewater-georgian-careful`, whose terrace is a named refusal now that its breakfast room
    stands in a west dependency (see PLACED/REFUSED above). `good-02` places one on its west
    face and is the same question: a seated appendage door is on BOTH records, at one position.

    Re-pointing rather than deleting is the point -- the behaviour is still real and still needs
    a guard; what is gone is one plan's luck."""
    sol = _solved(str(ROOT / "plans" / "reference" / "good-02-portico-library-house.json"))
    rooms = {r["id"]: r for lv in sol["levels"] for r in lv["rooms"]}
    d = next(x for x in rooms["family"]["doors"] if x["to"] == "terrace")
    assert "unplaced" not in d and d["wall"] == "W"
    # the other side of the same door, on the terrace's own record
    t = next(x for x in rooms["terrace"]["doors"] if x["to"] == "family")
    assert t.get("wall") == "E" and t["position_ft"] == d["position_ft"]
    # AND THE AUTHORED WINDOWS ON THAT WALL ARE NOT OVERWRITTEN, which is WP-6.2's rule and the
    # half this test kept. On `good-02` they cannot be seated -- a 6 ft double door leaves that
    # wall no 7 ft run for two 5 ft units -- so the record says UNPLACED WITH A REASON and the
    # declared `count` still reads what its author wrote. That is the rule working, not a gap.
    # NO PLAN IN THIS CORPUS now seats a terrace door and its authored windows on one wall: the
    # Tidewater was the only one, so the positions-avoid-the-door half is UNJUDGED and is said
    # here rather than quietly dropped.
    w = next(x for x in rooms["family"]["windows"] if x["wall"] == "W")
    assert w["count"] == 2, "a placement outcome has overwritten an authored window count"
    assert w.get("positions_ft") is None and "reason" in w["unplaced"]


def test_place_interior_reads_the_appendage_rects_and_rect_is_left_alone():
    """`_rect` has six other call sites and every one of them must go on seeing a terrace as
    unplaced. The rectangle is threaded into the ONE reader that needs it, on WP-11.9's
    `bounds=` precedent."""
    src = (ROOT / "build" / "openings.py").read_text()
    # the PARAMETER ORDER, not the literal line: WP-19.1 added `porches` after `appendages`
    import inspect
    assert list(inspect.signature(OP._place_interior).parameters)[:4] == [
        "level_rooms", "occupied", "report", "appendages"]
    assert "ra, rb = _r(a), _r(b)" in src
    assert src.count("def _rect(r):") == 1
    body = src[src.index("def _rect(r):"):src.index("def _shared(")]
    assert "appendage" not in body, "_rect learned about appendages; six readers now see one"


def test_the_pass_runs_before_the_level_loop():
    """FORCED, not tidy: `_place_interior` is the first pass inside the loop, so an
    appendage derived after it can never seat the door it exists for. `entrance_pass` runs
    last for the opposite reason -- it reads placed doors."""
    src = (ROOT / "build" / "openings.py").read_text()
    assert src.index("apx = _appd().appendage_pass(") < src.index('for _li, lv in enumerate(plan["levels"]):')
    assert src.index("apx = _appd().appendage_pass(") < src.index("th = _thresh().entrance_pass(")


# --------------------------------------------------------------- outside

def test_a_placed_at_grade_appendage_is_outside_for_the_reachability_walk():
    """A person standing on a terrace is outside the house, and `outside` was seeded from
    placed `to: "exterior"` doors alone. The guard is narrow and every clause is read off the
    record: PLACED (a refused appendage mints no way in), `at_grade`, and NOT `roofed`."""
    def _plan(**ap):
        return {
            "id": "t", "name": "t", "style": "tidewater-georgian",
            "footprint": {"width_ft": 20, "depth_ft": 20},
            "appendages": {"placed": [dict({"room": "yard", "at_grade": True, "roofed": False},
                                           **ap)], "unplaced": []},
            "levels": [{"index": 0, "rooms": [
                {"id": "yard", "type": "terrace", "name": "Yard", "width_ft": 10, "length_ft": 10,
                 "doors": [{"to": "kit", "width_ft": 3, "wall": "E", "position_ft": 5}]},
                {"id": "kit", "type": "kitchen", "name": "Kitchen", "width_ft": 20, "length_ft": 20,
                 "geometry": {"x_ft": 0, "y_ft": 0, "width_ft": 20, "depth_ft": 20, "area_sf": 400},
                 "doors": [{"to": "yard", "width_ft": 3, "wall": "W", "position_ft": 5}]}]}]}
    def _kinds(res):
        return {f.get("kind") for f in res["findings"] if f["layer"] == "drawn"}

    res = PC.check(_plan())
    assert res["drawn_summary"]["unreachable"] == [], "the terrace is not being read as outside"
    assert "no-outside" not in _kinds(res)
    assert "outside-is-only-an-appendage" in _kinds(res), (
        "the one way in is a terrace door and nothing says so")
    # A ROOFED appendage is a mass with a roof over it and must not let anyone in as a garden.
    # With it refused there is no outside at all, so the walk reports COULD NOT EVALUATE --
    # which is the honest verdict and NOT an empty `unreachable` standing for a pass.
    res = PC.check(_plan(roofed=True))
    assert "no-outside" in _kinds(res)
    assert "outside-is-only-an-appendage" not in _kinds(res)
    # nor one that is not at grade
    assert "no-outside" in _kinds(PC.check(_plan(at_grade=False)))
    # and an appendage that was REFUSED rather than placed mints no way in either
    pl = _plan()
    pl["appendages"] = {"placed": [], "unplaced": [{"room": "yard", "code": "no-door"}]}
    assert "no-outside" in _kinds(PC.check(pl))


def test_the_one_cause_of_twenty_seven_fatals_is_named_once_beside_them():
    """Seeding `outside` from a terrace clears one fatal on `tidewater-georgian-careful` and
    turns three COULD-NOT-EVALUATE verdicts into 27 `unreachable` fatals -- `good-02` 7,
    `good-04` 10, `good-07` 10 -- which is *unjudged is not passed* working, because those three
    plans have NO placed exterior door at all and the walk had nowhere to start. Every one of
    the 27 is true of the drawing. But ten fatals whose single cause is one missing front door
    is a report a reader has to reconstruct, so the cause gets its own line."""
    named = []
    for name, sol in _all():
        for f in PC.check(sol)["findings"]:
            if f.get("kind") == "outside-is-only-an-appendage":
                named.append(name)
    # THREE PLANS UNTIL WP-19.1 (30 Nov 2026), ONE SINCE. `good-02` and `good-04` each carry an
    # entry porch, and a placed porch is outside too: it is the way in, where a terrace is a
    # garden, so on those two the walk no longer starts at a terrace alone. `good-07` has no
    # porch and no placed outside door, and its row is unmoved.
    assert sorted(named) == ["good-07-diamond-plan-house.json"], named
    # AND THE NUMBER IS PINNED, because the report quotes it and a quoted number nothing holds
    # goes stale in silence. The first draft of that report said "26" -- the NET, one cleared
    # against twenty-seven created -- and published it as the number created. Both halves are
    # here so neither can be quoted for the other. `engine="heuristic"`, deterministic.
    per = {}
    for name, sol in _all():
        n = len([f for f in PC.check(sol)["findings"] if f.get("kind") == "unreachable"])
        if n:
            per[name] = n
    # 7 -> 4 AT WP-19.1: entered through its portico, three more rooms have a route
    assert per["good-02-portico-library-house.json"] == 4
    # 10 -> 7 AT WP-11.18. `good-04` names an entrance face, so `partition`'s closer-side rule
    # re-places it; three of its ten unreachable rooms get a door the placement can draw. Its
    # `outside-is-only-an-appendage` row above is UNMOVED, which is the half this test is about:
    # the plan still has no placed exterior door, so the walk still starts at the terrace.
    # `good-02`, which the entrance selector refuses, is unmoved at 7 -- the control.
    # AND 7 -> 4 AT WP-19.1, by its two porches
    assert per["good-04-rambling-porch-farmhouse.json"] == 4
    # 10 -> 4 AT WP-11.18, the same cause as `good-04` above and the largest movement in the
    # corpus: this plan's fatal count falls 13 -> 7 and its undrawable doors 17 -> 8. Its
    # `outside-is-only-an-appendage` row is likewise unmoved -- the cause is still named once
    # beside however many fatals it produces, which is what this test is for.
    assert per["good-07-diamond-plan-house.json"] == 4
    # 7 -> 10 AT THE 17 SEP MERGE, AND THE THREE ADDED ARE `landing`, `library` AND `stair`.
    # Attributed to ONE LINE by measurement rather than by reading: on main's tree, untouched,
    # with nothing changed but `hallbath.stacks_over` deleted from its own copy of the record,
    # this count goes 7 -> 10 and the three added are exactly those three. `geometry.bias` reads
    # `stacks_over` while the level is being SLICED, so the claim WP-13.5 withdrew -- because
    # the powder room is in a single-storey dependency where it can only ever read BROKEN -- is
    # still steering the placer. `oq/a-withdrawn-claim-still-steers-the-placer`. The other three
    # plans above are UNMOVED at 7, 7 and 4, which is what says this is one record's placement
    # and not the reachability walk changing.
    # 10 -> 6 AT PHASE 17 (29 Oct 2026): the gridded wing (ruling 4) re-places this one record and
    # `landing`, `library`, `powder` and `stair` regain a route; none is added. The other three
    # plans are unmoved, which is the control.
    # WP-19.1, round three (30 Nov 2026): 6 -> 4. The count stood at 6 through rounds one and two
    # (and on the control), with `chamber2`, `chamber3`, `hallbath`, `primary`, `primarybath` and
    # `upperpassage` named. The through passage is centred on every candidate now, a different
    # candidate wins, and the upper floor is re-placed: the landing (16.5, 20.6) stands against
    # the upper passage (16.5, 0, 15.59 x 20.6), so `landing-upperpassage` is drawn and the upper
    # passage and the principal chamber off it have a route. `chamber2`, `chamber3`, `hallbath`
    # and `primarybath` are left; none is added, and `butlers` is not among them. The other three
    # plans above are unmoved since round one.
    assert per["tidewater-georgian-careful.json"] == 4, (
        "9 when WP-11.10 measured it and 8 after; 7 at WP-11.16, which tagged the service "
        "programme into a west dependency and cleared `library`. `breakfast` left this list at "
        "WP-11.10 by the reachability ruling and NOT by seating the terrace door, and its "
        "terrace door is a refusal again -- the room is in the wing now. 8 AT WP-11.17, AND THE "
        "ONE THAT RETURNED IS `butlers`: stating the entrance front lays the entry porch as an "
        "anchor and the caller takes the first anchor that lays, so the W hyphen anchor that "
        "had been pulling the pantry onto the main block's shared face is pre-empted and its "
        "two doors stop being drawable. That is the package's stated cost, measured against "
        "serious 60 -> 55 and minor 111 -> 105 on the same record. AND 7 AGAIN AT WP-11.18, "
        "WHICH TOOK `butlers` BACK OFF IT: the hyphen anchor carries the neighbour's own extent "
        "now (`geometry.anchor_span`) and the entrance anchor is chained into a rest-rectangle "
        "rather than pre-empting it, so the pantry is drawn 7.00 x 12.00 -- its declared "
        "rectangle -- on the main block's west face, over 12.00 ft of the hyphen's 9.62-27.62 "
        "band against the 3.50 ft `openings.required_wall_ft` asks. Both its doors place. If "
        "this ever reads 8 again with `butlers` in the list, that is the band being lost and "
        "not a cost to re-pin")
    # and NOT on the Tidewater plan, which has a placed front door as well
    sol = _solved(str(ROOT / "plans" / "tidewater-georgian-careful.json"))
    assert not [f for f in PC.check(sol)["findings"]
                if f.get("kind") == "outside-is-only-an-appendage"]


# --------------------------------------------------------------- the disclosure

def test_the_ground_an_appendage_covers_is_beside_the_built_extent_and_not_in_it():
    """WP-11.9 ruling 2 put the lot cap on the BUILT EXTENT, elements only. An at-grade
    appendage is not an element, so it does not enter that figure -- and a terrace fourteen
    feet past the east wall while `fits_lot` reads green is the OQ 52 family wearing the
    safe-looking sign. Two questions, two numbers."""
    # RE-CUT AT THE MERGE OF THE TWO PHASE 11s (8 Sep 2026) and RE-POINTED AT WP-11.16. It
    # pinned the literals 60.0 and 74.0; main's WP-11.2 made the Tidewater house 63 ft wide, so
    # it was re-cut to read the footprint. WP-11.16 then tagged that house's service programme
    # into a west dependency, which makes its terrace a named refusal -- so the specimen is
    # `good-02`, whose terrace is placed on its WEST face. The property is unchanged and is the
    # whole subject: the built extent is the ELEMENTS and the appendage is BESIDE it.
    sol = _solved(str(ROOT / "plans" / "reference" /
                      "good-02-portico-library-house.json"))
    row = sol["geometry_report"]["lot_extent"]
    fw = float(sol["footprint"]["width_ft"])
    assert row["built_extent_width_ft"] == fw
    ag = row["at_grade"]
    assert ag["appendages"] == 1 and ag["in_the_built_extent"] is False
    # WP-19.1: this house's portico is placed by the same pass and is counted APART, under
    # `porches`. It is roofed ground and not at grade, and it stands on the front, inside the
    # block's own width: oq/a-porch-on-a-flank-is-roofed-ground-the-lot-cap-does-not-count
    assert row["porches"]["count"] == 1 and row["porches"]["in_the_built_extent"] is False
    assert row["porches"]["covered_width_ft"] == fw
    # the terrace's own DEPTH is what it adds across the width, read off the placed rectangle
    # rather than pinned: a literal here could only ever be bumped.
    dep = float(next(a for a in sol["appendages"]["placed"]
                     if a.get("kind") != "porch")["rect"]["width_ft"])
    assert ag["covered_width_ft"] == fw + dep, (
        "the terrace's depth is outside the built extent and inside the covered figure")
    assert ag["covered_width_ft"] > row["built_extent_width_ft"], (
        "two questions, two numbers -- a covered figure equal to the built extent has lost one")
    # AND THE TIDEWATER PLAN, WHOSE TERRACE IS REFUSED, CARRIES NO SUCH ROW -- a refusal must
    # not leave a covered figure behind it.
    solt = _solved(str(ROOT / "plans" / "tidewater-georgian-careful.json"))
    assert "at_grade" not in solt["geometry_report"]["lot_extent"]
    # and a plan with no appendage carries no such row
    sol2 = _solved(str(ROOT / "plans" / "spec-builder-colonial.json"))
    assert "at_grade" not in sol2["geometry_report"]["lot_extent"]


# --------------------------------------------------------------- the drawing

def test_both_renderers_read_the_record_and_derive_nothing():
    py = (ROOT / "build" / "render_plan.py").read_text()
    js = (ROOT / "workbench" / "app" / "src" / "sheet" / "Sheet.jsx").read_text()
    assert py.count("def appendage_rects(plan):") == 1
    assert 'out = appendage_rects(plan)' in py, "the plate is not sized to hold the appendage"
    assert 'data-appendage=' in py and 'data-appendage={ap.room}' in js
    # AND BOTH TAKE THE APPENDAGE INTO THE DOOR LOOKUP, in the same argument position. Without
    # it, `derive_openings`/`doors` find no room for a door the record says is SEATED and report
    # it undrawable: the record and the sheet holding two answers about one door.
    dj = (ROOT / "workbench" / "app" / "src" / "sheet" / "derive.js").read_text()
    # WP-11.14 RE-CUT THESE TWO FROM WHOLE SIGNATURE STRINGS TO THE PROPERTY THEY MEAN. They
    # pinned `"def derive_openings(rooms, W, H, tol=0.6, appendages=None):"` and its JS twin
    # verbatim, so adding an argument AFTER `appendages` -- which is what WP-11.14 did, to teach
    # the drawing about massing elements -- broke a guard that has nothing to do with elements.
    # The property is that both take `appendages` at the same ORDINAL, which is what "the same
    # argument position" in the comment above says. Third instance of a guard reading a literal
    # rather than a property in two packages; the others are named in CLAUDE.md.
    import inspect
    RP = _mod("render_plan")
    py_params = list(inspect.signature(RP.derive_openings).parameters)
    assert py_params[:4] == ["rooms", "W", "H", "tol"] and py_params[4] == "appendages", (
        f"derive_openings takes {py_params}; `appendages` must stay the fifth")
    m = re.search(r"export function doors\(([^)]*)\)", dj)
    assert m, "derive.js no longer exports doors()"
    js_params = [q.split("=")[0].strip() for q in m.group(1).split(",")]
    assert js_params[:4] == ["rooms", "W", "H", "tol"] and js_params[4] == "appendages", (
        f"doors() takes {js_params}; the two renderers disagree about the argument order")
    # WP-14.6's second audit lifted the sheet's appendage reading into derive.js
    # (`levelAppendages`, `appendageRects`), because the census's reader of the bench
    # (tests/js/bench_marks.mjs) passed `null` here while the sheet passed the placed appendages
    # -- a copy of the sheet that had drifted from it. Both read those two functions now, and
    # these lines read the lift rather than the inline spelling it replaced; the behaviour is
    # held by workbench/app/src/benchSheet.test.mjs (E1).
    assert re.search(r"for \(const a of appendages \|\| \[\]\) if \(!idx\.has\(a\.id\)\) "
                     r"\{ idx\.set\(a\.id, a\);", dj), "the door lookup does not take the appendages"
    assert "const drs = doors(rooms, W, H, 0.6, appendageRects(appendages), elBounds);" in js
    # Neither renderer may decide a face or a size: those are the record's. Scoped to the
    # appendage block in each file rather than to the whole of it -- `render_plan.py` reads
    # `exterior_walls` legitimately for the openings it derives, and a whole-file assertion
    # here would have been a guard that could only ever have been deleted.
    py_block = py[py.index("def appendage_rects(plan):"):py.index("def threshold_rects(plan):")]
    py_draw = py[py.index('data-appendage="'):]
    py_draw = py_draw[:py_draw.index("for st in ((plan.get(\"threshold\")")]
    js_block = js[js.index("{appendages.map((ap, i) => ("):]
    js_block = js_block[:js_block.index("{levelIndex === 0 && ((placement?.threshold?.steps)")]
    dj_block = dj[dj.index("export function levelAppendages("):dj.index("export function doors(")]
    for src, where in ((py_block, "render_plan.appendage_rects"), (py_draw, "render_plan draw"),
                       (js_block, "Sheet.jsx"), (dj_block, "derive.js levelAppendages/appendageRects")):
        for banned in ("exterior_walls", "OPPOSITE", "width_ft / 2 +"):
            assert banned not in src, f"{where} is deriving what the record already states"
    assert "const appendages = levelAppendages(placement, levelIndex);" in js
    assert re.search(r"return \(\(placement\?\.appendages\?\.placed\) \|\| \[\]\)"
                     r"\.filter\(\(a\) => \(a\.level \?\? 0\) === levelIndex\);", dj_block), (
        "the JS draws every appendage on every plate")
    assert "...appendages.map((a) => a.rect)," in js, "the JS plate is not sized for it"


def test_derive_openings_draws_a_door_to_an_appendage_and_refuses_it_without_one():
    """THE DEFECT THIS BRANCH REMOVES, AND IT WAS FOUND BY LOOKING AT THE SHEET. The pass seated
    `family`→`terrace` on `good-02` and the plate went on printing it under *"6 DECLARED DOOR(S)
    WITHOUT A DRAWABLE OPENING … FAMILY–TERRACE"* — because `derive_openings` builds its lookup
    from rooms carrying `geometry`, and an appendage's room deliberately carries none. The record
    said seated and the drawing said undrawable: two records of one door, WP-6.1's own finding.

    HAND-BUILT rather than driven off `tests/fixtures/sheet_symbols/`, and the reason is on the
    record: that fixture predates this pass, and its own README says regenerating it re-solves the
    placement — eight hundred lines of solver noise for a branch two rectangles prove.
    `workbench/app/src/derive.test.mjs` carries the same numbers on the JavaScript side."""
    RP = _mod("render_plan")
    rooms = [{"id": "kit", "type": "kitchen", "name": "Kitchen", "exterior_walls": ["E"],
              "geometry": {"x_ft": 0, "y_ft": 0, "width_ft": 20, "depth_ft": 20, "area_sf": 400},
              "doors": [{"to": "yard", "width_ft": 3, "wall": "E", "position_ft": 10}]}]
    yard = {"yard": {"x_ft": 20, "y_ft": 4, "width_ft": 12, "depth_ft": 12}}

    without = RP.derive_openings(rooms, 20, 20)
    assert without["interior"] == []
    assert [u["reason"] for u in without["undrawable"]] == [
        "the other room is not placed on this level"]

    got = RP.derive_openings(rooms, 20, 20, appendages=yard)
    assert got["undrawable"] == []
    assert len(got["interior"]) == 1
    d = got["interior"][0]
    assert d["horiz"] is False and d["at_ft"] == 20 and d["pos_ft"] == 10.0
    assert d["swing_positive"] is True, "the swing reads the appendage rectangle"
    # and the shipped plates say it: the two plans whose terrace door was refused report one
    # fewer undrawable door than they did, and neither names the terrace any more
    # RE-DERIVED AT WP-11.16: the Tidewater count is 6, not 13 -- tagging the service programme
    # into a dependency re-placed every ground room. `good-02` is unmoved at 5.
    # AND AT WP-11.17: 6 -> 12, AND THAT IS THE PACKAGE'S LARGEST SINGLE COST. Stating the
    # entrance front lays the entry porch as an anchor on the S face, and the caller takes the
    # FIRST anchor that lays -- so the W hyphen anchor that had been pulling the butler's pantry
    # onto the main block's shared face is pre-empted and the doors through it stop being
    # drawable. Measured on this record, doors the placement cannot draw: 12 with the hyphen
    # anchor alone (and the house drawn back to front), 18 with neither, 23 with the entrance
    # anchor. Three ways of holding both were built and measured and all three were worse --
    # `geometry._partial_flank`'s docstring carries the numbers. `good-02` is unmoved at 5
    # because its record does not decide which of its two front rooms is the entrance, so it
    # gets no anchor at all; that it is unmoved here is the same control the corpus digests
    # carry, in a different instrument.
    # AND AT WP-11.18: 12 -> 10 on the Tidewater record. Stating the hyphen anchor's BAND puts
    # the butler's pantry back on the main block's west face opposite the hyphen -- drawn at its
    # declared 7 x 12 rather than the 184 sf strip that used to buy those doors -- so
    # `butlers`-`backhall` and `butlers`-`dining` become drawable. The ladder in full, on this
    # record: 12 with the hyphen anchor alone and the house drawn back to front, 18 with neither,
    # 23 with the entrance anchor alone (WP-11.17), 10 with both stated (WP-11.18). `good-02` is
    # unmoved at 5 for the same reason as ever -- its record does not decide which of its two
    # front rooms is the entrance, so it gets no anchor and this package cannot reach it.
    # 10 -> 12 AT THE 17 SEP MERGE on the Tidewater plan, and `good-02` UNMOVED at 5 -- which is
    # the control, because the entrance selector does not reach that record. A third value:
    # main 10, this branch 7, merged 12. The six added are `passage-dining`, `passage-library`,
    # `passage-stair`, `upperpassage-chamber3`, `upperpassage-hallbath` and `chamber3-cl3`, and
    # `landing-upperpassage` left; the three rooms that lost their reachability in the row above
    # are the stair, the library and the landing, so a door to each is undrawable here. Same
    # cause, same one deleted record line: `oq/a-withdrawn-claim-still-steers-the-placer`.
    # 12 -> 11 AT PHASE 17 (29 Oct 2026), AND THE NET HIDES SUBSTITUTIONS: the gridded wing
    # (ruling 4) makes `backhall-cellarstair`, `backhall-powder`, `kitchen-pantry`, `passage-dining`,
    # `passage-library`, `passage-stair` and `upperpassage-chamber2` drawable, and `backhall-kitchen`,
    # `cellarstair-kitchen`, `drawing-dining`, `dressing-primarybath`, `landing-upperpassage` and
    # `primary-primarybath` undrawable. Seven out, six in, on one record; `good-02` unmoved at 5.
    # WP-19.1 (30 Nov 2026): 11 -> 5 on the Tidewater record, the figure that package's report
    # publishes. The porch is outside the block and the passage runs from the front wall to the
    # rear, so the rooms off it share wall with it again. The five left are `butlers-backhall`,
    # `backhall-kitchen`, `breakfast-terrace`, `landing-upperpassage` and `upperpassage-chamber3`.
    # `good-02` reads 5 again and is no longer the control: it carries a portico, so it was
    # re-placed too and its five are a different five.
    # WP-19.1, round two (30 Nov 2026): 5 -> 10 on the Tidewater record, against the control's 11,
    # and the paragraph above describes a placement that has since moved. The slab beside the
    # through passage is filled to what it can hold, so the dining room is 16.5 x 24.02 on the W
    # and N walls and the drawing room is across the passage from it. Listed on this tree, ground:
    # `drawing-dining`, `backhall-kitchen` and `cellarstair-kitchen` (no shared wall),
    # `butlers-backhall` (2.0 ft shared, the leaf needs 3.5) and `breakfast-terrace` (the terrace
    # is refused); upper: `landing-upperpassage`, `upperpassage-chamber3`, `upperpassage-hallbath`,
    # `upperpassage-linen` and `chamber2-cl2`. Seven of the ten are on the control's list too.
    # `good-02` is unmoved since round one at 5.
    # WP-19.1, round three (30 Nov 2026): 10 -> 11 on the Tidewater record, the control's count
    # with a different list. The passage is centred on every candidate, a different candidate
    # wins, and the wing and the upper floor are re-placed (the main block's ground floor is
    # round two's). Against round two's ten: `cellarstair-kitchen` and `landing-upperpassage`
    # became drawable; `primary-dressing`, `primary-primarybath` and `upperpassage-chamber2` (no
    # shared wall) became undrawable; and `upperpassage-chamber3` is undrawable for a different
    # reason (2.6 ft shared, the leaf needs 3.7). Listed on this tree, ground: `drawing-dining`,
    # `backhall-kitchen`, `butlers-backhall`, `breakfast-terrace`; upper: `chamber2-cl2`,
    # `primary-dressing`, `primary-primarybath`, `upperpassage-chamber2`, `upperpassage-chamber3`,
    # `upperpassage-hallbath`, `upperpassage-linen`. `good-02` is unmoved at 5.
    for pf, n in ((ROOT / "plans" / "tidewater-georgian-careful.json", 11),
                  (ROOT / "plans" / "reference" / "good-02-portico-library-house.json", 5)):
        sol = _one_rectangle_solved() if pf is None else _solved(str(pf))
        fp = sol["footprint"]
        apx = {}
        for a in sol["appendages"]["placed"]:
            apx.setdefault(a.get("level", 0), {})[a["room"]] = a["rect"]
        und = []
        for i, lv in enumerate(sol["levels"]):
            if not any(r.get("geometry") for r in lv["rooms"]):
                continue
            und += RP.derive_openings(lv["rooms"], fp["width_ft"], fp["depth_ft"],
                                      appendages=apx.get(lv.get("index", i)))["undrawable"]
        assert len(und) == n, [f'{u["from"]}-{u["to"]}' for u in und]
        # SCOPED AT WP-11.16, because the clause stopped being true of both plans and for a
        # reason that is not this pass's. The Tidewater terrace is REFUSED now (its breakfast
        # room stands in the west dependency, so no face both readings admit is outside), and a
        # door to a room with no rectangle is correctly undrawable -- which is the OTHER half of
        # this very test, three assertions above. The claim being guarded is that a PLACED
        # appendage's door is drawable, so it is asserted where there is one.
        # WP-19.1 (30 Nov 2026): `placed` holds the house's entry porch too, so "has a placed
        # appendage" would be true of the Tidewater record whose terrace is refused. The branch
        # reads the terrace itself, and both branches are asserted to be reached.
        _terrace_placed = [a for a in sol["appendages"]["placed"] if a["room"] == "terrace"]
        assert bool(_terrace_placed) == (pf.name.startswith("good-02")), (
            "the specimens swapped: one plan must place its terrace and the other refuse it")
        if _terrace_placed:
            assert not [u for u in und if "terrace" in (u["from"], u["to"])]
        else:
            assert [u for u in und if "terrace" in (u["from"], u["to"])], (
                "a refused appendage's door must still be reported undrawable, not dropped")


def test_the_appendage_is_drawn_open_and_not_as_a_mass():
    """An at-grade appendage is a FLOOR: the paper is the terrace, exactly as the paper is
    every room. Giving it the wall's body would say the house is that shape, which is the one
    thing `rooms/terrace.json`'s own note is at pains to deny."""
    RP = _mod("render_plan")
    # SPECIMEN MOVED AT WP-11.16 (see PLACED/REFUSED above): the Tidewater terrace is a named
    # refusal now, so it draws no appendage at all. `good-02` places one and asks the same
    # question of the pen.
    sol = _solved(str(ROOT / "plans" / "reference" /
                      "good-02-portico-library-house.json"))
    out = ROOT / "tests" / "_tmp_appendage.svg"
    try:
        RP.render(sol, str(out))
        svg = out.read_text()
    finally:
        out.unlink(missing_ok=True)
    assert svg.count('data-appendage="terrace"') == 1
    # two since WP-19.1: the terrace and this house's portico, both drawn open
    assert svg.count('<rect class="ap"') == 2
    assert svg.count('data-appendage="portico"') == 1
    assert ">TERRACE<" in svg, "the appendage is drawn without its name"
    # `.ap` is the fine pen with no fill -- not poché, which is what `.st` (the stoop) takes
    style = svg[svg.index("<style>"):svg.index("</style>")]
    ap = [ln for ln in style.split("}") if ".ap{" in ln][0]
    assert "fill:none" in ap and "poche" not in ap.lower()
    assert "var(--lw" not in ap


def test_the_appendage_rect_is_inside_the_drawn_plate():
    """WP-11.4's own lesson: a thing outside the block that the plate was not sized for
    leaves the sheet with no error anywhere."""
    import re
    RP = _mod("render_plan")
    # SPECIMEN MOVED AT WP-11.16, and the face relation is now read rather than assumed. This
    # asserted `x_ft == footprint width`, which is the EAST-face case; `good-02`'s terrace is on
    # the WEST, at x -10.0, so the property is that the rectangle ABUTS the face the record
    # states -- one of the block's two vertical faces, not a particular one.
    sol = _solved(str(ROOT / "plans" / "reference" /
                      "good-02-portico-library-house.json"))
    # the terrace's rectangle; WP-19.1 places this house's portico through the same list
    _terr = [a for a in sol["appendages"]["placed"] if a.get("kind") != "porch"]
    assert len(RP.appendage_rects(sol)) == 2 and len(_terr) == 1
    rects = [r for r in RP.appendage_rects(sol)
             if (r["x_ft"], r["y_ft"]) == (_terr[0]["rect"]["x_ft"], _terr[0]["rect"]["y_ft"])]
    assert len(rects) == 1
    wall = _terr[0]["wall"]
    fw = float(sol["footprint"]["width_ft"])
    assert wall in ("E", "W"), "this specimen is a side terrace; the depth runs across x"
    near = rects[0]["x_ft"] + rects[0]["width_ft"] if wall == "W" else rects[0]["x_ft"]
    assert near == (0.0 if wall == "W" else fw), (
        f"the terrace does not abut the block's {wall} face: {rects[0]}")
    assert rects[0]["width_ft"] == float(_terr[0]["rect"]["width_ft"])
    assert rects[0]["area_sf"] == round(rects[0]["width_ft"] * rects[0]["depth_ft"])
    # AND THE DRAWN MARK IS ON THE PLATE, which is the question `appendage_rects` exists to
    # answer. Reading the function's return would pass with the call removed from `_pts`.
    out = ROOT / "tests" / "_tmp_appendage_plate.svg"
    try:
        RP.render(sol, str(out))
        svg = out.read_text()
    finally:
        out.unlink(missing_ok=True)
    vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', svg).group(1).split()]
    m = re.search(r'<rect class="ap" x="([-0-9.]+)" y="([-0-9.]+)" '
                  r'width="([0-9.]+)" height="([0-9.]+)"', svg)
    assert m, "the appendage is not drawn"
    x, y, w, h = (float(g) for g in m.groups())
    assert vb[0] <= x and x + w <= vb[0] + vb[2] + 0.6, (
        f"the terrace runs off the plate: {x}+{w} against a viewBox of {vb}")
    assert vb[1] <= y and y + h <= vb[1] + vb[3] + 0.6
    # AND THE PLATE'S OWN SCHEDULE SAYS THE TERRACE DOOR IS DRAWN. `render()` has to hand the
    # appendages to `derive_openings`, and a test reading only `derive_openings` passes with that
    # call site reverted — measured, on the first mutation pass.
    # RE-DERIVED AT WP-11.16 with the specimen: `good-02` reports 5, and the number is read off
    # the record rather than pinned, because what this asserts is that the PLATE and the RECORD
    # agree -- a literal would go stale on any placement change and say nothing about that.
    apx = {}
    for ap_ in sol["appendages"]["placed"]:
        apx.setdefault(ap_.get("level", 0), {})[ap_["room"]] = ap_["rect"]
    want = 0
    for i, lv in enumerate(sol["levels"]):
        if not any(r.get("geometry") for r in lv["rooms"]):
            continue
        want += len(RP.derive_openings(lv["rooms"], sol["footprint"]["width_ft"],
                                       sol["footprint"]["depth_ft"],
                                       appendages=apx.get(lv.get("index", i)))["undrawable"])
    line = re.search(r">(\d+) DECLARED DOOR\(S\) WITHOUT A DRAWABLE OPENING", svg)
    assert line and int(line.group(1)) == want, (
        "the schedule reports a different number of undrawable doors than the record does")
    tail = svg.split("DRAWABLE OPENING", 1)[1][:600]
    assert "TERRACE" not in tail, "the plate still calls the placed terrace door undrawable"


# --------------------------------------------------------------- the guarantee

# RE-DERIVED AT THE MERGE OF THE TWO PHASE 11s (8 Sep 2026), and it moved for a reason that is
# neither branch's alone. Measured on `git archive` checkouts of both parents and on the merged
# tree: this branch alone 151126d0269bbc61, main alone f9581168be01a1b5, merged
# 68b102ff6a724e47 -- a third value, because the FOOTPRINTS are main's (WP-11.2's massing bay
# count and centre-bay parity: the Tidewater 60.0 x 40.08 -> 63 x 38.17 on all sixteen plans)
# and the ROOM RECTANGLES inside them are this branch's (WP-11.7/11.8's proportion band as the
# first key of the candidate acceptance). Both are ruled packages and both compose; a merged
# digest equal to either parent's would have meant one side had been silently dropped.
# RE-DERIVED AT WP-11.16, AND THE MOVEMENT IS ATTRIBUTED RATHER THAN ACCEPTED. Tagging
# `tidewater-georgian-careful` re-places its ground floor, so this figure had to move -- what
# had to be PROVED is that nothing else did. Measured per plan on a `git worktree` of the
# parent commit and on the working tree: of the sixteen, exactly ONE digest differs and it is
# the tagged plan. A corpus digest is a single number over sixteen houses, so a movement in it
# says nothing about which one moved; the per-plan pass is what makes it evidence.
# AND RE-DERIVED AT WP-11.17, WHERE SIX OF SIXTEEN MOVED AND THE SIX ARE NAMED. That package
# states the entrance front as an anchor -- the room that must stand on it is placed against it
# rather than left to a guillotine that does not know the face matters -- and
# `geometry.entrance_anchors` reaches exactly the plans whose record decides the question:
# `tidewater-georgian-careful`, `spec-builder-colonial`, `good-01`, `good-03`, `good-04` and
# `good-07`. Re-derived PER PLAN on a `git worktree` of the parent commit `b6c7773`: those six
# differ and the other ten are byte-identical, INCLUDING `good-02-portico-library-house`, the
# plan whose portico and foyer the selector refuses to choose between -- which is the sharpest
# evidence the refusal is real rather than a silence.
# RE-PINNED AT WP-11.18 with `tests/test_elements.py`'s copy, per plan on a `git worktree` of
# `a0ae8b7`: six of sixteen differ and they are the six that name an entrance face.
# THE SECOND COPY OF THIS CONSTANT (`tests/test_elements.py` holds the other), re-derived at
# the 17 SEP merge by the same harness, proved against both parents first. Per plan it differs
# from main on 1 of 16 and from this branch on 6; the accounting is written out beside the copy
# in `test_elements.py`. Two files holding one number is a second spelling and is named here
# rather than left for a reader to find: they must move together.
# RE-DERIVED AT PHASE 17 (29 Oct 2026, WP-17.4, ruling 4): the derived service wing is stated on the whole-foot
# grid (27 x 23 ft where the two-quantum allowance made it 27 x 26.68; the hyphen 16 ft for 18). Measured
# per plan against the parent commit `6fcc665` on the search engine: 15 of the 16 shipped placements are
# byte-identical and the sixteenth is `plans/tidewater-georgian-careful.json`, the one tagged record.
# WP-19.1 (30 Nov 2026): d35a1ff2d00dfce5 -> 1aac081038508e91, with `tests/test_elements.py`'s
# copy. An entry porch takes no rectangle in the block now and the room behind it is anchored on
# the entrance front. Re-derived per plan against a worktree of the parent commit `32de6a2`, which
# reproduced the old pin first: eleven of sixteen placements differ, exactly the eleven plans with
# an entry-porch room, and bad-03, bad-06, good-03, good-05 and good-07 are byte-identical. The
# terrace pass still writes nothing to a room; what moved the placement is the porch.
# WP-19.1, round two (30 Nov 2026): 1aac081038508e91 -> ffac22fbf727bb70, with
# `tests/test_elements.py`'s copy. The slab beside a through passage is filled to what it can
# hold. Re-derived per plan twice. Against a `git archive` of `4f09b7a`, which reproduced
# 1aac081038508e91 first: one placement of sixteen differs, `tidewater-georgian-careful`, the
# only shipped record whose passage runs through. Against the worktree of `32de6a2`, which
# reproduced d35a1ff2d00dfce5: the same eleven plans with an entry-porch room differ and the
# same five are byte-identical.
# WP-19.1, round three (30 Nov 2026): ffac22fbf727bb70 -> 9deb48bc391bd77b, with
# `tests/test_elements.py`'s copy. Where the diagram wants a centre bay the through passage is
# laid in the centre on every candidate, so on the one shipped record with a through passage a
# different candidate wins. Re-derived per plan twice. Against a `git archive` of the round-two
# tree `5f8a1e2`, which reproduced ffac22fbf727bb70 first: one placement of sixteen differs,
# `tidewater-georgian-careful` (its wing and its upper floor; the main block's ground floor is
# the same). Against the worktree of `32de6a2`, which reproduced d35a1ff2d00dfce5: the same
# eleven plans with an entry-porch room differ and the same five are byte-identical.
CORPUS_PLACEMENT_SHA = "9deb48bc391bd77b"   # was ffac22fbf727bb70, 1aac081038508e91, and d35a1ff2d00dfce5 before WP-19.1


def test_placing_the_terrace_moved_no_shipped_placement():
    """THE GUARANTEE. Measured on a `git archive HEAD` checkout before the package and on the
    working tree after it. The appendage pass runs inside `openings.place()`, which runs after
    both engines have finished, and it writes nothing to a room -- so a movement here is a
    defect and not a trade. `tests/test_elements.py` carries the same pin and the openings one
    beside it, which this package moves on purpose."""
    h = hashlib.sha256()
    for pf in _plans():
        d = json.loads(pathlib.Path(pf).read_text())
        if "levels" not in d:
            continue
        sol = _solved(pf)
        geo = [(lv.get("index"), r["id"], r.get("geometry"))
               for lv in sol["levels"] for r in lv["rooms"]]
        h.update(json.dumps(geo, sort_keys=True).encode())
        h.update(json.dumps(sol.get("footprint"), sort_keys=True).encode())
    assert h.hexdigest()[:16] == CORPUS_PLACEMENT_SHA


def test_every_definition_this_package_added_landed_once():
    """WP-11.9 left TWO `def multi_element_disclosure`s in one file, new above old, and Python
    took the last: the record went on carrying the old text under the new docstring while the
    edit had unambiguously landed. Assert that an edit landed, and assert it landed ONCE."""
    for fn, src in (("appendage_pass", (ROOT / "build" / "appendages.py").read_text()),
                    ("served_face", (ROOT / "build" / "appendages.py").read_text()),
                    ("appendage_rects", (ROOT / "build" / "render_plan.py").read_text()),
                    ("_disclose_at_grade", (ROOT / "build" / "geometry.py").read_text())):
        assert src.count(f"def {fn}(") == 1, f"{fn} is defined more than once"
    js = (ROOT / "workbench" / "app" / "src" / "sheet" / "Sheet.jsx").read_text()
    assert js.count("const appendages =") == 1
