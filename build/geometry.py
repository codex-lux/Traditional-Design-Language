#!/usr/bin/env python3
"""Geometry — place room rectangles in a footprint, both levels solved together.

Bay-grid slicing with a relaxation pass. Rooms snap to the structural bay module the parti
declares, because traditional houses ARE built on one: joists span it, windows centre on it,
the facade composes from it. Where a room cannot be made to fit on the grid the cut is allowed
off it, and every such relaxation is recorded as a compromise rather than hidden.

Levels are solved jointly, not sequentially: candidate layouts are generated for each level and
scored in pairs on vertical alignment — bearing lines that continue, and wet rooms that stack.
That is a harder problem than constraining the upper floor to the lower, and it finds
arrangements the sequential method cannot.

This docstring claimed a third term — "a stair that lands where it left" — from the day it was
written until WP-6.1, and `vertical_score` had none for another three packages. WP-6.3 built a
charge and refused it as inert (byte-identical output at 100x and 10,000x); WP-7.1 made the
generator level-aware and moved bearing without moving stacking; WP-7.4 charges declared
`stacks_over` in both engines and works — the refused charge keyed on landing-over-stair, a
pair neither shipped plan declared UNTIL WP-11.6, which authored it (and the upper passage over
the passage) onto `plans/tidewater-georgian-careful.json` from the parti that had always made
both claims — 3 claims became 5 and the search keeps all three of the ones it can reach. The
charge was also measured against a 250-candidate pool too thin to contain the alternative.
Read `vertical_score`'s own comment before quoting any of that: two
published refusals are superseded there, with the measurement that superseded them. This file
says what it does, not what it was meant to.

When the rooms will not fit: grow the footprint first, then shrink rooms toward their bands,
then drop optional rooms. A room below its furniture minimum is a defect that survives the
building; a slightly larger house is just a slightly larger house.

  python3 build/geometry.py plans/<id>.json [--out plans/<id>.geo.json] [--svg dist/<id>.svg]
"""
from __future__ import annotations
import json, os, math, random, argparse, importlib.util, copy, hashlib, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _mod(n, p):
    # Delegates to build/modcache.py so a module is executed once per process
    # rather than once per call. Same signature, same standalone-script
    # behaviour; see that file's header for why (OQ 28). Loaded by path here
    # because this file is itself usually loaded by path, so `build/` is not
    # necessarily on sys.path yet.
    import sys as _sys
    _b = os.path.join(ROOT, "build")
    if _b not in _sys.path:
        _sys.path.insert(0, _b)
    import modcache as _mc
    return _mc.load(n, p)
PC = _mod("plan_check", f"{ROOT}/build/plan_check.py")
# WP-11.6. A LEAF, and the reason it is one is the import graph: this file loads plan_check on
# the line above, so plan_check may never load this file -- and those are exactly the two that
# must agree about what a stack is. `build/storeys.py` answered the identical problem the same
# way. Loaded HERE rather than beside its first use because `is_placed` (line ~72) delegates to
# it, and a module-level name used that early must be bound that early.
STK = _mod("stacking", f"{ROOT}/build/stacking.py")
# WP-13.2. The type's facts on the placed record, another leaf for the same reason, written from
# `_disclose` so both record writers carry it.
TF = _mod("typefacts", f"{ROOT}/build/typefacts.py")
C = PC.load_corpus()

DIRS = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0),
        "NE": (1, 1), "NW": (-1, 1), "SE": (1, -1), "SW": (-1, -1)}
OUTDOOR = {"outdoor"}

# ---------------------------------------------------------------- helpers
def is_indoor(rtype): return C["rooms"].get(rtype, {}).get("function_class") not in OUTDOOR

def void_spec(rtype):
    """OQ 55's `void` block on an outdoor room, or None if the room is not a reserved void.

    Ruled 24 Aug 2026: outdoor rooms are carried as placed, dimensioned voids -- excluded from
    the area budget and the heated envelope, drawn open -- rather than dropped before placement.
    A room with no `void` block is treated as `within_footprint: false`, which IS the behaviour
    before the ruling: left out of placement entirely. That is deliberately the default, because
    a room nobody has judged must not be silently promoted into the footprint.

    Returns None for anything not a within-footprint void, so `if void_spec(t)` reads as
    "this room takes a rectangle in the block but is not part of the heated envelope"."""
    r = C["rooms"].get(rtype, {})
    if r.get("function_class") not in OUTDOOR: return None
    v = r.get("void") or {}
    return v if v.get("within_footprint") else None

def is_placed(rtype):
    """Everything that takes a rectangle in the block: every indoor room, plus reserved voids.

    WP-11.6 moved the rule itself into `build/stacking.py`, a leaf, because `plan_check`'s new
    `rooms_unplaced` needs the identical answer and cannot load this file. `is_indoor` and
    `void_spec` above are kept -- they have other callers here -- and this one function is the
    place the two spellings are held together."""
    return STK.takes_a_rectangle(rtype, C["rooms"])
def band(rtype):
    d = C["rooms"].get(rtype, {}).get("dimensions", {})
    return (d.get("area_sf") or [40, 900])

# WP-9.4. `band()` above has read ONE KEY of the three the same dict carries since the room
# catalogue was written. `dimensions` states `area_sf`, `width_ft` AND `proportion`, and until
# this package the placer read the first and scored shape off a universal constant instead:
# `level_score`'s `if ar > 2.6`. Measured over the 60 room records --
#
#   54 declare `proportion`; 43 of those have a CEILING BELOW 2.6 (median 2.0), so the
#   constant was LOOSER than the corpus on four rooms in five; and the 11 above it are exactly
#   the rooms meant to be long -- gallery-corridor 12.0, centre-passage 5.0, entry-porch 5.0 --
#   which the constant OVER-charged for being what they are. A passage paid 8.9 points for its
#   own proportion while a kitchen drawn 10 x 30 paid 2.40 against 14 for one missing wall.
#
# Ruled by Lucas on 1 Sep 2026: the bands BIND AT THEIR STATED CEILING, per room type, exactly
# as written. That is the corpus deciding rather than this file, and it authors no threshold --
# the condition WP-9.1 worked under and this package keeps.
#
# A room type with no `proportion` keeps the old constant, and `shape_band` says which answer
# it gave, because a default that cannot be distinguished from a reading is how a constant
# survives a package that was supposed to remove it.
ASPECT_FALLBACK = 2.6

def shape_band(rtype):
    """(ceiling, source) for a room type's aspect. `source` is 'corpus' or 'fallback'."""
    d = C["rooms"].get(rtype, {}).get("dimensions", {})
    pr = d.get("proportion")
    if isinstance(pr, list) and len(pr) == 2 and pr[1]:
        return float(pr[1]), "corpus"
    return ASPECT_FALLBACK, "fallback"

def band_violations(rects, rooms):
    """How many placed rooms are drawn outside the proportion ceiling their OWN record states.

    WP-11.8. One reader, `shape_band`, which the soft SHAPE_W charge and `geometry_cp`'s hard
    pin already share -- so the search, the proof and `plan_check`'s drawn layer all mean the
    same thing by a room drawn too long. A room type with no band is not counted: it is
    UNJUDGED here exactly as it is unjudged in the drawn layer, and `shape_band` says which
    answer it gave.

    Measured before this existed, over the sixteen shipped plans on the search engine:
    **77 of 219 placed rooms, 35%, were drawn outside their own band** -- a dining room at
    5.0 to 1 against a ceiling of 1.8, a guest bedroom at 3.33 against 1.35.
    """
    n = 0
    for r in rooms:
        g = rects.get(r["id"])
        if not g:
            continue
        ceil, src = shape_band(r["type"])
        if src != "corpus":
            continue                  # no band stated: unjudged, not passed and not counted
        w, h = g[2], g[3]
        if max(w, h) > ceil * max(min(w, h), 1e-9) + 0.02:
            n += 1
    return n


def width_floor(rtype):
    """The short-dimension floor a room type states, or None. Read, never invented."""
    d = C["rooms"].get(rtype, {}).get("dimensions", {})
    w = d.get("width_ft")
    return float(w[0]) if isinstance(w, list) and w else None

def wall_lines(rects, r=1):
    """The x and y lines a set of placed rectangles puts walls on.

    One spelling, used by `vertical_score`'s bearing term and by the level-aware generator
    that feeds it (WP-7.1). A second copy of this is how a scorer and the generator it scores
    come to disagree about where the walls are."""
    xs = {round(v[0], r) for v in rects.values()} | {round(v[0] + v[2], r) for v in rects.values()}
    ys = {round(v[1], r) for v in rects.values()} | {round(v[1] + v[3], r) for v in rects.values()}
    return sorted(xs), sorted(ys)


def snap(v, module, tol, prefer=()):
    """Where a cut lands: a wall line below if there is one, else the nearest bay line.

    `prefer` is the level below's wall lines on this axis, and it is the whole of WP-7.1
    (OQ 95). Until it existed, `slice_rect` was called for the upper level with NO reference
    to the ground placement -- so `vertical_score` scored candidates produced blind, and 26 of
    49 `stacks_over` claims across the corpus were drawn broken because the search could not
    aim, only re-rank. The ground layout is fully populated at the moment the upper level is
    generated; it was simply never passed.

    THE RETURNED `off` IS THE DEFINITION CORRECTION, and it must be read carefully. A
    relaxation is defined in this file's own prose as "a joist run that does not land on a
    bearing wall"; the code has always approximated that as "misses the bay module". Those are
    not the same thing -- 18 of 30 ground wall lines on the shipped plans are themselves off
    the bay grid, so a cut landing squarely on a wall below would have been counted a
    compromise while a cut on a bare bay line with nothing under it was counted sound. A cut
    that lands on a wall below returns off=0.0 because it DOES land on bearing. That is the
    prose finally executed, not a loosening of it."""
    for L in prefer:
        if abs(L - v) <= tol:
            return (L, 0.0)
    s = round(v / module) * module
    return (s, 0.0) if abs(s - v) <= tol else (v, abs(s - v))

# ---------------------------------------------------------------- slicing
def bias(room, axis, below=None):
    """Directional pull from the room's declared exterior walls: +1 north/east, -1 south/west."""
    b = 0.0
    for w in (room.get("exterior_walls") or []):
        dx, dy = DIRS.get(w, (0, 0))
        b += (dy if axis == "y" else dx)
    # WP-7.1 (OQ 95), and this is the half that aims a ROOM rather than a wall line. Snapping
    # the upper cuts to the walls below makes upper walls continue -- measured, transfer beams
    # 21 -> 9 on the Tidewater plan -- and does nothing whatever for `stacks_over`, because
    # moving a line does not move a room. Measured across all 14 partis that declare the
    # field, cut-line snapping ALONE took broken claims from 26/49 to 30/49: worse, not
    # better. A room that says it stacks over another has to be PULLED toward it while the
    # rooms are being divided, which is here.
    #
    # Weighted at 2.0 against an exterior wall's 1.0: a waste stack with nothing under it is
    # a defect that survives the building, and a room's declared exposure is a preference the
    # search is meant to trade off. Scaled by how far off centre the target actually sits, so
    # a target in the middle of the block exerts no false pull.
    if below:
        t = (below.get("rects") or {}).get(room.get("stacks_over") or "")
        if t:
            span = (below.get("H") or 0) if axis == "y" else (below.get("W") or 0)
            if span:
                c = (t[1] + t[3] / 2.0) if axis == "y" else (t[0] + t[2] / 2.0)
                b += 2.0 * max(-1.0, min(1.0, (c - span / 2.0) / (span / 2.0)))
    return b

def partition(rooms, axis, rng, below=None, frac=None):
    """Split into two groups: the LOW group goes south or west, so it must be seeded with the
    rooms pulled that way. Grow each group through the door graph, so a cut severs as few
    connections as possible — a plan whose adjacencies survive the slicing is the whole point.

    `frac` STATES the share of area the low group should take, in place of the coin flip
    (WP-11.17). `slice_rect` chooses its own cut and wants the groups near even; a caller that
    has ALREADY chosen the rectangles -- `flank_slice`'s partial strip -- knows their areas and
    must fill them, because `slice_rect` tiles whatever rectangle it is handed with whatever
    rooms it is handed and a group whose area does not match its rectangle is stretched to fit.
    Byte-identical for every existing caller: `frac is None` draws exactly as before, in the
    same place in the stream."""
    ids = {r["id"] for r in rooms}
    doors = {r["id"]: {d["to"] for d in (r.get("doors") or []) if d["to"] in ids} for r in rooms}
    # bias ASCENDING: most negative (south/west) first, because lo is placed low
    ranked = sorted(rooms, key=lambda r: (bias(r, axis, below), -r["_area"], r["id"]))
    total = sum(r["_area"] for r in ranked)
    target = total * (rng.uniform(0.44, 0.56) if frac is None else max(0.0, min(1.0, frac)))
    lo, taken, acc = [], set(), 0.0
    seed = ranked[rng.randrange(min(3, len(ranked)))]      # vary the seed, or every run is identical
    lo.append(seed); taken.add(seed["id"]); acc = seed["_area"]
    while acc < target and len(taken) < len(ranked):
        # prefer a room already connected to the group AND pulled the right way
        best, bs = None, None
        for r in ranked:
            if r["id"] in taken: continue
            conn = len(doors[r["id"]] & taken)
            sc = (-conn, bias(r, axis, below), -r["_area"])
            if bs is None or sc < bs: best, bs = r, sc
        if best is None: break
        lo.append(best); taken.add(best["id"]); acc += best["_area"]
    # A STATED SHARE STOPS AT THE CLOSER SIDE AND NOT AT THE FIRST OVERSHOOT (WP-11.18). The loop
    # grows until it CROSSES the target, so the room that crosses it decides how far past it the
    # group lands. Where the share is a coin flip that costs nothing -- the share simply moves.
    # Where the share is STATED the caller has already chosen the rectangles, so a group past its
    # target is a stretched room and the room beside it is a shrunk one. MEASURED on the tagged
    # Tidewater: a 495.9 sf target took `passage` (408) and then `drawing` (396) -- 804 into a
    # 567.9 sf rectangle, 62% over -- and left `stair` alone in the 567.9 sf slab above it, drawn
    # 567.9 against 126 declared, 4.5x. Dropping the last room lands at 408 and is closer.
    if frac is not None and len(lo) > 1:
        without = acc - lo[-1]["_area"]
        if abs(without - target) < abs(acc - target):
            taken.discard(lo[-1]["id"]); lo = lo[:-1]
    hi = [r for r in ranked if r["id"] not in taken]
    if not lo or not hi:
        mid = max(1, len(ranked) // 2); lo, hi = ranked[:mid], ranked[mid:]
    return lo, hi

def spanning(rooms, axis):
    """A room with exterior walls on OPPOSITE sides has to run the full depth or width — which
    is exactly what a centre passage is, and why slicing it like any other room produces a
    treemap instead of a plan.

    REFUSES WHEN MORE THAN ONE ROOM QUALIFIES (WP-9.4). This returned the FIRST match in file
    order, and on `five-part-palladian` three level-0 rooms satisfy its test identically:
    `passage` (`["S","N"]`), `westhyphen` and `easthyphen` (both `["N","S"]`, both
    `gallery-corridor`, both circulation). It returned `passage` because the parti happens to
    list it first, and `easthyphen` after a shuffle -- verified. The spine of the house was
    being decided by JSON key order.

    A silent order-dependent answer is worse than no answer: the caller's slab branch is the
    single largest move the slicer makes, and there was no way to tell a diagram with one
    spine from a diagram with three. Refusing hands the rectangle to the ordinary partition,
    which is the honest fallback, and the count is reported by the caller so the refusal is
    visible rather than inferred from a plan that looks odd.
    """
    pairs = (("S", "N") if axis == "y" else ("W", "E"))
    hits = []
    for r in rooms:
        # Only CIRCULATION spans. A porch with three exterior walls wants the south edge,
        # not a slab through the middle of the house.
        if C["rooms"].get(r["type"], {}).get("function_class") != "circulation": continue
        w = set(r.get("exterior_walls") or [])
        if pairs[0] in w and pairs[1] in w: hits.append(r)
    if len(hits) <= 1:
        return hits[0] if hits else None
    # MORE THAN ONE ROOM QUALIFIES, AND REFUSING THROWS AWAY A CORRECT ANSWER. The first
    # draft of this returned None on a tie, which broke the shipped reference plan: on
    # plans/tidewater-georgian-careful.json BOTH `passage` (S,N) and `backhall` (N,S) are
    # circulation rooms declaring an opposite pair, so the slab never formed and the entry
    # porch left the S entrance wall (tests/test_composition.py:173).
    #
    # So the tie is BROKEN rather than refused, and by the corpus rather than by file order:
    # the spine is the larger circulation room. rooms/back-hall.json says why in its own
    # words -- it is "the second circulation system", existing "so that one set of people can
    # move through the house without meeting another set", and "designed to be invisible from
    # the formal plan". A back hall is not the axis of the house and a hyphen is not either.
    # Area is the corpus's own statement of that, already carried per room, and the id
    # tie-break makes the answer independent of dict order.
    hits.sort(key=lambda r: (-(r.get("_area") or 0.0), r["id"]))
    SPANNING_AMBIGUOUS.append(tuple(sorted(r["id"] for r in hits)))
    return hits[0]


# Every refusal `spanning()` makes, so the caller can report it. A list rather than a counter
# because WHICH rooms tied is the thing an author needs to fix, and `five-part-palladian`'s
# tie (passage / easthyphen / westhyphen) is a data question -- two hyphens identical in every
# typed field -- not a code one.
SPANNING_AMBIGUOUS = []

def ring_depth(W, H, court_area, sides=4):
    """Depth of the ranges around a court, solved from the court's own declared area.

    Four sides: the court is (W-2d) x (H-2d), so 4d^2 - 2d(W+H) + (WH - court) = 0 and the
    smaller root is the one that puts the ranges around the court rather than inside it.
    Three sides (a U): the court is (W-2d) x (H-d), open on the south.

    Returns None when the block cannot hold that court at all -- the discriminant goes
    negative, or the ranges come out too shallow to hold a room. That is a real answer and the
    caller falls back to the ordinary slicer rather than drawing a ring nobody could build."""
    if court_area <= 0 or W <= 0 or H <= 0: return None
    if sides >= 4:
        a, b, c = 4.0, -2.0 * (W + H), W * H - court_area
    else:
        a, b, c = 2.0, -(2.0 * H + W), W * H - court_area
    disc = b * b - 4 * a * c
    if disc < 0: return None
    d = (-b - math.sqrt(disc)) / (2 * a)
    if d < 7.0 or d > min(W, H) / 2.2: return None
    return d


def courtyard_slice(rooms, W, H, module, tol, rng, out, relax, sides=4):
    """Lay a block out as ranges around a court. Returns False if it cannot, having drawn nothing.

    OQ 55, and the reason this exists rather than a scoring term alone: a ring is not something
    a random guillotine partition finds. Four thousand candidates of the ordinary slicer put the
    court in the block's corner every time, because isolating one room into the innermost cell
    of a four-deep nesting is not a thing random splits do. A ring IS guillotine-decomposable --
    cut at the court's south and north edges to get three bands, then cut the middle band at its
    west and east edges -- so the tree is stated here instead of searched for. The ranges
    themselves are still sliced by the ordinary search, which is what it is good at.

    The court's depth is not chosen: it falls out of the court's own declared area against the
    block (see ring_depth), which is the corpus deciding rather than this function."""
    voids = [r for r in rooms if isinstance(r.get("_void"), dict) and not r["_void"].get("roofed")]
    if len(voids) != 1: return False
    court = voids[0]
    ring = [r for r in rooms if r["id"] != court["id"]]
    if len(ring) < sides: return False
    d = ring_depth(W, H, court["_area"], sides)
    if d is None: return False

    # The four (or three) bands, as guillotine cuts. South is y=0 by this file's convention.
    cw, ch = W - 2 * d, (H - 2 * d if sides >= 4 else H - d)
    bands = [("S", 0.0, 0.0, W, d)] if sides >= 4 else []
    y0 = d if sides >= 4 else 0.0
    bands += [("W", 0.0, y0, d, ch), ("E", W - d, y0, d, ch), ("N", 0.0, y0 + ch, W, d)]
    out[court["id"]] = (round(d, 2), round(y0, 2), round(cw, 2), round(ch, 2))

    caps = [(k, x, y, w, h, w * h) for (k, x, y, w, h) in bands]
    groups = {c[0]: [] for c in caps}

    # OQ 61: when the parti gives the covered walk one record per range -- as many roofed voids
    # as there are bands -- that IS the range assignment, and it is read rather than guessed:
    # the i-th walk takes the i-th band (the parti lists them in this file's own band order, S
    # W E N, so the range holding the entry passage is the one on the street), and every other
    # room goes to the band of the walk it has a door to. A room with no door to any walk
    # follows the room it does open off, which is how a larder reaches the kitchen's range and a
    # primary bathroom its bedroom's. That is the diagram stating its own topology; falling back
    # to filling bands by area would place a room in a range whose corredor it cannot reach.
    walks = [r for r in ring if isinstance(r.get("_void"), dict) and r["_void"].get("roofed")]
    assigned = False
    if len(walks) == len(caps):
        band_of = {}
        for c, wroom in zip(caps, walks):
            groups[c[0]].append(wroom); band_of[wroom["id"]] = c[0]
        rest = [r for r in ring if r["id"] not in band_of]
        walk_ids = set(band_of)
        def _doors(r):
            return [(d["to"] if isinstance(d, dict) else d) for d in (r.get("doors") or [])]
        # A door to a WALK first, for every room, before any room is placed by a neighbour.
        # Doing both in one pass lets a room inherit a range from a sibling that was itself
        # assigned earlier in the same pass -- which put the kitchen in the street range because
        # it happened to list the dining room before its own corredor.
        for r in rest:
            hit = next((d for d in _doors(r) if d in walk_ids), None)
            if hit: band_of[r["id"]] = band_of[hit]; groups[band_of[hit]].append(r)
        for _pass in range(3):
            for r in rest:
                if r["id"] in band_of: continue
                for tid in _doors(r):
                    if tid in band_of:
                        band_of[r["id"]] = band_of[tid]; groups[band_of[tid]].append(r); break
        if all(r["id"] in band_of for r in rest):
            assigned = True
        else:
            groups = {c[0]: [] for c in caps}

    if not assigned:
        # Rooms go round the ring in the order the parti wrote them, which is the order its
        # author walked the house. Each band takes rooms until it has its own area; nothing is
        # re-sorted, because the sequence IS the adjacency information a parti carries about a
        # ring. This is the path for a parti whose walk is still one record.
        total = sum(c[5] for c in caps)
        have = sum(r["_area"] for r in ring)
        i, queue = 0, list(ring)
        for n, c in enumerate(caps):
            want = c[5] / total * have
            acc = 0.0
            remaining_bands = len(caps) - n - 1
            while i < len(queue) and (acc < want or len(queue) - i > remaining_bands * 6):
                if acc >= want and len(queue) - i <= remaining_bands: break
                groups[c[0]].append(queue[i]); acc += queue[i]["_area"]; i += 1
                if remaining_bands and len(queue) - i <= remaining_bands: break
        for r in queue[i:]: groups[caps[-1][0]].append(r)
    if any(not groups[c[0]] for c in caps): return False
    # OQ 61 + OQ 62: the walk is laid against the COURT side of its own band, not left to the
    # ordinary slicer to place somewhere in it. A corredor is by definition the edge between the
    # ranges and the void -- that is what makes it the circulation -- and once OQ 62 gave the
    # four walks real declared sizes, a walk small relative to its band was pushed off the court
    # by the rooms beside it. Stating the strip is the same move as stating the ring: the search
    # is good at slicing a range and has no way to know which of its edges matters.
    INNER = {"S": "N", "N": "S", "W": "E", "E": "W"}
    for (k, x, y, w, h, _a) in caps:
        grp = groups[k]
        walk = next((r for r in grp if isinstance(r.get("_void"), dict)
                     and r["_void"].get("roofed")), None)
        rest = [r for r in grp if walk is None or r["id"] != walk["id"]]
        if walk is None or not rest:
            slice_rect(copy.deepcopy(grp), x, y, w, h, module, tol, rng, out, relax)
            continue
        along = w if k in ("S", "N") else h            # the band's length along the court
        strip = max(module * 0.55, min((h if k in ("S", "N") else w) * 0.6,
                                       walk["_area"] / max(along, 1.0)))
        side = INNER[k]
        if side == "N":     wx, wy, ww, wh = x, y + h - strip, w, strip; rx, ry, rw, rh = x, y, w, h - strip
        elif side == "S":   wx, wy, ww, wh = x, y, w, strip;             rx, ry, rw, rh = x, y + strip, w, h - strip
        elif side == "E":   wx, wy, ww, wh = x + w - strip, y, strip, h; rx, ry, rw, rh = x, y, w - strip, h
        else:               wx, wy, ww, wh = x, y, strip, h;             rx, ry, rw, rh = x + strip, y, w - strip, h
        out[walk["id"]] = (round(wx, 2), round(wy, 2), round(ww, 2), round(wh, 2))
        slice_rect(copy.deepcopy(rest), rx, ry, rw, rh, module, tol, rng, out, relax)
    return True


def face_toward(ra, rb, tol=0.6):
    """Which face of rectangle `ra` rectangle `rb` lies beyond, or None where it lies beyond none
    -- the diagonal case, which the ruling refuses rather than models.

    Both are `(x0, y0, x1, y1)`. Lifted out of `hyphen_anchors` at WP-11.18 so `anchor_span`
    below can be its neighbour: the two answer the same question about the same pair of
    rectangles -- WHICH face, and WHERE ALONG IT -- and the overlap test that decides the first
    is the extent that answers the second, so deriving the extent anywhere else would be a
    second spelling of one rule."""
    ax0, ay0, ax1, ay1 = ra
    bx0, by0, bx1, by1 = rb
    if min(by1, ay1) - max(by0, ay0) > tol:
        if bx0 >= ax1 - tol: return "E"
        if bx1 <= ax0 + tol: return "W"
    if min(bx1, ax1) - max(bx0, ax0) > tol:
        if by0 >= ay1 - tol: return "N"
        if by1 <= ay0 + tol: return "S"
    return None


def anchor_span(ra, rb, face):
    """`rb`'s own extent along `face` of `ra`, as an offset pair from `ra`'s origin on that axis.

    THE ANCHOR MECHANISM KEPT THE FACE AND THREW AWAY THE EXTENT, AND THAT IS WHAT COST THE
    BUTLER'S PANTRY ITS DOOR (WP-11.18). `hyphen_anchors` has the neighbouring element's whole
    rectangle in hand when it decides the face and returned the face alone, so the anchor knew
    the pantry belonged on the main block's west face and not that it belonged OPPOSITE THE
    HYPHEN. Measured over the three positions `_partial_flank` draws on that 37.24 ft face for a
    12 ft run -- low 0.00-12.00, centre 12.62-24.62, high 25.24-37.24 -- against a hyphen band of
    9.62-27.62, the overlaps are 2.38, 12.00 and 2.38 ft against the **3.50 ft** the record itself
    reports that door needing (`openings.required_wall_ft` of its own 2.8 ft leaf, read off the
    refusal rather than computed for a nominal one). **Only the centre position can ever place
    that door**, and two draws in three threw it away.

    None where the two do not overlap on that axis at all, which `face_toward` has already
    refused, and None for a face that is not one of N/E/S/W."""
    ax0, ay0, ax1, ay1 = ra
    bx0, by0, bx1, by1 = rb
    if face in ("E", "W"):
        lo, hi, o = max(ay0, by0), min(ay1, by1), ay0
    elif face in ("N", "S"):
        lo, hi, o = max(ax0, bx0), min(ax1, bx1), ax0
    else:
        return None
    return (lo - o, hi - o) if hi > lo else None


def hyphen_anchors(plan, blocks, level=0):
    """`{element_id: {face: ([room_ids], band)}}` -- for each element, the rooms of that element
    which an AUTHORED DOOR joins to a room in the element beyond that face (WP-11.6), and the
    neighbour's own extent along that face (`anchor_span`, WP-11.18) or None.

    A DOOR BETWEEN TWO ELEMENTS CANNOT BE PLACED UNLESS THE TWO ROOMS SHARE A WALL, and nothing
    made them. Measured on a re-authored `centre-passage-double-pile`: 5 of 5 cross-element doors
    unplaced, every one with the same reason -- *"the placement leaves these two rooms no shared
    wall"* -- while `hyphen -> kitchen`, whose rooms abut inside one element with 15.82 ft of
    shared run, placed. One cause, and it is the seventh defect
    `oq/a-massing-element-is-placed-and-nothing-below-the-placer-knows-it` records under item 3.

    THE SEARCH CANNOT FIND IT, AND THAT WAS SWEPT RATHER THAN ASSUMED. `adjacency_score` already
    charges every non-touching door pair, so the placement pays for this at every candidate. At
    the shipped 250 the butler's pantry never reaches the block's shared face on either seed; at
    1,000 it does on both, at 2,000 it does on one. **Four packages have now measured a placement
    rule whose verdict is a property of the candidate pool** --
    `oq/a-placement-rule-is-free-at-a-pool-the-server-cannot-afford` -- and this is the sharpest,
    because here the pool decides whether the house is drawn connected at all.

    So the strip is STATED rather than searched for, which is `courtyard_slice`'s own move and
    its own reason: *"the search is good at slicing a range and has no way to know which of its
    edges matters."*

    THE BAND IS THE HALF THIS RETURNED FOR THREE PACKAGES AND DID NOT (WP-11.18). A face alone
    says the pantry belongs on the west wall; it does not say the pantry belongs opposite the
    hyphen, and the door needs the second. `anchor_span` carries it and `_partial_flank` positions
    inside it; read that function for the measurement that made it necessary.

    `{}` on a one-element plan, and on any plan whose elements are joined by no authored door."""
    if len(blocks or []) < 2:
        return {}
    rect = {b["id"]: (b["x"], b["y"], b["x"] + b["W"], b["y"] + b["H"]) for b in blocks}
    of = {rid: b["id"] for b in blocks for rid in b["rooms"]}
    rooms = {}
    for lv in plan.get("levels", []):
        if (lv.get("index") or 0) != level:
            continue
        for r in lv.get("rooms", []):
            rooms[r["id"]] = r

    # ONLY WHERE THE CROSSING GOES THROUGH THE LINK. A door between two elements with open ground
    # between them cannot be placed however the rooms are laid -- a detached dependency IS
    # detached, and drawing that door would be the lie -- so pulling a room to the face for it
    # buys nothing and moves the placement for no gain. Measured: scoping this to a hyphen
    # element restores the package's own fixture byte-identically (it has no hyphen room) while
    # keeping every gain on the fixture that has one.
    role = {b["id"]: b.get("role") for b in blocks}
    out = {}
    for rid, r in rooms.items():
        ea = of.get(rid)
        if ea is None:
            continue
        for d in (r.get("doors") or []):
            to = d.get("to") if isinstance(d, dict) else d
            if not to or to == "exterior":
                continue
            eb = of.get(to)
            if eb is None or eb == ea:
                continue
            if role.get(ea) != "hyphen" and role.get(eb) != "hyphen":
                continue
            f = face_toward(rect[ea], rect[eb])
            if f is None:
                continue
            ent = out.setdefault(ea, {}).setdefault(f, ([], set()))
            if rid not in ent[0]:
                ent[0].append(rid)
            ent[1].add(eb)
    # THE BAND IS THE NEIGHBOUR'S OWN EXTENT, AND WHERE TWO NEIGHBOURS LIE BEYOND ONE FACE THERE
    # IS NO BAND (WP-11.18). Two elements past the same face have two extents, and choosing
    # between them -- or taking their union, or their midpoint -- would be this reader inventing
    # the answer the record does not give, which is `entrance_anchors`' own discipline one field
    # over. A `None` band is the three-way draw the anchor has always taken: unjudged, not passed.
    return {ea: {f: (ids, anchor_span(rect[ea], rect[next(iter(nb))], f) if len(nb) == 1 else None)
                 for f, (ids, nb) in faces.items()}
            for ea, faces in out.items()}


def entrance_anchors(plan, blocks, level=0):
    """The room that MUST stand on the entrance front, stated rather than searched for (WP-11.17).

    `entrance_score` has charged 100 points -- `compose.py`'s own fatal tier -- for a threshold
    room off the entrance wall since WP-2.2, and its docstring says that is "weighted heavily
    enough ... that no candidate with the porch off the entrance wall can win against one that
    has it right". THAT IS NOT TRUE AND WAS MEASURED ON THE TAGGED TIDEWATER RECORD: the search
    drew the entry porch at (32.07, 31.51), the REAR wall, against a declared `entrance_faces`
    of "S" and against CP's proof, which puts it at (31.0, 0.0). Two independent causes, both
    measured over 250 candidates:

      * THE POOL HELD NO CANDIDATE WITH THE PORCH ON THE FRONT AT ALL -- 0 of 250, minimum porch
        y of 21.32. `hyphen_anchors` lays the butler's pantry as a full-depth strip on the main
        block's W face and hands the remaining six rooms a narrowed 40.05 x 37.24 in which the
        porch never reaches y = 0. Suppressing that anchor gives 60 of 250; stripping the tags
        gives 159 of 250. A charge has nothing to prefer when every candidate pays it.
      * AND WHERE A MIXED POOL DOES EXIST THE CHARGE IS NEVER READ. `_key` is `(viol, tot)` and
        `entrance_score` lives in `tot`: front-porch candidates bottom out at viol 3 and
        back-porch ones at viol 1, so ONE EXTRA OUT-OF-BAND ROOM OUTRANKS A FATAL-TIER ENTRANCE
        VIOLATION, unconditionally. The ground score preferred the front by 92.3 points and the
        first key never let it speak. That is WP-11.8's band-first ruling silently winning, and
        it is REPORTED in `oq/the-search-loses-the-entrance-front-on-a-multi-element-plan`
        rather than fixed here: stating the front means every candidate has the porch on it, so
        the key never has to adjudicate the entrance and WP-11.8 stands untouched.

    So the front is STATED, which is `flank_slice`'s own move and `courtyard_slice`'s before it:
    "a room that must touch a particular edge is placed against it rather than left to a
    guillotine that does not know the edge matters."

    THE SELECTOR IS NARROW AND REFUSES RATHER THAN GUESSING, which is WP-11.7's idiom for the
    axis pin, and every clause of it was measured against the sixteen shipped records:

      * `entrance_faces` must be stated -- 7 of 16 plans state one, so this is silent on nine.
      * The room is `function_class: threshold` AND WANTS THE ENTRANCE FRONT: it declares one of
        the entrance walls in its own `exterior_walls`. "Every threshold room" is not the rule --
        `good-04-rambling-porch-farmhouse` is a south-facing house whose `north-porch` declares
        N and W, and anchoring it would have pulled a back porch onto the front.
      * WHERE MORE THAN ONE QUALIFIES, THE ONE THAT REACHES THE OUTSIDE WINS, and if that does
        not decide it the answer is nothing. Two plans carry a porch AND a foyer both declaring
        the entrance wall: on `spec-builder-colonial` the porch declares `to: exterior` and the
        foyer does not, which is the record saying which room you come in through; on
        `good-02-portico-library-house` neither does, and the record does not decide, so no
        anchor is stated there. A door graph cannot break that tie either -- both pairs door
        into each other -- and picking the porch by its TYPE would be this reader inventing the
        answer the record declines to give.
      * The face is the intersection of the entrance walls with the room's own declared walls,
        and must be unique. It is on all six that survive.

    Six of sixteen plans are anchored: the two shipped records and `good-01`, `good-03`,
    `good-04`, `good-07`. Returns `{element_id: {face: ([room_id], None)}}`, exactly as
    `hyphen_anchors` does so the caller's loop reads one shape, or `{}` where the record does not
    decide.

    THE BAND IS ALWAYS None HERE AND THAT IS A STATEMENT RATHER THAN A GAP (WP-11.18). A hyphen
    anchor has a band because the element beyond the face has an extent; the outdoors has none,
    and ANY position on the entrance front is a legitimate entrance. Pinning one would be
    `centre_bay_score` arriving through the back door -- WP-11.3 built that term, swept it, and
    deleted it because a door in the centre bay is a property of a plan organised about an axis
    and not of a placement scored for one. `off` stays the three-way draw the other scores pick
    from."""
    ew = entrance_walls(plan)
    if not ew or not blocks:
        return {}
    of = {rid: b["id"] for b in blocks for rid in b["rooms"]}
    cands = []
    for lv in plan.get("levels", []):
        if (lv.get("index") or 0) != level:
            continue
        _byid = {r["id"]: r for r in lv.get("rooms", [])}
        for r in lv.get("rooms", []):
            if STK.is_appended_porch(r.get("type"), C["rooms"]):
                # WP-19.1. THE PORCH STANDS OUTSIDE, SO THE ROOM IT DOORS INTO TAKES THE FRONT.
                # The same narrow selector as below, read one door inward: the porch declares
                # exactly one entrance wall and doors into exactly one placed room. A porch
                # serving two rooms names no single room for the front, and none is anchored.
                faces = ew & set(r.get("exterior_walls") or [])
                into = [(_d.get("to") if isinstance(_d, dict) else _d)
                        for _d in (r.get("doors") or [])]
                into = [_byid[t] for t in into if t in _byid and is_placed(_byid[t].get("type"))]
                if len(faces) == 1 and len(into) == 1 \
                        and not any(c[0]["id"] == into[0]["id"] for c in cands):
                    cands.append((into[0], next(iter(faces)), True))
                continue
            if not is_placed(r.get("type")):
                continue
            if C["rooms"].get(r["type"], {}).get("function_class") != "threshold":
                continue
            faces = ew & set(r.get("exterior_walls") or [])
            if len(faces) != 1:
                continue
            if any(c[0]["id"] == r["id"] for c in cands):
                continue
            cands.append((r, faces.pop(), False))
    _via_porch = [c for c in cands if c[2]]
    if _via_porch:
        # a room entered from an appended porch IS the room that reaches the outside
        cands = _via_porch
    cands = [(c[0], c[1]) for c in cands]
    if len(cands) > 1:
        # THE ROOM THAT REACHES THE OUTSIDE. See the docstring: this is the record saying which
        # of two front rooms you come in through, and where no candidate says it the tie stands.
        outward = [c for c in cands
                   if any((d.get("to") if isinstance(d, dict) else d) == "exterior"
                          for d in (c[0].get("doors") or []))]
        cands = outward
    if len(cands) != 1:
        return {}
    room, face = cands[0]
    el = of.get(room["id"])
    if el is None:
        return {}
    return {el: {face: ([room["id"]], None)}}


def _partial_flank(rooms, x, y, w, h, face, anchor_ids, module, tol, rng, out, relax, run,
                   span=None, later=(), through=()):
    """`flank_slice`'s partial branch: the anchor gets a rectangle of ITS OWN AREA on the face.

    Three guillotine cuts, in this order, and every one of them is a real cut of a real rectangle
    -- there is no L-shape anywhere and no rectangle any room is placed outside:

        cut 1, along the face at `off`          ->  P  |  (the rest)
        cut 2, along the face at `off + L`      ->       Q  |  R
        cut 3, across Q at the anchor's depth   ->    anchor | B

    `P` and `R` are the full-depth slabs either side; `B` is what stands behind the anchor. Any of
    the three may be absent -- `off` of 0 drops `P`, an anchor running the whole face drops both --
    and the anchor is the only room in its own rectangle.

    THE ANCHOR'S RECTANGLE IS SIZED FROM ITS OWN DECLARED AREA AND NOT FROM THE FACE, which is the
    whole difference from the strip above. `d = acc / L` makes the rectangle the anchor's area
    exactly; the clamps then re-derive `L` from whichever of the two the element can actually hold,
    so the area survives a clamp and the aspect is what gives. `slice_rect` tiles whatever
    rectangle it is handed with whatever rooms it is handed, so a rectangle whose area does not
    match its rooms' is not a smaller room, it is a STRETCHED one -- which is why `partition` grew
    a stated `frac` for this caller rather than this caller accepting its coin flip.

    `off` IS AN RNG DRAW OVER THREE POSITIONS -- the low end, the centre, the high end -- and the
    score picks. A bias rule was written first and measured: `bias(anchor, along_axis)` is exactly
    0 on ALL SIX anchored plans, because a threshold room on a front declares the entrance wall
    and then either nothing else or a symmetric pair (`["S","E","W"]` on both shipped records), so
    the along-axis components cancel. An instrument that cannot fire is worse than none. Letting
    the search draw keeps the WALL a guarantee -- every candidate has the anchor on the entrance
    face -- while leaving WHERE ALONG IT a question `centre_hall_symmetry_score`,
    `ceremonial_score` and `adjacency_score` answer, which is the division of labour the rest of
    this file already keeps.

    THE ENTRANCE IS LAID FIRST AND THE HYPHEN CROSSING LOSES ITS STRIP, AND THREE WAYS OF HAVING
    BOTH WERE BUILT, MEASURED AND REVERTED. The caller takes the first anchor that lays, and on a
    record carrying both -- the tagged Tidewater main block has an S entrance anchor (the porch)
    and a W hyphen anchor (the butler's pantry, for its door into the back hall) -- that costs
    real doors. Measured on it, doors the placement cannot draw:

        hyphen anchor alone      12      the house drawn back to front
        neither                  18
        entrance anchor alone    23      the entrance right, `unreachable: butlers` a new fatal

    `P` and `R` are full-depth slabs standing on the element's own low and high faces along the
    entrance axis, so a slab receiving the hyphen's rooms could take the ordinary full-face
    `flank_slice` against the face it really touches. All three attempts to make that happen were
    worse than not trying:

      * LETTING `partition` DECIDE is inert -- the pantry declares `exterior_walls: ["N"]`, so
        its x-bias is exactly 0, and the W slab held it in **0 of 841 draws**.
      * ADDING THE ANCHOR'S STATED DIRECTION TO THAT BIAS did not move it either (`partition`
        ranks door connectivity above bias and the pantry's other door is to the dining room)
        and cost **6 serious findings**.
      * PUTTING IT IN THAT SLAB OUTRIGHT, holding it out of the split and reducing the slab's
        target area by its own, works and is not worth it: a pantry laid as a full-face strip
        down a 16.5 ft slab is a worse room than one the guillotine places, and it took the
        score 672.3 -> 753.5, serious 55 -> 62 and doors 23 -> 24.

    The two statements genuinely compete on this record and the corpus's own arbiter prefers the
    entrance: `plan_check` reads serious 60 -> 55 and minor 111 -> 105 across the trade, against
    one new fatal. The residue is named in
    `oq/the-search-loses-the-entrance-front-on-a-multi-element-plan`.

    Returns False having placed nothing where the element cannot hold the cuts, exactly as
    `flank_slice` does, so the caller falls back to the ordinary slice."""
    want = set(anchor_ids)
    if len(anchor_ids) == 1 and anchor_ids[0] in through and span is None:
        # WP-19.1: a through room takes a strip across the element, not its area on the front
        return _through_strip(rooms, x, y, w, h, face, anchor_ids[0], module, tol, rng, out,
                              relax, run, later=later, through=through)
    keep = [r for r in rooms if r["id"] in want]
    rest = [r for r in rooms if r["id"] not in want]
    if not keep or not rest:
        return False
    acc = sum(r["_area"] for r in keep)
    if acc <= 0:
        return False

    horiz = face in ("S", "N")            # the face runs along x
    along = w if horiz else h
    across = h if horiz else w
    lo_face = face in ("S", "W")          # the band sits at the low end of the across axis
    u0, v0 = (x, y) if horiz else (y, x)
    floor_ = module * 0.55

    L = max(floor_, min(run, along - floor_))
    d = max(floor_, min(acc / L, across * 0.6))
    L = max(floor_, min(acc / d, along - floor_))
    if across - d < floor_ or along - L < floor_:
        return False

    if span is None:
        off = [0.0, (along - L) / 2.0, along - L][rng.randrange(3)]
        if off < floor_:
            off = 0.0
        elif along - off - L < floor_:
            off = along - L
    else:
        off = _band_off(along, L, floor_, span, len(rest))
        if off is None:
            return False

    # The rest-rectangles, in the order the cuts make them. `a` is each one's area, which is what
    # its share of the rooms must come to.
    aP = off * across
    aR = (along - off - L) * across
    aB = L * (across - d)
    want_p, want_r = off > 0.0, along - off - L > 0.0
    if len(rest) < 1 + int(want_p) + int(want_r):
        return False

    def rect(u, ulen, v, vlen):
        return (round(v0 + v, 2), round(u0 + u, 2), round(vlen, 2), round(ulen, 2)) if not horiz \
            else (round(u0 + u, 2), round(v0 + v, 2), round(ulen, 2), round(vlen, 2))

    av = 0.0 if lo_face else across - d      # the anchor band's across-origin
    bv = d if lo_face else 0.0               # and what stands behind it
    rB = rect(off, L, bv, across - d)
    rP = rect(0.0, off, 0.0, across) if want_p else None
    rR = rect(off + L, along - off - L, 0.0, across) if want_r else None

    # THE CHAIN. A second anchor stands on a DIFFERENT face of the same element, and one of the
    # rest-rectangles above may already stand on that face -- `P` and `R` are full-depth slabs on
    # the element's own low and high faces along this axis, and where `off` is 0 there is no `P`
    # at all and `B` is what stands on the low face. Its rooms are held out of the split below,
    # the host's own area target is reduced by theirs, and the host is decomposed in turn. Where
    # no rest-rectangle stands on the next anchor's face the chain stops and the rooms go back in
    # the pool, which is exactly the single-anchor behaviour.
    host, held = None, []
    if later:
        hold_ids = {i for _e in later for i in _e[1]}
        held = [r for r in rest if r["id"] in hold_ids]
        if held:
            host = _host_for(later[0][0], (x, y, x + w, y + h), (("B", rB), ("P", rP), ("R", rR)),
                             len(rest) - len(held))
    if host is None:
        held, free = [], rest
    else:
        free = [r for r in rest if r["id"] not in {r2["id"] for r2 in held}]
    ah = sum(r["_area"] for r in held)
    fP = max(0.0, aP - (ah if host == "P" else 0.0))
    fR = max(0.0, aR - (ah if host == "R" else 0.0))
    fB = max(0.0, aB - (ah if host == "B" else 0.0))

    grp = free
    gP = gR = None
    ax = "x" if horiz else "y"
    if want_p:
        gP, grp = partition(grp, ax, rng, frac=fP / max(fP + fB + fR, 1.0))
    if want_r:
        grp, gR = partition(grp, ax, rng, frac=fB / max(fB + fR, 1.0))
    if not grp or (want_p and not gP) or (want_r and not gR):
        return False
    if host == "P":   gP = list(gP) + held
    elif host == "R": gR = list(gR) + held
    elif host == "B": grp = list(grp) + held

    # THE CHAIN IS ATOMIC, AND THAT IS WHAT KEEPS WP-11.17's GUARANTEE (WP-11.18). The hosted
    # anchor can refuse -- its host may not have the rooms for the cuts its band needs -- and if
    # the refusal simply fell through to the ordinary slice, the ENTRANCE would be laid by the
    # guillotine on those candidates. Measured: 246 of 250 rather than 250 of 250 on the tagged
    # record, which is WP-11.17's whole census with four holes in it. So everything is placed into
    # a scratch dict and merged only on success; a refusal places NOTHING and the caller falls
    # through to the next anchor in its own list, which is this package's predecessor behaviour
    # exactly. `flank_slice`'s docstring has promised "returns False and places nothing" since
    # WP-11.6 and this is the first caller that could have broken it.
    _o, _rx = {}, []
    for key, rs, rc in (("A", keep, rect(off, L, av, d)),
                        ("B", grp, rB), ("P", gP, rP), ("R", gR, rR)):
        if rc is None:
            continue
        # A HOSTED ANCHOR IS BEST-EFFORT, AND IT COSTS FOUR DRAWS IN TWO HUNDRED AND FIFTY
        # (WP-11.18). A host holds two or three rooms rather than the element's seven, so the
        # cuts a partial lay needs are not always there; where they are not, the host is sliced
        # ordinarily and the entrance can leave the front. Measured on the tagged record,
        # porch-on-the-entrance-front is **246 of 250** against WP-11.17's 250 of 250 -- the
        # winner is still drawn at y = 0.0, and the four are charged the 100 points
        # `entrance_score` has always charged. TWO WAYS OF CLOSING THEM WERE BUILT AND REVERTED:
        #   * MAKING THE CHAIN ATOMIC -- a refused hosted anchor places nothing, so the caller
        #     falls through to WP-11.17's entrance-only lay -- restores 250 of 250 and LOSES THE
        #     DOOR: the chain is refused on the candidates that win, so the pantry goes back to
        #     the east end (fatal 7 -> 9, serious 57 -> 62, unplaced doors 20 -> 32).
        #   * FALLING BACK TO THE FULL-FACE STRIP inside the host also restores 250 of 250 and
        #     the WINNER THEN TAKES IT: the porch is drawn 45 x 4.95 = 222.8 sf against a
        #     declared 72, serious 57 -> 65. The `drawn-vs-declared` charge does not rank a
        #     veranda out, which was the assumption behind trying it, and that assumption is
        #     exactly what WP-11.17 removed the strip for.
        # So the four are a stated cost rather than a silence.
        if key == host and _partial_flank(rs, rc[0], rc[1], rc[2], rc[3], later[0][0],
                                          later[0][1], module, tol, rng, _o, _rx, later[0][3],
                                          span=later[0][2], later=later[1:], through=through):
            continue
        slice_rect(copy.deepcopy(rs), rc[0], rc[1], rc[2], rc[3], module, tol, rng, _o, _rx)
    out.update(_o)
    relax.extend(_rx)
    return True


def through_rooms(plan, level=0):
    """The ids of rooms that declare an OPPOSITE PAIR of exterior walls on this level.

    WP-19.1. A room that declares both the front and the rear is a through room: a centre
    passage, in every record that has one. Laid as an entrance anchor it takes a strip across
    the whole depth of its element, as wide as its own shorter declared side, and not a
    rectangle of its area on the front."""
    out = {}
    for lv in plan.get("levels", []):
        if (lv.get("index") or 0) != level:
            continue
        for r in lv.get("rooms", []):
            ex = set(r.get("exterior_walls") or [])
            if {"S", "N"} <= ex:
                out[r["id"]] = ("S", "N")
            elif {"W", "E"} <= ex:
                out[r["id"]] = ("W", "E")
    return out


def _through_strip(rooms, x, y, w, h, face, anchor_id, module, tol, rng, out, relax, run,
                   later=(), through=()):
    """Lay one through room as a strip from `face` to the face opposite it (WP-19.1).

        cut 1, along the face at `off`       ->  P  |  (the rest)
        cut 2, along the face at `off + L`   ->       anchor | R

    `L` is the room's own shorter declared side, clamped as `_partial_flank` clamps. `off` is
    the same three-way draw, low end, centre, high end, and the score picks. Returns False
    having placed nothing where the element cannot hold the cuts.

    THE STRIP IS LAID FIRST AND A SECOND ANCHOR IS HOSTED IN ITS SLAB. `P` and `R` are
    full-depth slabs standing on the two faces beside the front, so an anchor stated for one
    of those faces (a hyphen crossing) is laid inside that slab by `_partial_flank`, with its
    rooms held out of the split. Laid the other way round the passage is hosted in whatever
    rectangle the first anchor left on the front, which is not the element's depth: measured
    on the tagged Tidewater record, a passage 27 x 12 ft along the front."""
    keep = [r for r in rooms if r["id"] == anchor_id]
    rest = [r for r in rooms if r["id"] != anchor_id]
    if not keep or not rest:
        return False
    horiz = face in ("S", "N")
    along = w if horiz else h
    across = h if horiz else w
    floor_ = module * 0.55
    L = max(floor_, min(run, along - floor_))
    if along - L < floor_:
        return False
    off = [0.0, (along - L) / 2.0, along - L][rng.randrange(3)]
    if isinstance(through, dict) and through.get(anchor_id):
        # WHERE THE DIAGRAM WANTS A CENTRE BAY THE STRIP IS IN THE CENTRE, and the draw above is
        # taken and not used, so the stream of draws is the same either way. Left to the draw,
        # a composed single-pile house had its centre passage at the west end of a 70 ft front
        # and the shipped record with its container stripped had it at the east end: the score
        # does not rank an end passage out.
        off = (along - L) / 2.0
    if off < floor_:
        off = 0.0
    elif along - off - L < floor_:
        off = along - L
    want_p, want_r = off > 0.0, along - off - L > 0.0
    if len(rest) < int(want_p) + int(want_r):
        return False
    host, held = None, []
    if later:
        host = ({"W": "P", "E": "R"} if horiz else {"S": "P", "N": "R"}).get(later[0][0])
        if (host == "P" and not want_p) or (host == "R" and not want_r):
            host = None
        if host:
            held = [r for r in rest if r["id"] in set(later[0][1])]
            if not held:
                host = None
    free = [r for r in rest if r["id"] not in {r2["id"] for r2 in held}]
    ah = sum(r["_area"] for r in held)
    # THE ROOMS A HELD ANCHOR DOORS INTO GO INTO ITS SLAB WITH IT. The strip stands between the
    # two slabs, so a room left on the far side of it can share no wall with the anchor: on the
    # tagged Tidewater record the butler's pantry was held on the west face while the dining
    # room it serves was sliced into the east slab, and the pantry lost both its doors. Only
    # where the slab can hold them beside what it already holds.
    _pulled = False
    if host and want_p and want_r:
        _hid = {r2["id"] for r2 in held}
        _cap = (off if host == "P" else along - off - L) * across
        _pull = [r for r in free
                 if any((d.get("to") if isinstance(d, dict) else d) in _hid
                        for d in (r.get("doors") or []))]
        _pull = [r for r in _pull if r["id"] != anchor_id]
        if _pull and ah + sum(r["_area"] for r in _pull) <= _cap \
                and len(free) - len(_pull) >= 1:
            held = held + _pull
            _pulled = True
            free = [r for r in free if r["id"] not in {r2["id"] for r2 in _pull}]
            ah = sum(r["_area"] for r in held)
    gP, gR = (free, None) if not want_r else ((None, free) if not want_p else (None, None))
    if want_p and want_r:
        aP = max(0.0, off * across - (ah if host == "P" else 0.0))
        aR = max(0.0, (along - off - L) * across - (ah if host == "R" else 0.0))
        if not free:
            return False
        if len(free) == 1:
            gP, gR = (free, []) if host == "R" else ([], free)
        elif _pulled:
            # THE HOST SLAB IS FILLED TO WHAT IT CAN STILL HOLD, SMALLEST ROOM FIRST. `partition`
            # grows a group until it CROSSES its share, so with the anchor and its neighbour
            # already held it sent the largest free room in after them and the slab was a third
            # over: on the tagged Tidewater record the dining room was drawn 9.5 x 12 ft.
            _room_left = (aP if host == "P" else aR)
            _in, _out, _acc = [], [], 0.0
            for r in sorted(free, key=lambda r: (r["_area"], r["id"])):
                if _acc + r["_area"] <= _room_left * 1.1 and len(free) - len(_in) > 1:
                    _in.append(r); _acc += r["_area"]
                else:
                    _out.append(r)
            gP, gR = (_in, _out) if host == "P" else (_out, _in)
        else:
            gP, gR = partition(free, "x" if horiz else "y", rng, frac=aP / max(aP + aR, 1.0))
    gP, gR = list(gP or []), list(gR or [])
    if host == "P":
        gP += held
    elif host == "R":
        gR += held
    if (want_p and not gP) or (want_r and not gR):
        return False

    def rect(u, ulen):
        return (round(x + u, 2), round(y, 2), round(ulen, 2), round(h, 2)) if horiz \
            else (round(x, 2), round(y + u, 2), round(w, 2), round(ulen, 2))

    _o, _rx = {}, []
    ax, ay, aw, ah = rect(off, L)
    _o[anchor_id] = (ax, ay, aw, ah)
    for key, rs, rc in (("P", gP, rect(0.0, off) if want_p else None),
                        ("R", gR, rect(off + L, along - off - L) if want_r else None)):
        if rc is None or not rs:
            continue
        if key == host and _partial_flank(rs, rc[0], rc[1], rc[2], rc[3], later[0][0],
                                          later[0][1], module, tol, rng, _o, _rx, later[0][3],
                                          span=later[0][2], later=later[1:], through=through):
            continue
        slice_rect(copy.deepcopy(rs), rc[0], rc[1], rc[2], rc[3], module, tol, rng, _o, _rx)
    out.update(_o)
    relax.extend(_rx)
    return True


def _band_off(along, L, floor_, span, n_rest):
    """Where along the face the anchor's rectangle goes, given the band it must meet (WP-11.18).

    The three-way draw above is the answer when nothing states a band. When something does, the
    position is DERIVED and no draw is taken: the anchor is centred on the band, clamped to the
    face, and snapped to an end where the slab it would leave is below a module. The two end
    positions are kept as candidates and the one with the largest overlap wins, because a centred
    position needs BOTH end slabs and each needs a room of its own -- so on a rectangle with two
    rooms to spare the centre is not available and an end is the honest answer rather than a
    refusal. Ties go to the position that needs fewer slabs.

    None where no position the rectangle can hold overlaps the band at all; the caller then
    refuses and the ordinary slice runs."""
    lo, hi = span
    cands = []
    for o in ((lo + hi) / 2.0 - L / 2.0, 0.0, along - L):
        o = max(0.0, min(along - L, o))
        if o < floor_:
            o = 0.0
        elif along - o - L < floor_:
            o = along - L
        need = 1 + int(o > 0.0) + int(along - o - L > 0.0)
        if n_rest < need:
            continue
        ov = min(hi, o + L) - max(lo, o)
        cands.append((-max(0.0, ov), need, round(o, 6)))
    cands.sort()
    return None if not cands or cands[0][0] == 0.0 else cands[0][2]


def _host_for(face, element, rects, n_free):
    """Which of `_partial_flank`'s rest-rectangles stands on `face` of the element (WP-11.18).

    A rectangle hosts the next anchor only where its own `face` edge IS the element's, because an
    anchor is a statement about the building's outside wall and a rectangle one cut inside it is
    a different wall. `rects` is offered in the order `B`, `P`, `R` -- `B` first because it is the
    one that exists when `off` is 0, which is the case a first version of this missed. The host
    must also leave at least one room for every other slab; where it cannot, the next candidate
    is tried and then the chain stops."""
    ex0, ey0, ex1, ey1 = element
    tol = 0.01
    for key, rc in rects:
        if rc is None:
            continue
        rx, ry, rw, rh = rc
        on = {"W": abs(rx - ex0) <= tol, "E": abs(rx + rw - ex1) <= tol,
              "S": abs(ry - ey0) <= tol, "N": abs(ry + rh - ey1) <= tol}.get(face)
        if not on:
            continue
        others = sum(1 for k2, r2 in rects if r2 is not None and k2 != key)
        if n_free < others + 1:
            continue
        return key
    return None


def flank_slice(rooms, x, y, w, h, face, anchor_ids, module, tol, rng, out, relax, run=None,
                span=None, later=(), through=()):
    """Lay `anchor_ids` as a strip against `face` of this element, then slice the rest.

    The same statement `courtyard_slice` makes about a corredor, at one element's scale: a room
    that must touch a particular edge is placed against it rather than left to a guillotine that
    does not know the edge matters. Returns False and places nothing when the strip cannot be cut
    -- an anchor list that is the whole element, or a strip that would leave the remainder below a
    module -- so the caller falls back to the ordinary slice and the refusal is a fall-back rather
    than a malformed plan.

    `run` STATES THE ANCHOR'S OWN RUN ALONG THE FACE and takes the partial branch (WP-11.17). The
    strip below spans the WHOLE face, which is right for a hyphen crossing -- a wing runs the
    depth of the element it meets -- and wrong for an object standing on a front. Measured on the
    two shipped records: the Tidewater entry porch is declared 6 x 12 = 72 sf and a full-face
    strip draws it 45 x 4.95 = 222 sf, a veranda across the whole house; `spec-builder-colonial`'s
    is declared 4 x 6 = 24 sf and would be drawn about 275. `_partial_flank` cuts the band along
    the face as well, so the anchor gets a rectangle of its own area and the leftovers go back to
    the pool."""
    if run is not None:
        return _partial_flank(rooms, x, y, w, h, face, anchor_ids, module, tol, rng, out,
                              relax, run, span=span, later=later, through=through)
    want = set(anchor_ids)
    along = h if face in ("E", "W") else w
    across = w if face in ("E", "W") else h
    # ONLY WHAT FITS, SMALLEST FIRST, AND THE REST IS REFUSED RATHER THAN CRUSHED IN. A first
    # version took every anchor: on the re-authored `centre-passage-double-pile` that is the
    # CENTRE PASSAGE and a butler's pantry, and stating a strip for both put the passage 5.85 ft
    # OUTSIDE the main block and took the composed house from 11 fatal findings to 14. A centre
    # passage is in the centre -- swept over 250, 1,000 and 2,000 candidates on two seeds, it
    # abuts the shared face at none of them, correctly -- so a rule that asks it to sit on the
    # flank is a rule the diagram cannot keep, and the honest answer is to lay the rooms that fit
    # and leave the door that cannot be drawn saying so.
    cap = across * 0.6
    keep, acc = [], 0.0
    for r in sorted((r for r in rooms if r["id"] in want), key=lambda r: r["_area"]):
        if (acc + r["_area"]) / max(along, 1.0) > cap:
            continue
        keep.append(r); acc += r["_area"]
    kept = {r["id"] for r in keep}
    rest = [r for r in rooms if r["id"] not in kept]
    if not keep or not rest:
        return False
    strip = max(module * 0.55, min(cap, acc / max(along, 1.0)))
    if across - strip < module * 0.55:
        return False
    if face == "E":   sx, sy, sw, sh = x + w - strip, y, strip, h; rx, ry, rw, rh = x, y, w - strip, h
    elif face == "W": sx, sy, sw, sh = x, y, strip, h;             rx, ry, rw, rh = x + strip, y, w - strip, h
    elif face == "N": sx, sy, sw, sh = x, y + h - strip, w, strip; rx, ry, rw, rh = x, y, w, h - strip
    else:             sx, sy, sw, sh = x, y, w, strip;             rx, ry, rw, rh = x, y + strip, w, h - strip
    slice_rect(copy.deepcopy(keep), round(sx, 2), round(sy, 2), round(sw, 2), round(sh, 2),
               module, tol, rng, out, relax)
    slice_rect(copy.deepcopy(rest), round(rx, 2), round(ry, 2), round(rw, 2), round(rh, 2),
               module, tol, rng, out, relax)
    return True


def _clamp_cut(v, extent, module):
    """The corrected clamp, MEASURED AND NOT CALLED. Read this before calling it (WP-9.4).

    IT IS NOT WIRED IN, and that is a refusal with numbers behind it rather than an oversight.
    Building it, measuring it and leaving it uncalled is the honest record of what was found:
    the defect below is real, the fix below is right, and shipping the fix on its own makes
    the corpus worse in two ways that are both consequences of what the defect was silently
    doing. Wiring it in is a package of its own, and it must replace the accidental filter
    described below with a STATED one in the same change.

      * Fatals over the 21-parti sweep go 114 -> 127 on the heuristic.
      * THE ENTRY PORCH GOES SHALLOW. On plans/tidewater-georgian-careful.json it is drawn
        10.0 x 6.0 ft with the shipped clamp and 5.0 x 8.3 ft with this one, so its clear
        depth falls 6.0 -> 5.0 and `porch-nobody-can-sit-on` (at-least 6.0) fires again --
        a fault WP-7.4 had cleared, and whose clearing that package recorded as a real gain.
        Isolated by toggling this function alone against the door weights: the porch is
        10.0 x 6.0 under BOTH door settings with the old clamp and 5.0 x something under
        both with the new one.
      * The relaxation count moves 7 -> 8, pinned verbatim in two files.

    WHY A CORRECT FIX MAKES THINGS WORSE. No winning placement at HEAD contains a
    negative-dimension room, on any of the 21 partis -- checked directly. The defect never
    reached a sheet. What it did was ELIMINATE 22.3% of candidates before they could be
    scored, and those candidates were the cramped ones. Repairing the geometry admits them to
    the competition, where some of them win. The bug was an accidental filter, and this
    codebase already has the rule for that case: a fix that removes a shield is a fix that has
    to look at what the shield was covering.

    Keep the fix here, unwired, so the next reader has the corrected arithmetic, the
    measurements, and the reason -- rather than rediscovering the inversion and shipping it.

    ---- the defect, and this function's arithmetic ----

    The clamp this replaces was `max(module * 0.6, min(extent - module * 0.6, v))`, whose
    intent is "leave at least 0.6 of a module on each side". That is impossible when
    `extent < 1.2 * module`, and the expression does not fail there -- it INVERTS: the inner
    `min` returns something below `module * 0.6`, the outer `max` then returns `module * 0.6`,
    which is larger than the rectangle, and the second child is handed a NEGATIVE dimension.

    Measured before the fix, over 3,000 candidates on plans/tidewater-georgian-careful.json:
    670 layouts (22.3%) contained at least one negative-dimension room -- cellarstair 316,
    powder 271, pantry 76, butlers 49, stair 33, porch 6, library 5 -- and 72 broke the
    exact-tiling identity by more than 0.5 sf. That identity is what `over_band()`'s published
    refusal rests on. None of them ever reached a sheet, because `level_score` makes a
    negative-area room lose: THE POOL'S DIVERSITY WAS THE SHIELD, which is a reason to fix it
    rather than to keep relying on it.

    Byte-identical where the old expression was already correct. For `extent >= 1.2 * module`
    both bounds collapse to the old ones exactly; below it they collapse toward the midpoint,
    so the cut splits the rectangle evenly and both children stay positive.
    """  # noqa: unused -- deliberately, see above
    lo = min(module * 0.6, extent / 2.0)
    hi = max(extent - module * 0.6, extent / 2.0)
    return max(lo, min(hi, v))


def _relax(relax, off, axis, at, span_lo, span_hi):
    """Record a cut that missed the bay line, WITH ITS POSITION (OQ 33).

    P7 of the interface standard says a compromise is counted AND appears on the drawing, at its
    location. It was only ever counted: this list held bare floats, so the workbench could print
    an honest tally and had nothing to place a mark with, and `RelaxationMarker` -- a component
    built for exactly this -- had no data to render. The tally was true and the drawing was
    silent about where the truth applied.

    A relaxation is a guillotine cut that did not land on the structural bay: `axis` is the axis
    it cuts ACROSS ("x" a vertical line, "y" a horizontal one), `at_ft` is where the line sits on
    that axis, and from/to are its extent along the other one. That is a joist run that does not
    land on a bearing wall, and a builder can now be shown WHICH one.
    """
    relax.append({"off_ft": round(off, 2), "axis": axis, "at_ft": round(at, 2),
                  "from_ft": round(span_lo, 2), "to_ft": round(span_hi, 2)})


def slice_rect(rooms, x, y, w, h, module, tol, rng, out, relax, depth=0, below=None):
    if not rooms: return
    if len(rooms) == 1:
        r = rooms[0]; out[r["id"]] = (round(x, 2), round(y, 2), round(w, 2), round(h, 2)); return

    # --- a spanning room becomes a slab across the whole rectangle, and the rest is sliced
    # either side of it. This is the move that turns a treemap into a plan.
    if len(rooms) > 2:
        sp = spanning(rooms, "y")
        if sp and h > w * 0.55:
            sw = max(module * 0.7, min(w * 0.4, sp["_area"] / h))
            sws, d = snap(sw, module, tol)
            slab_off = d          # raw, NOT rounded: `if round(d, 2)` swallows a sub-half-inch
                                  # miss that `if d` counted, and the pinned relaxation count is
                                  # exactly the kind of number that must not move by accident.
            sw = max(module * 0.6, min(w * 0.45, sws)) * rng.uniform(0.94, 1.10)
            rest = [r for r in rooms if r["id"] is not sp["id"] and r["id"] != sp["id"]]
            west = [r for r in rest if bias(r, "x", below) < 0]
            east = [r for r in rest if r not in west]
            # let a borderline room cross the cut sometimes, or the search has nothing to explore
            for r in list(rest):
                if abs(bias(r, "x", below)) < 0.5 and rng.random() < 0.35:
                    (east if r in west else west).append(r)
                    (west if r in west else east).remove(r)
            if not west or not east:
                west, east = partition(rest, "x", rng, below)
            aw = sum(r["_area"] for r in west); ae = sum(r["_area"] for r in east)
            wfrac = aw / (aw + ae) if (aw + ae) else 0.5
            if "centre" in (sp["type"] or "") or "center" in (sp["type"] or ""):
                wfrac = (wfrac + 0.5) / 2.0      # a centre passage is named for where it goes
            wfrac = min(0.78, max(0.22, wfrac + rng.uniform(-0.07, 0.07)))
            rem = w - sw
            # The line this decides sits at x + wwid, so a wall line below -- which is stated
            # in MODEL coordinates, not in this rectangle's -- can only be preferred by
            # snapping the absolute position. The blind path keeps the original WIDTH snap
            # byte for byte: the two are not equivalent once x is off the module, and
            # changing it silently moved the ground placement, cost CP-SAT its proof of
            # `tidewater-georgian-careful`, and took a whole afternoon to find.
            _px = (below or {}).get("x", ())
            if _px:
                _abs, dd = snap(x + rem * wfrac, module, tol, _px)
                wwid = _abs - x
            else:
                wwid, dd = snap(rem * wfrac, module, tol)
            wwid = max(module * 0.6, min(rem - module * 0.6, wwid))   # _clamp_cut: refused, see it
            out[sp["id"]] = (round(x + wwid, 2), round(y, 2), round(sw, 2), round(h, 2))
            # Both edges of the spanning slab, now that its position is known. The width snap
            # (slab_off) misses the grid at the slab's FAR edge; the wwid snap at its near one.
            if dd: _relax(relax, dd, "x", x + wwid, y, y + h)
            if slab_off: _relax(relax, slab_off, "x", x + wwid + sw, y, y + h)
            slice_rect(west, x, y, wwid, h, module, tol, rng, out, relax, depth + 1, below)
            slice_rect(east, x + wwid + sw, y, rem - wwid, h, module, tol, rng, out, relax, depth + 1, below)
            return
        sp = spanning(rooms, "x")
        if sp and w > h * 0.55:
            sh = max(module * 0.5, min(h * 0.4, sp["_area"] / w))
            rest = [r for r in rooms if r["id"] != sp["id"]]
            south = [r for r in rest if bias(r, "y", below) < 0]
            north = [r for r in rest if r not in south]
            if not south or not north: south, north = partition(rest, "y", rng, below)
            a_s = sum(r["_area"] for r in south); a_n = sum(r["_area"] for r in north)
            sfrac = a_s / (a_s + a_n) if (a_s + a_n) else 0.5
            rem = h - sh
            shgt = max(module * 0.5, min(rem - module * 0.5, rem * sfrac))
            out[sp["id"]] = (round(x, 2), round(y + shgt, 2), round(w, 2), round(sh, 2))
            slice_rect(south, x, y, w, shgt, module, tol, rng, out, relax, depth + 1, below)
            slice_rect(north, x, y + shgt + sh, w, rem - shgt, module, tol, rng, out, relax, depth + 1, below)
            return

    axis = "x" if w >= h else "y"
    if abs(w - h) < module * 0.9 and rng.random() < 0.45: axis = "y" if axis == "x" else "x"
    lo, hi = partition(rooms, axis, rng, below)
    a_lo = sum(r["_area"] for r in lo); a_tot = a_lo + sum(r["_area"] for r in hi)
    frac = a_lo / a_tot if a_tot else 0.5
    if axis == "x":
        cut = w * frac
        s, d = snap(x + cut, module, tol, (below or {}).get('x', ()))
        cut = max(module * 0.6, min(w - module * 0.6, s - x))         # _clamp_cut: refused, see it
        if d: _relax(relax, d, "x", x + cut, y, y + h)
        slice_rect(lo, x, y, cut, h, module, tol, rng, out, relax, depth + 1, below)      # lo goes west
        slice_rect(hi, x + cut, y, w - cut, h, module, tol, rng, out, relax, depth + 1, below)
    else:
        cut = h * frac
        s, d = snap(y + cut, module, tol, (below or {}).get('y', ()))
        cut = max(module * 0.6, min(h - module * 0.6, s - y))         # _clamp_cut: refused, see it
        if d: _relax(relax, d, "y", y + cut, x, x + w)
        slice_rect(lo, x, y, w, cut, module, tol, rng, out, relax, depth + 1, below)      # lo goes south
        slice_rect(hi, x, y + cut, w, h - cut, module, tol, rng, out, relax, depth + 1, below)

# ---------------------------------------------------------------- scoring one level
SHAPE_W = 6.0        # the charge per unit of aspect over a room's OWN ceiling (WP-9.4)

# BUILT, SWEPT, AND SHIPPED AT ZERO (WP-9.4). The charge per foot below a room's own stated
# short-dimension floor -- `dimensions.width_ft[0]`, declared by 58 of 60 room types, already
# read by `compose.repair()` and by `plan_check`'s room layer, and invisible to the placer.
#
# It does what it was built to do, ON THE WEAKER ENGINE ONLY. Swept over the 21 partis:
#
#   weight        0     2     6    14    30
#   below floor 100    98    90    84    69      <- monotone, and the point of the term
#   over ratio  134   133   123   119   111      <- monotone
#   fatal       119   118   124   126   135      <- worse in the middle than at the bottom
#
# That fatal column is WP-7.4's published hazard recurring: a term can be worse in the middle
# of its range than at either end, so zero and both extremes were swept.
#
# AND ON `auto`, WHICH IS WHAT SHIPS, IT IS A BAD TRADE: fatal 39 -> 42 to move rooms below
# their floor 113 -> 112. CP already holds each room inside 0.88-1.20 of its programme as a
# HARD constraint, so the floor has little left to say there, and the three fatals are real.
# The heuristic's own gain (106 -> 95) is not worth buying on the engine nobody draws with.
#
# Kept rather than deleted, at zero, so the next reader has the term, the sweep and the reason
# instead of rebuilding it. Raise the weight only with a fresh sweep ON `auto`.
WIDTH_W = 0.0


def level_score(rects, rooms):
    """Area error, aspect against the room's OWN band, width floor, exterior-wall satisfaction.

    WP-9.4 replaced a universal `if ar > 2.6` with the ceiling each room type states. Read
    `shape_band()`'s comment for the measurement; the short version is that the constant was
    looser than the corpus on 43 of 54 room types and charged the other 11 for being long,
    which is what a passage and a gallery are FOR. Weight is unchanged at 6.0 so the only
    thing that moved is which number the 6.0 multiplies.

    The width floor is new and is the same move: `dimensions.width_ft[0]` is stated by 58 of
    60 room types, is what `compose.repair()` already widens a room to, and is what
    `plan_check`'s room layer already convicts a record on. The placer was the one reader of
    that dict that could not see it -- which is how a 16 x 20 kitchen was drawn 10 x 30 while
    the record, the composer and the critic all agreed 10 ft was below its floor.
    """
    s = 0.0
    for r in rooms:
        x, y, w, h = rects[r["id"]]
        got, want = w * h, r["_area"]
        s += abs(got - want) / max(want, 1) * 10
        short, long_ = min(w, h), max(w, h)
        ar = long_ / max(short, 0.1)
        ceil, _src = shape_band(r["type"])
        if ar > ceil: s += (ar - ceil) * SHAPE_W
        floor = width_floor(r["type"])
        if floor and short < floor: s += (floor - short) * WIDTH_W
        lo, hi = band(r["type"])
        if got < lo * 0.85: s += 12
    return s

def exterior_score(rects, rooms, W, H, tol=0.6, bounds=None):
    """`bounds` (OQ 40) maps a room id to the massing element it sits in, as (x, y, W, H).

    A wing room's north wall is the WING's north wall; charged against the main block's it
    would be missing three walls it actually has, at 14 points each, and the solver would pull
    every dependency room back into the main rectangle to stop paying. With `bounds` absent --
    or on a one-element house, where every room maps to (0, 0, W, H) -- this is the arithmetic
    it has always done."""
    s = 0.0
    for r in rooms:
        want = set(r.get("exterior_walls") or [])
        if not want: continue
        x, y, w, h = rects[r["id"]]
        bx, by, bW, bH = (bounds or {}).get(r["id"], (0.0, 0.0, W, H))
        have = set()
        if y - by <= tol: have.add("S")
        if y + h >= by + bH - tol: have.add("N")
        if x - bx <= tol: have.add("W")
        if x + w >= bx + bW - tol: have.add("E")
        missing = {d for d in want if d in "NSEW"} - have
        s += len(missing) * 14
    return s

def void_enclosure_score(rects, rooms, W, H, shape, tol=0.6):
    """OQ 55: an unroofed void on a courtyard massing has to be surrounded, or it is a notch.

    Found by building the ruling and looking at the first drawing it produced: the court came
    out in the block's SW corner against two exterior walls. That is the right area in the
    right block and it is not a courtyard -- a court is defined by what encloses it, which is
    `rooms/courtyard.json`'s own first sentence, so a court open to the street is a
    contradiction of the diagram rather than a variant of it.

    How many sides may be open is a fact about the MASSING, not about the room: the same
    `courtyard` room serves `courtyard-full` (enclosed on four) and `courtyard-u` (three ranges
    and a fourth side held by a wall or left open), so the allowance is read from the massing's
    own `footprint` field. Any other shape is not charged at all -- a piazza runs along a flank
    and MUST reach the perimeter, and charging it for that would be the check misfiring on the
    case it was not written for."""
    allowed = {"courtyard": 0, "u": 1}.get((shape or "").strip().lower())
    if allowed is None: return 0.0
    s = 0.0
    for r in rooms:
        v = r.get("_void")
        if not isinstance(v, dict) or v.get("roofed"): continue
        if r["id"] not in rects: continue
        x, y, w, h = rects[r["id"]]
        touched = sum(1 for hit in (y <= tol, y + h >= H - tol, x <= tol, x + w >= W - tol) if hit)
        if touched > allowed: s += (touched - allowed) * 14
    return s

# WP-9.4 (task B). A door pair's charge is scaled by what the CORPUS says the opening between
# those two rooms IS, read from openings/grammar.json — the document that already types all
# 1,890 room pairs — rather than by one flat number for every pair in the house.
#
# Ruled by Lucas on 1 Sep 2026: a door is a hard adjacency where the grammar dimensions it as a
# real opening, and a connectivity wish otherwise. The grammar draws that line itself and needs
# no help: `open` (5.0-6.5 and 6.0-10.0 ft), `double` (5.0-6.0) and `cased-opening` (4.0-6.0)
# are openings two rooms can only have by being one architectural volume, while a `swing` at
# 2.0-3.7 ft is the connectivity case. `openings.required_wall_ft` — this corpus's ONE spelling
# of how much shared wall an opening needs — then supplies the scale, so the ratio between
# pairs comes entirely from the corpus and the only authored number is the anchor below.
#
# ANCHORED ON THE GRAMMAR'S OWN DEFAULT so the change is a re-weighting and not a re-scaling:
# `og-default` is a 2.6-3.0 ft swing, whose midpoint needs 3.5 ft of wall, and ADJ_ANCHOR is
# set so that pair costs exactly the 14 it has always cost. Every other pair moves relative to
# it, in the direction the corpus states.
ADJ_ANCHOR = 14.0 / 3.5          # points per foot of the shared wall the corpus asks for
_ADJ_CACHE = {}
_HARD_OPENING = ("open", "double", "cased-opening")


def door_weight(a_type, b_type):
    """(points, hard) for a door between two room types, from the grammar. Cached: this is
    called inside the 250-candidate loop and resolving walks the rule list."""
    key = tuple(sorted((a_type or "", b_type or "")))
    hit = _ADJ_CACHE.get(key)
    if hit is not None:
        return hit
    try:
        CO = _mod("check_openings", f"{ROOT}/build/check_openings.py")
        OP = _mod("openings", f"{ROOT}/build/openings.py")
        g = CO.load_grammar() if hasattr(CO, "load_grammar") else json.load(
            open(os.path.join(ROOT, "openings", "grammar.json")))
        rule = CO.resolve(g, a_type, C["rooms"].get(a_type) or {},
                          b_type, C["rooms"].get(b_type) or {})
        op = rule.get("opening") or {}
        band = op.get("width_band_ft") or [2.8, 3.0]
        need = OP.required_wall_ft(sum(band) / 2.0)
        out = (ADJ_ANCHOR * need, op.get("type") in _HARD_OPENING)
    except Exception:
        out = (14.0, False)          # the flat charge this replaces, if the grammar cannot be read
    _ADJ_CACHE[key] = out
    return out


def adjacency_score(rects, rooms, plan_rooms):
    """Rooms with a door between them should actually touch, weighted by what the door IS."""
    s = 0.0
    byid = {r["id"]: r for r in plan_rooms}
    for r in plan_rooms:
        if r["id"] not in rects: continue
        for d in (r.get("doors") or []):
            t = d["to"]
            if t == "exterior" or t not in rects: continue
            if touching(rects[r["id"]], rects[t]): continue
            pts, _hard = door_weight(r.get("type"), (byid.get(t) or {}).get("type"))
            s += pts
    return s / 2.0

def touching(a, b, tol=0.35):
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    if ax + aw < bx - tol or bx + bw < ax - tol: return False
    if ay + ah < by - tol or by + bh < ay - tol: return False
    ox = min(ax + aw, bx + bw) - max(ax, bx)
    oy = min(ay + ah, by + bh) - max(ay, by)
    return (ox > tol and oy > -tol) or (oy > tol and ox > -tol)

# ---------------------------------------------------------------- WP-2.2 compositional scoring
# entrance_faces (brief/plan context, 8-point compass) mapped down to this file's 4-wall model
# (N/S/E/W is all exterior_score/window placement ever used) -- a diagonal entrance is honoured
# by either of its two adjacent cardinals, not forced onto one arbitrarily.
_ENTRANCE_WALLS = {
    "N": {"N"}, "S": {"S"}, "E": {"E"}, "W": {"W"},
    "NE": {"N", "E"}, "SE": {"S", "E"}, "SW": {"S", "W"}, "NW": {"N", "W"},
}
_OPPOSITE = {"N": "S", "S": "N", "E": "W", "W": "E"}

def entrance_walls(plan):
    ef = (plan.get("context") or {}).get("entrance_faces")
    return _ENTRANCE_WALLS.get(ef, set())

def _touches_wall(rect, wall, W, H, tol=0.6):
    x, y, w, h = rect
    if wall == "S": return y <= tol
    if wall == "N": return y + h >= H - tol
    if wall == "W": return x <= tol
    if wall == "E": return x + w >= W - tol
    return False

def _dist_from_walls(rect, walls, W, H):
    """How far a room's near edge sits from the given wall set, in feet -- 0 if it touches one
    of them. Used to test the ceremonial sequence gets spatially deeper, not just door-connected."""
    x, y, w, h = rect
    best = None
    for wall in walls:
        d = {"S": y, "N": H - (y + h), "W": x, "E": W - (x + w)}[wall]
        best = d if best is None else min(best, d)
    return max(0.0, best) if best is not None else 0.0

def porch_served(plan, level=0):
    """`{room id: {entrance walls its appended porch declares}}` for this level (WP-19.1)."""
    ew = entrance_walls(plan)
    out = {}
    for lv in plan.get("levels", []):
        if (lv.get("index") or 0) != level:
            continue
        ids = {r["id"] for r in lv.get("rooms", []) if is_placed(r.get("type"))}
        for r in lv.get("rooms", []):
            if not STK.is_appended_porch(r.get("type"), C["rooms"]):
                continue
            faces = ew & set(r.get("exterior_walls") or [])
            if not faces:
                continue
            for d in (r.get("doors") or []):
                t = d.get("to") if isinstance(d, dict) else d
                if t in ids:
                    out.setdefault(t, set()).update(faces)
    return out


def entrance_score(rects, rooms, W, H, ewalls, porch_served=None):
    """WP-2.2: the entry-porch (function_class 'threshold') and whatever it opens into
    (typically an entrance-hall or centre-passage, function_class 'circulation') must sit on
    the entrance front. This is the specific bug PLAN-OF-ACTION.md names -- 'the current
    rendered Tidewater plan puts the portico inside the footprint' -- and it is weighted heavily
    enough (on the scale fatal-tier findings use elsewhere: compose.py's own SEV_W gives a
    fatal 100) that no candidate with the porch off the entrance wall can win against one that
    has it right, across the 250-candidate search."""
    if not ewalls: return 0.0
    s = 0.0
    byid = {r["id"]: r for r in rooms}
    # WP-19.1. AN APPENDED PORCH IS NOT IN `rooms` (it takes no rectangle), so the room it
    # doors into carries the charge the porch used to: 100 where that room is off the front.
    for rid, face in (porch_served or {}).items():
        if rid in rects and not any(_touches_wall(rects[rid], w, W, H) for w in (face or ewalls)):
            s += 100.0
    for r in rooms:
        if r["id"] not in rects: continue
        fc = C["rooms"].get(r["type"], {}).get("function_class")
        if fc != "threshold": continue
        rect = rects[r["id"]]
        if not any(_touches_wall(rect, w, W, H) for w in ewalls):
            s += 100.0
        # whatever this threshold room opens into should also reach the entrance front,
        # directly or by being the room that receives the sequence (a hall, not a closet).
        for d in (r.get("doors") or []):
            t = d["to"]
            if t not in rects or t not in byid: continue
            tfc = C["rooms"].get(byid[t]["type"], {}).get("function_class")
            if tfc != "circulation": continue
            if not any(_touches_wall(rects[t], w, W, H) for w in ewalls):
                s += 40.0
    return s

def principal_and_service_score(rects, rooms, W, H, ewalls):
    """WP-2.2: principal rooms (drawing-room, parlor, living-room, dining-room -- function_class
    public/living/dining) want the entrance front; service rooms (kitchen, pantry, laundry,
    mudroom -- function_class service/work) want the wall opposite it. Soft, unlike
    entrance_score -- not every principal room can reach the front of a real house, and this is
    a preference the search should trade off against area and adjacency, not a rejection."""
    if not ewalls: return 0.0
    rear = {_OPPOSITE[w] for w in ewalls if w in _OPPOSITE}
    s = 0.0
    for r in rooms:
        if r["id"] not in rects: continue
        fc = C["rooms"].get(r["type"], {}).get("function_class")
        rect = rects[r["id"]]
        if fc in ("public", "living", "dining"):
            if not any(_touches_wall(rect, w, W, H) for w in ewalls): s += 3.5
        elif fc in ("service", "work"):
            if not any(_touches_wall(rect, w, W, H) for w in rear): s += 2.0
            if any(_touches_wall(rect, w, W, H) for w in ewalls): s += 3.0  # service ON the front is worse than merely not-rear
    return s

def ceremonial_score(rects, rooms, W, H, ewalls):
    """WP-2.2: 'the ceremonial sequence approach -> porch -> passage -> principal room is a
    path of increasing privacy rank with no backtracking.' Checked geometrically, not just by
    the door graph (which the parti already fixed at compose time and this solver cannot
    change): a principal room reached through a threshold room should sit spatially DEEPER
    into the plan (farther from the entrance wall) than the threshold room it passes through,
    door hop by door hop, for exactly the hops privacy_rank actually rises. Scoped to the direct
    porch-to-hall-to-principal-room chain PLAN-OF-ACTION.md's own acceptance example names, not
    an arbitrary-length whole-plan traversal -- see docs/geometry.md for what that would take."""
    if not ewalls: return 0.0
    byid = {r["id"]: r for r in rooms}
    s = 0.0
    for r in rooms:
        if r["id"] not in rects: continue
        rank = C["rooms"].get(r["type"], {}).get("privacy_rank")
        if rank is None: continue
        d_here = _dist_from_walls(rects[r["id"]], ewalls, W, H)
        for door in (r.get("doors") or []):
            t = door["to"]
            if t not in rects or t not in byid: continue
            trank = C["rooms"].get(byid[t]["type"], {}).get("privacy_rank")
            if trank is None or trank <= rank: continue        # only check rank-increasing hops
            d_there = _dist_from_walls(rects[t], ewalls, W, H)
            if d_there < d_here - 0.6:                          # backtrack: the deeper room is nearer the street
                s += 6.0 * (trank - rank)
    return s

def centre_hall_symmetry_score(rects, rooms, W, H, tol_frac=0.18):
    """WP-2.2: 'on a centre-hall parti the plan is symmetric about the passage to a stated
    tolerance.' Gated on the same spanning-circulation-room test the bay-grid slicer already
    uses for a centre passage (spanning() in this file) -- only a plan that actually has one is
    a centre-hall parti at all. For each room on one side of the spanning room's centreline,
    reward a same-type room roughly mirrored to the other side within tol_frac of the
    footprint's own width; a lone (unmirrored) room pays a small, not punitive, penalty --
    plenty of correct centre-hall plans have one asymmetric service room."""
    sp = spanning(rooms, "y") or spanning(rooms, "x")
    if not sp or sp["id"] not in rects: return 0.0
    sx, sy, sw, sh = rects[sp["id"]]
    axis_x = sw < sh  # a passage spanning north-south splits the plan left/right (mirror in x)
    centre = sx + sw / 2 if axis_x else sy + sh / 2
    tol = (W if axis_x else H) * tol_frac
    others = [r for r in rooms if r["id"] != sp["id"] and r["id"] in rects]
    used = set()
    s = 0.0
    for r in others:
        if r["id"] in used: continue
        rx, ry, rw, rh = rects[r["id"]]
        rc = rx + rw / 2 if axis_x else ry + rh / 2
        best, bd = None, None
        for o in others:
            if o["id"] == r["id"] or o["id"] in used or o["type"] != r["type"]: continue
            ox, oy, ow, oh = rects[o["id"]]
            oc = ox + ow / 2 if axis_x else oy + oh / 2
            # a mirror pair sits on opposite sides of the centreline at roughly equal distance
            if (rc - centre) * (oc - centre) >= 0: continue
            d = abs(abs(rc - centre) - abs(oc - centre))
            if bd is None or d < bd: best, bd = o, d
        if best and bd <= tol:
            used.add(r["id"]); used.add(best["id"])
        else:
            s += 1.5
    return s

# ---------------------------------------------------------------- joint scoring
# WP-7.4 (OQ 95). The one NAMED weight in this file, and it is named because it was chosen by
# sweep rather than by analogy -- see the measurement in vertical_score below. Its neighbours
# (the wet-stack 8, the transfer-beam 2.0) are inline literals like every other weight here;
# this one carries a name so the sweep that set it can be re-run against it.
STACK_W = 40.0

# Re-exported from the leaf under the names this file used before the move, so any caller that
# already had `geometry.stacking_report` or `geometry.multi_level_disclosure` keeps working.
STACK_UNJUDGED_REASONS = STK.STACK_UNJUDGED_REASONS
PLACED_LEVEL_INDICES = STK.PLACED_LEVEL_INDICES


def stacking_report(plan):
    return STK.report(plan, weight=STACK_W)


def multi_level_disclosure(plan):
    return STK.multi_level_disclosure(plan, is_placed)

# DECLARED STACKING AS A RULE RATHER THAN A CHARGE (WP-11.5). A named switch, not a literal
# threaded through the loop, for the reason WP-7.4 records: `_SOLVE_CACHE` is keyed on call
# ARGUMENTS, so a sweep over a module constant silently measures the first value unless the
# cache is cleared -- and a sweep that cannot be run is a rule nobody can refuse. Clear
# `_SOLVE_CACHE` between settings.
#
# **DEFAULT OFF, AND THE NUMBER THAT DECIDED IT IS A 40 FT CLEAR SPAN.** The rule works: broken
# claims 4 -> 1 on the spec Colonial and 8 -> 2 on the Tidewater at the shipped 250 candidates,
# and 4 -> 0 and 3 -> 0 at 1,000. It also more than halves the spec Colonial's worst squeezed
# room (Stair Hall 53% short -> 16%, total shortfall 46 sf -> 30 sf). But at 250 candidates the
# strict candidate on that same plan introduces **two over-capacity clear spans where there were
# none, the worst 40.0 ft against a 20 ft capacity** -- a structural defect on a shipped
# reference plan, traded for a waste stack. On the Tidewater plan the same trade goes the other
# way: 2 spans -> 4, but the worst falls 53.9 ft -> 36.0.
#
# Two shipped plans, opposite structural verdicts, at a pool size the infrastructure audit says
# is already the server's bound and at which the rule is NOT free. That is a ruling, not a
# default: `oq/a-placement-rule-is-free-at-a-pool-the-server-cannot-afford`. The mechanism is
# built, guarded and measured both ways; flipping it is one line.
STACK_HARD = False

# WP-7.4 (OQ 97). The span charge, and both halves of its form were chosen by sweep.
#
# OQ 97 asked whether span capacity should be a search term "and at what force", and answered
# its own cost question wrongly: it said putting the check in a 250-candidate loop is the
# "25 s x N cost that build_section's own docstring exists to avoid". That 25 s is the SOLVE
# inside build_section, which the candidate loop already has. The check itself --
# structure.wall_lines -> bearing_lines -> span_check over rects that already exist -- measures
# 0.026 s for 250 iterations, against the 250-candidate search's own 0.21 s. So the corpus's
# REAL structural check is affordable here and the "cheap proxy" OQ 97 speculated about is not
# needed. A proxy would also have been wrong: geometry.wall_lines collects every room edge and
# cannot tell bearing from partition, so its widest gap is an under-estimate of the clear span
# -- which is exactly the error WP-7.4 had just removed from span_check itself.
#
# PROPORTIONAL TO HOW FAR OVER CAPACITY THE SPAN IS -- `SPAN_W * span/capacity` -- and the
# ratio rather than the absolute overage, so a hand-framed 20 ft bay and a light-frame joist
# table compare on the same scale. Because ONLY over-capacity spans are charged, that ratio is
# greater than 1 by construction: a marginal violation already costs about SPAN_W and a 60 ft
# run over a 20 ft capacity costs three times it. (This was first written as
# `SPAN_W * (1 + (span/cap - 1))` under a comment arguing for "flat plus graded, because
# neither alone is right". The two are the same expression. The comment described a
# distinction the code did not make, which is the WP-6.4 failure mode in code an hour old --
# the algebra is stated here so the next person does not re-derive the argument.)
SPAN_W = 20.0


def over_capacity_spans(rects_by_level, prep, W, H, bay, style, floor_catalog, elements=None):
    """Over-capacity clear spans, using structure.py's own check rather than a restatement.

    Returns the span records themselves -- `{axis, from_ft, to_ft, span_ft, member,
    max_span_ft, note, level}` -- because WP-11.12 puts them on the record so the critic can
    name each one. `_span_charge` below sums this; nothing recomputes it.

    Deliberately NOT re-spelled here. There are already two `wall_lines` in this tree
    (this file's, over raw rects, and structure's, over placed room records) and the
    REF_RE/CITE_RE/parseCite drift is what a third spelling of one rule costs. `structure`
    imports this module, so it is loaded lazily on first use rather than at import."""
    if floor_catalog is None:
        # the catalogue could not be read: the span cannot be evaluated, so it is not scored
        # and not reported as clear either. A zero here would read as "no span exceeds
        # capacity", which is the OQ 52 lie in the cheapest possible place. `_span_charge`
        # turns this empty list back into the None the record carries.
        return []
    rooms_by_level = {}
    for idx, rects in rects_by_level.items():
        if not rects: continue
        rs = []
        for r in prep.get(idx, []):
            v = rects.get(r["id"])
            if not v: continue
            g = {"x_ft": v[0], "y_ft": v[1], "width_ft": v[2], "depth_ft": v[3]}
            # a wall facing an unroofed void is weather-facing and bearing (OQ 55), and
            # structure.wall_lines reads that off the geometry block, not the catalogue
            vd = r.get("_void")
            if isinstance(vd, dict):
                g["void"] = {"heated": False, "roofed": bool(vd.get("roofed"))}
            rs.append({"id": r["id"], "geometry": g})
        if rs:
            rooms_by_level[idx] = rs
    return spans_over_capacity(rooms_by_level, W, H, bay, style, floor_catalog,
                               elements=elements)


# The element-containment tolerance, read from the leaf so there is ONE of it. WP-11.15's
# audit found the workbench transcribing this at 0.01 against the leaf's 0.5 -- fifty times
# tighter under a comment claiming it was the same rule.
EL_TOL = 0.5


def spans_over_capacity(rooms_by_level, W, H, bay, style, floor_catalog, elements=None):
    """The same check over PLACED ROOM RECORDS, which is the shape a solved plan already has.

    Two callers with two shapes and ONE arithmetic: the search holds rectangles and a prep
    list, and a finished record holds rooms with a `geometry` block. `over_capacity_spans`
    above converts the first into the second and this does the work. A second loop over the
    same `span_check` results is exactly the third-spelling defect this file refuses.
    """
    if floor_catalog is None:
        return []
    ST = _mod("structure", f"{ROOT}/build/structure.py")
    out = []
    for idx, rs in rooms_by_level.items():
        if not rs: continue
        # WP-11.9: this level's own elements, or None for one rectangle. Keyed by LEVEL and not
        # taken plan-wide, because the placer lays every upper room into the main block (that is
        # `multi_level`'s own disclosure) -- handing level 1 a dependency envelope with no rooms
        # inside it would manufacture exactly the phantom span that package removes.
        _els = (elements or {}).get(idx)
        # ONE PASS PER ELEMENT, WHICH IS MAIN'S SPELLING AND IS BETTER THAN THE ONE THIS BRANCH
        # HAD. Both Phase 11s fixed the same defect -- a dependency's partitions becoming
        # bearing lines out beyond the main block, `span_check` manufacturing a clear span
        # ACROSS THE HYPHEN GAP between two buildings, and the dependency itself modelled with
        # no envelope at all, wrong in both directions from one reading. This branch passed an
        # element LIST into `wall_lines`; main runs `wall_lines`/`bearing_lines`/`span_check`
        # once per element over that element's own rooms, so the cross-gap span cannot be
        # computed rather than being filtered out afterwards. The merge keeps main's, and this
        # is that loop over the bounds this function is handed.
        #
        # Membership is GEOMETRIC here and by TAG in `structure._element_groups`, and the
        # difference is forced rather than chosen: the search calls this with synthesised
        # `{"id", "geometry"}` rooms that carry no `block` tag at all, so the tag join is not
        # available on that path. `elements` is None on every plan in this corpus (one
        # rectangle) and the charge is then byte-identical to what it was.
        for (ex, ey, eW, eH) in (_els or [(0.0, 0.0, W, H)]):
            here = rs if _els is None else [
                r for r in rs
                if (r["geometry"]["x_ft"] >= ex - EL_TOL
                    and r["geometry"]["y_ft"] >= ey - EL_TOL
                    and r["geometry"]["x_ft"] + r["geometry"]["width_ft"] <= ex + eW + EL_TOL
                    and r["geometry"]["y_ft"] + r["geometry"]["depth_ft"] <= ey + eH + EL_TOL)]
            if not here:
                continue
            bearing = ST.bearing_lines(ST.wall_lines(here, eW, eH, origin=(ex, ey)), bay)
            for sp in ST.span_check(bearing, eW, eH, style, floor_catalog, origin=(ex, ey)):
                if sp["ok"] or not sp.get("max_span_ft"): continue
                out.append(dict(sp, level=idx))
    return out


def _span_charge(rects_by_level, prep, W, H, bay, style, floor_catalog, elements=None):
    """The charge and the count, summed from `over_capacity_spans` rather than recomputed.

    WP-11.12 split the list out of this function so a record writer can name the spans
    individually -- `plan_check` had no span finding of any kind, so an over-capacity run
    reached no sheet, no critique and no revision report (OQ 98's reporting half). The
    arithmetic is unchanged and this is deliberately the ONLY summing of it; the alternative
    was a second loop over the same `span_check` results, which is the third-spelling defect
    this file's own `_span_charge` docstring exists to refuse.
    """
    if floor_catalog is None:
        return 0.0, None
    spans = over_capacity_spans(rects_by_level, prep, W, H, bay, style, floor_catalog,
                                elements=elements)
    charge = sum(SPAN_W * (sp["span_ft"] / sp["max_span_ft"]) for sp in spans)
    return charge, len(spans)


def element_of(plan, groundrooms):
    """`{ground_room_id: element_id}`, or `{}` on a one-element plan (WP-11.6, layer 3).

    The join is the room's own `block` tag and NOT `footprint.blocks`, and the reason is an
    ordering one that cost a first attempt: `blocks_record` writes that list inside
    `write_record`, AFTER the search loop this runs in, so a map built from it is empty exactly
    where the charge is decided. The tag is what `blocks_for` itself groups on
    (`is_block_tag(r.get("block"))`), so reading it here is the same spelling one step earlier.

    `{}` on a plan where no ground room carries a tag, which is every plan in this corpus."""
    tagged = {r["id"]: r["block"] for r in (groundrooms or []) if is_block_tag(r.get("block"))}
    if not tagged:
        return {}
    return {r["id"]: tagged.get(r["id"], "main") for r in groundrooms}


def declared_stack_breaks(g, u, upperrooms, elements=None):
    """Every `stacks_over` claim the placement BREAKS, in ONE place (WP-11.5).

    The test is `stacking.lands` -- CONTAINMENT, the smaller rectangle at least 90% inside the
    larger -- which is what `stacking.judge` reads for the record and therefore what
    `plan_check`'s drawn layer reports, so the search, the charge and the critic cannot convict
    and acquit the same house. It was strict positive intersection until WP-13.2, under which a
    0.16 sf corner was a landed stack. It was spelled once inside `vertical_score` and is now
    read once here, because WP-11.5 needs the same test at CANDIDATE-REJECTION time and a second
    transcription is the `openings.required_wall_ft` error (an arbiter carrying its own copy of
    a rule) in a new place. `geometry_cp.py`'s soft penalty still means intersection until
    WP-13.3 makes the stack hard on the prover.

    A CLAIM WHOSE TARGET IS NOT ON THE LEVEL BELOW IS NOT A BREAK AND IS NOT RETURNED. The
    generator cannot answer it; counting it as broken would convict a placement of something
    nobody could have placed, and counting it as satisfied would be a fake pass. It is neither,
    and `declared_stack_census` below is what says how many there are."""
    ut = {r["id"]: r for r in upperrooms}
    out = []
    for rid, (x, y, w, h) in u.items():
        so = (ut.get(rid, {}) or {}).get("stacks_over")
        if not so:
            continue
        t = g.get(so)
        if not t:
            continue
        # A CLAIM ACROSS TWO MASSING ELEMENTS IS UNJUDGED, NOT BROKEN (WP-11.6, layer 3 of 6).
        # The placer lays only level 0 into elements, so every upper room is inside the main
        # block and a dependency is entirely outside it -- 14 ft away at the closest on the
        # reference fixture, the hyphen's own default gap. No placement this engine can produce
        # puts an upper room over a dependency room, so charging STACK_W for the failure
        # convicts the record of something the generator cannot do. Measured: an upper bath
        # declaring `stacks_over` a kitchen tagged into a west dependency was charged 40 points
        # and told "is drawn clear of it", which reads as a placement gone wrong rather than a
        # claim nobody could keep. That is the OQ 52 family.
        #
        # It is returned as `unjudged` rather than dropped, so a caller counting breaks and a
        # caller reporting them see the same three states the rest of this corpus uses.
        if (elements or {}).get(so, "main") != "main":
            out.append({"room": rid, "over": so, "name": ut[rid].get("name") or rid,
                        "unjudged": f"in the {elements[so]} element"})
            continue
        if not STK.lands((x, y, w, h), t):
            out.append({"room": rid, "over": so,
                        "name": ut[rid].get("name") or rid})
    return out


def stack_breaks_only(g, u, upperrooms, elements=None):
    """The BROKEN claims alone -- what a charge and a rejection may act on. An unjudged claim is
    neither, and a caller that treated the full list as breaks would charge for one."""
    return [b for b in declared_stack_breaks(g, u, upperrooms, elements)
            if not b.get("unjudged")]


def declared_stack_census(g, u, upperrooms):
    """`{claimed, judged, broken, unjudged}` for a placement's declared stacking.

    THREE STATES, because two would lie: `unjudged` counts a claim whose target is not on the
    level below or whose own room was not placed, and `judged` is the denominator any rate
    should be read against. A placement that satisfies zero of zero claims is not a placement
    that stacks."""
    ut = {r["id"]: r for r in upperrooms}
    claimed = judged = 0
    for r in upperrooms:
        if not r.get("stacks_over"):
            continue
        claimed += 1
        if r["id"] in u and g.get(r["stacks_over"]):
            judged += 1
    broken = len(declared_stack_breaks(g, u, upperrooms))
    return {"claimed": claimed, "judged": judged, "broken": broken,
            "satisfied": judged - broken, "unjudged": claimed - judged}


def vertical_score(g, u, groundrooms, upperrooms, plan):
    """The reason both levels are solved together: bearing lines, stacks, and the stair."""
    if not u: return 0.0, []
    s, notes = 0.0, []
    # WP-11.9, the third of the six layers. A ground wall can only support an upper wall that
    # stands over it, and this read EVERY ground rect -- so a dependency wall 37 ft west of the
    # house counted as support for an upper wall above the main block, WHERE THERE IS NO UPPER
    # FLOOR AT ALL. Measured on the hand-tagged Tidewater record. The test is containment in the
    # upper level's own extent rather than element membership, deliberately: it is the same
    # answer on a tagged plan (the placer lays every upper room in the main block) and it is
    # also right for a dependency that DOES carry an upper storey, which element membership
    # alone would not be. On a one-rectangle house the upper extent is inside the block and
    # every ground rect is kept, so nothing moves.
    ux0 = min(v[0] for v in u.values()); ux1 = max(v[0] + v[2] for v in u.values())
    uy0 = min(v[1] for v in u.values()); uy1 = max(v[1] + v[3] for v in u.values())
    under = {rid: v for rid, v in g.items()
             if min(v[0] + v[2], ux1) - max(v[0], ux0) > 0.01
             and min(v[1] + v[3], uy1) - max(v[1], uy0) > 0.01}
    gx, gy = wall_lines(under)   # the same spelling the generator slices against (WP-7.1)
    off = 0
    for rid, (x, y, w, h) in u.items():
        for val, lines in ((x, gx), (x + w, gx), (y, gy), (y + h, gy)):
            if not any(abs(val - L) <= 0.75 for L in lines): off += 1
    s += off * 2.0
    if off: notes.append(f"{off} upper wall line(s) do not continue to a wall below; each is a transfer beam.")
    gt = {r["id"]: r for r in groundrooms}
    wet_g = {rid: v for rid, v in g.items() if set(gt.get(rid, {}).get("fixtures") or [])}
    ut = {r["id"]: r for r in upperrooms}
    for rid, (x, y, w, h) in u.items():
        if not set(ut.get(rid, {}).get("fixtures") or []): continue
        cx, cy = x + w / 2, y + h / 2
        over = any(vx <= cx <= vx + vw and vy <= cy <= vy + vh for (vx, vy, vw, vh) in wet_g.values())
        if not over: s += 8; notes.append(f"{ut[rid].get('name') or rid} sits over no wet room; its stack has nowhere to land.")
    # DECLARED STACKING, CHARGED (WP-7.4, OQ 95). A room whose record says it sits over
    # another room and does not is a waste stack with nothing under it -- a defect that
    # survives the life of the building. Until this package it was REPORTED by
    # plan_check.drawn_layer and prevented by neither engine.
    #
    # THIS SUPERSEDES TWO PUBLISHED REFUSALS, AND BOTH ARE WORTH KNOWING BEFORE TOUCHING IT.
    #
    # (1) WP-6.3 built a stacking charge, swept it at 100x and 10,000x, got BYTE-IDENTICAL
    # output, and concluded "the search can only re-rank blind candidates and can never
    # produce a stacking one". The measurement was sound and the conclusion drawn from it was
    # not. That charge keyed on landing-over-stair, a pair neither shipped plan declared at the
    # time, so it was inert for a reason that had nothing to do with the search's reach.
    # WP-11.6 authored the pair (the record's own parti had always declared it) and the charge
    # is live on it: measured, the landing lands and so does the upper passage. WP-7.1 falsified
    # the stated reason directly: over 24 seeds the winning candidate satisfies 1 to 3 of
    # tidewater's 3 cross-level claims. The search reaches stacking placements.
    #
    # (2) WP-7.1 then made the generator level-aware and moved broken claims 26/47 -> 27/47:
    # flat. That is also true, and it is not evidence against a term. Moving a cut line moves a
    # wall; it does not move a room over another room. Bearing continuity and declared stacking
    # are two problems and OQ 95 conflated them.
    #
    # WHAT MADE THE TERM LOOK INERT WAS THE SIZE OF THE POOL IT WAS RE-RANKING. Measured over
    # 2,000 candidates (5 seeds x 400) rather than the shipped 250 at one seed: on
    # tidewater-georgian-careful, 12 candidates beat the winner's 3 broken claims WHILE KEEPING
    # THE PORCH ON THE ENTRANCE FRONT, at a cost of +41.3 points; on spec-builder-colonial, 6
    # candidates at +2.1. In the thin pool the only better-stacking candidates are ones that
    # move the porch off the front -- entrance_score 0 -> 100, WP-2.2's founding bug -- which is
    # why the break-even read 378 and 52 there. A sampling artefact, not a property of the
    # charge.
    #
    # THE TEST IS plan_check's, DELIBERATELY. `stacking.lands` -- containment, the smaller
    # rectangle at least 90% inside the larger (WP-13.2; strict positive intersection before
    # it) -- read through `declared_stack_breaks`, the same leaf function plan_check.py's drawn
    # layer reads through `stacking.judge`, so the search and the critic cannot convict and
    # acquit the same house. Do not "improve" it to a centroid or another fraction here without
    # changing it there in the same commit -- that is the openings.required_wall_ft error (an
    # arbiter carrying its own transcription of a rule) in a new place.
    #
    # A CLAIM WHOSE TARGET IS NOT ON THE LEVEL BELOW IS UNJUDGED AND IS NOT CHARGED. The
    # generator cannot answer it and a zero would read as a pass (the OQ 52 rule).
    _els = element_of(plan, groundrooms)
    for br in declared_stack_breaks(g, u, upperrooms, _els):
        if br.get("unjudged"):
            notes.append(f"{br['name']} declares it stacks over "
                         f"{gt.get(br['over'], {}).get('name') or br['over']}, which is "
                         f"{br['unjudged']} — COULD NOT EVALUATE: this placer lays only the "
                         f"ground level into elements, so no upper room can be placed over a "
                         f"dependency and the claim can neither hold nor be broken here.")
            continue
        s += STACK_W
        notes.append(f"{br['name']} declares it stacks over "
                     f"{gt.get(br['over'], {}).get('name') or br['over']} and is drawn clear "
                     f"of it.")

    # OQ 55: nothing may sit over an UNROOFED reserved void. A courtyard is open to the sky --
    # a room placed above it has no floor and no bearing, and the roof plane it would need is
    # the hole. A ROOFED void is the opposite case and is deliberately not charged: the whole
    # point of separating `roofed` from `within_footprint` is that a Charleston single's upper
    # piazza sits on its lower one, and that is correct rather than a defect.
    open_voids = {rid: g[rid] for rid in g
                  if isinstance(gt.get(rid, {}).get("_void"), dict)
                  and not gt[rid]["_void"].get("roofed") and rid in g}
    for rid, (x, y, w, h) in u.items():
        if isinstance(ut.get(rid, {}).get("_void"), dict): continue   # void over void is fine
        for vid, (vx, vy, vw, vh) in open_voids.items():
            ox = min(x + w, vx + vw) - max(x, vx)
            oy = min(y + h, vy + vh) - max(y, vy)
            if ox > 1.0 and oy > 1.0:
                s += 40
                notes.append(f"{ut[rid].get('name') or rid} is placed over "
                             f"{gt[vid].get('name') or vid}, which is open to the sky: "
                             f"no floor under it, no bearing, and the roof it needs is the hole.")
    return s, notes

# ---------------------------------------------------------------- the solve
def lot_usable_width_ft(plan):
    """WP-2.4. Same rule as build/compose.py's own lot_usable_width_ft -- kept as a second,
    independent copy rather than a cross-module import, because geometry.py is loaded
    standalone via _mod() throughout this codebase (see main(), and every test's
    geometry_module fixture) and importing compose.py into it would pull in the composer's
    own heavy corpus load for a four-line helper. If this drifts from compose.py's version,
    docs/site.md says so and names both call sites."""
    site = plan.get("site") or {}
    ctx = plan.get("context") or {}
    lot_width = site.get("lot_width_ft")
    if lot_width is None: lot_width = ctx.get("lot_width_ft")
    if lot_width is None: return None
    side = site.get("setback_side_ft") or 0
    return max(0.0, lot_width - 2 * side)

def prep_rooms(plan):
    """Rooms per level index, each carrying the `_area` its own record declares. Shared by the
    heuristic search below and the CP-SAT engine (WP-2.3, build/geometry_cp.py) so the two
    engines place exactly the same room set. Returns **(levels, prep)**, or (levels, None) when
    there is no ground level.

    That order is the one every caller reads and the comment above the `return` explains why it
    is not the other branch's; this line said `(prep, levels)` until WP-11.13, which is the
    order of the branch that did NOT survive the 25 Aug merge. Nothing reads a docstring, so
    nothing caught it -- WP-6.4's own class, in the one function both engines call to agree
    about the room set.

    Since OQ 55 this is no longer only indoor rooms: reserved voids (outdoor rooms whose own
    record says they sit within the block -- a courtyard, a piazza, a loggia) are placed too,
    carrying `_void`. Terraces and anything else with no `void` block still drop out here,
    which is right: a terrace is appended at grade and the block would be the same shape
    without it.

    (Named `prep_rooms` after the 25 Aug merge: two sessions built WP-2.3 independently and
    this function had two names. `geometry_cp.py` calls this one, so it is the one that
    survives; the void handling is the other branch's and is kept.)"""
    levels = {lv.get("index", i): lv for i, lv in enumerate(plan["levels"])}
    prep = {}
    for idx, lv in levels.items():
        rs = []
        for r in lv["rooms"]:
            if not is_placed(r["type"]): continue
            q = dict(r); q["_area"] = (r.get("width_ft") or 10) * (r.get("length_ft") or 12)
            # OQ 55: a reserved void is placed and dimensioned like any other room, and is
            # marked here so every consumer that means HEATED area rather than FOOTPRINT area
            # can tell the difference. `_void` is False on an indoor room and a dict on a void,
            # so the flag carries the roofed/unroofed fact with it rather than needing a second
            # corpus lookup at each use.
            q["_void"] = void_spec(r["type"]) or False
            rs.append(q)
        prep[idx] = rs
    # (levels, prep), which is the order geometry_cp.py unpacks at its two call sites. The
    # other branch returned (prep, levels) and signalled "no ground level" by returning None
    # for prep; that guard is kept below at the one caller that needs it, because silently
    # returning None here would make the CP engine's `levels, prep = ...` bind prep to a level
    # dict. Merge of 25 Aug: two independent WP-2.3 implementations, one surviving signature.
    return levels, prep


# Footprint depth from the MASSING's own pile: a single-pile house is one room deep and a
# double-pile two, and inventing an aspect ratio instead produces a house that is the right
# area and the wrong shape.
PILE = {"single-pile": 22.0, "one-and-a-half-pile": 28.0, "double-pile": 36.0,
        "triple-pile": 46.0, "variable": 32.0}


# ---------------------------------------------------------------- massing elements (OQ 40)
# A house is one rectangle in this corpus until a room says otherwise. OQ 40 was ruled on
# 3 Sep 2026: a dependency is a SECOND MASSING ELEMENT -- not a second plan level (which
# `write_record` below would hand an empty source and draw nowhere, while structure.py's
# unfiltered eave sum added its storey height to the main block) and not a new record kind
# (which forfeits plan_check's `via` bridge, on which butlers-pantry's HARD must_adjoin
# kitchen depends). A room joins an element by its own `block` field; a room with none is in
# the main block.
#
# THE DISCIPLINE THIS FUNCTION EXISTS TO KEEP: a plan that declares no second block must place
# BYTE-IDENTICALLY. All sixteen plans in this corpus are one rectangle, two of them ship, and
# their placements and pinned relaxation counts are the regression guard for the whole change.
# So the one-block case returns a single element at 0,0 covering the footprint derive_footprint
# already computed, every room in it, in `prep`'s own order -- which makes the slice call below
# the same call with the same rng draws, not a similar one.
HYPHEN_DEFAULT_FT = 14.0   # dependency-and-hyphen.json bands hyphen_length_ft 12-20. NOT the band's
                           # midpoint, which is 16 -- an earlier comment here said so and was wrong;
                           # used only until a hyphen room is placed and states its own width.

# WP-11.13. THE QUANTUM THE PROVING MODEL ROUNDS A NON-MAIN ELEMENT'S BOX TO, in feet.
#
# `geometry_cp._element_boxes` makes a room's integer box a SUBSET of its element's stated box
# -- `ceil` the low edge, `floor` the high one -- deliberately, so nothing CP proves is outside
# the mass the record states. The main block is snapped integral (`_snap_fpd`) so that is the
# identity on it. A dependency is not: its edges land on 23.37 and its origin on a half-foot,
# and BOTH roundings bite, so the integer box is up to two quanta shorter than the stated one
# in each axis.
#
# `flank_sizes` below (this branch called it `dependency_sizes`) sized the stated box to
# composed into a box provably smaller than the rooms it had to hold -- measured on the
# hand-tagged Tidewater at coverage 1.016 needed for the dependency and 1.067 for the hyphen,
# against a floor of 0.97. Not a tolerance and not a taste: the allowance is two quanta per
# axis because two edges are rounded inward, and it is derived from that rule rather than
# chosen. `tests/test_element_capacity.py` holds this against `geometry_cp.U`, which is its
# reciprocal and the only other place the grid is spelled.
ELEMENT_GRID_FT = 1.0


def is_block_tag(v):
    """Is this `block` field a massing-element id? One rule, read in both places that ask.

    A `block` is an id, and only a non-empty STRING is one. The plan record on the heavy
    workbench routes is caller-supplied and nothing validates it against the schema before it
    reaches here, so a list or a dict arriving in this field became a `TypeError: unhashable
    type` inside `blocks_for`'s `setdefault` -- an HTTP 500 from a field the schema types
    `string`. Anything else is ignored, which puts the room in the main block: the conservative
    answer, and the same one a record written before this field existed already gets.

    It is a named function rather than an inline test because two readers here ask the same
    question -- `blocks_for` and `flank_sizes` -- and the two answering differently is how
    a room comes to be sized into one element and placed in another. A THIRD reader used to ask
    it, `solve()`'s CP refusal, and WP-11.11 removed that refusal by teaching the model about
    elements; the sentence naming it is corrected here rather than left, because a comment
    pointing at a caller that no longer exists is the "until X lands" class (WP-6.4).
    """
    return isinstance(v, str) and bool(v.strip())


def _grid_y(h, main_h):
    """The element's y: exactly centred where `_centred_depth` made that integral (an integral main
    block -- every prover footprint, `_snap_fpd`), else the whole foot nearest the centring. The
    second case is the SEARCH's own unsnapped footprint (the careful record's main block is
    45 x 37.24 there), where an exactly centred element would land on a fractional y and the
    prover's inward rounding of that box would take its strips back; there the element stands up
    to half a foot off the axis, which is said here because it is a cost."""
    y = (main_h - h) / 2.0
    return y if abs(y - round(y)) < 1e-6 else float(round(y))


# WHERE A FLANKING RANGE STANDS ALONG THE MAIN BLOCK'S DEPTH (ruled by Lucas, 26 to 27 Nov 2026).
# Every dependency was centred on the main block's axis, which is the five-part house's rule: two
# dependencies that answer each other. `groupings/dependency-and-hyphen.json` states the other case
# in the same hard sentence -- "Where dependencies are paired they are symmetrical about the main
# block's axis; where there is one, it does not sit on the entrance elevation." So a house with
# dependencies on ONE flank lays that range against its REAR wall, the face opposite the stated
# entrance front, and a house with a range on each flank keeps the axis. Measured on the composed
# centre-passage double pile before the ruling: with its one range centred, the main block could
# not hold its type's facts at any depth tried to +6 ft; with the range against the rear wall the
# whole house held every fact in 3 to 10 s. The record of the question and the answer is
# `oq/the-double-piles-service-wing-cannot-tile-on-its-hyphens-face`.
#
# Where the entrance front is not stated, or is stated on the flank's own axis (E or W), there is
# no rear to read and the range keeps the axis. That is a reading declined, not a default taken.
#
# AND THE RECORD STATES IT (`plan.flank_laying`, plan schema 0.14.0). The first build of the ruling
# read it off the flank alone, which also moved the one SHIPPED record with a dependency,
# `plans/tidewater-georgian-careful.json`. Measured on that record before anything was pinned: on
# the prover its verdict is unchanged (refused PROVEN for bearing, hearth and tiling, 1 fatal and
# 45 serious findings on both trees); on the search it is worse (fatal 6 to 9, serious 59 to 65,
# the hearth fact held to downgraded), and 14 tests of the 361 in the seventeen element files went
# red on it alone. Moving a shipped placement inside a package about something else is what this
# project has declined each time it came up (WP-11.13 left the `block` tags to WP-11.16; Phase 17
# left `oq/a-shipped-record-files-a-wet-stack-as-structural` at a ceiling of one). So the laying
# is a statement the record carries, the composer writes it on what it composes, and the shipped
# record does not carry it yet: `oq/the-shipped-range-is-still-laid-on-the-axis`.
def flank_laying(plan, rows):
    """`("rear", wall)` where the record states `flank_laying: rear`, the flanking elements stand
    on one side of the main block, and the record states an entrance front on the depth axis; else
    `("axis", None)`. `wall` is the main block's rear face, "N" or "S"."""
    if (plan or {}).get("flank_laying") != "rear":
        return "axis", None
    sides = {el["side"] for el in rows}
    front = entrance_walls(plan)
    if len(sides) == 1 and len(front) == 1:
        f = next(iter(front))
        if f in ("S", "N"):
            return "rear", ("N" if f == "S" else "S")
    return "axis", None


def _whole(v):
    """`v` where it is on the whole-foot grid, else the nearest whole foot -- `_grid_y`'s own rule
    for the search's unsnapped footprint, and the same stated cost: up to half a foot off."""
    return v if abs(v - round(v)) < 1e-6 else float(round(v))


def _rear_y(h, main_h, rear):
    """The y of an element `h` deep standing against the main block's `rear` face."""
    return 0.0 if rear == "S" else _whole(main_h - h)


def _centred_depth(h, main_h):
    """The whole-foot depth at or above `h` that centres EXACTLY on a main block of depth `main_h`
    (WP-17.4): where the main block is integral, `(main_h - h)` must be even, or the centred element
    lands on a half-foot and the prover's inward rounding takes a strip off each side. A
    non-integral main block (the search's own footprint, which only the prover snaps) is left alone."""
    if abs(main_h - round(main_h)) > 1e-6:
        return h
    if (int(round(main_h)) - int(round(h))) % 2:
        h += 1.0
    return h


# WHICH ROOM MAY BE THE LINK OF AN ELEMENT (26 Nov 2026). It was a circulation room alone -- a back
# hall, a breezeway, a gallery. Lucas ruled that day that the garage of a house with a service wing
# is ITS OWN MASS, linked by the mudroom, and a mudroom is a `threshold` room: the place one passes
# through on the way in, which is what a link is. So a threshold room carrying `hyphen: true` is a
# link as well. No record in the corpus tagged one before the ruling, so nothing that was placed
# moves. The ruling is recorded in
# `oq/the-double-piles-service-wing-cannot-tile-on-its-hyphens-face`.
LINK_CLASSES = ("circulation", "threshold")


def flank_side(rooms):
    """The flank a set of rooms declares, from their own `exterior_walls`: E where some room names
    E and none names W, else W -- a tie or a silence goes west. ONE spelling, read by `flank_sizes`
    and by `compose.attach_garage`, which must turn a garage's free walls to the side its wing is
    on rather than to a side written into the composer."""
    walls = {d for r in rooms for d in (r.get("exterior_walls") or [])}
    return "E" if ("E" in walls and "W" not in walls) else "W"


def _is_link(r):
    return (bool(r.get("hyphen"))
            and C["rooms"].get(r.get("type"), {}).get("function_class") in LINK_CLASSES)


def _beyond(bid, hyph, rooms):
    """The element this one is chained BEYOND, read off the door graph: the block of a room its
    link room shares a door with, where that block is another element's. None where the link
    doors only its own element and the main block, which is every element placed before
    26 Nov 2026 -- those hang off the main block.

    A door is read from either side, because a hand-authored record may state it once."""
    if not hyph:
        return None
    link = hyph[0]
    tag_of = {r["id"]: r["block"] for r in rooms if is_block_tag(r.get("block"))}

    def _tos(r):
        return [(d.get("to") if isinstance(d, dict) else d) for d in (r.get("doors") or [])]
    for to in _tos(link):
        t = tag_of.get(to)
        if t and t != bid:
            return t
    for r in rooms:
        t = tag_of.get(r["id"])
        if t and t != bid and link["id"] in _tos(r):
            return t
    return None


def flank_sizes(prep, bay, level=0):
    """Every flanking element's side, hyphen gap, width and depth -- the ONE spelling, read twice.

    `blocks_for` lays these out; `derive_footprint` asks how much roofed ground they take beside
    the main block, because the lot cap is on the BUILT EXTENT (WP-11.6 layer 4). It has to be one
    function: a second transcription of the sizing rule would let the cap and the placement
    disagree about how wide the house is, which is the very defect the cap exists to catch,
    arriving one layer up.

    THE SIZES DO NOT DEPEND ON THE MAIN BLOCK, and that is what makes the cap computable before
    the main block's bay count is chosen rather than after it. A dependency's width comes from its
    own rooms' declared areas over a single-pile depth and its gap from the hyphen room's own
    width; neither reads `fp["W"]`. Only the x positions and the y centring do, and those stay in
    `blocks_for`.

    Returns an ordered list of `{id, side, gap, W, H, hyph, body, beyond, one_room}` -- empty on
    a plan that tags no room. (This line said "empty on every plan in this corpus, all sixteen of
    which are one rectangle" until 26 Nov 2026; one shipped plan has been tagged since WP-11.16.)

    A CHAINED ELEMENT COMES AFTER THE ONE IT STANDS BEYOND (26 Nov 2026). `beyond` is the element
    this one's link room doors into (`_beyond`), None where it hangs off the main block. A chained
    element takes its parent's side whatever its own rooms declare, and the list is ordered parent
    first, each element followed at once by the elements beyond it, so `blocks_for`'s outward walk
    lays a carriage house against the wing it serves and not past an unrelated element."""
    rooms = (prep or {}).get(level) or []
    by_id, order = {}, []
    for r in rooms:
        if not is_block_tag(r.get("block")):
            continue
        by_id.setdefault(r["block"], []).append(r)
        if r["block"] not in order: order.append(r["block"])
    rows = {}
    for bid in order:
        rs = by_id[bid]
        need = sum(r["_area"] for r in rs)
        # Side from the rooms' own exterior_walls; a tie or a silence goes west, and says so.
        side = flank_side(rs)
        # A hyphen room tagged into this element states the gap; otherwise the grouping's own
        # band midpoint stands in and says so. This is the whole reason the hyphen is a ROOM:
        # `hyphen_length_ft` is a machine-tested rule in both hyphen groupings and it had never
        # been evaluated on any plan, because the only hyphen this composer produced was a local
        # variable inside two f-strings.
        hyph = [r for r in rs if _is_link(r)]
        gap = float(hyph[0].get("width_ft") or HYPHEN_DEFAULT_FT) if hyph else HYPHEN_DEFAULT_FT
        body = [r for r in rs if r not in hyph]
        need_body = sum(r["_area"] for r in body) or need
        # A dependency is sized against a SINGLE-PILE depth, not the main block's own pile.
        # Using the main block's produced a 10 x 50 ft splinter off a 70 ft house: the target
        # depth for a double-pile main block is 36 ft, and dividing a small service programme by
        # it leaves one bay of width and all the area in depth. The massing catalogue states the
        # relation in its own prose -- five-part-palladian is "2-2.5 main / 1-1.5 wings" -- and a
        # wing one room deep is what that describes.
        dep_depth = PILE["single-pile"]
        bays = max(1, round((need_body / dep_depth) / bay))
        W = round(bays * bay, 2)
        # WP-11.13, PORTED INTO MAIN'S SPELLING AT THE MERGE. `H = need_body / W` gives the box
        # ZERO SLACK by construction, and `geometry_cp._element_boxes` then rounds BOTH edges of
        # each axis INWARD (WP-11.11's deliberate ruling, so nothing CP proves sits outside the
        # stated mass) -- so the box the proving model works in was smaller than its own contents
        # and the plan was infeasible before a single declared fact was read. Measured against a
        # 0.97 floor: dependency 690 sf of box for 701 sf of rooms, hyphen 105 for 112. The
        # allowance is DERIVED by solving `(W - 2g)(H - 2g) >= need` for H, not chosen.
        # PHASE 17, WP-17.4 (ruled by Lucas, 29 Oct 2026, ruling 4): A DERIVED ELEMENT IS STATED ON
        # THE WHOLE-FOOT GRID. The box used to be `need / (W - g) + g` -- two quanta of allowance so
        # that `geometry_cp._element_boxes`' inward rounding could not leave it smaller than its
        # rooms -- and centred on a half-foot, so the prover tiled an integer box while the gate
        # measured the float one and read the difference (5.5 sf on the hyphen, 28.6 on the wing,
        # measured) as floor in no room. The element is now integral at its source: the depth is the
        # whole foot at or above the rooms' need, the gap a whole foot, and `blocks_for` centres it
        # exactly (parity with the main block's depth), so the inward rounding is the identity and
        # nothing is left to measure. The report records that this is WP-14.21's D3 shape -- an
        # element landed on whole feet -- made legitimate by the ruling, and that no RECORD is
        # sized to the grid: the placer states its own boxes.
        H = float(math.ceil(need_body / W - 1e-9)) if W else 0.0
        gap = float(math.ceil(gap - 1e-9))
        # AN ELEMENT OF ONE ROOM IS THAT ROOM (26 Nov 2026). The single-pile rule above is how a
        # PROGRAMME of several rooms becomes a wing; applied to one room it re-cuts the room: a
        # two-car garage declared 22 x 20 ft -- 11 ft a bay by the 20 ft `rooms/garage.json` says
        # takes a 16 ft car -- came out 18 x 25, whose only wall long enough for two 9 ft doors and
        # a pier is 18 ft from the wall the cars would stop against. So where the body is one room
        # stating both its dimensions, the box is that rectangle on the whole-foot grid, `width_ft`
        # along the flank and `length_ft` across it, which is the reading the gap and the link's
        # depth already take of a link room's own two figures. It is not a bay multiple, and
        # `one_room` says so on the row.
        one = (len(body) == 1 and body[0].get("width_ft") and body[0].get("length_ft"))
        if one:
            W = float(math.ceil(float(body[0]["width_ft"]) - 1e-9))
            H = float(math.ceil(float(body[0]["length_ft"]) - 1e-9))
        rows[bid] = {"id": bid, "side": side, "gap": gap, "W": W, "H": H,
                     "hyph": hyph, "body": body, "beyond": _beyond(bid, hyph, rooms),
                     "one_room": bool(one)}
    # Parent first, each element followed at once by the elements chained beyond it. A `beyond`
    # that names no element here, or one that closes a loop, is dropped: the element hangs off the
    # main block, which is what it did before the relation existed.
    kids = {}
    for bid in order:
        par = rows[bid]["beyond"]
        seen, p = {bid}, par
        while p is not None and p in rows and p not in seen:
            seen.add(p)
            p = rows[p]["beyond"]
        if par not in rows or p is not None:
            rows[bid]["beyond"] = par = None
        kids.setdefault(par, []).append(bid)
    out = []

    def _walk(par, side):
        for bid in kids.get(par, []):
            if side is not None:
                rows[bid]["side"] = side
            out.append(rows[bid])
            _walk(bid, rows[bid]["side"])
    _walk(None, None)
    return out


def flanking_extent_ft(prep, bay, level=0):
    """The roofed ground the flanking elements take beside the main block, in feet.

    THE HYPHEN IS COUNTED, and that is the ruling and not an implementation choice:
    `oq/a-massing-element-is-placed-and-nothing-below-the-placer-knows-it` item 2, ruled 4 Sep
    2026 -- *"the hyphen is roofed ground; a building whose covered area overruns its lot has
    overrun it"*. So the sum is `gap + width` per element and never width alone.

    0.0 on every plan in this corpus, which is what keeps the lot cap byte-identical for the
    sixteen one-rectangle records by construction rather than by a branch."""
    return round(sum(e["gap"] + e["W"] for e in flank_sizes(prep, bay, level)), 2)


def blocks_for(plan, fp, prep, level=0):
    """The massing elements this level's rooms are laid into, main block first.

    Returns a list of {id, role, x, y, W, H, rooms}. `rooms` is the ordered list of room ids
    that belong to the element. The main block is always first and always at the origin, so a
    reader that only understands one rectangle can take element zero and be right.

    A dependency is sized from its OWN rooms' declared areas -- never from a share of the main
    block's -- because that is what makes it a second element rather than a subdivision of the
    first. Its side comes from the rooms' own `exterior_walls`, which is the corpus's existing
    idiom for laterality (five-part's kitchen dependency declares W and its carriage dependency
    E) rather than a new field nobody has authored.
    """
    rooms = prep.get(level) or []
    tagged = [r for r in rooms if is_block_tag(r.get("block"))]
    # x and y are the INTEGER 0, not 0.0, and that is not fussiness: the call this replaces
    # passed `slice_rect(..., 0, 0, W, H, ...)`, and a float origin makes the written record
    # carry `"x_ft": 0.0` where it carried `"x_ft": 0` -- numerically identical, textually not.
    # A first pass here used 0.0 and a placement-hash comparison duly reported both shipped
    # plans as moved; they had not moved, the instrument had. Keeping the int keeps the record
    # byte-identical as well as the geometry, and costs nothing.
    main = {"id": "main", "role": "main", "x": 0, "y": 0,
            "W": fp["W"], "H": fp["H"], "rooms": [r["id"] for r in rooms if not r.get("block")]}
    if not tagged:
        # The whole corpus, today. One element, every room, the footprint as derived.
        main["rooms"] = [r["id"] for r in rooms]
        return [main]

    bay = fp["bay"]
    out = [main]
    west_edge, east_edge = 0.0, fp["W"]
    # The sizing moved to `flank_sizes` at WP-11.6 layer 4 so the lot cap could read it without a
    # second transcription. What is left here is what actually needs the main block: where each
    # element sits along x, and the y centring on the main block's axis.
    final_h = {}       # each dependency's depth as laid, for the link of an element beyond it
    final_y = {"main": 0.0}
    rows = flank_sizes(prep, bay, level)
    laying, rear = flank_laying(plan, rows)
    # A BOX THE PROVER FOUND FOR A WING'S DOOR SET (`geometry_cp.size_wings`, ruled 26 to 27 Nov
    # 2026) arrives on the footprint as `flank_box`, beside `flank_grow_ft`. It replaces the derived
    # box, and a wing so sized does not grow with the house: the box is the one its rooms were shown
    # to tile, and four feet more of depth was measured to stop the composed wing tiling again.
    sized = fp.get("flank_box") or {}
    for el in rows:
        bid, side, gap, W, H = el["id"], el["side"], el["gap"], el["W"], el["H"]
        hyph = el["hyph"]
        parent = el.get("beyond")
        door_set = bid in sized
        if door_set:
            W, H = float(sized[bid][0]), float(sized[bid][1])
        # THE DEPTH AS LAID, before the link, because a chained link is no deeper than either mass
        # it joins. A ONE-ROOM ELEMENT DOES NOT GROW WITH THE HOUSE: its box is its room, and
        # growing it would be the prover enlarging a garage to make a house fit.
        grow = float(fp.get("flank_grow_ft") or 0.0)
        H_laid = H
        if grow and not el.get("one_room") and not door_set:
            H_laid = min(H + grow, max(H, float(fp["H"])))
        if laying == "axis":
            # only an element centred on the axis needs its depth to share the main block's parity
            H_laid = _centred_depth(H_laid, fp["H"])
        y_el = _rear_y(H_laid, fp["H"], rear) if laying == "rear" else _grid_y(H_laid, fp["H"])
        if side == "W":
            # `west_edge`, not a hardcoded 0.0. The east branch three lines down reads
            # `east_edge` correctly, and the asymmetry was the tell: a SECOND west element put
            # its hyphen back at [-gap, 0] on top of the first one's, and possibly on top of the
            # first dependency. One element hid it, because then `west_edge` IS 0.
            hx = west_edge - gap
            west_edge -= gap + W
            x = west_edge
        else:
            hx = east_edge
            x = east_edge + gap
            east_edge = x + W
        if hyph:
            # The hyphen is its own element, in the gap, lower and shallower than both -- which
            # is dependency-and-hyphen.json's own rule about it.
            # WP-11.13: the hyphen's box takes the same grid allowance as the dependency's,
            # and for the same reason -- it is centred on the main block's axis, so its `y` is a
            # half-foot and `_element_boxes` floors a whole one off its depth. Its room declared
            # 7 x 16 = 112 sf and the integer box held 105, which the coverage floor then asked
            # for 108.6 of. The WIDTH takes no allowance: that is the gap between two masses, a
            # real dimension of the house, and its origin is integral by construction.
            hh = float(math.ceil(min(H, float(hyph[0].get("length_ft") or H)) - 1e-9))
            if parent:
                # A link between two flanking masses is shallower than BOTH, as laid
                # (dependency-and-hyphen.json: "lower and shallower than both elements it joins").
                # The clause above reads this element's own depth before growth and is left as it
                # was for an element on the main block, so nothing placed before the chain moves.
                hh = float(math.ceil(min(H_laid, final_h.get(parent, H_laid),
                                         float(hyph[0].get("length_ft") or H_laid)) - 1e-9))
            if laying == "rear":
                # THE LINK STANDS ON THE SMALLER OF THE TWO MASSES IT JOINS, CENTRED ON IT. Against
                # the rear wall the two masses no longer share a centre line, so "centred" has to
                # say on which; the shallower one is the only one whose whole face the link can
                # stand inside. Offered to Lucas as "its link centred on the wing" and measured to
                # work at three places; this is the one taken.
                p_y = final_y.get(parent or "main", 0.0)
                p_h = final_h.get(parent, float(fp["H"])) if parent else float(fp["H"])
                c_y, c_h = (y_el, H_laid) if H_laid <= p_h else (p_y, p_h)
                hh = min(_centred_depth(min(hh, c_h), c_h), c_h)
                y_h = _whole(c_y + (c_h - hh) / 2.0)
            else:
                hh = _centred_depth(hh, fp["H"])
                y_h = _grid_y(hh, fp["H"])
            out.append({"id": bid + "-hyphen", "role": "hyphen", "x": round(hx, 2),
                        "y": round(y_h, 2), "W": round(gap, 2), "H": round(hh, 2),
                        "rooms": [r["id"] for r in hyph], "attached_to": parent or "main",
                        "side": side, "laid": laying})
        # THE WING GROWS WITH THE HOUSE (Phase 17, ruling 4's third part, and decision 11). A wing
        # is sized at the whole foot above its rooms' area -- no slack at all -- so its rooms could
        # not all stand inside their bands with their doors placed (the composed centre passage's
        # service wing: 18 x 17 ft for 306 sf of rooms). Where the prover grows the main block's
        # depth before compromising a room, it grows each dependency's by the same even step,
        # never past the main block's own depth, so the wing stays exactly centred.
        H = H_laid
        final_h[bid] = H
        final_y[bid] = y_el
        out.append({"id": bid, "role": "dependency", "x": round(x, 2),
                    "y": round(y_el, 2),   # on the main block's axis, or against its rear wall
                    "W": W, "H": H, "rooms": [r["id"] for r in el["body"]],
                    "attached_to": parent or "main", "side": side, "laid": laying,
                    **({"sized": "door-set"} if door_set else {})})
    return out


def parti_for(plan, parti=None):
    """The parti this placement is of: the one the caller passed, else the one the RECORD names.

    A plan record may name its parti since WP-11.2 (`plan.parti`, an id and never a record --
    WP-9.4's rule, because a caller-supplied parti RECORD reached `bay_module_ft` unchecked and
    put 114 bays of half a foot on a house). Until then the diagram's own bay module could not
    reach the placement at all: `centre-passage-double-pile` states 9 ft and every sheet of it
    was drawn on this function's 10 ft default, because the only route in was a caller who
    happened to pass the parti separately, and the CLI, the bench's drawing route and the
    shipped reference plans all did not.

    The id becomes a path in exactly ONE place in this repository -- `core.load_parti` -- and
    this is not a fourth copy of that join: it calls it. Loaded lazily, because `core` loads
    THIS module and an import at module scope would close the cycle."""
    if parti:
        return parti
    pid = plan.get("parti")
    if not pid or not isinstance(pid, str):
        return None
    core = _mod("tdlcore", os.path.join(ROOT, "mcp_server", "core.py"))
    return core.load_parti(pid)


def massing_bays(massing):
    """What the massing states about its own bay count, read CONSERVATIVELY.

    `bays` is prose across the catalogue -- "5", "3-5", "variable", "irregular", "5-7 main",
    "3 (narrow end to street)", "1 per face" -- so this reads only the two forms it can be sure
    of, a bare integer and a bare range, and reports every other as UNREADABLE rather than
    guessing. "5-7 main" is refused deliberately: the word `main` is doing work (the count is of
    the main block of a multi-element house) and a reader that dropped it would state a fact
    about the wrong thing.

    Returns {"min", "max", "stated", "readable"}; `readable` False means the massing said
    something this function may not act on, which is not the same as the massing saying nothing.
    """
    stated = (massing or {}).get("bays")
    out = {"stated": stated, "readable": False, "min": None, "max": None}
    if not isinstance(stated, str):
        return out
    t = stated.strip()
    m = re.fullmatch(r"(\d+)", t)
    if m:
        out.update(readable=True, min=int(m.group(1)), max=int(m.group(1)))
        return out
    m = re.fullmatch(r"(\d+)\s*[-–]\s*(\d+)", t)
    if m:
        lo, hi = int(m.group(1)), int(m.group(2))
        if lo <= hi:
            out.update(readable=True, min=lo, max=hi)
    return out


def wants_a_centre_bay(plan, parti, massing):
    """Whether this diagram needs an ODD bay count, and why, stated rather than assumed.

    A five-bay Georgian's one non-negotiable move is the door in the middle bay with two
    windows either side, and an even count has no middle bay -- so a diagram whose entrance is
    on the axis of a through-passage cannot be drawn on six bays however good the placement is.
    The corpus states this twice and neither statement had a reader: `four-over-four` says
    `bays: "5"` and *"Facade symmetry is a hard constraint, not a preference"*, and
    `centre-passage-core`'s own description says the passage *"makes the facade symmetrical
    because the door is now genuinely in the middle."*

    Two signals, and the massing's own stated count is the stronger: it is a fact about this
    record's massing rather than an inference from its circulation type. Returns (bool, why)."""
    mb = massing_bays(massing)
    if mb["readable"] and mb["min"] == mb["max"] and mb["min"] % 2 == 1:
        return True, f'the massing states {mb["stated"]} bays'
    if (parti or {}).get("circulation_parti") == "center-hall":
        return True, "a centre-hall diagram puts its door in the middle bay"
    return False, None


def derive_footprint(plan, parti=None, prep=None):
    """Bay module, bay count and footprint, with the lot cap and the growth ordering.

    Extracted from solve() in WP-2.3 so the CP-SAT solver derives its footprint from
    exactly the same rule rather than a second copy that could drift: decision #11's
    "grow the footprint before compromising a room" is a settled decision, and it should
    have one implementation. Behaviour is verbatim what solve() did inline; the pinned
    relaxation count in tests/test_geometry.py is what proves it.

    Returns a dict of footprint facts, or one carrying `error` when the lot cannot hold
    even the minimum two bays."""
    parti = parti_for(plan, parti)
    bay = ((parti or {}).get("scaling") or {}).get("bay_module_ft") or 10.0
    # WHO STATED THE MODULE, carried to the record (WP-14.4). The sheet draws a bay grid and
    # reads its bearing walls off it; where no parti states a module that grid is this function's
    # own 10 ft, and fifteen of the sixteen shipped sheets drew it labelled like a reading.
    bay_stated_by = (((parti or {}).get("id") or "the parti")
                     if ((parti or {}).get("scaling") or {}).get("bay_module_ft") else None)
    catalog_maxbay = ((parti or {}).get("scaling") or {}).get("max_bay_count") or 7
    maxbay = catalog_maxbay
    # WP-2.4: compose.py's own footprint() estimate already caps candidate selection by lot
    # width, but this solver derives its own bay count independently (from the massing's pile
    # depth, not from compose.py's estimate) and is the placement that actually gets rendered
    # -- so it needs the same cap, or a plan that "fit the lot" in compose.py's estimate can
    # still be solved wider than its own lot right here, and the SVG lot line would be a lie
    # about the building drawn inside it. Unlike the parti's own catalogue max_bay_count --
    # which the growth loop below is already allowed to exceed by up to 3 bays rather than
    # leave a room too deep -- the lot is a physical fact, not a diagram convention, so it
    # bounds that growth loop too (see growth_ceiling below), not just the starting guess.
    # WP-11.6 LAYER 4: THE CAP IS ON THE BUILT EXTENT, HYPHEN INCLUDED. Ruled 4 Sep 2026,
    # `oq/a-massing-element-is-placed-and-nothing-below-the-placer-knows-it` item 2 -- "the hyphen
    # is roofed ground; a building whose covered area overruns its lot has overrun it". Until this
    # the cap was on the MAIN BLOCK alone, so the flanking elements were free: measured on the
    # Tidewater plan with its service rooms tagged into a west dependency, an 80 ft lot got a
    # 104 ft built extent -- 24 ft over -- and the record said `lot_capped: false`, which is the
    # placer asserting the lot did not constrain a house that overruns it.
    #
    # The flank is computable HERE, before the main block's bay count is chosen, because a
    # dependency is sized from its own rooms and its gap from its own hyphen; see `flank_sizes`,
    # which is the one spelling both this and `blocks_for` read.
    if prep is None:
        _, prep = prep_rooms(plan)
    flank = flanking_extent_ft(prep, bay)
    lot_usable = lot_usable_width_ft(plan)
    lot_maxbay = None
    # WP-11.9, ruling 2: THE LOT CAP IS ON THE BUILT EXTENT, elements only, gap excluded.
    # It capped the MAIN BLOCK, and a house was measured `lot_capped: true` at 34 ft wider than
    # its whole lot. Both branches of Phase 11 fixed this and the MERGE keeps main's spelling:
    # `flanking_extent_ft` above, which reads `flank_sizes` -- the one function `blocks_for`
    # also lays the elements out with, so the reserve and the placement cannot disagree. This
    # branch's `reserved`, computed from its own `dependency_sizes`, was the same quantity under
    # a second name and is gone; keeping both would have been two spellings of the reserve, which
    # is the defect the sentence above is about.
    if lot_usable is not None:
        for_main = lot_usable - flank
        # `int(x // bay)` where the old line said `max(1, int(lot_usable // bay))`: with no flank
        # the two agree wherever the answer is 2 or more, and both take the refusal below where it
        # is less, so the sixteen one-rectangle plans are untouched. Where they differ is a lot the
        # flank has already eaten, and there 0 is honest where 1 is a lie about a house that has
        # no room for even one bay.
        lot_maxbay = int(for_main // bay) if for_main > 0 else 0
        maxbay = min(maxbay, max(1, lot_maxbay))
        if lot_maxbay < 2:
            if flank:
                return {"error": f"lot too narrow for the built extent: {lot_usable:.0f} ft usable "
                                  f"width after side setbacks, of which the flanking element(s) and "
                                  f"their hyphen(s) take {flank:.0f} ft, leaves {for_main:.0f} ft "
                                  f"for the main block -- not this diagram's minimum 2 bays "
                                  f"({2*bay:.0f} ft) at its {bay:.0f} ft bay module. The cap is on "
                                  f"the built extent, hyphen included, and no bay count for the "
                                  f"main block makes this house fit this lot."}
            return {"error": f"lot too narrow: {lot_usable:.0f} ft usable width after side setbacks "
                              f"cannot hold even this diagram's minimum 2 bays ({2*bay:.0f} ft) at its "
                              f"{bay:.0f} ft bay module."}
    tol = bay * 0.28
    # The "no ground level" guard from main's side. It used to be signalled by prep_rooms
    # returning None for prep; that could not survive the (levels, prep) signature the CP
    # engine needs, so it is an explicit check here instead. PILE stays at module scope --
    # main's side redeclared it locally and the two copies were identical.
    # `prep` is resolved above the lot block now (the flank needs it); this is the check alone.
    if 0 not in prep or not prep[0]:
        return {"error": "no ground level"}
    # THE MAIN BLOCK IS SIZED FROM THE MAIN BLOCK'S OWN PROGRAMME (WP-11.6 item 4). This read
    # the WHOLE ground programme, dependencies included, while `flank_sizes` sizes each
    # dependency from its own rooms and lays it BESIDE the main block -- so a wing's area was
    # counted twice and the main block came out that much too large. The hill-climb absorbed it
    # silently as empty floor (measured 2,405 sf of main block for 1,863 sf of main-block rooms
    # on this package's own fixture, 29% over) and CP-SAT, which has a coverage floor, correctly
    # reported the house INFEASIBLE at every bay count with every declared requirement dropped:
    # "the rooms cannot tile any footprint this parti and lot allow". A search that tolerates an
    # over-size and a prover that refuses it are the same defect read twice.
    #
    # `au` is deliberately the whole upper programme: `blocks_for` lays only level 0 into
    # elements, so every upper room IS in the main block. With one element -- every plan in this
    # corpus -- `a0` is the sum it always was.
    a0 = sum(r["_area"] for r in prep[0] if not is_block_tag(r.get("block")))
    au = sum(r["_area"] for r in prep.get(1, []))
    m = C["massings"].get(plan.get("massing") or "", {})
    target_depth = PILE.get(m.get("depth_rooms"), 32.0)
    need = max(a0, au)
    # OQ 55, found by building it: on a void-bearing massing `depth_rooms` describes the RANGE,
    # not the block. `courtyard-full` and `courtyard-u` both read `single-pile` -- correctly, the
    # ranges around a court ARE one room deep -- and crossing the block you pass range, corredor,
    # court, corredor, range. Feeding the court's area into a 22 ft depth target produced a
    # 121 x 24.6 ft strip with the patio inside it: the right area, a shape that is not the
    # diagram, and a house nobody could build. The massing's own `footprint` field is what
    # distinguishes them -- "courtyard" has ranges on both sides of the void, "U" on one -- and
    # the void band's depth is the reserved area over the block width, which is why this is
    # recomputed inside the growth loop rather than fixed before it.
    void_sf = sum(r["_area"] for r in prep[0] if isinstance(r.get("_void"), dict))
    void_ranges = {"courtyard": 2, "u": 1}.get((m.get("footprint") or "").strip().lower())
    if void_ranges is not None and void_sf:
        base_depth = void_ranges * target_depth
        def depth_for(width): return base_depth + void_sf / max(width, 1.0)
    else:
        void_ranges = None
        def depth_for(width): return target_depth
    # WP-11.2. THE MASSING'S OWN BAY COUNT IS THE STARTING POINT, AND ITS PARITY SURVIVES
    # GROWTH. Until this the count came only from the area arithmetic below, so
    # `four-over-four`'s `bays: "5"` had no reader and the shipped Tidewater sheet was drawn
    # SIX bays wide under a title that says five -- and an even count has no middle bay, which
    # is where a Georgian door goes. The growth loop steps by TWO on a diagram that wants a
    # centre bay, so a five-bay house that will not fit becomes seven and never six.
    odd_wanted, odd_why = wants_a_centre_bay(plan, parti, m)
    mb = massing_bays(m)
    step = 2 if odd_wanted else 1
    from_area = max(2, min(maxbay, round((need / target_depth) / bay)))
    start = from_area
    if mb["readable"]:
        # the massing's stated minimum is a floor on the diagram, not a target for the area:
        # a house with more program than five bays hold grows, and one with less does not
        # shrink below the count its own massing names.
        start = max(mb["min"], from_area)
        if mb["max"] is not None:
            start = min(start, max(mb["max"], from_area))
    if odd_wanted and start % 2 == 0:
        # THE BUMP MAY NOT CROSS THE LOT (WP-11.6 layer 4). It used to, and that is one of the two
        # ways the cap was bypassed: on a lot holding six bays this line made a seven-bay house,
        # 3 ft over, on a ONE-RECTANGLE plan -- so the bypass was never about massing elements at
        # all. And `bay_count_forced_even` twenty lines below says "today the only way here is a
        # lot too narrow to hold the odd count", which was unreachable for exactly this reason:
        # the bump made the count odd whatever the lot said, so the lot could never force an even
        # one. A refusal that cannot fire, with a comment naming the case it cannot fire in.
        if lot_maxbay is None or start + 1 <= lot_maxbay:
            start += 1
    grown, bays = [], max(2, start)
    growth_ceiling = catalog_maxbay + 3
    if lot_maxbay is not None: growth_ceiling = min(growth_ceiling, lot_maxbay)
    while True:
        W = bays * bay
        H = need / W
        # grow the footprint before compromising a room — the stated infeasibility ordering.
        # `depth_for(W)` rather than the bare `target_depth` main's side used: on a ring massing
        # the pile describes the RANGE and the block's target is ranges x pile PLUS the void
        # band (OQ 55), so a fixed target shrinks a courtyard block to a light well.
        if H <= depth_for(W) * 1.18 or bays + step > growth_ceiling: break
        bays += step; grown.append(bays)
    floor_bays = max(2, mb["min"] if mb["readable"] else 2)
    while bays - step >= floor_bays and \
            need / ((bays - step) * bay) <= depth_for((bays - step) * bay) * 1.18:
        bays -= step
    # OQ 55: on a ring massing the bay count decides the COURT's proportion, not just the
    # block's, and the court's proportion is the number the diagram turns on --
    # rooms/courtyard.json says so at length ("below about 0.8 the court is a light well...
    # above about 3.0 it has stopped being a court"). The growth-and-shrink loops above are
    # written for a block that holds rooms, and left alone they shrank this block to 4 bays and
    # made the court a 16 x 40 slot: in band for area, out of band for the one ratio that
    # matters. So on a ring massing the bay count is re-chosen against the courtyard room's own
    # `proportion` band, which is the corpus deciding rather than this function.
    if void_ranges is not None and void_sf:
        court = next((r for r in prep[0] if isinstance(r.get("_void"), dict)
                      and not r["_void"].get("roofed")), None)
        prop = ((C["rooms"].get((court or {}).get("type"), {}).get("dimensions") or {})
                .get("proportion")) if court else None
        if court and prop:
            aim = (prop[0] + prop[1]) / 2.0
            scored = []
            for b in range(2, int(growth_ceiling) + 1):
                Wb = b * bay; Hb = need / Wb
                dd = ring_depth(Wb, Hb, court["_area"], 4 if void_ranges == 2 else 3)
                if dd is None: continue
                cw = Wb - 2 * dd
                chh = (Hb - 2 * dd) if void_ranges == 2 else (Hb - dd)
                if cw <= 0 or chh <= 0: continue
                ar = max(cw, chh) / min(cw, chh)
                penalty = 0.0 if prop[0] <= ar <= prop[1] else min(abs(ar - prop[0]), abs(ar - prop[1])) * 10
                scored.append((penalty + abs(ar - aim), b))
            if scored:
                bays = min(scored)[1]
    W = round(bays * bay, 2); H = round(need / W, 2)
    # `tol` is carried in the dict (main's side) so solve_heuristic and geometry_cp read one
    # relaxation allowance rather than each recomputing it. The void keys are OQ 55's.
    # A diagram that wanted a centre bay and did not get one is a REFUSAL, named -- not a
    # silent six. Today the only way here is a lot too narrow to hold the odd count.
    forced_even = bool(odd_wanted and bays % 2 == 0)
    return {"bay": bay, "bay_stated_by": bay_stated_by, "tol": tol, "bays": bays, "W": W, "H": H,
            "wants_centre_bay": odd_wanted, "centre_bay_why": odd_why,
            "bay_count_forced_even": forced_even,
            "massing_bays": mb["stated"], "massing_bays_readable": mb["readable"],
            "massing_min_bays": mb["min"] if mb["readable"] else None,
            "slack": (W * H) - max(a0, au),
            "grown": grown, "lot_usable": lot_usable, "lot_maxbay": lot_maxbay,
            "flank": flank, "built_extent": round(W + flank, 2),
            "catalog_maxbay": catalog_maxbay, "growth_ceiling": growth_ceiling,
            "target_depth": round(depth_for(W), 2), "range_depth": target_depth,
            "void_ranges": void_ranges, "void_sf": round(void_sf), "need": need}


# What `geometry_report.score` MEANS, said where the number is built rather than left to the
# reader. It is a sum of penalties -- 10 a unit of area error, 12 a room under its band, 14 a
# missing exterior wall, 1.5 an off-grid relaxation -- so LOWER IS BETTER and the argmin wins.
# Raised by the adversarial audit of the candidate-score fix (26 Aug 2026) as the same defect
# one layer down: compose.py published a demerit total under the word "score" and every reader
# took the biggest number for the winner. This one is not renamed, because it is consumed by
# tests/test_solver.py's benchmark and by mcp_server/core.py as a comparison quantity and not
# as a grade -- but it now says which way it runs everywhere it is printed or published.
DEMERIT_NOTE = ("The score is a DEMERIT TOTAL: lower is better, no ceiling, and the best "
                "placement is the smallest number. It is not the candidate score compose.py "
                "publishes, which is out of 100 and runs the other way. ")

def _lot_block(fp):
    """What the lot did to this placement, measured on the BUILT EXTENT (WP-11.6 layer 4).

    Written once because both engines must say the same thing -- `_over_band_block`'s own reason,
    one function up.

    THE EXTENT IS THE ROOFED GROUND, HYPHEN INCLUDED, which is the ruling of 4 Sep 2026 on
    `oq/a-massing-element-is-placed-and-nothing-below-the-placer-knows-it` item 2 and not an
    implementation choice. Until this the record carried `lot_capped` alone, which is a claim
    about the MAIN BLOCK'S BAY COUNT, and it was published as `false` -- "the lot did not
    constrain this house" -- over a built extent 24 ft wider than the lot it names. A boolean
    about one rectangle cannot answer a question about a building.

    THREE STATES, NEVER TWO: a plan that states no lot width gets COULD NOT EVALUATE and is not
    told it fits."""
    usable = fp.get("lot_usable")
    flank = fp.get("flank") or 0.0
    extent = fp.get("built_extent")
    if extent is None: extent = fp.get("W")
    made_of = (f" ({fp.get('W'):.1f} ft of main block and {flank:.1f} ft of flanking element(s) "
               f"and hyphen(s))") if flank else ""
    out = {"usable_width_ft": usable, "built_extent_ft": extent, "flanking_ft": flank,
           "main_block_ft": fp.get("W")}
    if usable is None:
        out["over_ft"] = None
        out["note"] = ("COULD NOT EVALUATE: this plan states no lot width, so the built extent is "
                       "reported, nothing is capped, and nothing is claimed to fit.")
        return out
    over = round(extent - usable, 2)
    out["over_ft"] = max(0.0, over)
    if over <= 0:
        out["note"] = (f"The built extent is {extent:.1f} ft{made_of} within {usable:.1f} ft of "
                       f"usable lot width.")
        return out
    # THE RESIDUE IS NAMED RATHER THAN LEFT AS A NUMBER. The cap bounds the growth loop and the
    # centre-bay parity bump; it does NOT overrule the massing's own stated minimum bay count,
    # because nobody has ruled that a lot outranks a diagram's floor and silently shrinking below
    # it would compromise the diagram to save the site -- decision #11's ordering in reverse.
    mmin, bays, lmb = fp.get("massing_min_bays"), fp.get("bays"), fp.get("lot_maxbay")
    why = ""
    if mmin and bays is not None and bays <= mmin and lmb is not None and lmb < mmin:
        why = (f" The main block is at its massing's own stated minimum of {mmin} bays and the lot "
               f"holds {lmb}: the cap bounds the growth loop and the parity bump and does not "
               f"overrule the diagram's floor. Whether it should is "
               f"oq/a-lot-too-narrow-for-the-diagrams-own-minimum-bay-count.")
    out["note"] = (f"OVER THE LOT BY {over:.1f} ft: a built extent of {extent:.1f} ft{made_of} on "
                   f"{usable:.1f} ft of usable lot width.{why}")
    return out


def _over_band_block(ob):
    """The report block, written once because both engines must say the same thing."""
    by_record = [r for r in ob if r["declared_over_ceiling"]]
    return {
        "count": len(ob), "rooms": ob,
        "declared_over_ceiling": len(by_record),
        "note": ("Rooms placed above the ceiling of their own catalogue band. This is "
                 "REPORTED and deliberately not charged: the slicer tiles the footprint "
                 "exactly, so an over-band charge is an under-band charge plus a constant "
                 "(measured: three formulations, not one room changed size), and "
                 "`level_score` already bills area error symmetrically. Where "
                 "`declared_over_ceiling` is true the room was over its ceiling AS "
                 "DECLARED and the placement is not the author of it. See over_band()'s "
                 "own docstring for the identity and the measurements."
                 if ob else "Every room was placed at or below the ceiling of its own band.")}


def over_band(rects_by_level, prep):
    """Rooms this layout placed ABOVE the ceiling of their own catalogue band.

    WP-6.3, and the shape of it is a finding. The obvious move was to mirror `under_band`
    with a matching CHARGE in `level_score`, so that a passage placed 63% over its
    declaration would cost a candidate something. That was measured and refused, because
    the slicer tiles the footprint EXACTLY: with `Sum(got)` fixed at the block area T,

        Sum max(0, got - hi)  ==  (T - Sum hi)  +  Sum max(0, hi - got)

    is an identity, not an approximation — verified to under 0.5 sf on both levels of the
    shipped plan. So "penalise a room over its ceiling" IS "penalise a room under its
    ceiling", plus a constant. It pushes every room UP; it does not oppose `under_band`,
    it amplifies it. On the Tidewater upper level the term is 96.3% constant (an
    irreducible floor of 671 sf against 697 placed) and its coefficient of variation
    across all 250 candidates is 4.67%. Three formulations — flat 12 a room, proportional,
    per-square-foot — were run through the whole search: **not one room changed size**, and
    the score moved by exactly the predicted constant.

    Over-size is also already charged. `level_score` bills `abs(got - want)/want * 10`,
    which is symmetric, and the upper passage already pays 6.3 of it. What produces the
    +63% is that `1/want` weighting routing unavoidable slack to the LARGEST room, which is
    a deliberate allocation; an over-band charge normalised by `hi` has the same gradient
    and would reinforce it.

    And the slack is the RECORD's, not the placement's: the Tidewater upper storey is
    programmed at 1,621 sf inside a block sized by the 2,405 sf ground floor. No placement
    can absorb 784 sf. Charging for it would convict the solver of the brief's arithmetic —
    the OQ 52 family of error. SIX rooms on that plan are over their band ceiling AS
    DECLARED, before any placement runs (`landing` 108 against 60, `hallbath` 88 against 70,
    `linen` 15 against 6, and `passage`, `powder`, `chamber2`), which is the same point
    again. Note that this is not the same set as `declared_over_ceiling` below, which counts
    only rooms the placement ALSO put over the ceiling: five, because `passage` is declared
    at 408 against a 400 ceiling and is then placed under it. The two numbers answer
    different questions and a reader meeting them together should be told which.

    So this REPORTS and does not charge, and it says which of the two cases each room is:
    over its ceiling because it was declared that way, or because the placement put it
    there. The drawn layer in build/plan_check.py is where a reader is told about it."""
    out = []
    for idx, rects in rects_by_level.items():
        for r in prep.get(idx, []):
            rect = rects.get(r["id"])
            if not rect:
                continue
            got = rect[2] * rect[3]
            _lo, hi = band(r["type"])
            if hi and got > hi + 0.5:
                declared = (r.get("width_ft") or 0) * (r.get("length_ft") or 0)
                out.append({"room": r["id"], "name": r.get("name") or r["id"],
                            "type": r["type"], "placed_sf": round(got),
                            "band_ceiling_sf": round(hi),
                            "over_by_pct": round(100 * (got - hi) / hi),
                            # the distinction that stops this reading as an accusation
                            "declared_over_ceiling": bool(declared and declared > hi + 0.5)})
    return sorted(out, key=lambda d: -d["over_by_pct"])


def under_band(rects_by_level, prep):
    """Rooms this layout placed below the floor of their own catalogue band.

    OQ 54, ruled 24 Aug 2026. `level_score` charges a flat 12 points for a room under its band
    and a candidate can win the search while paying it, so the spec Colonial's dining room comes
    out at 91 sf against a 122 sf floor -- on every seed. Nothing reported it: the plan RECORD
    still says 12 x 12, only the placement shrinks the room, and `plan_check.py` never reads
    `room.geometry`, so no layer of the critic was looking at the number that changed.

    The ruling was to report it here rather than to make the search refuse (which could leave a
    brief with no candidate and no explanation) or to teach the critic to read geometry (a much
    larger change every plan layer would feel). The search keeps its freedom to trade a room's
    size against everything else, which is what a heuristic is for. It stops doing it silently.

    WP-6.4 closed an asymmetry with `over_band`, which has read the DECLARATION since it was
    written and carries `declared_over_ceiling` so a room the brief made oversized is not
    blamed on the placement. This read only the catalogue band, so a kitchen declared 16 x 20
    and placed at 63% of that was invisible here unless it ALSO crossed the catalogue floor --
    and the catalogue floor is the looser of the two tests for a generously declared room. It
    now carries the declared figure alongside the band one. The two are different questions
    and the entry says which is which: `short_by_pct` is against the type's catalogue floor,
    `declared_short_by_pct` is against what this plan actually asked for."""
    out = []
    for idx, rects in rects_by_level.items():
        for r in prep.get(idx, []):
            rect = rects.get(r["id"])
            if not rect: continue
            got = rect[2] * rect[3]
            lo, _hi = band(r["type"])
            floor = lo * 0.85
            if got < floor - 0.5:
                e = {"room": r["id"], "name": r.get("name") or r["id"], "type": r["type"],
                     "placed_sf": round(got), "band_floor_sf": round(floor),
                     "short_by_pct": round(100 * (floor - got) / floor)}
                declared = (r.get("width_ft") or 0) * (r.get("length_ft") or 0)
                if declared:
                    e["declared_sf"] = round(declared)
                    # signed: a room can sit under its catalogue floor and still be at or over
                    # what the brief asked for, and calling that a shortfall would be the OQ 52
                    # error -- convicting the placement of the record's own arithmetic
                    e["declared_short_by_pct"] = round(100 * (declared - got) / declared)
                out.append(e)
    return sorted(out, key=lambda d: -d["short_by_pct"])


def voids_report(rects_by_level, prep, ring=None):
    """What was reserved, where, and what it cost the heated area (OQ 55).

    Shared with build/geometry_cp.py so both engines report the reservation identically -- the
    drawing is a render of the data, and two engines describing the same court two different
    ways would put that guarantee back in doubt. `ring` is the heuristic's own ring-layout
    tally and is None for the constraint solver, which does not lay out a ring: it inherits the
    heuristic's slicing tree as its topology and refines it."""
    voids = []
    for idx, rects in sorted(rects_by_level.items()):
        for r in prep.get(idx, []):
            if not isinstance(r.get("_void"), dict) or r["id"] not in (rects or {}): continue
            x, y, w, h = rects[r["id"]]
            voids.append({"room": r["id"], "name": r.get("name") or r["id"], "type": r["type"],
                          "level": idx, "area_sf": round(w * h),
                          "roofed": bool(r["_void"].get("roofed"))})
    return {
        "count": len(voids), "rooms": voids,
        "ring_layout": ring,
        "reserved_sf": round(sum(v["area_sf"] for v in voids if v["level"] == 0)),
        "note": ("Reserved voids: placed and dimensioned like any other room, excluded from the "
                 "heated envelope, drawn open (OQ 55). The block was sized to hold them, so the "
                 "footprint is larger than the heated area by the reserved figure -- that is the "
                 "diagram being honoured rather than the house being inflated. An unroofed void "
                 "is a hole in the roof plane; nothing is placed over it, and the roof pass is "
                 "told so rather than left to span it." if voids
                 else "No reserved voids on this plan.")}


def _record_prep(levels):
    """The ground rooms `blocks_record` measures, filtered exactly as the SLICER filters them.

    The two call sites below built this dict inline and did NOT apply `is_placed()`, which the
    slicing path applies in `prep_rooms`. So a room the placer never gives a rectangle to -- an
    outdoor room with no `void.within_footprint`, a terrace -- still counted toward its block's
    area and toward the side its `exterior_walls` vote for. Measured on a synthetic dependency
    holding a garage and a terrace: the sliced element was 20 x 22 ft holding one room, and the
    element WRITTEN INTO THE RECORD was 50 x 20.8 holding two -- a rectangle no room occupies,
    in the field a reader takes for the building's shape.

    One function with two callers, for the same reason `plan_check.furniture_shortfalls` is: the
    two spellings were identical when written and drifted the moment one of them was right.
    """
    return {0: [dict(r, _area=(r.get("width_ft") or 10) * (r.get("length_ft") or 12))
                for r in levels[0]["rooms"] if is_placed(r.get("type"))]}


_ELEMENTS = None


def _elements():
    """build/elements.py — which massing element a room stands in. A LEAF (WP-11.9)."""
    global _ELEMENTS
    if _ELEMENTS is None:
        _ELEMENTS = _mod("elements", f"{ROOT}/build/elements.py")
    return _ELEMENTS


def multi_element_disclosure(plan):
    """What a multi-element placement does and does NOT judge, stated on the record (OQ 40).

    The block machinery places a dependency beside the house and both renderers draw it there.
    SIX layers below it read `footprint.width_ft/depth_ft` as though it were the whole building
    when this block was written, and WP-11.6 taught all six -- `openings`, `structure`,
    `vertical_score`, the lot cap, `plan_check`'s drawn layer and `export_ifc`. Each was wrong in
    its own direction on a dependency room, measured rather than supposed by an adversarial audit
    of the change that introduced blocks, and each entry below is kept as the record and marked.
    **The count is written out in words here and the list below it is the record; the WORD said
    FIVE for two commits while the list held three**, which is why the machine-readable answer is
    `not_element_aware` and never this sentence:

      openings   TAUGHT AT WP-11.6 and no longer in the list. It got the MAIN block's W and H,
                 so on the reference fixture a dependency at x -41..-14 touched no boundary at
                 all and NINE of fourteen declared openings came back `unplaced` saying "the
                 placement puts this room on no such boundary wall" -- a refusal produced by the
                 instrument rather than by the house. `envelopes()` maps a room to its own
                 element by the `block` tag the placer itself groups on.
      structure  TAUGHT AT WP-11.6 and no longer in the list. `wall_lines` swept every placed
                 room into one envelope, so a dependency partition became a bearing line beyond
                 W and the gap between the elements could be spanned; the dependency itself got
                 no envelope walls at all (measured 0 of 2). `build_section` runs the three
                 structure functions once per element now, at the element's own origin.
      vertical   TAUGHT AT WP-11.6, and the entry's own description of it was half wrong. The
                 support-credit it named is UNREACHABLE (the upper level is always inside the
                 main block and dependency lines always outside it, 14 ft away at the closest
                 against a 0.75 ft tolerance). What was real is the other sign: a `stacks_over`
                 claim naming a room in another element was charged 40 points for a failure no
                 placement could avoid. Unjudged now, with its reason.
      lot        TAUGHT AT WP-11.6, and the bypass turned out not to be about elements at all.
                 The cap is on the BUILT EXTENT now, hyphen included (the ruling's item 2), and
                 `flank_sizes` is the one spelling this and `blocks_for` both read. But the probe
                 that measured 24 ft over an 80 ft lot found TWO bypasses and the second is on
                 every plan: the centre-bay parity bump ignored the cap, so a lot holding six bays
                 got a seven-bay ONE-RECTANGLE house. `geometry_report.lot` reports the extent,
                 the flank and the overrun in three states.
      critic     TAUGHT AT WP-11.6. The drawn layer's four `touches` tests read the room's own
                 element (`openings.envelopes`, layer 1's map, not a second spelling), and where
                 a wall of that element looks across the gap at another element the finding SAYS
                 SO -- exterior to the weather, interior to the view, which is ruling 4's second
                 half and a sentence rather than a severity. Measured on the fixture: two
                 dependency rooms read `[]` against the main block and `['S','W']` / `['S','E']`
                 against their own, while `chamber2` and `stair` read `[]` on both.
      export_ifc TAUGHT AT WP-11.6, and the last of the six. It sized ONE floor slab per storey
                 `W + 2*t_ext` centred on the main block while every `IfcSpace` is placed from
                 its room's own ABSOLUTE rectangle, so a dependency's spaces floated clear of
                 every slab in the model -- measured, 3 of them. `slab_boxes` is one slab per
                 storey AND per element, and it is PURE ARITHMETIC so it can be measured where
                 ifcopenshell is absent, which is here and in CI.

    All six are fixed now (WP-11.6, layers 1-6) and their entries above are kept as the record.
    THE BLOCK ITSELF STAYS, and its `not_element_aware` list is empty rather than gone. It used
    to give TWO reasons and now gives ONE, because item 4 removed the other: `engine="cp"` no
    longer refuses a multi-element plan. `geometry_cp._boxes` gives each room its own element
    box and the prover places the tagged fixture -- so the engine that PROVES is available here,
    and this note may no longer say it is not.
    What survives is that the ROOF is still derived for the main block alone, with no stated
    ridge relation per element (ruling 1's second half, unbuilt), and that the abutment between
    two ADJACENT elements is still nobody's rule: CP refuses a door across a gap and states why,
    which is honest and is not the same thing as knowing when two elements ought to touch.
    A `block` reaches a room only from a parti that states one, and no shipped parti does, so
    the way into this state is still a caller-supplied record.
    """
    fp = plan.get("footprint") or {}
    if len(fp.get("blocks") or []) < 2:
        return None
    note = {
        "elements": len(fp["blocks"]),
        # FIVE, DOWN FROM SIX (WP-11.6). `openings` is taught: `openings.envelopes()` maps each
        # room to its OWN element's rectangle and `_boundary_walls` tests against that instead of
        # the main block. Measured on the reference fixture, dependency openings refused fell
        # 9 -> 5, and the five that remain are honest -- a kitchen whose north edge is 23.72
        # against its element's 29.12 really does not reach that face.
        #
        # **THE FALLING COUNT IS THE RULING'S OWN CHECK** ("must name five, then four, then none
        # -- a falling count, in the record, is how this ruling is checked rather than claimed").
        # Do not remove a name here until the layer it names reads the element. The order is
        # ruled and it is not arbitrary: openings first, because it makes the dependency's
        # windows real and therefore turns `structure`'s missing envelope into a DRAWN collision
        # rather than a silent absence.
        # FOUR, down from five (WP-11.6 layer 2). `structure` is taught: `build_section` runs
        # `wall_lines`/`bearing_lines`/`span_check` ONCE PER ELEMENT over that element's own
        # rooms, with the element's own origin. Measured on the reference fixture: the main
        # element's wall set no longer carries the dependency's partition (an x line at -23.3 on
        # a 0-63 block), the dependency has its own two envelope walls where it had 0 of 2, and
        # no span is computed across the gap. **The dependency's own structure is judged for the
        # first time and immediately fails**: 27.0 ft and 20.07 ft against a 20 ft hand-framed
        # capacity. That is the shield lesson arriving as the ruling predicted -- teaching
        # openings made its windows real, teaching structure makes its spans real.
        # THREE, down from six (WP-11.6 layers 1-3). `vertical_score` is taught, and ONE HALF OF
        # WHAT THE ENTRY SAID ABOUT IT WAS NEVER REACHABLE, which is worth more than the fix.
        #
        # The entry's claim -- "an upper wall within 0.75 ft of a dependency wall line scores as
        # continues to a wall below, where there is no upper floor at all" -- CANNOT FIRE with
        # this placer. `blocks_for` lays only level 0 into elements, so every upper room is
        # inside the main block and every dependency line is outside it; on the reference
        # fixture the nearest dependency face is 14 ft away, which is the hyphen's own default
        # gap against a 0.75 ft tolerance. Measured, not reasoned: 0 upper edges within
        # tolerance of any of -41.0, -23.3, -14.0.
        #
        # What WAS reachable is the opposite sign: a `stacks_over` claim naming a room in
        # another element was CHARGED 40 points and told "is drawn clear of it", when no
        # placement this engine can produce could satisfy it. It is COULD NOT EVALUATE now, with
        # its reason. Measured on the fixture: vertical_score 114 -> 74.
        #
        # The wet-stack test needed no change and that was measured too: an upper bath over a
        # kitchen that has moved into a detached dependency really does sit over no wet room.
        # TWO, down from six (WP-11.6 layers 1-4). The lot cap is on the built extent now, and
        # the finding that came with it is that ITS BYPASS WAS NEVER ABOUT ELEMENTS: the
        # centre-bay parity bump crossed the cap on a one-rectangle plan (a lot holding six bays,
        # a seven-bay house, 3 ft over), and `bay_count_forced_even` -- the refusal whose own
        # comment says "today the only way here is a lot too narrow to hold the odd count" --
        # could not fire, because the bump made the count odd whatever the lot said.
        #
        # A residue is DISCLOSED rather than capped: the massing's own stated minimum bay count
        # still outranks the lot, so a five-bay diagram on a lot holding four is 9 ft over and
        # `geometry_report.lot.note` says exactly that and names the question.
        # ONE, down from six (WP-11.6 layers 1-5). `plan_check`'s drawn layer is taught, and
        # the finding that came with it was recorded two layers earlier: teaching `openings` had
        # made this layer's SYMPTOM vanish (landlocked findings 2 -> 0) without touching its
        # arithmetic, so a meter watching the finding would have crossed this name off at layer 1.
        # Driving the condition -- stripping the placement from the dependency's windows -- is
        # what kept it honest, and it is what the guard does now.
        # NONE, down from six (WP-11.6 layers 1-6). `export_ifc` gets a slab per element, and its
        # geometry is `export_ifc.slab_boxes` -- PURE ARITHMETIC, because ifcopenshell is optional
        # and absent here, so a slab rule written inside the writer would have been "fixed"
        # against a check that never ran. Measured: 3 placed rooms over no slab -> 0.
        #
        # THE LIST BEING EMPTY IS NOT THE QUESTION BEING CLOSED. The ruling's own check was a
        # falling count and it has fallen; two of its four items are still unbuilt -- the
        # per-element ROOF with its stated ridge relation (item 1's second half) and the
        # abutment between adjacent elements (item 3's seventh defect). This block stays, because
        # the two facts below it are true whatever the list holds.
        "not_element_aware": [],
        "note": ("This placement has more than one massing element. Every layer below the placer "
                 "that used to read footprint.width_ft/depth_ft as the whole building now reads "
                 "the room's own element (WP-11.6): openings, structure, vertical_score, the lot "
                 "cap, plan_check's drawn layer and export_ifc's slabs -- and `engine=\"cp\"` "
                 "places each element in its own rectangle rather than refusing the plan, so the "
                 "engine that PROVES is available here. TWO THINGS ARE STILL TRUE and neither is "
                 "a layer: the roof is derived for the main block alone, with no stated ridge "
                 "relation per element; and the abutment between two adjacent elements is "
                 "nobody's rule -- a door across a gap is refused with its reason on both "
                 "engines, which is not the same as knowing when two elements ought to touch."),
    }
    _els = _elements().elements(plan)
    # WP-11.13: PER-ELEMENT CAPACITY, on the record. `flank_sizes` sized a non-main
    # element's box to exactly its rooms' declared area and the proving model then rounded that
    # box inward, so the box CP worked in was smaller than its own contents -- and the only
    # surface that ever said so was an infeasibility whose core blamed the tiling. The box the
    # MODEL uses is the one reported, through `elements.integer_box`, because the stated box was
    # never the rectangle at issue.
    # Membership is the GEOMETRIC join -- `elements.element_of`, the same one WP-11.9 uses --
    # because `footprint.blocks` carries no room list. A room in NO element is left out of every
    # element's members rather than assigned to element zero, which is that package's own rule:
    # defaulting a room into the main block is the defect, not the fallback.
    _members = {e.get("id"): {} for e in _els}
    for _lv in plan.get("levels") or []:
        if (_lv.get("index") or 0) != 0:
            continue
        for _r in _lv.get("rooms") or []:
            _own = _elements().element_of(plan, _r, _els)
            if not _own or _own.get("id") not in _members:
                continue
            _w, _l = _r.get("width_ft"), _r.get("length_ft")
            _members[_own["id"]][_r["id"]] = (float(_w) * float(_l)) if (_w and _l) else None
    _cap = _elements().capacity_report(_els, _members, ELEMENT_GRID_FT)
    note["element_capacity"] = _cap
    _short = [c["id"] for c in _cap
              if c.get("fits_stated") is False or c.get("fits_on_the_proving_grid") is False]
    _unj = [c["id"] for c in _cap if c.get("fits_stated") is None]
    if _short:
        note["elements_too_small_for_their_own_rooms"] = _short
        note["note"] += (f" And {len(_short)} element(s) are sized smaller than the rooms they "
                         "hold, so no placement of them can satisfy the coverage floor: "
                         + ", ".join(_short) + ".")
    if _unj:
        # unjudged is not a fit
        note["element_capacity_unjudged"] = _unj
    note["built_extent_width_ft"] = round(_elements().extent_width_ft(plan, _els), 2)
    note["union_bbox_ft"] = _elements().union_bbox(plan, _els)
    across = _elements().faces_across_a_gap(plan, _els)
    if across:
        # ruling 4 counts these as exterior and asked for the number kept separately
        note["faces_across_a_gap"] = across
    _ab = _elements().abutment_report(
        plan, [r for lv in plan.get("levels") or [] if (lv.get("index") or 0) == 0
               for r in lv.get("rooms") or []], _els)
    if _ab["gaps"] or _ab["hyphen_rooms_connecting_nothing"]:
        note["abutment"] = _ab
    off = sorted({r["id"] for lv in plan.get("levels", [])
                  if (lv.get("index") or 0) != 0
                  for r in lv.get("rooms", []) if is_block_tag(r.get("block"))})
    if off:
        # The schema admits `block` on any room; the placer only ever reads level 0. The KEY
        # NAME is `ignored_tags_above_ground` and stays that: WP-11.9 rewrote this function and
        # renamed it in passing, which broke a WP-10.1 guard that had nothing to do with the
        # change. A rewrite is not a licence to rename what a reader already reads.
        note["ignored_tags_above_ground"] = off
        note["note"] += (f" And {len(off)} room(s) above the ground level carry a `block` tag that "
                         "the placer does not read -- they were placed in the main rectangle.")
    return note


_ELEMENTS = None


def _elements():
    """build/elements.py — which massing element a room stands in. A LEAF (WP-11.9)."""
    global _ELEMENTS
    if _ELEMENTS is None:
        _ELEMENTS = _mod("elements", f"{ROOT}/build/elements.py")
    return _ELEMENTS


def blocks_record(plan, fp, prep):
    """`footprint.blocks` for the record, or None on a one-rectangle house (OQ 40).

    Returns None rather than a single-entry list when there is one element, and that is
    deliberate: every plan in this corpus was one rectangle when this was written -- WP-11.16 has
    since tagged one, and the branch below is what it reaches -- and writing a `blocks` key onto all
    sixteen of them would be a schema-visible change to records nothing has asked to change.
    The footprint scalars beside it already describe the main block and always have."""
    blocks = blocks_for(plan, fp, prep, 0)
    if len(blocks) < 2:
        return None
    out = []
    for b in blocks:
        row = {"id": b["id"], "role": b["role"], "x_ft": float(b["x"]), "y_ft": float(b["y"]),
               "width_ft": float(b["W"]), "depth_ft": float(b["H"]),
               "area_sf": round(b["W"] * b["H"])}
        if b.get("attached_to"): row["attached_to"] = b["attached_to"]
        note = block_note(b)
        if note: row["note"] = note
        out.append(row)
    return out


def block_note(b):
    """What a reader of the record needs to know about how a flanking element was laid and sized,
    in the block's own `note`. None where there is nothing to say: an element on the axis at its
    derived box, which is what every block was before 26 Nov 2026, so those records do not move."""
    parts = []
    if b.get("laid") == "rear":
        parts.append("stands against the main block's rear wall: the one range on a flank does not "
                     "sit on the entrance elevation (groupings/dependency-and-hyphen.json)")
    if b.get("sized") == "door-set":
        parts.append("its box is the smallest the prover found in which its own rooms tile inside "
                     "their bands with their doors; it is off the bay module and does not grow "
                     "with the house")
    return "; ".join(parts) or None


def write_record(plan, levels, ground, upper, fp, report):
    """Write coordinates, footprint and geometry_report back into the plan record.

    Shared with build/geometry_cp.py so both engines emit an identically-shaped record --
    the drawing is a render of the data (decision #11), and two engines writing two
    slightly different records would make that guarantee engine-dependent."""
    void_sf = 0.0
    for idx, lv in levels.items():
        src = ground if idx == 0 else (upper if idx == 1 else {})
        for r in lv["rooms"]:
            if r["id"] in src:
                x, y, w, h = src[r["id"]]
                r["geometry"] = {"x_ft": x, "y_ft": y, "width_ft": round(w, 2), "depth_ft": round(h, 2),
                                 "area_sf": round(w * h)}
                # OQ 55: the record says on the rect itself whether it is a reserved void, so
                # every downstream consumer -- the renderer, the structure pass, the roof pass,
                # anything that reads a plan file it did not solve -- can tell without going
                # back to the room catalogue. `heated: false` is the operative claim; `roofed`
                # says whether anything may sit above it.
                v = void_spec(r["type"])
                if v:
                    r["geometry"]["void"] = {"heated": False, "roofed": bool(v.get("roofed"))}
                    if idx == 0: void_sf += w * h
    gross = fp["W"] * fp["H"]
    plan["footprint"] = {"width_ft": fp["W"], "depth_ft": fp["H"], "bays": fp["bays"],
                         "bay_module_ft": fp["bay"], "area_sf": round(gross),
                         "slack_sf": round(fp["slack"])}
    _blocks = blocks_record(plan, fp, _record_prep(levels)) if levels.get(0) else None
    if _blocks: plan["footprint"]["blocks"] = _blocks
    if void_sf:
        # area_sf keeps its meaning -- the block, outside the reserved voids as much as inside
        # them, which is what the roof spans and the lot must hold. What it never meant and
        # was silently taken for was the heated area, so that is now stated separately rather
        # than left to be inferred from a number that does not carry it.
        # Derived from the two rounded figures rather than rounded independently, so the three
        # numbers in the record add up. A footprint block that is out by a square foot invites
        # exactly the doubt this ruling exists to remove.
        plan["footprint"]["void_area_sf"] = round(void_sf)
        plan["footprint"]["heated_area_sf"] = plan["footprint"]["area_sf"] - round(void_sf)
        plan["footprint"]["area_note"] = (
            "area_sf is the gross block: what the roof spans and the lot must hold. "
            "heated_area_sf takes out the reserved voids (OQ 55) -- they are placed and "
            "dimensioned, and they are not conditioned space.")
    if fp.get("lot_usable") is not None:
        plan["footprint"]["lot_usable_width_ft"] = round(fp["lot_usable"], 1)
    plan["geometry_report"] = report
    _disclose(plan, fp)  # multi_element (OQ 40), multi_level and the stacking tally, in ONE place
    return plan


def solve_heuristic(plan, parti=None, candidates=250, seed=7, level_aware=True):
    """The hill-climbing search. Named `solve_heuristic` since the 25 Aug merge: `solve()`
    below is now a dispatcher that prefers the CP-SAT engine and falls back to this one.

    `level_aware` (WP-7.1, OQ 95) slices the upper level against the ground layout instead of
    blind. It is TRUE for a placement and FALSE for a CP warm-start, and that split is a
    measured necessity rather than a preference. A hint's only job is to be REPAIRABLE; a
    placement's job is to be right, and they are not the same job. Measured on
    `plans/tidewater-georgian-careful.json`, the plan WP-6.3 fought to make solvable at all:
    hinting CP-SAT with the level-aware run took it from OPTIMAL to UNKNOWN at its 25 s
    budget, so the whole sheet fell back to the hill-climb. A better hint by this file's own
    score was a worse basin for the proof. `geometry_cp.py::_hint_heuristic` therefore asks
    for the blind run, and CP's own placement is unchanged byte for byte."""
    rng = random.Random(seed)
    levels, prep = prep_rooms(plan)
    if prep is None or 0 not in prep: return {"error": "no ground level"}
    fp = derive_footprint(plan, parti, prep)
    if "error" in fp: return {"error": fp["error"]}
    bay, bays, W, H = fp["bay"], fp["bays"], fp["W"], fp["H"]
    grown, lot_maxbay, catalog_maxbay = fp["grown"], fp["lot_maxbay"], fp["catalog_maxbay"]
    lot_usable, slack, tol = fp["lot_usable"], fp["slack"], fp["tol"]

    # WP-2.2: composition_parti (the style's kit) and entrance_faces (the plan's own context)
    # feed the compositional scoring terms below. composition_parti is read for completeness
    # and future use, per PLAN-OF-ACTION.md's task list -- as of this package no style's kit
    # actually specifies it (status: empty everywhere), so nothing here branches on its value
    # yet; entrance_faces is what every term below actually keys off, and it is already on
    # every plan this solver has ever been run against (context.entrance_faces).
    composition_parti = ((C["kits"].get(plan.get("style") or "") or {}).get("slots") or {}).get("composition_parti")
    ewalls = entrance_walls(plan)
    void_shape = (C["massings"].get(plan.get("massing") or "", {}).get("footprint") or "")

    # OQ 55: on a courtyard massing the ground level is laid out as ranges around the court
    # rather than searched for, because the search cannot find a ring (see courtyard_slice).
    # `ring_sides` is None for every other massing, and everything below is then untouched.
    ring_sides = {"courtyard": 4, "u": 3}.get(void_shape.strip().lower())
    ring_used = ring_failed = 0

    # loaded once per solve rather than once per candidate: it is a file read, and the span
    # charge below is only affordable because nothing in it touches the disk
    try:
        _floor = _mod("structure", f"{ROOT}/build/structure.py").load_construction()["floor"]
    except Exception:
        _floor = None

    gblocks = blocks_for(plan, fp, prep, 0)
    # room id -> the element's own rectangle, so exterior_score charges a wing room against the
    # wing's walls and not against the main block's. One element -> every room maps to 0,0,W,H,
    # which is exactly what the function did before it took this argument.
    gbounds = {rid: (b["x"], b["y"], b["W"], b["H"]) for b in gblocks for rid in b["rooms"]}
    # WP-11.9: the same rectangles, as the ground level's envelope list for the span charge.
    # None on a one-rectangle house, which is every plan here, so the charge does not move.
    _span_elements = ({0: [(b["x"], b["y"], b["W"], b["H"]) for b in gblocks]}
                      if len(gblocks) > 1 else None)
    # WP-11.9, ruling 3: the abutment key's inputs, built once. `_gel` is None on a
    # one-rectangle house, and the whole term is then skipped rather than computed and found
    # to be zero.
    _gel = gblocks if len(gblocks) > 1 else None
    _gowner = {rid: b["id"] for b in gblocks for rid in b["rooms"]} if _gel else {}
    # Computed once per solve rather than once per candidate: it walks the door graph and the
    # element rectangles, neither of which a candidate moves.
    _anchors = hyphen_anchors(plan, gblocks, 0)
    _eanchors = entrance_anchors(plan, gblocks, 0)
    _pserved = porch_served(plan, 0)
    # THE RUN ALONG THE FACE IS THE ROOM'S OWN LONGER DECLARED DIMENSION, which is not a taste:
    # `_partial_flank` derives the depth as `area / run`, so this hands it the room's own declared
    # rectangle with its long side on the front, and a threshold room standing on a front is what
    # it is by being wider than it is deep (6 x 12 and 4 x 6 on the two shipped records).
    _run = {r["id"]: max(r.get("width_ft") or 10, r.get("length_ft") or 12) for r in prep[0]}
    # WP-19.1. A THROUGH ROOM ON THE FRONT PRESENTS ITS SHORT SIDE. The passage an appended
    # porch doors into declares the front and the rear; its run along the front is its own
    # shorter declared dimension and it takes the element's whole depth (`_through_strip`).
    # THE PARTI THE RECORD NAMES, as `derive_footprint` reads it: a composed plan names its parti
    # and most callers pass none, and read raw the centring never fired on a composed single pile.
    _centre_wanted = bool(wants_a_centre_bay(plan, parti_for(plan, parti),
                                             C["massings"].get(plan.get("massing")))[0])
    _through = {rid: _centre_wanted for rid, pair in through_rooms(plan, 0).items()
                if any(f in pair for _e in _eanchors.values() for f, (ids, _s) in _e.items()
                       if rid in ids)}
    # AND A HALL ENTERED FROM AN APPENDED PORCH RUNS BACK FROM ITS DOOR. rooms/entrance-hall.json:
    # "the hall is its front end, and the axis must continue to a rear opening". So a threshold
    # or circulation room behind a porch presents its shorter side too, with its own area
    # (`_partial_flank`). Measured on the sixteen plans against the longer side on the front:
    # fatal 146 -> 137, serious 658 -> 670. Any other room behind a porch keeps the longer side.
    for _r in prep[0]:
        _hall = _r["id"] in _pserved and C["rooms"].get(_r["type"], {}).get(
            "function_class") in ("threshold", "circulation")
        if _r["id"] in _through or _hall:
            _run[_r["id"]] = min(_r.get("width_ft") or 10, _r.get("length_ft") or 12)

    def _anchor_list(bid):
        """Every anchor stated for this element, `(face, ids, band, run)`, IN THE ORDER LAID.

        A BANDED ANCHOR GOES FIRST, AND THE REASON IS THE BAND RATHER THAN A PREFERENCE BETWEEN
        THE TWO STATEMENTS (WP-11.18). A hyphen anchor must meet the neighbouring element's own
        extent, and the centred position that meets it needs a slab on either side -- so it wants
        the rectangle with the most rooms in it, which is the element itself. The entrance anchor
        has no band: any position on the front is a legitimate entrance, so it can take an end
        position, which needs one slab fewer, which is what a hosted rectangle can give it.
        Laying the free one first and the constrained one second asks the constrained one to meet
        its band inside two rooms' worth of slab, and it cannot -- measured, the pantry lands at
        one end of the west face with 2.38 ft of overlap against the 3.70 ft
        `openings.required_wall_ft` asks for, which is the door failing by the width of a jamb.

        WP-11.17 laid the entrance first and took the first anchor that laid, and the hyphen
        crossing lost its strip entirely -- one new fatal, `unreachable: butlers`. The order here
        is not that trade made the other way: both are laid, and the chain in `_partial_flank` is
        what makes that possible.

        `run` is the room's own longer declared dimension and is None for a MULTI-ROOM anchor,
        which keeps the full-face strip. That is a refusal rather than a convenience: several
        rooms have no single such figure, and inventing one -- a sum, a maximum -- would be
        reading one quantity as another, which is OQ 48's error. On the tagged Tidewater that
        leaves the dependency's own `{E: [powder, cellarstair, kitchen]}` on the path it has
        always taken."""
        out = []
        for src in (_eanchors, _anchors):
            for f, (ids, span) in sorted((src.get(bid) or {}).items()):
                out.append((f, list(ids), span,
                            _run.get(ids[0]) if len(ids) == 1 else None))
        out.sort(key=lambda e: (e[2] is None, e[3] is None))
        # WP-19.1: a through room on the front is laid first, and hosts the rest in its slabs
        out.sort(key=lambda e: not (len(e[1]) == 1 and e[1][0] in _through))
        return out
    best = None
    # DECLARED STACKING AS A RULE RATHER THAN A CHARGE (WP-11.5). Two incumbents: the best
    # candidate overall, and the best that breaks NO claim its own author wrote. The strict one
    # wins if it exists.
    #
    # IT IS NOT A `continue`, AND THAT IS THE WHOLE DESIGN. Rejecting a breaking candidate
    # outright empties the pool on any plan whose claims the slicing tree cannot satisfy, and an
    # empty pool is a placement failure where the corpus wants a stated compromise. When no
    # strict candidate exists the search SAYS SO on the record and falls back to the charge it
    # has always paid -- a silent fallback would be a hard rule that is not one.
    best_strict = None
    for _ in range(candidates):
        gr, grelax = {}, []
        drew = False
        if ring_sides:
            drew = courtyard_slice(copy.deepcopy(prep[0]), W, H, bay, tol, rng, gr, grelax, ring_sides)
            if drew: ring_used += 1
            else: gr, grelax, ring_failed = {}, [], ring_failed + 1
        if not drew:
            # OQ 40: one slice per massing element. With one element -- every plan in this
            # corpus today -- `gblocks` is a single entry at 0,0 holding every room in prep's
            # own order, so this is the same single call with the same rng draws it always was.
            for _b in gblocks:
                _rs = [r for r in prep[0] if r["id"] in set(_b["rooms"])]
                if not _rs:
                    continue
                # WP-11.6: where an AUTHORED door crosses into the element beyond a face, the
                # rooms it joins are laid against that face as a strip rather than left to the
                # guillotine. `hyphen_anchors` says why, with the pool sweep that refused the
                # search. One element -> `_anchors` is `{}` and this is the same single call
                # with the same rng draws it always was.
                _laid = False
                _al = _anchor_list(_b["id"])
                for _i, (_f, _ids, _span, _rn) in enumerate(_al):
                    _laid = flank_slice(
                        _rs, _b["x"], _b["y"], _b["W"], _b["H"], _f, _ids, bay, tol, rng,
                        gr, grelax, run=_rn, span=_span,
                        later=tuple(e for e in _al[_i + 1:] if e[3] is not None),
                        through=_through)
                    if _laid:
                        break
                if not _laid:
                    slice_rect(copy.deepcopy(_rs), _b["x"], _b["y"], _b["W"], _b["H"],
                               bay, tol, rng, gr, grelax)
        sg = (level_score(gr, prep[0]) + exterior_score(gr, prep[0], W, H, bounds=gbounds) + adjacency_score(gr, prep[0], levels[0]["rooms"])
              + entrance_score(gr, prep[0], W, H, ewalls, _pserved) + principal_and_service_score(gr, prep[0], W, H, ewalls)
              + ceremonial_score(gr, prep[0], W, H, ewalls) + centre_hall_symmetry_score(gr, prep[0], W, H)
              + void_enclosure_score(gr, prep[0], W, H, void_shape))
        ur, urelax = {}, []
        if prep.get(1):
            # WP-7.1 (OQ 95): the upper level is sliced AGAINST THE GROUND LAYOUT, not blind.
            # `gr` is fully populated four lines above and was simply never passed, so
            # `vertical_score` below has always been scoring candidates produced with no
            # knowledge of what they must sit on. Nothing else changes: the rng stream is
            # untouched (no new draws), so the slicing TREE is identical candidate for
            # candidate and only the cut POSITIONS move -- onto the walls below where one is
            # within tolerance, and onto the bay line exactly as before where none is.
            below = None
            if level_aware:
                gx, gy = wall_lines(gr)
                below = {"x": gx, "y": gy, "rects": gr, "W": W, "H": H}
            slice_rect(copy.deepcopy(prep[1]), 0, 0, W, H, bay, tol, rng, ur, urelax,
                       below=below)
            su = (level_score(ur, prep[1]) + exterior_score(ur, prep[1], W, H) + adjacency_score(ur, prep[1], levels[1]["rooms"])
                  + centre_hall_symmetry_score(ur, prep[1], W, H))
        else: su = 0.0
        vs, vnotes = vertical_score(gr, ur, prep[0], prep.get(1, []), plan)
        _breaks = len(stack_breaks_only(gr, ur, prep.get(1, []),
                                        element_of(plan, prep[0]))) if (ur and STACK_HARD) else 0
        # WP-7.4 (OQ 97): the structural check the corpus already runs, run here too. See
        # _span_charge -- this is structure.span_check itself and not a proxy.
        #
        # THE EARLY-OUT IS EXACT, NOT AN APPROXIMATION, and it is here because the check is
        # the most expensive thing in this loop: it rebuilds each level's room records and
        # runs structure.wall_lines' O(n^2) shared-segment scan, which took a 250-candidate
        # solve from 0.21 s to 0.57 s -- and `solve_heuristic` is what the workbench's wall
        # drag calls by name. `_span_charge` can only ever ADD, so a candidate already at or
        # above the incumbent cannot win however few spans it has, and skipping it changes no
        # outcome. Most candidates lose, so most never pay for the check.
        # THE BAND IS THE FIRST KEY, AND THE SCORE IS THE SECOND (WP-11.8, ruled 5 Sep 2026).
        #
        # `SHAPE_W` charges 6 points per ratio point past a room's own ceiling, and a candidate
        # can win while paying it -- which is exactly what `level_score`'s flat-12 width charge
        # does and what CLAUDE.md records as "the search will place a room below the floor of
        # its own band and say nothing". Measured over the sixteen shipped plans, the search
        # drew **77 of 219 placed rooms outside their own band, 35%**, worst a dining room at
        # 5.0 to 1 against a ceiling of 1.8.
        #
        # So conformance is ranked ABOVE the score: a candidate that leaves fewer rooms outside
        # their band beats one that scores better, always. That is what "hard" can mean in a
        # search which has no conflict set to fall back on -- it cannot refuse to place, so the
        # band governs the CHOICE rather than the feasibility, and where no candidate reaches
        # zero the residual is reported rather than passed over.
        #
        # ZERO OF 250 CANDIDATES CONFORM on the Tidewater ground floor -- the distribution runs
        # 3 to 10 rooms out of band, best 3 -- so this ranking alone cannot reach zero and is
        # not claimed to. It picks the best of what the slicer produces.
        # A THIRD KEY WAS BUILT AHEAD OF THIS ONE AND REFUSED, WITH ITS MEASUREMENT.
        # Ranking the band above the score costs sixteen fatal findings corpus-wide, and every
        # one is `unreachable` in the drawn layer -- adjacency (38) and fault (17) fatals do not
        # move. A squarer room shares less wall, so its declared doors lose the run they need.
        # So a count of doors the placement cannot seat was written and ranked FIRST, above the
        # band, to protect the more serious fact. Measured, it is worse on every axis at once:
        #
        #   baseline          out of band 77/219   fatal 113   serious 745   minor 1031
        #   band then score   out of band 28/219   fatal 129   serious 695   minor 1006
        #   doors, band, score out of band 68/219  fatal 131   serious 780   minor 1022
        #
        # because that count is a PROXY for the drawn layer's rule and not the rule: the drawn
        # layer seats openings through `openings.place`, which reads walls and obstructions,
        # while the proxy compared a shared run against `required_wall_ft`. Optimising a proxy
        # optimises the proxy. It was deleted rather than left as a reported number, because a
        # figure that looks like the drawn layer's and is not would be read as the drawn
        # layer's.
        #
        # WHAT SETTLED THE TRADE INSTEAD: all 74 of the resulting `unreachable` fatals carry
        # `adjacent_placed`, so `critique._intended_move` answers every one of them with
        # `add-the-grammar-door` -- and the revision loop is on by default wherever a product
        # is made. A room drawn outside its own band has NO move at all; `_intended_move`
        # returns None and says the record already states the right size. So this trades 49
        # defects nothing can fix for 16 the corrective loop is built to clear.
        #
        # THE KEY COUNTS THE BAND IN BOTH DIRECTIONS, AND THE SECOND HALF WAS ADDED BY A GUARD
        # RATHER THAN BY DESIGN. Ranked on the proportion ceiling alone, this took the corpus's
        # under-band rooms 15 -> 21 and put `spec-builder-colonial`'s dining room back below its
        # own floor -- undoing WP-7.4, and caught by the assertion WP-7.4 left behind for exactly
        # that ("the dining room is under band again on the hill-climb ... something has undone
        # that"). A ranking that fixes one band by breaking the other is not the room's own
        # record being honoured; it is one term winning. Both are counted, so:
        #
        #   baseline            out of band 77/219   under band 15   fatal 113  serious 745  minor 1031
        #   ceiling only        out of band 28/219   under band 21   fatal 129  serious 695  minor 1006
        #   both directions     out of band 30/219   under band 13   fatal 136  serious 681  minor 992
        #
        # The third row is better than the second on four axes of five and better than the
        # BASELINE on under-band as well, at two more rooms over their ceiling and seven more
        # fatals -- and all 81 of the resulting `unreachable` fatals still carry
        # `adjacent_placed`, so the argument above holds unchanged at the larger number. The
        # under-band count costs about 7% of the search's wall clock (0.35 -> 0.38 s on the
        # Tidewater plan, 250 candidates); `under_band` is the same reader the report uses, so
        # the key and the disclosure cannot drift apart.
        #
        # AND A HYPHEN THAT CONNECTS NOTHING IS A THIRD KIND OF VIOLATION (WP-11.9, ruling 3:
        # *a hyphen is an element, and abutment becomes a constraint*). `blocks_for` centres
        # every element on the main block's depth axis and then slices each with an INDEPENDENT
        # `slice_rect` call, so nothing made the room on the house side of the boundary share
        # any wall with the hyphen room, or the hyphen room with the dependency's anchor.
        # Measured on the one parti whose door graph was correct: the hyphen at y 9.36-29.36
        # against a stair at y 30.0-38.71, missing by 0.64 ft, both its doors `unplaced` and the
        # hyphen itself fatal-unreachable -- the one room whose entire reason for existing is to
        # connect two elements connected neither.
        #
        # It is a RANKING and not a rejection, for the same reason the bands are: this engine
        # has no conflict set and cannot decline to place. It is 0 on every plan in this corpus,
        # because every one of them is a single rectangle and `unabutted_hyphens` returns
        # immediately -- which is what lets it join the first key without moving one shipped
        # placement.
        viol = (band_violations(gr, prep[0])
                + (band_violations(ur, prep.get(1) or []) if ur else 0)
                + len(under_band({0: gr, 1: ur} if ur else {0: gr}, prep))
                + (len(_elements().unabutted_hyphens(_gel, gr, _gowner)) if _gel else 0))
        part = sg + su + vs + 1.5 * len(grelax + urelax)
        # The span-charge prune is only sound WITHIN a violation tier: a candidate with fewer
        # rooms out of band must be reached even when its score is worse, or the first key is
        # not a key at all. This is the kind of early-out that silently un-does a new ranking.
        # AND IT MUST NOT PRUNE A CANDIDATE THE OTHER INCUMBENT COULD STILL WANT (the merge of
        # the two Phase 11s, 8 Sep 2026). This branch's prune reads `best`; main runs a SECOND
        # incumbent, `best_strict`, over the candidates that break no declared stacking claim.
        # Pruning against `best` alone silently denied `best_strict` every candidate that scored
        # worse overall -- which is the whole point of a strict incumbent -- so with `STACK_HARD`
        # on, the rule looked as though nothing in the corpus could drive it. The prune is
        # skipped for a candidate that breaks nothing while the strict incumbent is still open.
        _may_be_strict = STACK_HARD and _breaks == 0 and (
            best_strict is None or (viol, part) < (best_strict["_viol"], best_strict["_raw"]))
        if best is not None and not _may_be_strict:
            if viol > best["_viol"]:
                continue
            if viol == best["_viol"] and part >= best["_raw"]:
                continue
        try:
            spc, sp_over = _span_charge({0: gr, 1: ur}, prep, W, H, bay, plan.get("style"), _floor,
                                        elements=_span_elements)
        except Exception:
            # The catalogue LOAD is guarded above; the CALL was not, so a floor-structure.json
            # missing `light_frame_joist_spans` (KeyError) or holding an empty list (ValueError
            # out of max()) took down the whole placement, while an unreadable file degraded to
            # a stated COULD NOT EVALUATE. Same failure, two behaviours. Now one: unjudged.
            spc, sp_over = 0.0, None
        tot = part + spc
        # Compare raw against raw. "score" is stored rounded to 1dp, so comparing an
        # unrounded challenger against it let a strictly WORSE candidate win whenever
        # rounding nudged the incumbent up: 40.06 stores as 40.1, and a 40.08 challenger
        # satisfies 40.08 < 40.1. The error is bounded at 0.05, but it meant a
        # 250-candidate search did not reliably return its own argmin.
        # ONE ROW, TWO INCUMBENTS (WP-11.5). Built once and shared by reference: an earlier
        # draft built it twice and the two copies are a second transcription waiting to drift.
        # Nothing downstream mutates a row.
        # THE MERGE OF THE TWO PHASE 11s IS IN THESE FOUR LINES, and it broke on the first run
        # without them. Main's acceptance is `tot < best["_raw"]` with a SECOND incumbent for the
        # strict-stacking candidate (its WP-11.5); this branch's is LEXICOGRAPHIC on
        # `(viol, tot)` -- the proportion band a room's own record states is the FIRST key and
        # the score is the second (its WP-11.8, ruled). Taking main's row alone dropped `_viol`
        # and the comparison above raised `KeyError: '_viol'` on every plan; taking this
        # branch's alone would have dropped the strict incumbent. Both keys, one row.
        _key = (viol, tot)
        _bk = (best["_viol"], best["_raw"]) if best is not None else None
        _sk = (best_strict["_viol"], best_strict["_raw"]) if best_strict is not None else None
        _row = None
        if ((best is None or _key < _bk)
                or (_breaks == 0 and (best_strict is None or _key < _sk))):
            _row = {"_raw": tot, "_viol": viol, "_breaks": _breaks,
                    "score": round(tot, 1), "ground": gr, "upper": ur, "vnotes": vnotes,
                    # Level stamped as the two lists merge — slice_rect does not know which
                    # storey it is slicing, and a mark has to know which plan it belongs on (OQ 33).
                    "relaxations": ([dict(r, level=0) for r in grelax]
                                    + [dict(r, level=1) for r in urelax]),
                    "sg": round(sg, 1), "su": round(su, 1), "sv": round(vs, 1),
                    "span_charge": round(spc, 1), "spans_over_capacity": sp_over}
        if _row is not None and (best is None or _key < _bk):
            best = _row
        if _row is not None and _breaks == 0 and (best_strict is None or _key < _sk):
            best_strict = _row

    # THE STRICT WINNER TAKES IT IF ONE EXISTS (WP-11.5), and the record says which happened.
    # `declared` is the denominator: a plan with no `stacks_over` claim at all takes this branch
    # with `claimed: 0` and the rule is vacuous on it, which is stated rather than implied.
    _claimed = (sum(1 for r in prep.get(1, []) if r.get("stacks_over"))
                if STACK_HARD else 0)
    _stacking = {"claimed": _claimed,
                 "rule": "hard" if (_claimed and best_strict is not None) else "charge"}
    if _claimed and best_strict is not None:
        if best_strict is not best:
            # TWO FIGURES, POINTS AND BANDS, AND THE SECOND ONE IS WHY (ruled at the merge of the
            # two Phase 11s, 8 Sep 2026). Main computed the rule's cost as one scalar,
            # `best_strict["_raw"] - best["_raw"]`, which is exactly right while the search ranks
            # on one number. This branch's WP-11.8 made the candidate key LEXICOGRAPHIC -- the
            # room's own proportion band first, the score second -- so `best` may be worse on
            # points and better on bands, and the scalar came out NEGATIVE (-72.8 and -168.7 on
            # the two shipped plans), reading as though the rule paid the search to obey it.
            #
            # A negative cost is not a cheaper house; it is one number trying to describe two
            # keys. So the cost is reported the way this corpus reports every other pair of
            # questions about one quantity: "two questions, two numbers; say which". Both are
            # signed the same way -- POSITIVE MEANS THE RULE COST SOMETHING -- so a reader can
            # add neither and compare either.
            _stacking["cost_points"] = round(best_strict["_raw"] - best["_raw"], 1)
            _stacking["cost_band"] = best_strict["_viol"] - best["_viol"]
            _stacking["note"] = (
                f"A candidate satisfying all {_claimed} declared stacking claim(s) was preferred "
                f"over one that broke {best['_breaks']}, at {_stacking['cost_points']} points and "
                f"{_stacking['cost_band']} room(s) outside their own proportion band. THE TWO "
                f"FIGURES ARE SEPARATE KEYS AND NEITHER SUMS INTO THE OTHER: the band is the "
                f"first key of the acceptance (WP-11.8) and the score the second, so a negative "
                f"points figure beside a positive band figure means the rule was bought with "
                f"shape rather than with score, which is a trade a reader must be able to see.")
        else:
            _stacking["note"] = (f"The best candidate overall already satisfied all {_claimed} "
                                 f"declared stacking claim(s); the rule cost nothing.")
        best = best_strict
    elif _claimed:
        # NOT A SILENT FALLBACK. No candidate in the pool satisfied every claim, so the search
        # is paying STACK_W instead and the sheet must be able to say so -- a hard rule that
        # quietly becomes a charge is worse than the charge, because a reader then believes the
        # claims were honoured.
        _stacking["note"] = (
            f"NO CANDIDATE of {candidates} satisfied all {_claimed} declared stacking claim(s); "
            f"the best breaks {best['_breaks']} and is charged {STACK_W:g} points for each. The "
            f"rule fell back to the charge and this note is the disclosure.")
        # `broken_at_selection`, NOT `broken`, AND THE RENAME IS A FINDING (merge, 8 Sep
        # 2026). Two quantities were sharing one key. This is the winning CANDIDATE's
        # break count, counted by `stack_breaks_only` over the candidate rectangles at
        # the moment it was chosen. The stacking LEAF's `broken` is a different
        # measurement: it walks the PLACED RECORD after the post-solve passes have run,
        # and `check_stacking.py` enforces `claims == kept + broken + unjudged` on it.
        # They CAN disagree, because the post-solve passes move rectangles after the
        # candidate is chosen, and under the intersection-era rule they did on the
        # Tidewater plan (a strict candidate chosen, the record it became drawn clear on
        # most of its claims). Both readers spell `stacking.lands` now (WP-13.2), and
        # RE-MEASURED under it (WP-13.3, `engine="heuristic"`, rule on): the Tidewater
        # plan has NO strict candidate at 250 -- the winner breaks 5 of 5 at selection and
        # the leaf reads 5 of 5 broken on the record; the spec Colonial 2 and 2. Agreeing
        # today is not the same quantity, which is the whole argument for keeping both.
        _stacking["broken_at_selection"] = best["_breaks"]

    # --- write coordinates back into the plan (write_record does it, below)
    rel = best["relaxations"]
    report = {
        "score": best["score"], "ground_score": best["sg"], "upper_score": best["su"], "vertical_score": best["sv"],
        "bays_grown": fp["grown"],
        "lot_capped": (fp["lot_maxbay"] is not None and fp["lot_maxbay"] < fp["catalog_maxbay"]),
        "lot": _lot_block(fp),
        "relaxations": {"count": len(rel),
                        "max_off_grid_ft": round(max(r["off_ft"] for r in rel), 2) if rel else 0,
                        # P7: counted AND locatable. Each mark carries the axis it cuts across,
                        # where it sits, and its extent, so the sheet can draw it in place
                        # instead of only tallying it (OQ 33).
                        "marks": rel,
                        "note": ("Cuts taken off the bay line to make a room fit. Each one is a joist run that "
                                 "does not land on a bearing line and a window bay that will not centre." if rel
                                 else "Every cut landed on a bay line.")},
        "vertical": best["vnotes"] or ["Every upper wall continues to a wall below and every stack lands."],
        "stacking": _stacking,
        "reading": (DEMERIT_NOTE +
                    "Ground and upper were solved together and scored as a pair, so an upper "
                    "layout that would score LOWER alone is rejected when it leaves walls "
                    "unsupported.")}
    # WP-7.4 (OQ 97). Reported for exactly the reason `under_band` below is: the search now
    # TRADES against this, and a trade the record does not carry is a trade nobody can see. An
    # over-capacity span is a defect that survives the building, so the count is stated whether
    # it is zero or not -- and `None` is the third state, meaning the construction catalogue
    # could not be read and the span was never evaluated. A zero there would read as "nothing
    # exceeds capacity", which is the OQ 52 lie in the cheapest possible place.
    _spo = best.get("spans_over_capacity")
    report["span_capacity"] = {
        "over_capacity": _spo,
        "charge": best.get("span_charge"),
        "weight": SPAN_W,
        "note": ("COULD NOT EVALUATE -- construction/floor-structure.json was unreadable, so no "
                 "span was checked and none is claimed clear." if _spo is None else
                 "Every clear span between bearing lines is within its framing capacity."
                 if not _spo else
                 f"{_spo} clear span(s) exceed the capacity their framing tradition states. The "
                 f"search charges each in proportion to how far over it is and trades that "
                 f"against everything else it scores; build/structure.py's section report names "
                 f"them individually.")}
    ub = under_band({0: best["ground"], 1: best["upper"]}, prep)
    report["over_band"] = _over_band_block(
        over_band({0: best["ground"], 1: best["upper"]}, prep))
    report["under_band"] = {
        "count": len(ub), "rooms": ub,
        "note": ("Rooms placed below the floor of their own catalogue band. The search is allowed to "
                 "trade a room's size against everything else it is scoring, and it charges itself 12 "
                 "points each time -- but the plan record still carries the room's DECLARED size, and "
                 "nothing downstream reads these coordinates, so without this list the trade is "
                 "invisible. A room below its band is a defect that survives the life of the building. "
                 "build/geometry_cp.py refuses to make this trade at all (OQ 54)." if ub
                 else "Every room was placed at or above the floor of its own catalogue band.")}
    report["voids"] = voids_report(
        {0: best["ground"], 1: best["upper"]}, prep,
        ring=(None if not ring_sides else
              {"sides": ring_sides, "used": ring_used, "fell_back": ring_failed,
               "note": ("Ground laid out as ranges around the court, stated as a guillotine tree "
                        "rather than searched for." if ring_used else
                        "Courtyard massing, but the ring could not be built -- the block cannot "
                        "hold the declared court with ranges deep enough to be rooms, so the "
                        "ordinary search ran instead and the court is a notch in the block, not "
                        "a court. Read the drawing before believing the plan.")}))
    return write_record(plan, levels, best["ground"], best["upper"], fp, report)


def _finish(plan, best, fpd, levels, solver=None, infeasible=None):
    """Write a placement back into the plan record. Main's side extracted this so the CP engine
    and the heuristic emit the same record shape; `solve()` below calls it for the CP path.
    `solver` names which engine produced this placement and why; `infeasible` carries the CP
    engine's named conflict set when the declared facts cannot all hold and this drawing is the
    labelled least-bad relaxation.

    OQ 55 on this path: the CP engine does not yet lay out a courtyard RING -- that is stated as
    a guillotine tree in courtyard_slice() and the heuristic owns it -- but the footprint's void
    accounting is derived from the same fpd, so a CP-produced record still says what is reserved
    and what is heated rather than silently reporting the gross block as conditioned space. The
    remaining gap (a CP-placed ring) is recorded in docs/geometry.md rather than papered over.
    """
    W, H, bays, bay = fpd["W"], fpd["H"], fpd["bays"], fpd["bay"]
    for idx, lv in levels.items():
        src = best["ground"] if idx == 0 else (best["upper"] if idx == 1 else {})
        for r in lv["rooms"]:
            if r["id"] in src:
                x, y, w, h = src[r["id"]]
                r["geometry"] = {"x_ft": x, "y_ft": y, "width_ft": round(w, 2),
                                 "depth_ft": round(h, 2), "area_sf": round(w * h)}
    plan["footprint"] = {"width_ft": W, "depth_ft": H, "bays": bays, "bay_module_ft": bay,
                         "area_sf": round(W * H), "slack_sf": round(fpd["slack"])}
    _blocks = blocks_record(plan, fpd, _record_prep(levels)) if levels.get(0) else None
    if _blocks: plan["footprint"]["blocks"] = _blocks
    void_sf = fpd.get("void_sf") or 0
    if void_sf:
        plan["footprint"]["void_area_sf"] = round(void_sf)
        plan["footprint"]["heated_area_sf"] = plan["footprint"]["area_sf"] - round(void_sf)
        plan["footprint"]["area_note"] = (
            "area_sf is the gross block: what the roof spans and the lot must hold. "
            "heated_area_sf takes out the reserved voids (OQ 55) -- they are placed and "
            "dimensioned, and they are not conditioned space.")
    if fpd.get("lot_usable") is not None:
        plan["footprint"]["lot_usable_width_ft"] = round(fpd["lot_usable"], 1)

    # The report is built HERE, not by the caller. The 25 Aug merge moved the shared
    # report block into solve_heuristic (which augments it with under_band and voids) and
    # left this path writing into a `geometry_report` that did not exist yet -- a KeyError
    # on every CP-produced placement, which main's own test_check_plans_solve_with_stated
    # _downgrades caught immediately.
    rel = best.get("relaxations") or []
    plan["geometry_report"] = {
        "score": best.get("score"), "ground_score": best.get("sg"),
        "upper_score": best.get("su"), "vertical_score": best.get("sv"),
        # WP-7.4: the CP path builds its report from named keys, so a term added to `_score`
        # reaches the record only if it is named here too. It was not, and the span charge the
        # CP acceptance comparison now uses was computed and dropped -- the same shape as the
        # bug this package opened with.
        "span_capacity": {
            "over_capacity": best.get("spans_over_capacity"),
            "charge": best.get("span_charge"),
            "weight": SPAN_W,
            "note": ("COULD NOT EVALUATE -- construction/floor-structure.json was unreadable, "
                     "so no span was checked and none is claimed clear."
                     if best.get("spans_over_capacity") is None else
                     "Every clear span between bearing lines is within its framing capacity."
                     if not best.get("spans_over_capacity") else
                     f"{best.get('spans_over_capacity')} clear span(s) exceed the capacity their "
                     f"framing tradition states; build/structure.py's section report names "
                     f"them individually.")},
        "bays_grown": fpd.get("grown"),
        "lot_capped": (fpd.get("lot_maxbay") is not None
                       and fpd["lot_maxbay"] < fpd.get("catalog_maxbay", 10 ** 9)),
        "lot": _lot_block(fpd),
        "relaxations": {
            "count": len(rel),
            "max_off_grid_ft": round(max(r["off_ft"] for r in rel), 2) if rel else 0,
            "marks": rel,        # P7, on the CP path too (OQ 33)
            "note": ("Cuts taken off the bay line to make a room fit. Each one is a joist run "
                     "that does not land on a bearing line and a window bay that will not "
                     "centre." if rel else "Every cut landed on a bay line.")},
        "vertical": best.get("vnotes")
                    or ["Every upper wall continues to a wall below and every stack lands."],
        "reading": (DEMERIT_NOTE +
                    "Ground and upper were solved together and scored as a pair, so an upper "
                    "layout that would score LOWER alone is rejected when it leaves walls "
                    "unsupported.")}
    # OQ 54 and OQ 55 must be reported on BOTH engines. `solve_heuristic` builds these with
    # its own prep and ring tally; here they are derived from the plan, because a guarantee
    # that holds only on the fallback engine is not a guarantee. `ring=None` is honest: the CP
    # engine does not lay out a ring (see OQ 55), and voids_report says so rather than
    # implying one was placed.
    _levels, _prep = prep_rooms(plan)
    _rects = {idx: {r["id"]: (r["geometry"]["x_ft"], r["geometry"]["y_ft"],
                              r["geometry"]["width_ft"], r["geometry"]["depth_ft"])
                    for r in lv["rooms"] if r.get("geometry")}
              for idx, lv in (_levels or {}).items()}
    ub = under_band(_rects, _prep)
    plan["geometry_report"]["over_band"] = _over_band_block(over_band(_rects, _prep))
    plan["geometry_report"]["under_band"] = {
        "count": len(ub), "rooms": ub,
        "note": ("Rooms placed below the floor of their own catalogue band (OQ 54)." if ub
                 else "Every room was placed at or above the floor of its own catalogue band.")}
    plan["geometry_report"]["voids"] = voids_report(_rects, _prep, ring=None)
    # THE SOLVER REPORT IS WRITTEN BEFORE THE VERDICT IS DRAWN (19 Nov 2026). `_disclose` ends in
    # `TF.judge`, and the refusal's class is read off `geometry_report.solver` -- which this
    # function used to write AFTER `_disclose`, so every refusal of a CP-SAT placement read no
    # engine and was classed SEARCH ("the fallback search drew this arrangement") over a record
    # whose solver block said cp-sat. Found by a sweep printing both. `_disclose` reads nothing
    # from the solver block, so the order is free.
    if solver:
        plan["geometry_report"]["solver"] = solver
    _disclose(plan, fpd)
    if infeasible:
        _refuse(plan, infeasible)      # attach the conflict set, then re-decide (WP-13.4)
    return plan


def _disclose(plan, fpd=None):
    """Attach every "what this placement does not judge" block, for BOTH record writers.

    One call site per writer, one function, because the alternative is measured: OQ 40's
    `multi_element` disclosure was wired into `write_record` and not into `_finish`, so a
    CP-produced multi-element placement carried no disclosure from the day it was written
    until WP-11.6 found it while adding the second one beside it.
    """
    rep = plan.setdefault("geometry_report", {})
    # THE BAY MODULE AND WHO STATED IT (WP-14.4). The grid the sheet draws and the bearing walls
    # it reads off that grid are this module; where no parti states one it is `derive_footprint`'s
    # own 10 ft, and the plate has to say so rather than draw a convention as though it were a
    # reading -- `disclosures.bay_module` is the one line both surfaces print.
    if fpd is not None and fpd.get("bay") is not None:
        rep["bay_module"] = {
            "ft": fpd["bay"], "stated_by": fpd.get("bay_stated_by"),
            "note": ("The bay module the footprint, the bay grid and the bearing walls are laid on. "
                     "`stated_by` names the parti that states it; null means no parti states a "
                     "module and this is the placer's own default.")}
    # TWO WRITERS OF ONE KEY, MERGED RATHER THAN ONE OVERWRITING THE OTHER (the merge of the two
    # Phase 11s, 8 Sep 2026). `solve_heuristic` writes main's WP-11.5 block here -- `rule`
    # ("hard" or "charge"), `claimed`, `cost_points`, `broken` -- which says whether declared
    # stacking was ENFORCED or merely priced and what that cost. This branch's leaf writes the
    # WP-11.6 audit of the claims themselves: `claims == kept + broken + unjudged`, with a reason
    # on every unjudged one. They answer different questions about the same field and both are
    # on the record; a plain assignment here silently deleted main's, which is how
    # `test_stacking_rule` came to read `KeyError: 'rule'` after a clean merge.
    #
    # The leaf's keys win where they collide (`broken` and `note` are both defined): its `broken`
    # is measured against the placed record rather than carried from the winning candidate, and
    # its note states the arithmetic. Main's note is kept beside it rather than dropped.
    _prev = rep.get("stacking") or {}
    _leaf = stacking_report(plan)
    if _prev.get("note") and _prev.get("note") != _leaf.get("note"):
        _leaf = dict(_leaf, rule_note=_prev["note"])
    rep["stacking"] = {**_prev, **_leaf}
    # THE TYPE'S FACTS, ON THE RECORD FOR BOTH ENGINES (WP-13.2). `build/typefacts.py` is a leaf
    # and measures the placed record it is handed: today the residual void -- floor inside no
    # room, which the prover's 0.97 coverage floor leaves and across which no wall is drawn --
    # per placed level, located. HERE, beside the stacking tally, for the reason this function
    # exists: a block written from one record writer and not the other shipped that way for two
    # phases. WP-13.3 adds the rest of the ruled precedence under this same key, and WP-13.4
    # the verdict drawn from it -- both written at the FOOT of this function by `TF.judge`,
    # because `bearing` reads `span_capacity` and `_disclose_spans` below has not run yet.
    # WP-11.8: how many rooms are drawn outside the proportion ceiling their own record states.
    # HERE rather than in `solve_heuristic`'s report dict, because `_finish` builds the CP
    # path's report from named keys and a figure added to one writer and not the other is the
    # exact defect this function exists for (OQ 40's disclosure shipped in `write_record` alone
    # for two phases). Read off the PLACED record so the two engines cannot count differently.
    #
    # It reads differently on the two engines and both readings are honest. On CP the band is a
    # hard, downgradable pin (WP-11.7), so a non-zero count means pins were released and
    # `downgraded_shape_pins` names them. On the search it is the first key of the acceptance
    # and no pool of 250 has ever reached zero -- the Tidewater ground floor's distribution runs
    # 3 to 10 rooms out of band with a best of 3 -- so a non-zero count is the best the pool
    # offered. "Held every band" and "held as many as it could" look identical in a drawing.
    _rooms_by_lvl = {}
    for lv in plan.get("levels") or []:
        _rooms_by_lvl[lv.get("index", 0)] = lv.get("rooms") or []
    _v = 0
    for _rs in _rooms_by_lvl.values():
        _rects = {r["id"]: (r["geometry"]["x_ft"], r["geometry"]["y_ft"],
                            r["geometry"]["width_ft"], r["geometry"]["depth_ft"])
                  for r in _rs if r.get("geometry")}
        _v += band_violations(_rects, _rs)
    rep["shape_band"] = {
        "rooms_outside_their_band": _v,
        "note": ("Rooms drawn longer than the proportion ceiling their own room record states. "
                 "On the proving engine this is zero unless a shape pin was downgraded, and "
                 "`downgraded_shape_pins` then names which. On the searching engine the band is "
                 "the first key of the acceptance but the search cannot refuse to place, so a "
                 "count here is the best its candidate pool offered rather than a proof. Room "
                 "types stating no band are unjudged and are not counted."
                 if _v else
                 "Every placed room is inside the proportion band its own record states.")}
    # WP-11.9, ruling 2. THE BUILT EXTENT, and the lot verdict taken on it.
    #
    # `lot_capped` beside this says only that the MAIN BLOCK's bay count was reduced, and a
    # house was measured carrying it at 34 ft wider than its whole lot. This is the figure the
    # ruling put the cap on: the measure of the union of the elements' x-intervals, so open
    # ground between two DETACHED elements is not charged against the lot while a hyphen that
    # fills the gap is. The union bounding box is written beside it, because the roof spans
    # something and a site drawing frames something and neither of those is the extent
    # (ruling 1's "union reported beside it").
    #
    # In `_disclose`, so both record writers carry it: the CP path builds its report from named
    # keys, and a figure added to one writer and not the other is the exact defect this function
    # exists for -- OQ 40's own disclosure shipped in `write_record` alone for two phases.
    _els = _elements().elements(plan)
    if _els:
        _ext = _elements().extent_width_ft(plan, _els)
        _lot = lot_usable_width_ft(plan)
        _row = {"elements": len(_els), "built_extent_width_ft": round(_ext, 2),
                "union_bbox_ft": _elements().union_bbox(plan, _els)}
        if _lot is None:
            _row["fits_lot"] = None
            _row["note"] = ("COULD NOT EVALUATE: this plan states no lot, so there is nothing to "
                            "hold the built extent against.")
        else:
            _row["lot_usable_width_ft"] = round(_lot, 2)
            _row["fits_lot"] = _ext <= _lot + 0.01
            _row["note"] = ("The built extent is the union of the massing elements' widths, gap "
                            "excluded -- open ground between two detached elements is not the "
                            "building. `lot_capped` beside this reports only that the MAIN "
                            "block's bay count was reduced, which is a different question.")
        rep["lot_extent"] = _row
    _ml = multi_level_disclosure(plan)
    if _ml:
        rep["multi_level"] = _ml
    elif "multi_level" in rep:
        del rep["multi_level"]
    _me = multi_element_disclosure(plan)
    if _me:
        rep["multi_element"] = _me
    _disclose_spans(plan)
    # LAST, because every fact it measures reads something written above it: `stacks` reads the
    # tally at the head of this function and `bearing` reads `span_capacity.over_capacity`, which
    # `_disclose_spans` has just finished. `TF.judge` writes `type_facts` AND `refused` -- one
    # spelling of "measure the type's facts and decide whether this may be drawn".
    TF.judge(plan)


def _refuse(plan, infeasible=None):
    """Attach a proven infeasibility and RE-DECIDE. The one writer of `geometry_report.refused`
    beside `_disclose` (WP-13.4).

    `_disclose` runs inside each record writer and the infeasible block arrives AFTER it, from
    two places -- `_finish`'s own argument and the `auto` fallback in `_solve_uncached`, which
    hands the heuristic's least-bad placement the conflict set CP-SAT proved. A refusal computed
    before that block lands would miss the one case it most exists for, so those two sites route
    through here instead of assigning the key themselves, and `TF.judge` re-runs.

    The record keeps the placement. Lucas's 15 Sep ruling moves the refusal to the SURFACES: the
    least-bad placement is the conflict set's own explanation and the wall drag's working sketch,
    and `geometry_report.refused` is what every route, exporter and tool reads before drawing
    any of it."""
    rep = plan.setdefault("geometry_report", {})
    if infeasible:
        rep["infeasible"] = infeasible
    TF.judge(plan)
    return rep.get("refused")


def _disclose_spans(plan):
    """Name each over-capacity clear span on the record (WP-11.12, OQ 98's reporting half).

    `geometry_report.span_capacity` has carried a COUNT and a CHARGE since WP-7.4 and nothing
    else, and `plan_check` has never had a span finding of any kind -- so a 60 ft unsupported
    joist run reached no sheet, no critique and no `revision_report`, and the corpus's own
    measurement of it lived in one report. WP-11.8 moved the corpus figure from 11 to 23 by
    ranking room shape above the score, and the only reason anyone saw that was two tests in
    `tests/test_structure.py` that happened to pin one plan.

    `marks` is the key name `relaxations` already uses one block above, and for the identical
    reason stated there: *counted AND locatable*. `plan_check.drawn` reads these rather than
    recomputing them -- it may not load `structure.py` (that file loads this one) and the drawn
    layer's rule is that it reads the placement off the record.

    In `_disclose`, so BOTH record writers carry it. OQ 40's own disclosure shipped in
    `write_record` alone for two phases, which is the defect that convention exists to stop.
    """
    rep = plan.get("geometry_report") or {}
    row = rep.get("span_capacity")
    # A COUNT OF ZERO IS WRITTEN TOO, and that is not tidiness. The understatement note below
    # matters MOST on a plan reported clear: "no span exceeds capacity" is precisely the claim
    # a bearing line credited across the whole plate can make falsely. `relaxations` one block
    # above prints its own zero for the same reason.
    if not isinstance(row, dict) or row.get("over_capacity") is None:
        return
    fp = plan.get("footprint") or {}
    W, H = fp.get("width_ft"), fp.get("depth_ft")
    if not W or not H:
        return
    try:
        floor = _mod("structure", f"{ROOT}/build/structure.py").load_construction()["floor"]
    except Exception:
        return
    rooms_by_level = {}
    for i, lv in enumerate(plan.get("levels") or []):
        idx = lv.get("index", i)
        rs = [r for r in (lv.get("rooms") or []) if r.get("geometry")]
        if rs:
            rooms_by_level[idx] = rs
    _els = _elements().elements(plan)
    # PER LEVEL, and the first version of this line was not: it handed every level every
    # element, so a house with a ground-floor dependency was published with a clear span across
    # that dependency ON THE UPPER STOREY, where it has no rooms at all. `spans_over_capacity`
    # takes this map keyed by level precisely so that cannot happen, and says so in its own
    # comment; this call site did the one thing that comment forbids.
    #
    # THE COUNT DID NOT MOVE WHEN IT WAS WRONG, WHICH IS WHY NOTHING CAUGHT IT. On the tagged
    # Tidewater the phantom level-1 span REPLACED a real one (a 30 ft run at -37..-7 for a
    # 29.9 ft run at 0..29.9), so `over_capacity`, `len(marks)` and `worst_span_ft` all read
    # exactly the same either way. Only the CONTENTS differ, and the contents are what
    # `plan_check` names, what the critique classes and what the plate prints.
    #
    # These marks are the spans `SPAN_W` CHARGED, ON EITHER ENGINE -- and that used to carry an
    # "on the search path" qualifier, because `geometry_cp._score` called `_span_charge` with NO
    # `elements=` at all: on a CP placement `over_capacity` and `charge` were computed with the
    # whole footprint as one rectangle while these marks were per element. On a one-rectangle
    # house the two coincide and every shipped plan is one, which is why nothing caught it.
    # SETTLED as WP-11.16's precondition, in its own commit, because it moves a multi-element
    # placement (`_finish_feasible` ranks its hard-valid candidates by that score) and a package
    # that does two things can only be reasoned about as one. Measured on
    # `geometry_cp._multi_element_fixture()` before the fix: `over_capacity` **0** against **1**
    # mark, a 37.5 ft run in the dependency against its own 24.0 ft capacity -- a record
    # claiming nothing exceeded capacity, which is the OQ 52 family rather than a disagreement.
    #
    # The search builds its own map for level 0 alone because the placer reads a `block` tag on
    # the ground level only. Filtering by which elements actually hold rooms reproduces that
    # exactly, and keeps doing so if the placer ever reads an upper tag.
    #
    # AND THE EMPTY CASE IS NOT `None`, WHICH THE FIRST VERSION OF THIS FIX GOT WRONG. An
    # audit measured it: with `or None`, a level on which EVERY room fails `element_of` handed
    # `spans_over_capacity` a `None`, `structure.wall_lines` then took its `elements or
    # [(0, 0, W, H)]` default -- the MAIN BLOCK -- and a dependency's own 30 ft over-capacity
    # span VANISHED from the record. Reachable at 0.51 ft of overshoot, because `elements.TOL`
    # is 0.5 and `_absorb` is documented to grow a room past its element. That is a real defect
    # reported clear, in the flattering direction, inside the package whose whole subject is a
    # false measurement -- and the code this replaced got it right by accident, because it
    # never produced an empty list at all.
    #
    # So an element set that cannot be determined falls back to EVERY element and says so. That
    # over-reports (the phantom span comes back for that level) and never under-reports, which
    # is the only safe direction: a false positive is visible on the plate and in the findings,
    # a false negative is invisible everywhere. `unresolved` is on the record so it is not
    # merely a comment.
    els = None
    if len(_els) > 1:
        els, _unresolved = {}, []
        _all_bounds = [_elements().bounds_of(e) for e in _els]
        for idx, rs in rooms_by_level.items():
            here = [_elements().bounds_of(e)
                    for e in _elements().elements_on_level(plan, rs, _els)]
            # ANY UNRESOLVED ROOM, NOT MERELY ALL OF THEM. The first version of this fallback
            # tested `if not here`, which is the case where EVERY room on the level fails
            # `element_of` -- and an audit found the realistic case is that SOME do. One stray
            # room is enough to take the last room out of an element, and the element then
            # vanishes from the level with a full list still returned, so the empty test never
            # fires: measured on this package's own fixture, nudging two wing rooms 1.0 ft west
            # lost BOTH of the wing's over-capacity spans and set no flag. A membership that is
            # partly unknown is not a membership that is known.
            _stray = [r for r in rs
                      if r.get("geometry") and _elements().element_of(plan, r, _els) is None]
            if _stray or not here:
                _unresolved.append(idx)
                # ONE ENVELOPE OVER EVERY ELEMENT, not the list of them. The per-element loop in
                # `spans_over_capacity` selects each element's rooms by the SAME containment test
                # that just failed, so handing it the element list would give every element an
                # empty room set and publish NO span at all -- the silent drop this fallback
                # exists to prevent, arriving through the fallback itself. A single rectangle
                # spanning them all keeps every room in scope and over-reports (a span may be
                # measured across the gap), which is the direction stated above.
                _xs = [b[0] for b in _all_bounds] + [b[0] + b[2] for b in _all_bounds]
                _ys = [b[1] for b in _all_bounds] + [b[1] + b[3] for b in _all_bounds]
                here = [(min(_xs), min(_ys), max(_xs) - min(_xs), max(_ys) - min(_ys))]
            els[idx] = here
        if _unresolved:
            row["element_membership_unresolved"] = {
                "levels": sorted(_unresolved),
                "note": ("A placed room on these levels could not be resolved to a massing "
                         "element, so which elements stand on them is UNJUDGED. Every element "
                         "is charged rather than a subset, because a span reported that does "
                         "not exist is visible and a span not reported is not.")}
    marks = spans_over_capacity(rooms_by_level, W, H, fp.get("bay_module_ft") or 10.0,
                                plan.get("style"), floor, elements=els)
    row["marks"] = marks
    row["worst_span_ft"] = max((m["span_ft"] for m in marks), default=0.0)
    # THE FIGURE IS A FLOOR AND NOT A CEILING, AND THE RECORD SAYS SO. `structure.span_check`
    # credits a bearing wall across the whole plate however short it actually runs -- it reads
    # each wall's `position_ft` and never the `lo_ft`/`hi_ft` extent `wall_lines` computes
    # beside it. That is OQ 98's measurement half, unruled, and it under-reports in the
    # direction that looks safe. Publishing this count without saying so would be the OQ 52
    # family in a new place.
    row["understated"] = ("A bearing line is credited across the whole plate however short the "
                          "wall actually runs (OQ 98), so this count is a floor and not a "
                          "ceiling.")


def _disclose_at_grade(plan):
    """What the at-grade appendages add to the ground the building covers (WP-11.10).

    NOT in `_disclose`, and the reason is an ordering fact worth stating rather than
    discovering: `_disclose` runs inside each record writer, BEFORE `openings.place()`, and
    `plan["appendages"]` does not exist until that pass has run. So this is a second
    disclosure call, made once in `solve()` immediately after the openings, and it writes
    into the row `_disclose` already built.

    WP-11.9 ruled the lot cap is on the BUILT EXTENT, elements only. An at-grade appendage is
    NOT an element -- it has no walls, no storey and no roof -- so it does not enter that
    figure and `fits_lot` is unchanged by it. It does cover ground, and a terrace fourteen
    feet past the east wall while `fits_lot` reads green is the OQ 52 family wearing the
    safe-looking sign, so the number is published BESIDE the cap rather than folded into it
    or left out. Which of the two a lot line should be held against is a question for
    whoever writes a site plan; this states both.
    """
    row = ((plan.get("geometry_report") or {}).get("lot_extent"))
    _all_aps = ((plan.get("appendages") or {}).get("placed") or [])
    if not isinstance(row, dict):
        return
    # WP-19.1. AN ENTRY PORCH IS ROOFED GROUND AND IS NOT AT GRADE, so it is counted apart.
    # WP-11.9 put a hyphen in the built extent because "the hyphen is roofed ground"; whether a
    # porch on a flank is built extent by the same sentence is NOT ruled, so the lot cap is
    # measured without it and the width it covers is published beside the cap:
    # oq/a-porch-on-a-flank-is-roofed-ground-the-lot-cap-does-not-count.
    _porches = [a for a in _all_aps if a.get("kind") == "porch"]
    row.pop("porches", None)
    if _porches:
        _els = _elements().elements(plan)
        _iv = [(e["x"], e["x"] + e["W"]) for e in _els] + \
              [(a["rect"]["x_ft"], a["rect"]["x_ft"] + a["rect"]["width_ft"]) for a in _porches]
        row["porches"] = {
            "count": len(_porches),
            "covered_width_ft": round(_elements().union_measure(_iv), 2),
            "in_the_built_extent": False,
            "note": ("An entry porch is roofed ground outside the block. `built_extent_width_ft` "
                     "and `fits_lot` are measured WITHOUT it; whether a porch on a flank is "
                     "built extent is not ruled.")}
    aps = [a for a in _all_aps if a.get("at_grade")]
    if not aps:
        row.pop("at_grade", None)
        return
    els = _elements().elements(plan)
    ivals = [(e["x"], e["x"] + e["W"]) for e in els] + \
            [(a["rect"]["x_ft"], a["rect"]["x_ft"] + a["rect"]["width_ft"]) for a in aps]
    covered = _elements().union_measure(ivals)
    row["at_grade"] = {
        "appendages": len(aps),
        "covered_width_ft": round(covered, 2),
        "in_the_built_extent": False,
        "note": ("An at-grade appendage covers ground and is not built extent: it has no "
                 "walls, no storey and no roof plane, so `built_extent_width_ft` and "
                 "`fits_lot` above are measured WITHOUT it and this figure is measured with "
                 "it. Two questions, two numbers; say which one a lot line is being held "
                 "against.")}


_SOLVE_CACHE = {}
# A plan larger than this is solved and returned but never cached — see solve(). 1 MB is ~40x
# the largest record in plans/ and small enough that 64 of them cannot matter.
MAX_CACHEABLE_BYTES = 1024 * 1024

# TWO BUDGETS, RULED 5 SEP 2026 (WP-11.8), because one number was serving two jobs.
#
# WP-11.7 made the room proportion band a hard CP pin, which makes the model harder: measured,
# `plans/spec-builder-colonial.json` proves OPTIMAL in 29.6 s where it used to prove inside 25,
# so a shipped reference plan lost its proof by five seconds and fell back to the search.
# `PLAN-OF-ACTION.md` offered "raise the budget on the reference plans or state the fallback";
# WP-11.7 stated the fallback and put the choice to Lucas, who ruled: SPLIT IT.
#
# The split is the honest one because the two callers are not alike. `check_all.py`,
# `corpus.drawing()`, the CLI and the reference plans have no latency budget worth the name and
# a proof is worth waiting for. `/api/plan/evaluate` is the route the infrastructure audit
# measured as the whole server's bound, with a person waiting on a 400 ms debounce; there, a
# longer worst case is a worse instrument. So the DEFAULT is the batch budget and the two
# interactive call sites pass the other one by name.
#
# Raising the batch number is cheap and raising the interactive one is not. Anyone tempted to
# collapse them again should read `docs/reports/infrastructure-audit.md` first.
BUDGET_BATCH_S = 40.0
# THE PROVER'S SIZE PIN, STATED ONCE (the audit of 30 Oct 2026). `geometry_cp._build` holds every
# room to at least this fraction of its declared area as a hard requirement the ladder never
# releases (sizes are a never-downgrade fact, ruling 6). `drawability` refuses a drawing only past
# it: the drawn layer's `drawn-vs-declared` finding fires at a tenth, so a room the prover placed
# 10-12% under its declared area inside its own pin was read NOT DRAWABLE -- an instrument fact
# convicting a house the model had held, which is the MISMATCH class this phase forbids.
SIZE_PIN_FLOOR = 0.88
BUDGET_INTERACTIVE_S = 25.0
# A COMPOSE JOB'S PER-SOLVE BUDGET (Phase 17, WP-17.6), passed by `compose` explicitly and never by
# changing a default, because `revise.py`'s and `critique.py`'s 25 s defaults serve the synchronous
# `/api/plan/critique` route and the chip revise jobs, which are R11's interactive budget. A job is
# not a person waiting (WP-13.9's own sentence below). Measured on the composed foursquare (4 cores,
# shared with a running build): the prover's portfolio decides the grown box in 11-29 s, and at a
# 40 s budget its slices were too short to; 60 s gives the portfolio 45.
BUDGET_COMPOSE_S = 60.0

# AND A THIRD, FOR THE ROUNDS THE BENCH RUNS BEFORE IT DRAWS (WP-13.9, ruled 19 Sep 2026).
# Lucas read a sheet carrying sixty drawn findings beside a revision panel reporting nothing
# applied, and ruled that the explicit solve runs one or two corrective rounds before the plan
# is surfaced. That loop's own clock is not this module's `time_limit_s` -- each round inside
# it still solves at `BUDGET_INTERACTIVE_S` -- it is the ceiling on the WHOLE loop, which the
# two chip routes get from `core.REVISE_DEFAULT_BUDGET_S` (120 s) and which a person waiting on
# a re-solve cannot be given.
#
# READ WHAT THIS NUMBER IS BEFORE CHANGING IT: `revise()` tests its budget at the TOP of each
# round, so it is a ceiling on STARTING another round and the true worst case is this plus one
# round. The first draft of this package set it to 50.0 on the reasoning that 50 is "two
# interactive proofs plus their checks", and measured on `tidewater-georgian-careful` at
# `engine="auto"` the loop then ran for 69.6 s: round one ended at about 35 s, 35 is less than
# 50, so round two started and ran to 70. A ceiling that is not a ceiling is worse than none,
# because it reads as one.
#
# 30 s is DERIVED from that measurement rather than chosen: one round on a CP placement costs
# about 35 s (a 25 s re-solve plus its check), so a second round starts only where the first
# was cheaper than this -- which is exactly the search, where two rounds cost 2.9 s in total
# because the hill-climb places in milliseconds and the loop's first critique reuses the
# placement evaluate already solved. So the inline loop runs BOTH rounds where they are nearly
# free and ONE where each costs a proof, and says `stop_reason: budget` when it stops. That is
# the ruling's "at least one or two" landing on either engine rather than a number that means
# two on one of them and a minute of somebody's time on the other.
#
# `revise_budget_s` on the route overrides it, bounded by `core.REVISE_MAX_BUDGET_S`; the two
# chip routes keep their own far larger budgets, because a job is not a person waiting.
BUDGET_REVISE_INLINE_S = 30.0

# THE ALLOCATION INSIDE A BUDGET (WP-13.3), because one number was serving three phases and the
# last of them never ran. Measured on `plans/tidewater-georgian-careful.json` at the shipped
# 40 s before this package (`a9f7f77`, two runs): the hard-only phase A took the scout and the
# whole remaining budget it is allowed to spend on an UNKNOWN (about 20 s), the reinstatement
# pass then ran 21 and 25 restore attempts at up to 2 s each until 2.5 s remained, and the
# compositional polish got the 1.5 s floor and came back `B:UNKNOWN` -- so the sheet the bench
# draws was a placement to which not one soft term applied, under a status reading
# `OPTIMAL (hard-only)`, and at the bench's 25 s phase B never started at all
# (`docs/reports/wp-13.1-the-gate.md`). "Best of N" then ranked the objective-free phase A
# placement against any polish by `GEO._score`, the search's own post-hoc demerit total.
#
# The shares below are of `time_limit_s`, read by `geometry_cp.solve_cp` and nowhere else:
# the feasibility rounds (phase A, the ladder and the bay growth) may spend at most the first;
# the reinstatement pass at most the second, and never into the polish's; the polish is
# GUARANTEED the third and takes whatever the first two left besides. They sum to one. A phase A
# still UNKNOWN at its share is UNSOLVED -- `auto` falls back to the search and says so --
# rather than eating the composition's time, because a placement whose objective never ran is
# the thing the gate's title-block row exists to refuse.
#
# THE SHARES WERE CHOSEN BY MEASUREMENT, not by round numbers: see `geometry_cp.solve_cp`'s
# own comment for the sweep, and the WP-13.3 report for the ladder over 40 / 60 / 75 / 90 s.
BUDGET_SHARE_FEASIBILITY = 0.45
BUDGET_SHARE_REINSTATE = 0.15
BUDGET_SHARE_POLISH = 0.40


def solve(plan, parti=None, candidates=250, seed=7, engine="auto",
          time_limit_s=BUDGET_BATCH_S):
    # The default is the BATCH budget above, not 15 and no longer 25: both reference plans
    # need ~20-40 s of CP — a budget that can never finish them makes "auto" a tax that always
    # ships the heuristic anyway (found in the WP-2.3 audit; re-measured at 29.6 s and raised
    # in WP-11.8, which is why this sentence no longer names a number of its own).
    """The placement entry point every consumer calls (WP-2.3 dispatcher).

    engine="auto" (default): the CP-SAT engine (build/geometry_cp.py) when
    OR-Tools is available — hard constraints on the record's own declared
    facts, a named conflict set on infeasibility — falling back to the
    heuristic search when the library is absent or the solver runs out of
    time, with the reason named in geometry_report.solver either way.
    engine="cp" | "heuristic" force one engine.

    On a proven-infeasible plan (per the 25 Aug ruling): geometry_report
    carries the named conflict set AND the heuristic's least-bad placement,
    clearly labelled — the partner hears the refusal and still sees a drawing.

    Results are memoized per process (deep-copied out) because the
    structure→roof→elevation chain and the test suite solve the same record
    many times over, and a CP solve is not free the way the slicer was.
    Read the RETURNED record — on a cache hit the argument is left untouched,
    so the old solve-then-read-the-argument idiom is unreliable now.

    time_limit_s is a target, not a hard wall: the CP phases carry small
    minimum budgets so a retry is never starved, and a 15 s limit can take
    ~20 s of wall clock on a hard record before falling back.
    """
    if engine not in ("auto", "cp", "heuristic"):
        return {"error": f"unknown engine {engine!r} — one of auto, cp, heuristic",
                "unsolved": True}
    # the parti's CONTENT keys the cache, not its id: an id-less parti stub
    # (tests build them) or two partis sharing an id must never collide
    plan_s = json.dumps(plan, sort_keys=True, default=str)
    parti_s = json.dumps(parti, sort_keys=True, default=str) if parti else None
    # HASHED, not stored. The key used to be the serialised plan itself, and 64 of those were
    # retained — so a caller posting a large record 64 times pinned 64 copies of it in the key
    # alone, on top of 64 deep-copied results. A plan record arrives over HTTP; its size is
    # the caller's choice. sha256 makes the key constant-size whatever the record weighs.
    # THE WORKER COUNT IS AN INPUT TO A CP ANSWER (the audit of Phase 17, 30 Oct 2026, finding 36).
    # Since WP-17.5 the prover's formulation turns on `portfolio_workers()` -- one worker runs the
    # assumption ladder, several the hard portfolio first -- so a key without it served a one-worker
    # answer to a four-worker request: reproduced, the two-storey fixture solved with one worker and
    # then with four, no clear, came back identical with no portfolio line. The tests concede it by
    # clearing the cache by hand around a forced one-worker solve.
    workers = None
    if engine in ("auto", "cp"):
        try:
            workers = _mod("geometry_cp", f"{ROOT}/build/geometry_cp.py").portfolio_workers()
        except Exception:                              # no prover to ask: nothing to key on
            workers = None
    key = (hashlib.sha256(plan_s.encode()).hexdigest(),
           hashlib.sha256(parti_s.encode()).hexdigest() if parti_s else None,
           candidates, seed, engine, time_limit_s, workers)
    hit = _SOLVE_CACHE.get(key)
    if hit is not None:
        return copy.deepcopy(hit)
    leg = {}
    out = _solve_uncached(plan, parti, candidates, seed, engine, time_limit_s, leg=leg)
    # WP-6.2 — openings are placed HERE, in the one dispatcher both engines come through,
    # so a CP placement and a heuristic placement carry the same kind of record and every
    # consumer (the renderers, the exporters, the drawn-house layer of plan_check) reads
    # positions rather than inventing them. Before this, a door had no wall and each
    # consumer guessed its own.
    if "error" not in out and not out.get("unsolved"):
        try:
            OP = _mod("openings", f"{ROOT}/build/openings.py")
            OP.place(out, C)
            _disclose_at_grade(out)
        except Exception as exc:                       # never lose a good placement to it
            out.setdefault("geometry_report", {})["openings_error"] = (
                f"could not place openings: {exc.__class__.__name__}: {exc}")
        # WHICH DECLARED RECORD THIS IS A PLACEMENT OF (Phase 17, WP-17.3). Every surface that
        # is handed a placed record decides by this whether the placement is still the house's:
        # a record edited since it was placed declares a different house, and its old rectangles
        # are a drawing of the house before the edit.
        (out.setdefault("geometry_report", {}).setdefault("solver", {}))["input_digest"] = declared_digest(plan)
    # And a large INPUT is not remembered at all. Stated precisely because the first version of
    # this comment said "the VALUE is bounded too" and the guard below reads len(plan_s) — the
    # input, not the cached result. The result is a solved plan, strictly larger than the record
    # that produced it (~1.5x measured), so 64 entries just under the limit still retain
    # something over 100 MB. That is far better than the unbounded original and it is not the
    # bound the old sentence claimed. Every plan in plans/ is under 30 KB, so no real record is
    # affected either way.
    #
    # THE OPENINGS PASS RUNS BEFORE THE GUARD, NOT INSIDE IT (merge of main, 27 Aug 2026). The
    # two changes are orthogonal and both are wanted: openings must be placed on every result
    # this dispatcher returns, cached or not, or an over-large plan would come back with doors
    # that have no wall. Only the CACHE WRITE is size-guarded.
    if len(plan_s) <= MAX_CACHEABLE_BYTES and _cacheable(leg):
        if len(_SOLVE_CACHE) > 64:
            _SOLVE_CACHE.clear()
        _SOLVE_CACHE[key] = copy.deepcopy(out)
    return out


def _cacheable(leg):
    """May this solve's answer be served to the next identical request? NOT where the CP leg did not
    decide (UNKNOWN in budget is a fact about this machine's load at that moment, and the fallback or
    the error built on it would outlive the load), and NOT where it ran on fewer workers than the box
    offered (the portfolio lock was held by another solve -- a compose job -- so the formulation was
    the one-worker ladder, and the answer would outlive the contention). The audit of Phase 17
    (finding 36): a placement decided under contention was cached and served to every later identical
    request even when the portfolio was free. No key computed BEFORE the solve can see the lock,
    which is why this reads the solve's own record of what it ran on (`geometry_cp._run`).

    "Decided" is `_cp_undecided`'s, and since the second audit of Phase 17 it is not merely "not
    unsolved": a FEASIBLE answer reached through an UNKNOWN feasibility attempt, or one whose
    reinstatement pass never reached a released pin, is the clock's and is not cached either."""
    cp = leg.get("cp")
    if cp is None:
        return True                   # the heuristic, or no CP leg ran
    if not cp.get("decided"):
        return False
    w, avail = cp.get("workers"), cp.get("workers_available")
    return not (isinstance(w, int) and isinstance(avail, int) and w < avail)


# The feasibility attempts whose UNKNOWN is the clock's: phase A (`A:`) and the hard portfolio
# (`H:`), as `geometry_cp._solve_cp` tags them. A restore (`R:`) or a polish (`B:`) that comes back
# UNKNOWN is not read here -- see `_cp_undecided`.
_FEASIBILITY_UNKNOWN = ("A:UNKNOWN", "H:UNKNOWN")


def _cp_undecided(res):
    """Why the CP leg's answer rests on the clock rather than on a decision, as a list of short
    reasons -- empty where it decided. Read off STRUCTURE the prover writes, never its prose:

    * the leg did not solve (`unsolved`, or an error);
    * a feasibility attempt in `attempts` -- phase A or the portfolio -- came back UNKNOWN. The
      ladder then releases the type's facts at once on an undecided scout (`round N: UNDECIDED at
      the 2 s scout ...`), so the placement that follows was reached by spending the budget, and on
      a quieter box the same request decides differently;
    * the reinstatement pass never reached some released pins (`solver.reinstatement.never_reached`,
      the counts `geometry_cp.reinstate_counts` writes beside its line): those pins are carried on
      no proof, released because the window closed.

    THE SECOND AUDIT OF PHASE 17 (30 Oct 2026) reproduced the defect this closes: the shipped
    Tidewater record on `auto` at a 3 s budget, attempts `5b r5 A:UNKNOWN` and a reinstatement line
    reading "64 never reached", was cached as decided and served in 0.0 s to the next request --
    every fact refused, on an answer the load wrote.

    NOT READ, AND SAID SO: a restore that came back UNKNOWN (`R:`) leaves its pin carried on the
    clock too, and a polish that did not finish (`B:`) leaves the objective unrun. Both are as
    load-dependent as the two read here; whether an answer resting on them may be cached is not
    ruled, and reading them would stop the cache on most composed candidates."""
    if res.get("unsolved") or "error" in res:
        return ["the CP leg returned no placement (" + str(res.get("status") or "error") + ")"]
    rs = res.get("solver") or res.get("infeasible") or res
    why = []
    unk = [str(a[0]) + " " + str(a[1]) for a in (rs.get("attempts") or [])
           if len(a) >= 2 and a[1] in _FEASIBILITY_UNKNOWN]
    if unk:
        why.append("a feasibility attempt came back UNKNOWN: " + "; ".join(unk))
    never = int((rs.get("reinstatement") or {}).get("never_reached") or 0)
    if never:
        why.append(f"the reinstatement pass never reached {never} released pin(s)")
    return why


def declared_digest(plan):
    """The fingerprint of a record's DECLARED half: everything a placement did not write
    (`openings.strip_placement`'s keys) and not the revision loop's account of itself. A placed
    record carries the digest of the declared record it was placed from
    (`geometry_report.solver.input_digest`), so `declared_digest(placed) == input_digest` says the
    placement is of THIS record and not of one before an edit (WP-17.3, one house, one placement)."""
    OP = _mod("openings", f"{ROOT}/build/openings.py")
    d = OP.strip_placement(copy.deepcopy(plan))
    d.pop("revision_report", None)
    return hashlib.sha256(json.dumps(_canonical_numbers(d), sort_keys=True, default=str)
                          .encode()).hexdigest()[:16]


def _canonical_numbers(o):
    """An integral float hashed as the integer it is (the audit of Phase 17, 30 Oct 2026). The
    composer writes `9.0` throughout a declared record; the bench holds the record as a JavaScript
    object, which has one number type, and posts it back with `JSON.stringify`, so every `9.0`
    arrives as `9`. `json.dumps` tells the two apart, so the digest of the posted record never
    equalled the one the composer stamped, and the bench re-solved every composed candidate at
    the interactive budget -- WP-17.3's one house, one placement, never firing on the path it was
    for. A non-integral float survives the round trip exactly (both sides write the shortest
    repr), so only the integral case is made canonical."""
    if isinstance(o, dict):
        return {k: _canonical_numbers(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_canonical_numbers(v) for v in o]
    if isinstance(o, float) and o.is_integer():
        return int(o)
    return o


def carries_its_own_placement(plan):
    """True where `plan` carries a placement AND that placement is of this declared record -- the
    digest it was stamped with equals the digest of what it declares now. A record with rectangles
    and no digest, or a digest that no longer matches, is a record whose placement may be of
    another house; it is re-solved, never drawn as it stands."""
    if not any(r.get("geometry") for lv in plan.get("levels") or [] for r in lv.get("rooms") or []):
        return False
    got = (((plan.get("geometry_report") or {}).get("solver") or {}).get("input_digest"))
    return bool(got) and got == declared_digest(plan)


def _solve_uncached(plan, parti, candidates, seed, engine, time_limit_s, leg=None):
    if engine == "heuristic":
        out = solve_heuristic(plan, parti, candidates, seed)
        if "error" not in out:
            out["geometry_report"]["solver"] = {"engine": "heuristic", "reason": "requested"}
        return out

    # CP-SAT PLACES PER ELEMENT NOW (WP-11.6 item 4), AND THIS IS WHERE ITS REFUSAL STOOD.
    # Until 5 Sep 2026 a plan with a dependency was refused here and `auto` fell back to the
    # hill-climb, because `geometry_cp._build` gave every room the bounds `NewIntVar(0, Wi)` and
    # `x + w <= Wi` -- one rectangle, one non-negative coordinate space. Handed a dependency it
    # did not fail: it placed the wing's rooms INSIDE the main block while `footprint.blocks`
    # went on describing an element at x = 84-114, so the record and the drawing disagreed about
    # where the house is. The refusal was the honest answer and it cost the engine that PROVES
    # on exactly the plans that most need proving.
    #
    # `geometry_cp._boxes` gives each room its own element box, read from `blocks_for` -- this
    # module's own function, so the two engines cannot come to disagree about where an element
    # is. WITH ONE ELEMENT every room maps to (0, 0, Wi, Hi), which is what the model spelled
    # inline, so the sixteen one-rectangle records take the same path unchanged.
    #
    # The hyphen's abutment needed no new constraint and that is the finding: the door rule was
    # ALREADY a hard abutment (`a.x + a.w == b.x`), vacuous while every room shared one
    # rectangle and real the moment the elements are. What it needed was the other half -- a
    # door between elements that do NOT touch is not the model's fact, stated, because a
    # detached dependency is detached and proving a buildable house impossible is the one thing
    # a hard constraint here must never do.
    try:
        # probe the exact import the engine needs — a broken or partial
        # install where `import ortools` succeeds but the sat module is
        # missing must take the honest fallback, not crash mid-solve
        from ortools.sat.python import cp_model  # noqa: F401 — probe only
        cp_available = True
    except ImportError:
        cp_available = False
    if not cp_available:
        if engine == "cp":
            return {"error": "could not solve with CP-SAT: the ortools package is not installed "
                             "(pip install ortools).", "unsolved": True}
        out = solve_heuristic(plan, parti, candidates, seed)
        if "error" not in out:
            out["geometry_report"]["solver"] = {
                "engine": "heuristic",
                "reason": "ortools is not installed — the CP-SAT engine (WP-2.3) is the real "
                          "solver; this placement is the 250-candidate hill-climb and its "
                          "compositional terms are preferences, not proven constraints"}
        return out

    GC = _mod("geometry_cp", f"{ROOT}/build/geometry_cp.py")
    res = GC.solve_cp(plan, parti, seed=seed, time_limit_s=time_limit_s, candidates=candidates)
    # WHAT THE CP LEG RAN ON AND WHETHER IT DECIDED (the audit of Phase 17, findings 13 and 36):
    # handed back to `solve()` for its cache, and written onto a record the prover did not place
    # (the least-bad drawing, the budget fallback) as `cp_run`, so a reader of the fallback can
    # tell an UNKNOWN on one worker from one on four.
    _rs = res.get("solver") or res.get("infeasible") or res
    cp_run = {"workers": _rs.get("workers"), "workers_available": _rs.get("workers_available"),
              "mode": _rs.get("mode"), "status": _rs.get("status") or res.get("status"),
              # what the prover's hard steps said of every type fact held together (26 Nov 2026):
              # a fallback drawn after a PROOF that the facts cannot all hold says so here
              "all_facts": _rs.get("all_facts")}
    if leg is not None:
        undecided = _cp_undecided(res)
        leg["cp"] = dict(cp_run, decided=not undecided, undecided=undecided)
    if "error" in res:
        return res
    if res.get("infeasible"):
        # the ruling: named conflict set + the least-bad drawing, clearly labelled
        out = solve_heuristic(plan, parti, candidates, seed)
        if "error" in out:
            out["infeasible"] = res["infeasible"]
            return out
        out["geometry_report"]["solver"] = {
            "engine": "heuristic (least-bad, labelled)",
            "reason": "CP-SAT proved the declared facts cannot all hold; this drawing is the "
                      "heuristic's least-bad relaxation and the conflicts below say what it relaxes",
            "cp_run": cp_run}
        _refuse(out, res["infeasible"])   # the conflict set, and the refusal drawn from it
        return out
    if res.get("unsolved"):
        if engine == "cp":
            # forced-cp means PROVE or refuse — quietly shipping the heuristic
            # placement would let the "prove" button return an unproven drawing
            return {"error": f"could not solve with CP-SAT in {time_limit_s:.0f}s "
                             f"({res.get('status', '?')}) — no placement was proven; "
                             f"engine=\"auto\" falls back to the heuristic and says so",
                    "unsolved": True, "status": res.get("status")}
        out = solve_heuristic(plan, parti, candidates, seed)
        if "error" not in out:
            # WHY it fell back, as a machine-readable word beside the sentence. UNKNOWN means
            # the solver ran and could not decide inside the budget — a loaded machine, and a
            # genuinely unjudged state. Anything else (MODEL_INVALID, or a status this code
            # does not recognise) means the model or the engine is broken, which is a failure
            # and must never be mistaken for the first case. They used to share one sentence,
            # so a test discriminating on the words could not tell them apart: tests/test_solver.py
            # skipped on a structurally invalid model and check_all stayed green. Found by an
            # adversarial audit of the OQ 66 work.
            status = res.get("status", "?")
            out["geometry_report"]["solver"] = {
                "engine": "heuristic",
                "fallback": "budget" if status == "UNKNOWN" else "engine",
                "status": status,
                "reason": f"CP-SAT returned no solution in {time_limit_s:.0f}s "
                          f"({status}); fell back to the hill-climb",
                "cp_run": cp_run}
        return out
    out = _finish(plan, res["best"], res["fpd"], res["levels"], solver=res["solver"])
    if engine == "auto":
        drawn = _the_search_where_it_holds_the_facts(out, plan, parti, candidates, seed)
        if drawn is not None:
            return drawn
    _offer_the_alternative(out, plan, parti, candidates, seed)
    return out


def _the_search_where_it_holds_the_facts(out, plan, parti, candidates, seed):
    """RULINGS 1 AND 6 OF 29 OCT 2026: a placement that holds the type's facts outranks one that
    releases them, WHICHEVER ENGINE -- re-ruling 4 Sep's "the proof outranks the search on
    feasibility" -- and two placements are compared on the NEVER-DOWNGRADE facts first (rooms drawn
    to their declared size, rooms inside their own band, doors placed), then on the type's facts.

    So where the PROOF is refused a drawing, the search's placement is drawn instead -- but only if
    it HOLDS every fact the proof judged (measured `held` on the search, never merely not
    downgraded) AND is no worse than the proof on each never-downgrade count. A search that holds
    the stacks by drawing a room past its band, or by leaving a door unplaced, is never drawn: that
    is ruling 6's whole point, and the search draws rooms out of band on every two-storey house it
    has been measured on (WP-11.8). The three counts of both travel together, so the plate can say
    which it drew and why. Returns the record to draw, or None to keep the proof.

    `solver.proof` KEEPS THE PROOF'S STATUS, ITS REFUSAL AND ITS DOWNGRADED WALL PINS, AND NOT ITS
    RECTANGLES. This docstring said "the proof's placement is kept as `solver.proof`" until the audit
    of Phase 17 (30 Oct 2026) read the dict and found three keys and no geometry: a reader looking
    for the proof's drawing finds the account of why it was refused, never the drawing.

    TWO THINGS THE AUDIT OF PHASE 17 FOUND THIS FUNCTION DOING (30 Oct 2026, findings 8 and 40):

    * IT COMPARED DOORS BEFORE ANY DOOR WAS PLACED. `drawability.doors_unplaced` reads the
      `unplaced` marks `openings.place` writes, and `solve()` places openings AFTER this function
      returns, so both records read 0 here and the door half of ruling 6 could not fail on any real
      path -- measured on the shipped Tidewater record: the search read 0 unplaced pairs at this
      point and 11 once its openings were placed, the proof 0 and 1. The two counts are taken off
      PLACED COPIES now (`openings.place`, the one spelling, on a deep copy of each), and the record
      returned is still the unplaced one, which `solve()` places as it places every result. Where
      the openings cannot be placed on either copy the doors were not compared, and an uncompared
      count is not a no-worse count: the proof stays.
    * IT TOOK "NO FACT DOWNGRADED" FOR "EVERY FACT HELD". `typefacts.refusal` names downgraded
      facts only -- unjudged does not refuse a drawing, rightly -- so a search with the stacks
      UNJUDGED replaced a proof that measured them broken, under a sentence saying the search
      "holds every type fact". Ruling 1 says HOLDS. Every fact the proof judged (held, or downgraded
      and therefore named in its refusal) must be measured `held` on the search; a fact neither
      engine could judge (a one-storey house's bearing, a house stating no fire) is unjudged on
      both, does not block, and is NAMED unjudged in the reason -- never called held.

    Costs a heuristic solve (~0.3 s measured on the shipped plans) and an openings pass on two
    copies, and ONLY on a refused proof."""
    if engine_of(out) != "cp-sat":
        return None
    rep_proof = out.get("geometry_report") or {}
    proof_ref = rep_proof.get("refused")
    if not proof_ref:
        return None
    alt = solve_heuristic(copy.deepcopy(plan), parti, candidates, seed)
    if "error" in alt or (alt.get("geometry_report") or {}).get("refused"):
        return None
    named = sorted(proof_ref.get("facts") or [])
    st_alt = ((alt.get("geometry_report") or {}).get("type_facts") or {}).get("status") or {}
    st_proof = (rep_proof.get("type_facts") or {}).get("status") or {}
    must_hold = sorted(set(named) | {f for f, v in st_proof.items() if v in ("held", "downgraded")})
    if not named or any(st_alt.get(f) != "held" for f in must_hold):
        return None                          # held is measured, never inferred from no refusal
    unjudged = sorted(f for f, v in st_alt.items() if v == "unjudged")
    OP = _mod("openings", f"{ROOT}/build/openings.py")
    placed_alt, placed_proof = copy.deepcopy(alt), copy.deepcopy(out)
    try:
        OP.place(placed_alt, C)
        OP.place(placed_proof, C)
    except Exception as exc:                 # doors not compared: the proof stays, unjudged --
        # AND SAYS SO (the second audit of Phase 17, 30 Oct 2026). A search that held every fact
        # and could not be compared vanished here in silence, so the record of a refused proof
        # could not tell "no search held the facts" from "one did and was never compared".
        rep_proof.setdefault("solver", {})["search_not_compared"] = (
            "the search's placement held " + ", ".join(must_hold) + " but its doors could not be "
            "compared with the proof's, so the proof stays: openings.place raised "
            f"{exc.__class__.__name__}: {str(exc)[:160]}")
        return None
    DR = _mod("drawability", f"{ROOT}/build/drawability.py")
    ok, n_alt, n_proof = DR.no_worse(placed_alt, placed_proof)
    if not ok:
        return None
    sv_proof = rep_proof.get("solver") or {}
    alt["geometry_report"]["solver"] = {
        "engine": "heuristic",
        "reason": ("the proof was refused a drawing (" + ", ".join(named) + " not held); the search's "
                   "placement holds " + ", ".join(must_hold) + ", each measured held"
                   + (" (" + ", ".join(unjudged) + " could not be judged on either placement, and "
                      "is not called held)" if unjudged else "")
                   + ", and is no worse on rooms drawn to size, rooms in their band and doors placed "
                     "(counted with both placements' openings placed), so it is the one drawn "
                     "(rulings 1 and 6 of 29 Oct 2026)"),
        "chosen_over_the_proof": True,
        "facts": {"held": must_hold, "unjudged": unjudged},
        "never_downgrade": {"drawn": n_alt, "proof": n_proof},
        "proof": {"status": sv_proof.get("status"), "refused": proof_ref,
                  "downgraded_wall_pins": sv_proof.get("downgraded_wall_pins") or [],
                  "workers": sv_proof.get("workers"),
                  "workers_available": sv_proof.get("workers_available"),
                  "mode": sv_proof.get("mode")}}
    return alt


def engine_of(out):
    return (((out or {}).get("geometry_report") or {}).get("solver") or {}).get("engine")


def _offer_the_alternative(out, plan, parti, candidates, seed):
    """Where the CP objective did not run, record the SEARCH's placement beside the proof.

    WP-11.8, executing `oq/a-proof-of-feasibility-is-not-a-proof-of-composition` (ruled 4 Sep
    2026): *"a CP-SAT placement outranks a hill-climb placement on FEASIBILITY and on nothing
    else. Where the compositional objective did not run, the bench draws both and labels both,
    and the plate says which it drew and why."*

    Phase A proves the hard set; phase B carries every compositional term the corpus has. When B
    times out, `objective` is null and the drawn house is whatever CP-SAT reached first — no term
    for the front, the axis, the mirror pair or the stack was evaluated on it. The hill-climb runs
    all of them on every candidate it looks at, so its placement is the composed one, and a reader
    is entitled to see it.

    **IT RECORDS TWO NUMBERS AND THE SECOND ONE IS WHY.** The ruling says to offer the search
    "with its demerit score", and the demerit score ALONE would mislead in the search's favour --
    measured, on `spec-builder-colonial`: the search scores **592.3** against the proof's
    **789.3**, 197 points better, and it buys that by violating **SIXTEEN hard facts the proof
    honours** (0 against 16, judged against the same downgrade list). `hard_fact_violations`'
    own docstring says exactly this: *"when the hill-climb 'outscores' the constrained optimum,
    this is the number that says what the cheaper score actually bought."* So both travel
    together, and the plate may not print one without the other.

    Costs a heuristic solve (~0.3 s measured) and ONLY on the branch where the objective is null;
    a proof whose objective ran has nothing to be offered against it and this returns without
    solving anything."""
    if "error" in out:
        return
    sv = (out.get("geometry_report") or {}).get("solver") or {}
    if sv.get("engine") != "cp-sat" or sv.get("objective") is not None:
        return
    alt = solve_heuristic(copy.deepcopy(plan), parti, candidates, seed)
    if "error" in alt:
        # stated, never swallowed: a reader told nothing is offered must know whether that is
        # because there is nothing to offer or because the offer could not be computed
        sv["alternative"] = {"verdict": "could-not-evaluate", "why": alt["error"]}
        return
    try:
        GC = _mod("geometry_cp", f"{ROOT}/build/geometry_cp.py")
        pins = sv.get("downgraded_wall_pins") or []
        # JUDGED AGAINST THE SAME FACTS. A heuristic record carries no downgrade list of its own,
        # and charging it for pins CP-SAT PROVED impossible would rig the comparison in the
        # proof's favour -- `hard_fact_violations` takes `extra_downgraded` for this reason and
        # the honest comparison is the whole point of the ruling.
        alt_v = GC.hard_fact_violations(alt, alt, extra_downgraded=pins)
        drawn_v = GC.hard_fact_violations(out, out)
    except Exception as e:
        sv["alternative"] = {"verdict": "could-not-evaluate",
                             "why": f"the two placements could not be compared "
                                    f"({type(e).__name__}: {e})"}
        return
    sv["alternative"] = {
        "verdict": "offered", "engine": "heuristic",
        "score": alt["geometry_report"].get("score"),
        "hard_fact_violations": alt_v,
        "drawn_score": out["geometry_report"].get("score"),
        "drawn_hard_fact_violations": drawn_v,
        "why": ("The compositional objective did not run on the drawn placement, so no term for "
                "the front, the axis or the stack was evaluated on it. The hill-climb runs all of "
                "them. Its placement is offered here with BOTH numbers: a lower demerit score is "
                "not on its own a better house, because the search trades away hard facts the "
                "proof holds and this comparison is judged against the same downgrade list "
                "(oq/a-proof-of-feasibility-is-not-a-proof-of-composition)."),
        "geometry": {"footprint": alt.get("footprint"),
                     "levels": [{"index": lv.get("index", 0),
                                 "rooms": [{"id": r["id"], "geometry": r.get("geometry")}
                                           for r in lv.get("rooms", [])]}
                                for lv in alt.get("levels", [])]}}

# ---------------------------------------------------------------- cli
def conflict_lines(out):
    """The named conflict set a refused solve carries, as the lines the CLI prints.

    `infeasible.conflicts`, WHICH IS THE SHAPE THE WRITER ACTUALLY STATES (WP-12.9). This read
    `out["conflict"]["requirements"]` and NEITHER key exists anywhere in this tree -- so the
    named-conflict printer printed nothing in exactly the case it exists for: CP-SAT proved the
    declared facts cannot all hold AND the heuristic could not place the house either, which is
    the one path reaching that branch with an `infeasible` block attached. `geometry_cp.solve_cp`
    states `{"infeasible": {"proven", "conflicts", "minimized", "downgraded_wall_pins",
    "downgraded_shape_pins", "note", "attempts"}}` and has since it was written.

    IT IS A FUNCTION SO THAT THE BRANCH CAN BE DRIVEN. Reaching it from the corpus needs a plan
    CP proves infeasible and the hill-climb also refuses, which no shipped record does; a guard
    written against `main()` would be a guard nothing runs. Computed where a test can read it,
    printed where it cannot -- which is `export_ifc.slab_boxes`' own reason.

    The NOTE is printed as well as the conflicts, because a sufficient core that was not fully
    minimized says so in that sentence and a reader given the list without it will read a
    removable requirement as a necessary one."""
    inf = out.get("infeasible") or {}
    lines = [f"    \u00b7 {r}" for r in (inf.get("conflicts") or [])]
    if inf.get("note"):
        lines.append(f"\n  {inf['note']}")
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan"); ap.add_argument("--out"); ap.add_argument("--svg")
    ap.add_argument("--parti"); ap.add_argument("--candidates", type=int, default=250)
    # `--engine`, matching solve()'s own parameter. This was `--solver heuristic|cp|both`
    # against build/solver.py until the 25 Aug merge: two sessions built WP-2.3 independently
    # and geometry_cp.py is the engine that survived, so the flag now names the dispatcher's
    # own vocabulary rather than a second solver's.
    ap.add_argument("--engine", default="auto", choices=["auto", "cp", "heuristic"],
                    help="auto (default: the CP-SAT engine when OR-Tools is present, falling "
                         "back to this file's search with the reason named in "
                         "geometry_report.solver), or force one of cp / heuristic")
    ap.add_argument("--time", type=float, default=25.0, help="CP time budget, seconds")
    a = ap.parse_args()
    plan = json.load(open(a.plan))
    parti = json.load(open(f"{ROOT}/partis/{a.parti}.json")) if a.parti else None
    out = solve(plan, parti, a.candidates, engine=a.engine, time_limit_s=a.time)
    if "error" in out:
        print(out["error"])
        for line in conflict_lines(out):
            print(line)
        return
    fp, gr = out["footprint"], out["geometry_report"]
    print(f"\n  {plan['name']}")
    print(f"  footprint {fp['width_ft']} x {fp['depth_ft']} ft, {fp['bays']} bays of {fp['bay_module_ft']} ft, {fp['area_sf']} sf gross")
    # WP-7.4 audit: the decomposition has to ADD UP. It listed ground, upper and vertical while
    # `score` also carried the span charge and the relaxation tax, so the Tidewater plan printed
    # 714.6 against parts summing to 644.7 -- 69.9 unexplained, which is the 70.0 span charge.
    # A breakdown a reader cannot reconcile with its own total is worse than no breakdown.
    _sc = (gr.get("span_capacity") or {}).get("charge") or 0.0
    _rx = 1.5 * (gr.get("relaxations") or {}).get("count", 0)
    print(f"  score {gr['score']} — LOWER IS BETTER, it counts what the placement costs "
          f"(ground {gr['ground_score']}, upper {gr['upper_score']}, "
          f"vertical {gr['vertical_score']}, spans {_sc}, relaxations {_rx:g})")
    print(f"  relaxations {gr['relaxations']['count']}, worst {gr['relaxations']['max_off_grid_ft']} ft off the bay line")
    for n in gr["vertical"][:6]: print(f"    · {n}")
    # THE REFUSAL, AND IT STOPS THE DRAWING (WP-13.4, Lucas's ruling of 15 Sep 2026). A placement
    # that breaks a hard fact of the type is refused, not drawn; the record still carries the
    # least-bad placement, because it is what the conflict set is ABOUT. So `--out` still writes
    # the record -- a reader diagnosing a refusal needs it -- and `--svg` writes nothing, because
    # a sheet is a surface a person reads. The verdict is `TF.refusal`'s and is read off the
    # record rather than re-derived here: one spelling.
    ref = gr.get("refused")
    if a.out: json.dump(out, open(a.out, "w"), indent=1, ensure_ascii=False); print(f"  wrote {a.out}")
    if ref:
        print(f"\n  PLACEMENT REFUSED ({ref['kind']}) — this house is not drawn.")
        for line in ref["lines"]:
            print(f"    · {line}")
        if a.svg:
            print(f"  {a.svg} NOT written: a refused placement is not drawn. The record above "
                  f"carries it under geometry_report, with the conflict set.")
        print()
        return
    if a.svg:
        rp = _mod("render_plan", f"{ROOT}/build/render_plan.py")
        rp.render(out, a.svg); print(f"  wrote {a.svg}")
    print()

if __name__ == "__main__":
    main()
