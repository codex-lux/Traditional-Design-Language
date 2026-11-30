#!/usr/bin/env python3
"""axis.py — the centre line, the bay a door stands in, and the mirror about it (WP-11.3).

`build/plan_check.py` says it in its own comment: *"There is no axis vocabulary anywhere in this
codebase."* This file is that vocabulary, in ONE place, read by the critic and by both engines.

What it is for. `docs/reports/tidewater-layout-diagnosis-2026-09-04.md` B1: the sheet's "centre
passage" was the whole WEST bay of a six-bay house, and the one executable rule the corpus has
about a passage — its width as a share of the facade, 0.18 to 0.27 — PASSED it, at 11/60 = 0.183,
because that rule measures the passage's WIDTH and not its PLACE. Nothing anywhere could see that
a centre passage was in an end bay, that a front door was in no middle bay, or that a six-bay
front has no middle bay to put one in.

THE TOLERANCE, AND ITS STANDING. Half a bay module for the passage's centreline; NONE for the
door's bay. Ruled by Lucas on 4 September 2026 and **editorial**: no source states it. It is
chosen so that the period's own *"slightly off-center"* passages are admitted — Westover's and
Wilton's, where the off-centre passage makes one pair of rooms larger than the other, which every
survey of those houses records as a deliberate asymmetry — and a passage in an end bay is not. The
door's bay carries no tolerance because a door is in a bay or it is not.

EVERY FUNCTION HERE RETURNS COULD NOT EVALUATE RATHER THAN A ZERO. A plan whose passage reaches
the boundary at only one end has no through-axis, and a house with an even bay count has no middle
bay: in both cases the question does not arise, and the corpus's fourth state is what says so. A
zero here would read as "on the axis" and "in the centre bay", which are the two claims this file
exists to stop anyone making by accident.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))
import modcache  # noqa: E402

# `build/elements.py` is the ONE reader of which massing element a room stands in, and it is a
# pure leaf (it imports `math` and nothing else), so loading it here closes no cycle. Every layer
# that has learned about massing elements since WP-11.9 reads it -- `openings.py`, `structure.py`,
# `export_ifc.py`, `render_plan.py` -- and this file is the next one. Do not re-derive
# containment anywhere in this module; that is the defect WP-11.15 found spelled five ways.
EL = modcache.load("elements", os.path.join(ROOT, "build", "elements.py"))

# The entrance front's default. `context.entrance_faces` states it per plan; south is the
# convention every renderer in this tree already draws to (x east, y north, origin at the
# building's south-west corner).
DEFAULT_FRONT = "S"

# The passage's centreline may sit this far from the footprint's, in bay modules. Editorial,
# ruled 4 Sep 2026, and marked as judgment wherever it is reported. See the module docstring.
CENTRE_TOL_BAYS = 0.5


def front_of(plan):
    return ((plan.get("context") or {}).get("entrance_faces") or DEFAULT_FRONT).upper()


def axis_runs_x(front):
    """The axis of a house entered on its south or north front runs in X: the centre line is a
    constant x, and everything mirrors left to right about it."""
    return front in ("S", "N")


def footprint_centre(plan):
    """The centre of the MAIN BLOCK, and that qualifier matters on a multi-element house: a
    dependency's rooms sit outside `footprint.width_ft`, and a centre line taken over the built
    extent would move with the wing. `geometry_report.multi_element` names the layers that read
    the main block as the whole building AND SHOULD NOT (six at WP-10.1, two after WP-11.6's
    layers 1-4); this one reads it ON PURPOSE and is not in that list. The count is deliberately
    not repeated here -- it fell twice while this sentence said six."""
    fp = plan.get("footprint") or {}
    w, d = fp.get("width_ft"), fp.get("depth_ft")
    if w is None or d is None:
        return None
    return {"x_ft": w / 2.0, "y_ft": d / 2.0}


def bay_of(pos_ft, plan):
    """Which bay a position on the entrance front stands in, 0-based from the west, or None
    where the footprint does not state a bay grid."""
    fp = plan.get("footprint") or {}
    bay, bays = fp.get("bay_module_ft"), fp.get("bays")
    if not bay or not bays or pos_ft is None:
        return None
    i = int(pos_ft // bay)
    return max(0, min(int(bays) - 1, i))


def centre_bay(plan):
    """The index of the middle bay, or None where there is not one.

    An EVEN bay count has no middle bay, and that is the finding rather than an error: a
    five-bay Georgian's one non-negotiable move is the door in the centre with two windows
    either side, and six bays cannot carry it. WP-11.2 made the placer keep an odd count where
    the diagram asks for one; this says what to do when it could not."""
    bays = (plan.get("footprint") or {}).get("bays")
    if not bays:
        return None
    bays = int(bays)
    if bays % 2 == 0:
        return None
    return (bays - 1) // 2


def through_axis(room):
    """The pair of opposite walls a circulation room reaches with a placed exterior opening,
    or None. Copied in SPIRIT from `plan_check`'s `_reaches_outside` and deliberately not in
    code: that one asks whether you can get OUT (it follows a door into a porch that has its
    own exterior door), which is a question about walking, and this asks whether the room
    itself spans the block, which is a question about geometry."""
    walls = set()
    for d in (room.get("doors") or []):
        # WP-19.1: a door onto an appended porch reaches the outside on its own wall
        if (d.get("to") == "exterior" or d.get("outward")) and not d.get("unplaced") \
                and d.get("wall"):
            walls.add(d["wall"])
    for w in (room.get("windows") or []):
        # a partly seated window reaches its wall with the units it seated (WP-15.8's audit)
        if w.get("wall") and (not w.get("unplaced") or w.get("positions_ft")):
            walls.add(w["wall"])
    for a, b in (("N", "S"), ("E", "W")):
        if a in walls and b in walls:
            return (a, b)
    return None


def spine(plan, level=0, C=None):
    """The circulation room this house is organised on, and where its centre line falls.

    Returns a dict with `room`, `centre_ft`, `off_ft`, `tol_ft` and `verdict`, or a dict whose
    `verdict` is `could-not-evaluate` and whose `why` says which of the three reasons applies:
    no placed circulation room, no footprint, or no room spanning the block."""
    fp = plan.get("footprint") or {}
    centre = footprint_centre(plan)
    bay = fp.get("bay_module_ft")
    if centre is None or not bay:
        return {"verdict": "could-not-evaluate",
                "why": "the placement states no footprint with a bay module"}
    runs_x = axis_runs_x(front_of(plan))
    # THE SPINE IS THE MAIN BLOCK'S, AS ITS CENTRE LINE IS (WP-15.8's audit pass). Every room on
    # the level was a candidate, so once a partly seated window counted as reaching its wall, the
    # Tidewater back hall -- the HYPHEN, a massing element of its own, spanning its own 18 ft
    # depth -- became the house's through-axis and was convicted of standing 26 ft off the main
    # block's centre line. `front_openings`' filter, for `front_openings`' reason (WP-13.8): a
    # room in another element, or in none, is not on the main block's axis.
    els = EL.elements(plan)
    best = None
    for lv in plan.get("levels", []):
        if (lv.get("index") or 0) != level:
            continue
        for r in lv.get("rooms", []):
            g = r.get("geometry")
            if not g:
                continue
            if not EL.in_main_block(plan, r, els):
                continue
            if C is not None:
                fc = ((C.get("rooms") or {}).get(r.get("type")) or {}).get("function_class")
                if fc != "circulation":
                    continue
            elif "passage" not in (r.get("type") or ""):
                continue
            if not through_axis(r):
                continue
            # the longest spanning circulation room is the spine where a house has two
            extent = g["depth_ft"] if runs_x else g["width_ft"]
            if best is None or extent > best[0]:
                cl = g["x_ft"] + g["width_ft"] / 2.0 if runs_x else g["y_ft"] + g["depth_ft"] / 2.0
                best = (extent, r, cl)
    if best is None:
        return {"verdict": "could-not-evaluate",
                "why": "no placed circulation room reaches the boundary at both ends, so the "
                       "house has no through-axis to be off"}
    _, room, cl = best
    want = centre["x_ft"] if runs_x else centre["y_ft"]
    off = abs(cl - want)
    tol = bay * CENTRE_TOL_BAYS
    return {"verdict": "on-centre" if off <= tol else "off-centre",
            "room": room["id"], "name": room.get("name") or room["id"],
            "centre_ft": round(cl, 2), "footprint_centre_ft": round(want, 2),
            "off_ft": round(off, 2), "tol_ft": round(tol, 2),
            "tol_basis": "half a bay module — editorial, ruled 4 Sep 2026, no source states it"}


def front_openings(plan, level=0):
    """Every placed opening on the MAIN BLOCK's entrance front, one level, west to east.

    An opening the placement could not place is NOT here and is counted separately: the
    elevation shows what was drawn, and a declared window that is not on the wall is not on the
    facade. That count is the sheet's `windows` disclosure (WP-11.1) and this returns it so a
    caller cannot mistake a short list for a sparse facade.

    THE POPULATION IS THE MAIN BLOCK'S, AND THAT QUALIFIER IS THE WHOLE OF WP-13.8. This swept
    every room on the level with no element filter of any kind, so the moment WP-13.5 gave
    `plans/tidewater-georgian-careful.json` a west dependency, that wing's four south-facing
    openings joined the main block's front -- at x -27.9, -18.4, -14.4 and -10.4 on a block that
    starts at 0. `mirror` then reflected each about `footprint_centre` (22.5 ft), found its twin
    would have to stand at 55 to 73 ft on a 45 ft block, and returned all four as `unmatched`;
    `elevation.py` turns that count into
    `count_of_openings_without_a_mirror_twin_about_the_facade_centreline`, which
    `faults/one-bay-symmetry-break.json` tests `at-most 0` at severity FATAL. And `facade.compare`
    convicted the same four with `front-opening-in-no-bay`. A wing's window measured against the
    main block's centreline is a defect reported where none is possible -- the OQ 52 family -- and
    the remedy is the one this corpus has applied since WP-11.9: read `build/elements.py`.

    **`footprint_centre` IS DELIBERATELY NOT CHANGED AND MUST NOT BE.** Its own docstring says it
    reads the main block *"ON PURPOSE and is not in that list"*: a centre-door diagram's centre
    line is the block's, and a centre taken over the built extent would move with the wing. The
    centre line was always right. What was wrong was the population measured against it.

    THREE BUCKETS, BECAUSE A ROOM IN NO ELEMENT IS UNJUDGED (WP-11.9's rule). `openings` is the
    main block's and is what every caller judges. `off_the_main_block` carries each opening with
    the element it stands in, REPORTED and not judged -- the ruled answer, on the precedent of
    `openings.faces_across_a_gap`, because a silence here reads as a pass and that is the
    fake-unjudged shape. `element_unresolved` is the third: a room the placement did not place,
    or whose rectangle straddles two elements, is assigned to NEITHER rather than defaulted into
    the main block, because defaulting there is the defect itself.

    A ONE-RECTANGLE HOUSE IS UNTOUCHED BY CONSTRUCTION: `elements()` synthesises a single `main`
    from the footprint scalars, every placed room is inside it, and both new lists come back
    empty. A record with no footprint at all has no element model, so the filter is NOT APPLIED
    and `element_filter` says so -- refusing to filter is not the same as filtering to nothing,
    and emptying the front of a record that states no footprint would be a new defect of exactly
    the kind this function is being fixed for."""
    front = front_of(plan)
    els = EL.elements(plan)
    main = EL.main_element(els)
    placed, off, unresolved, unplaced, unplaced_off = [], [], [], 0, 0

    def _of(room):
        """Which bucket this room's front openings belong in, decided ONCE per room."""
        if main is None:
            return "main"                      # no element model: the filter does not apply
        el = EL.element_of(plan, room, els)
        if el is None:
            return "unresolved"
        return "main" if el is main else (el.get("id") or el.get("role") or "element")

    for lv in plan.get("levels", []):
        if (lv.get("index") or 0) != level:
            continue
        for r in lv.get("rooms", []):
            here, here_unplaced = [], 0
            for w in (r.get("windows") or []):
                if (w.get("wall") or "").upper() != front:
                    continue
                # A PARTLY SEATED WINDOW IS ITS SEATED UNITS PLUS ITS REFUSED ONES (WP-15.8's audit,
                # auditor F). This read `unplaced` as "none seated": it counted the whole `count` as
                # undrawn and dropped the seated sashes from the front, so `good-02` reported 3
                # units undrawn where it is 1 and the mirror behind the fatal
                # `one-bay-symmetry-break` read 2 of 2 unmatched where the drawn front gives 3 of 4.
                # `unplaced` beside `positions_ft` is a PARTIAL refusal, and the placer drops the
                # positions of a window it refuses whole, so the shortfall is legible as
                # count - len(positions_ft) -- the placer's own comment says so.
                seated = w.get("positions_ft") or []
                if w.get("unplaced"):
                    here_unplaced += max(0, int(w.get("count") or 1) - len(seated))
                for x in seated:
                    here.append({"room": r["id"], "kind": "window", "pos_ft": round(x, 3),
                                 "width_ft": w.get("width_ft")})
            for d in (r.get("doors") or []):
                if not (d.get("to") == "exterior" or d.get("outward")) or d.get("unplaced"):
                    continue
                if (d.get("wall") or "").upper() != front or d.get("position_ft") is None:
                    continue
                here.append({"room": r["id"], "kind": "door",
                             "pos_ft": round(d["position_ft"], 3),
                             "width_ft": d.get("width_ft")})
            if not here and not here_unplaced:
                continue
            where = _of(r)
            if where == "main":
                placed.extend(here)
                unplaced += here_unplaced
            elif where == "unresolved":
                unresolved.extend(here)
                unplaced_off += here_unplaced
            else:
                for o in here:
                    o["element"] = where
                off.extend(here)
                unplaced_off += here_unplaced

    placed.sort(key=lambda o: o["pos_ft"])
    off.sort(key=lambda o: o["pos_ft"])
    unresolved.sort(key=lambda o: o["pos_ft"])
    return {"front": front, "openings": placed, "declared_but_unplaced": unplaced,
            "off_the_main_block": off, "element_unresolved": unresolved,
            "declared_but_unplaced_off_the_main_block": unplaced_off,
            "element_filter": "not-applied" if main is None else "main-block",
            "elements": len(els)}


def door_bay(plan):
    """Which bay the front door stands in, and which bay is the middle one.

    `verdict` is `in-the-centre-bay`, `off-the-centre-bay`, or `could-not-evaluate` with a
    reason — an even bay count being the reason worth reading, because it means the house has
    no middle bay for any door to be in."""
    fo = front_openings(plan, 0)
    doors = [o for o in fo["openings"] if o["kind"] == "door"]
    if not doors:
        # WP-13.8: the population is the MAIN BLOCK's now, so "no door here" has two causes and
        # they call for different things. A house with no front door at all is one answer; a
        # house whose only front door stands in a wing is another, and reporting the second as
        # the first would be a true sentence about a different situation -- WP-11.4's "a refusal
        # with one message for three causes has stopped being one".
        away = [o for o in fo.get("off_the_main_block") or [] if o["kind"] == "door"]
        if away:
            return {"verdict": "could-not-evaluate",
                    "why": f'the {fo["front"]} front of the main block carries no exterior door; '
                           f'{len(away)} stand(s) on the same face of another massing element '
                           f'({", ".join(sorted({o.get("element") or "?" for o in away}))}), and a '
                           f'bay is a division of the main block, so no bay can be named for one'}
        return {"verdict": "could-not-evaluate",
                "why": f'no exterior door is placed on the {fo["front"]} front'}
    mid = centre_bay(plan)
    bays = (plan.get("footprint") or {}).get("bays")
    if mid is None:
        return {"verdict": "could-not-evaluate", "bays": bays,
                "why": f'{bays} bays is an even count and has no middle bay, so no door can '
                       f'stand in one'}
    # the widest door on the front is the front door where a plan places more than one
    door = max(doors, key=lambda o: (o.get("width_ft") or 0))
    b = bay_of(door["pos_ft"], plan)
    return {"verdict": "in-the-centre-bay" if b == mid else "off-the-centre-bay",
            "bay": b, "centre_bay": mid, "bays": bays, "room": door["room"],
            "position_ft": door["pos_ft"]}


# THE MIRROR'S TOLERANCE, ONE SPELLING (WP-16.7). R7 reads "symmetric about the front's centre line"
# with this tolerance (the reading recorded beside the ruling, 29 Sep 2026), so the shutters an
# elevation hangs and the mirror the drawn layer judges cannot disagree about which two windows are
# each other's reflection.
MIRROR_TOL_FT = 1.0


def mirror(plan, level=0, tol_ft=MIRROR_TOL_FT):
    """How much of the entrance front is mirrored about the footprint's centre line.

    `massings/catalog.json`'s `four-over-four` says *"Facade symmetry is a hard constraint, not
    a preference"* and no reader existed. This counts, for one level, how many placed front
    openings have a partner reflected about the centre within `tol_ft`, and returns the
    unmatched ones by position so a finding can name them."""
    centre = footprint_centre(plan)
    if centre is None:
        return {"verdict": "could-not-evaluate", "why": "the placement states no footprint"}
    if not axis_runs_x(front_of(plan)):
        return {"verdict": "could-not-evaluate",
                "why": "the entrance front is a gable end; the mirror runs the other way and "
                       "this reader has not been shown to be right about that case"}
    fo = front_openings(plan, level)
    xs = [o["pos_ft"] for o in fo["openings"]]
    if not xs:
        return {"verdict": "could-not-evaluate",
                "why": f'nothing is placed on the {fo["front"]} front of this level'
                       + (f' ({fo["declared_but_unplaced"]} declared unit(s) not drawn)'
                          if fo["declared_but_unplaced"] else "")}
    cx = centre["x_ft"]
    unmatched = []
    for o in fo["openings"]:
        want = 2 * cx - o["pos_ft"]
        if not any(abs(x - want) <= tol_ft for x in xs):
            unmatched.append(o)
    return {"verdict": "mirrored" if not unmatched else "not-mirrored",
            "openings": len(xs), "unmatched": unmatched,
            "declared_but_unplaced": fo["declared_but_unplaced"],
            "centre_ft": round(cx, 2), "tol_ft": tol_ft}


def alignment(plan, tol_ft=1.0):
    """Whether each opening on an upper storey's entrance front stands over one below.

    `massings/catalog.json`: *"Window bays must align vertically; a misaligned upper window is
    a structural admission that the plan is not really Georgian."* Authored, and read by
    nothing — not by the critic, not by either engine, not by the sheet."""
    ground = front_openings(plan, 0)
    if not ground["openings"]:
        return {"verdict": "could-not-evaluate",
                "why": "nothing is placed on the ground storey's entrance front, so there is "
                       "no rhythm for an upper opening to stand over"}
    gx = [o["pos_ft"] for o in ground["openings"]]
    rows = []
    for lv in plan.get("levels", []):
        idx = lv.get("index") or 0
        if idx == 0:
            continue
        up = front_openings(plan, idx)
        over = [o for o in up["openings"] if any(abs(o["pos_ft"] - x) <= tol_ft for x in gx)]
        rows.append({"level": lv.get("id"), "index": idx,
                     "openings": len(up["openings"]), "aligned": len(over),
                     "unaligned": [o for o in up["openings"] if o not in over],
                     "declared_but_unplaced": up["declared_but_unplaced"]})
    if not rows:
        return {"verdict": "could-not-evaluate", "why": "this plan has one storey"}
    bad = sum(len(r["unaligned"]) for r in rows)
    return {"verdict": "aligned" if not bad else "not-aligned", "levels": rows,
            "unaligned": bad, "tol_ft": tol_ft}


def front_complete(plan):
    """Whether the entrance front the placement drew is the front the record declares. THE ONE
    READER of that question, for the drawn layer and for the elevation alike (R12, ruled
    29 Sep 2026: an incomplete front goes unjudged for symmetry and alignment EVERYWHERE, not
    only where the diagram wants a centre bay).

    WP-11.3's refusal is the reason: *"A facade missing seven of its eleven declared units is
    not the facade the record describes, and convicting it of asymmetry would charge the house
    twice for one cause."* `plan_check`'s drawn layer applied it where the diagram wants a
    centre bay, while `build/elevation.py` measured the same front on every plan and handed the
    figures to two fatal faults -- one house, two answers
    (`oq/the-elevation-measures-a-front-the-drawn-layer-refuses-to-judge`).

    A front is incomplete where a declared window unit on the MAIN BLOCK's entrance front, at
    any storey, was not drawn (`front_openings`' own `declared_but_unplaced`: a refused window,
    or the refused units of a partly seated one). ONE ANSWER FOR THE WHOLE FRONT, because the
    refusal is about the facade: the drawn layer read the ground storey's count alone, which
    let a front missing an upper window be judged for alignment with the missing window counted
    as "missing or off" -- the one cause charged twice, one storey up.

    An undrawn DOOR is not counted, as the drawn layer never counted one: a refused exterior door
    belongs to no face (`elevation.openings_unplaced`), and the refusal was written about window
    units. That is stated so a reader does not take `complete` for a claim about doors."""
    undrawn = {}
    for lv in plan.get("levels") or []:
        idx = lv.get("index") or 0
        undrawn[idx] = front_openings(plan, idx)["declared_but_unplaced"]
    total = sum(undrawn.values())
    why = None
    if total:
        parts = [f"{n} on {'the ground storey' if i == 0 else f'storey {i}'}"
                 for i, n in sorted(undrawn.items()) if n]
        why = (f"{total} declared window unit(s) on the {front_of(plan)} front were not drawn "
               f"({', '.join(parts)}), so the drawn front is not the one the record describes")
    return {"front": front_of(plan), "undrawn": undrawn, "total_undrawn": total,
            "complete": total == 0, "why": why}


def report(plan, C=None):
    """Everything above, for one placed plan — the shape a critic layer and a sheet both read."""
    return {"front": front_of(plan), "centre": footprint_centre(plan),
            "spine": spine(plan, 0, C), "door": door_bay(plan),
            "mirror": mirror(plan, 0), "alignment": alignment(plan)}
