#!/usr/bin/env python3
"""The scene record — constructed 3D geometry between the placed plan and any camera.

WP-12.1, `docs/prd/phase-12-the-sheet-in-the-round.md` §§5-6.

WHAT THIS IS FOR, AND THE FINDING IT INHERITS. WP-5.11 asked whether SVG could carry a
drawn cornice or whether the project needed CAD or BIM underneath, and answered that the
FORMAT was never the constraint: *a format serialises what is modelled and cannot invent
what is not*. The missing thing was the layer between — constructed 2D geometry
(`build/profiles.py`). This is the same finding one dimension up. A continuous camera needs
a scene resident in the browser; what it does NOT need is a modelling kernel, because
everything a camera can show is already in the record. So the geometry is constructed here,
in Python, once, and the viewer only draws it. **JavaScript learns no more about a house
than it knows about a cyma today, which is nothing.**

THE FRAME. x east, y north, z up, feet throughout; the origin is the main block's SW corner
at GRADE, which is the plan frame `render_plan.py` fixed with z added. `z = 0` is grade and
the ground floor sits at `section.storeys[0].grade_to_floor_ft`. A viewer sets its up vector
to +z and transforms nothing: what the record says is what the camera sees.

WHAT IT MAY NOT DO (PRD §5.5, and every one of these is a rule this corpus already keeps):

- It may not invent a dimension. Every solid carries the `source.record` path of the numbers
  that made it and the WEAKEST `kind` among them.
- It may not restate a rule that exists. It imports `export_ifc.slab_boxes`,
  `structure.wall_thickness`, `hearths.breast`, `compass`, `storeys` — it does not
  re-derive any of them. A second transcription of a rule is how two records of one
  building come to disagree, which is the defect WP-12.0 had just finished removing one
  layer up.
- It may not carry a numeric literal that is a dimension. `tests/test_scene.py` reads this
  file's source and refuses one outside the named-constant allowlist below.
- **It may not draw what the record does not hold.** Where the record states a thing this
  layer cannot construct — a hip roof's planes, a stair's flights, an opening's reveal —
  the thing goes in `not_modelled` with its reason and is COUNTED, never silently omitted.
  A scene with an empty list prints "0 things not modelled" rather than nothing, because an
  empty list is not the question closed (WP-11.6).

WHAT IT IS NOT, YET. Openings are WP-12.2's — until then an exterior wall is a plain box and
this file says so in `not_modelled` rather than letting a blank wall read as a finished one.
Sashes, chimney solids, dormers, the entrance and the porch are WP-12.6 and 12.7. THE EAVE
CORNICE IS NOT ONE OF THEM, and this paragraph said "cornices" until WP-16.8 (the audit of
Phase 16, auditor C): the doorcase's entablature is drawn, and the eave cornice, its frieze, the
gable end's returns, the water table and the belt course are built by no function here.
`_envelope_bands` names each one the elevation draws.

CLI:
    python3 build/scene.py plans/tidewater-georgian-careful.json [--engine auto] [--out s.json]
    python3 build/scene.py selftest
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build"))
import modcache as _mc  # noqa: E402

SCENE_VERSION = "0.1.0"

# ---------------------------------------------------------------- editorial constants
# The allowlist the source-reading test enforces. A number here is a DECISION nobody has
# sourced, and it says so in its own name and note; a number anywhere else in this file is
# a bug. Both are ruled and both are marked, exactly as `storey-graduation`'s 7.5 in riser
# divisor is.

# editorial: the drafting convention for a plan's cut plane, 4 ft above finished floor
# (PRD ruling R2, taken 8 Sep 2026). The corpus states no rule for it, so it is judgment,
# it is named, and the plan caption prints it. A ruled number with no source is still
# editorial.
CUT_HEIGHT_FT = 4.0

# NOT a dimension, and named for a different reason: the search pool a scene is placed on.
# `oq/a-placement-rule-is-free-at-a-pool-the-server-cannot-afford` records that four packages
# have now measured a placement rule whose verdict is a property of THIS number, so it is the
# last figure in this file that should sit unnamed in an argparse call.
DEFAULT_CANDIDATES = 250


def _mod(name):
    return _mc.load(name, os.path.join(ROOT, "build", f"{name}.py"))


# ---------------------------------------------------------------- ids
# The `tdl_id` scheme is `export_ifc.py`'s, extended. It is not a new convention: a solid
# and the IfcProduct that will one day be swept from it must answer to the same name, or
# click-to-record means one thing in the viewer and another in the model a drafter opens.

def _wall_id(level, i):
    return f"L{level}-wall-{i}"


def _slab_id(level, element):
    return f"floor-L{level}" + (f"-{element}" if element and element != "main" else "")


# ---------------------------------------------------------------- the three states

class _States:
    """Drawn, not modelled, judgment — collected as the scene is built so that a refusal
    is recorded where it is TAKEN rather than remembered and listed at the end. The count
    is printed on the plate; the list is what a reader opens."""

    def __init__(self):
        self.not_modelled = []
        self.judgment = []

    def cannot(self, what, why, source, cls="geometry"):
        self.not_modelled.append({"what": what, "why": why, "source": source, "class": cls})

    def judged(self, what, why, source):
        self.judgment.append({"what": what, "why": why, "source": source})


def _solid(sid, cls, geometry, ink, tone, source, kind, level=None, element="main",
           face=None, room=None, note=None):
    """One drawable thing. `ink` and `tone` are NAMES the viewer resolves from `tokens.css`
    — a solid never carries a hex, because colour in this system is nomenclature and a hex
    in a record is a decision nobody can argue with."""
    s = {"id": sid, "class": cls, "geometry": geometry, "ink": ink, "tone": tone,
         "source": source, "kind": kind, "element": element}
    if level is not None:
        s["level"] = level
    if face:
        s["face"] = face
    if room:
        s["room"] = room
    if note:
        s["note"] = note
    return s


# ---------------------------------------------------------------- the layers

def _storey_datums(section, states):
    """Every horizontal datum a drawing names, from the section's own storeys and roof.

    The heights are `structure.py`'s and are not recomputed here. A storey that states no
    height is CARRIED as unjudged rather than dropped: `storeys.py` returns None where a
    level states no ceiling, and a datum silently missing reads as a building with one
    fewer floor."""
    out, storeys = [], section.get("storeys") or []
    for st in storeys:
        z = st.get("grade_to_floor_ft")
        if z is None:
            states.cannot(f"storey {st.get('id')} floor datum",
                          "the level states no ceiling, so storeys.py returns no height "
                          "for it and there is no floor to place",
                          f"section.storeys[{st.get('index')}]", cls="datum")
            continue
        out.append({"id": f"floor-{st['id']}", "label": _feet(z), "z_ft": z,
                    "class": "floor", "source": f"section.storeys[{st.get('index')}]"
                    ".grade_to_floor_ft", "kind": "derived"})
        ch = st.get("ceiling_ft")
        if ch is not None:
            out.append({"id": f"ceiling-{st['id']}", "label": _feet(z + ch),
                        "z_ft": round(z + ch, 3), "class": "ceiling",
                        "source": f"section.storeys[{st.get('index')}].ceiling_ft",
                        "kind": "measured"})
    roof = section.get("roof") or {}
    for key, cls in (("grade_to_eave_ft", "eave"), ("grade_to_ridge_ft", "ridge")):
        z = roof.get(key)
        if z is None:
            states.cannot(f"{cls} datum", roof.get("note") or
                          "the section states no height for it", f"section.roof.{key}",
                          cls="datum")
            continue
        out.append({"id": cls, "label": _feet(z), "z_ft": z, "class": cls,
                    "source": f"section.roof.{key}", "kind": "derived"})
    out.append({"id": "grade", "label": _feet(0.0), "z_ft": 0.0, "class": "grade",
                "source": "frame.origin", "kind": "editorial"})
    return sorted(out, key=lambda d: d["z_ft"])


def _feet(v):
    """A datum's label in feet and inches. `render_plan.py` and `derive.js` both spell this;
    this is the third and it is deliberate — the scene record is consumed by a viewer that
    must not know how this corpus writes a dimension, so the STRING travels with the datum.
    The arithmetic is trivial and the alternative is a fourth copy in JavaScript."""
    neg = v < 0
    v = abs(v)
    ft = int(v)
    inch = int(round((v - ft) * 12))
    if inch == 12:
        ft, inch = ft + 1, 0
    return ("-" if neg else "+") + f"{ft}′-{inch}″"


def _slabs(plan, section, states):
    """One box per (storey, element), from `export_ifc.slab_boxes` — IMPORTED, never
    re-derived. That function is pure arithmetic precisely so it can be read where
    `ifcopenshell` is absent, which is here and in CI; this is its second reader and the
    reason it was written that way."""
    ei = _mod("export_ifc")
    t_ext = (section.get("wall") or {}).get("exterior_in")
    if t_ext is None:
        states.cannot("floor slabs", "the section states no exterior wall thickness",
                      "section.wall.exterior_in")
        return []
    boxes = ei.slab_boxes(plan, section, t_ext / 12.0)
    out = []
    for b in boxes:
        out.append(_solid(
            _slab_id(b["level"], b.get("element")), "slab",
            {"type": "box",
             "origin": [round(b["cx"] - b["width_ft"] / 2, 3),
                        round(b["cy"] - b["depth_ft"] / 2, 3),
                        round(b["grade_to_floor_ft"] - b["thickness_ft"], 3)],
             "size": [round(b["width_ft"], 3), round(b["depth_ft"], 3),
                      round(b["thickness_ft"], 3)]},
            "seen", "paper-mat",
            {"record": "export_ifc.slab_boxes(plan, section, t_ext)",
             "also": ["section.wall.exterior_in", "section.storeys[].grade_to_floor_ft"]},
            "derived", level=b["level"], element=b.get("element") or "main"))
    return out


def _walls(section, states):
    """Every wall segment on every level, as a box.

    The segments, their roles and their bearing verdicts are `structure.wall_lines` and
    `structure.bearing_lines`' — read, not recomputed. Two things this layer must add and
    does so from the record rather than by choosing:

    HEIGHT comes from the storey the wall is on (`ceiling_ft`), and a storey with no stated
    ceiling yields no walls and a refusal, because a wall of invented height is exactly the
    class OQ 52 removed from the elevation.

    THICKNESS and the direction it grows are `export_ifc.py`'s convention, and following it
    is the point: an exterior wall grows OUTWARD from the clear line so its inner face sits
    where the room's rectangle says the room ends, and an interior wall is centred on the
    line it shares. Diverge from that and the scene and the IFC model are two buildings."""
    wall_rec = section.get("wall") or {}
    t_ext = wall_rec.get("exterior_in")
    t_bear = wall_rec.get("bearing_interior_in")
    t_part = wall_rec.get("partition_in")
    if t_ext is None or t_bear is None or t_part is None:
        states.cannot("walls", "the section states no wall thicknesses",
                      "section.wall")
        return []
    storeys = {st.get("index"): st for st in (section.get("storeys") or [])}
    out = []
    for lv in section.get("levels") or []:
        idx = lv.get("index")
        st = storeys.get(idx) or {}
        h = st.get("ceiling_ft")
        z = st.get("grade_to_floor_ft")
        if h is None or z is None:
            states.cannot(f"walls on level {idx}",
                          "the storey states no ceiling height, so a wall on it would have "
                          "to be given one — which is the invented measurement OQ 52 removed",
                          f"section.storeys[{idx}]")
            continue
        for i, w in enumerate(lv.get("walls") or []):
            exterior = w.get("role") == "exterior"
            t_in = t_ext if exterior else (t_bear if w.get("bearing") else t_part)
            t = t_in / 12.0
            lo, hi, pos = w.get("lo_ft"), w.get("hi_ft"), w.get("position_ft")
            if lo is None or hi is None or pos is None:
                states.cannot(f"wall {_wall_id(idx, i)}",
                              "the segment states no extent", f"section.levels[{idx}]"
                              f".walls[{i}]")
                continue
            # An exterior wall grows OUTWARD from the clear line so its inner face sits where
            # the room's rectangle says the room ends; an interior one is centred on the line
            # it shares. `wall["wall"]` names which side of the block an exterior segment is,
            # and outward is negative on the low sides (S at y=0, W at x=0) and positive on
            # the high ones (N, E).
            #
            # THE FIRST VERSION HAD THIS EXACTLY BACKWARDS AND EVERY EXTERIOR WALL GREW INTO
            # THE HOUSE. It was not visible in any single number — each wall was the right
            # thickness in the right place along its own axis — and it was caught by summing
            # the extent: the envelope came out 63.0 x 38.17, which is the CLEAR footprint,
            # where an outside-to-outside envelope must be larger than the rooms it wraps.
            # Measure the whole, not the part.
            grow = t
            if exterior:
                near = pos if w.get("wall") in ("N", "E") else pos - t
            else:
                near = pos - t / 2.0
            if w.get("axis") == "x":          # constant x, running along y
                origin = [round(near, 3), round(lo, 3), round(z, 3)]
                size = [round(grow, 3), round(hi - lo, 3), round(h, 3)]
            else:                              # constant y, running along x
                origin = [round(lo, 3), round(near, 3), round(z, 3)]
                size = [round(hi - lo, 3), round(grow, 3), round(h, 3)]
            out.append(_solid(
                _wall_id(idx, i), "wall", {"type": "box", "origin": origin, "size": size},
                "cut" if exterior else ("profile" if w.get("bearing") else "seen"),
                "salmon" if exterior else "paper-deep",
                {"record": f"section.levels[{idx}].walls[{i}]",
                 "also": ["section.wall", f"section.storeys[{idx}].ceiling_ft"]},
                # `kind` is the WEAKEST of the numbers that made a solid, and for a wall box
                # that is its thickness. `structure.wall_thickness` writes a `note` on exactly
                # one occasion — when the plan declared no `construction_type` and it assumed
                # one ("No construction_type declared on this plan; assumed platform-frame") —
                # so the note is a declared-versus-assumed signal and not decoration. Measured:
                # `tidewater-georgian-careful` declares solid masonry and its walls come out
                # `derived`; `spec-builder-colonial` declares nothing, and all 41 of its walls
                # are honestly `editorial`.
                "editorial" if wall_rec.get("note") else "derived",
                level=idx, element=w.get("element") or "main",
                face=w.get("wall") if exterior else None,
                note=w.get("why")))
    return out


# A CAP ON A CALLER-SUPPLIED COUNT, AND NOT A STATEMENT ABOUT STAIRS (WP-12.8). `_porch`
# draws one solid per riser and `plan.threshold.steps[].riser_count` is an unbounded
# `integer` in the plan schema, reached by `POST /api/scene` from any caller. Two of the three
# bounds below it are the record's own -- the treads that fit the flight's stated depth, and
# the risers that stand below the floor the flight serves -- and both are defeated by a tread
# or a rise small enough. This one is a GUARD: it bounds the work, refuses the excess by name,
# and asserts nothing about how many risers a stoop has.
# `oq/a-room-count-cap-on-the-heavy-routes` is the open question this belongs to.
_MAX_DRAWN_RISERS = 64


class UnknownPrimitive(ValueError):
    """`_extent` met a primitive it has no rule for (WP-12.8).

    NAMED SO `build/validate.py` CAN TELL IT FROM A REFUSAL. That checker wraps the scene
    selftest in a blanket `except Exception` and prints `N/EV -- could not evaluate`, which is
    right for a plan whose PLACEMENT could not be made and is exactly wrong here: the whole
    argument for `_extent` raising is that a primitive nobody measured must not be silent, and
    the only CI consumer of that raise was turning it into one line of text and exiting 0. A
    loud failure routed into a quiet channel is a quiet failure.
    """


def _extent(g):
    """The axis-aligned extent of one primitive, as (min[3], max[3]) in the scene's own frame.

    IT RAISES ON A PRIMITIVE IT DOES NOT UNDERSTAND, and that is the whole discipline. WP-12.2's
    own containment guard says why: a reader blind to `plane` and `extrude` "would say nothing
    about the two things this phase added and the two that went wrong". A frame computed by
    silently skipping what it cannot read is a frame that is too small and says so nowhere.
    """
    t = g.get("type")
    if t == "box":
        o, sz = g["origin"], g["size"]
        return ([o[i] for i in range(3)], [o[i] + sz[i] for i in range(3)])
    if t == "prism":
        xs = [p[0] for p in g["polygon"]]
        ys = [p[1] for p in g["polygon"]]
        return ([min(xs), min(ys), g["z0"]], [max(xs), max(ys), g["z1"]])
    if t == "plane":
        v = g["vertices"]
        return ([min(p[i] for p in v) for i in range(3)],
                [max(p[i] for p in v) for i in range(3)])
    if t == "extrude":
        us = [p[0] for p in g["outline"]]
        zs = [p[1] for p in g["outline"]]
        a, b = g["at"], g["at"] + g["thickness"]
        n0, n1 = min(a, b), max(a, b)
        if g["plane"] == "xz":                       # (u, v, n) -> (x, z, y)
            return ([min(us), n0, min(zs)], [max(us), n1, max(zs)])
        if g["plane"] == "yz":                       # (u, v, n) -> (y, z, x)
            return ([n0, min(us), min(zs)], [n1, max(us), max(zs)])
        if g["plane"] == "xy":                       # (u, v, n) -> (x, y, z)
            # ADMITTED BECAUSE THE SCHEMA AND THE VIEWER BOTH ADMIT IT (WP-12.8). Nothing in
            # this file emits an `xy` extrusion yet, but `scene.schema.json`'s plane enum
            # carries it and `round/solids.js`'s PLANES map builds it -- so a record the
            # schema calls valid and the viewer can draw was one the FRAME refused to measure,
            # and the refusal takes `build_scene` down. A vocabulary gap between three
            # spellings of one enum is what WP-12.8's pen maps were; this is the same gap in
            # the other direction, closed rather than left as a latent crash.
            return ([min(us), min(zs), n0], [max(us), max(zs), n1])
        raise UnknownPrimitive(f"extrude on an unknown plane {g['plane']!r}")
    # AND THE SCHEMA NO LONGER ADMITS ANYTHING THIS CANNOT MEASURE (WP-12.9). `sweep` and
    # `lathe` sat in the `oneOf` declared by field NAME alone -- no shape, no units, no frame --
    # and nothing emitted either, so an extent rule for them would have had to invent the
    # semantics before it could measure them. They are removed from the schema rather than
    # specified, which makes this function TOTAL over everything a valid record can hold: the
    # raise below is now unreachable from any schema-valid scene, and it stays because the
    # records this function is handed are not all schema-checked first.
    raise UnknownPrimitive(f"no extent rule for primitive {t!r}")


def _face_extrude(face, u0, u1, z0, z1, ox, oy, W, D, t_ext, fp=None):
    """(plane, at, outline) for a rectangle on one face, in the scene's own frame (WP-12.6).

    THE ONE SPELLING, lifted out of `_openings` because WP-12.6 needed the identical mapping
    for every sash bar, shutter leaf and cornice run — forty more copies of it on the Tidewater
    plan alone. `u` runs along the face from its own left edge AS SEEN FROM OUTSIDE (WP-16.3) and
    `z` above grade, both in FEET.

    `at` IS THE LOW FACE AND THE EXTRUSION ALWAYS RUNS +AXIS. That is WP-12.2's contract, and its
    first version put `at` on the OUTSIDE face with an always-positive thickness — so south and
    west openings went INTO their walls and north and east ones stood PROUD of them, which no
    number in the record disagreed with and one picture showed at once.
    """
    # THE FACE'S `u` RUNS FROM ITS OWN LEFT EDGE AS SEEN FROM OUTSIDE (R2, WP-16.3): with the
    # plan's axis on S and E, against it on N and W, so on those two a rectangle's u is its
    # distance from the far end of the envelope. `elevation.FACE_MIRRORED` says which, and the
    # outline is written low coordinate first on every face, whichever way the face reads.
    # The far end is the axis the elevation reflected about -- the face's drawn width,
    # `elevation.face_span_outside_ft`, one spelling for every mirrored reader -- so a rectangle
    # the elevation reflected lands back exactly where the plan seats it. A mirrored face without
    # the footprint is refused, not guessed.
    EL = _mod("elevation")
    if EL.FACE_MIRRORED.get(face):
        if fp is None:
            raise ValueError(f"the {face} face is drawn as seen from outside and its span was "
                             "not handed over: pass the section's footprint")
        span = EL.face_span_outside_ft(face, fp)
        u0, u1 = span - u1, span - u0
    if face in ("S", "N"):
        return ("xz", (oy if face == "S" else oy + D - t_ext),
                [[ox + u0, z0], [ox + u1, z0], [ox + u1, z1], [ox + u0, z1]])
    return ("yz", (ox if face == "W" else ox + W - t_ext),
            [[oy + u0, z0], [oy + u1, z0], [oy + u1, z1], [oy + u0, z1]])


def _on_the_outside_face(face, at, t_ext, thickness=0.0):
    """The `at` for a member that sits ON the outside face of its wall (WP-12.8).

    `_face_extrude` returns the LOW face, which is exactly right for the opening FRAME: the
    frame's thickness is the whole wall, so low + full thickness spans it on every face. It is
    exactly wrong for anything THINNER. On S and W the low face IS the outside face; on N and E
    it is the INSIDE one, so a sash bar, a shutter leaf, a surround or a flush entablature
    member placed at `at` stood on the wrong side of the house — measured on
    `spec-builder-colonial`, whose N wall runs y 30.750 to 31.417 and whose muntins, meeting
    rails, shutters, door surround, both sidelights and flush frieze all sat at **30.747**.
    That plan's entrance front IS the N face, so its entire doorcase was inside the house with
    only the two projecting mouldings outdoors above a blank wall. Corpus-wide, counting out the
    projecting entablature members, which were already face-aware and did not move: **1,769
    dressing solids on the wrong side against 1,713 on the right, of 3,482**.

    It is WP-12.2's own defect with the sign reversed — that one put `at` on the outside face
    with an always-positive thickness and stood the N and E openings PROUD of their walls — and
    it survived for the same reason: no number in the record disagrees with it, every test read
    the in-plane extent, and only a picture of the north side shows it. The extrusion still
    always runs +axis, which is the contract; what this states is where a thin member starts.
    """
    return at if face in ("S", "W") else at + t_ext - thickness


def _openings(elev, section, states):
    """The openings, as their own solids, from `elevation.opening_rects` — the THIRD caller of
    the one function WP-12.2 lifted (the SVG renderer and the DXF exporter are the other two).

    THEY ARE FRAMES AND NOT HOLES, and the distinction is the honest one. A hole is a boolean
    subtraction from the wall it sits in, and this layer does no CSG: the wall stays the box the
    section describes and the opening is drawn as the rectangle the elevation states, in its own
    face plane, at the reveal. WP-12.6 dresses it with sash, muntins, sill and shutters; what is
    here is the opening's extent, which is what the elevation actually determines.

    A face the elevation refuses carries no openings and says so once, rather than per bay.
    """
    out = []
    if not elev or elev.get("error") or not elev.get("faces"):
        states.cannot("openings on every face",
                      (elev or {}).get("error") or "the elevation generator refuses outside the "
                      "classical-front family, so no face states an opening",
                      "elevation.faces", cls="opening")
        return out
    fp = section.get("footprint") or {}
    W, D = fp.get("width_ft"), fp.get("depth_ft")
    t_ext = ((section.get("wall") or {}).get("exterior_in") or 0) / 12.0
    ox = oy = -t_ext
    # AN OPENING STANDS ON A STOREY AND THE RECORD DID NOT SAY WHICH (WP-12.8). `opening_rects`
    # names its storey by ID (`'ground'`, `'upper'`) and `solid.level` is an INTEGER, so the two
    # vocabularies had to be joined and the first version simply omitted the key: 432 of the
    # Tidewater plan's 500 solids carried no `level` at all. It is a fact the record holds --
    # the elevation resolved the storey to lay the opening out -- and omitting it made the
    # viewer's `explode: levels` lift the walls, the slabs and the hearths and leave every
    # window, sash bar, shutter and doorcase behind, because `three-scene.js` picks an offset
    # with `byLevel[solid.level]`. Wrong long before this package; visible now that there are
    # eleven times as many solids without one.
    _lvl = {st.get("id"): st.get("index") for st in (section.get("storeys") or [])
            if st.get("id") is not None and st.get("index") is not None}
    EL = _mod("elevation")
    kept = {}
    for face in ("S", "N", "E", "W"):
        got = EL.opening_rects(elev, face)
        kept[face] = got["rects"]
        for r in got["refused"]:
            states.cannot(f"opening on face {face} bay {r.get('bay')}", r["why"], r["source"],
                          cls="opening")
        for r in got["rects"]:
            # The face's own horizontal runs along the wall it is on: x for S and N, y for E
            # and W. The elevation lays every face out from its own left edge at 0, and the
            # faces are laid over the OUTSIDE footprint, so they take the same origin shift the
            # roof does — one frame for the whole scene.
            u0, u1 = r["x0_in"] / 12.0, r["x1_in"] / 12.0
            z0, z1 = r["sill_in"] / 12.0, r["head_in"] / 12.0
            # `at` IS THE LOW FACE AND THE EXTRUSION ALWAYS RUNS +AXIS, which is the whole
            # contract: a viewer extrudes `thickness` from `at` in the plane's own positive
            # direction and never has to know which side of the building it is on. The first
            # version put `at` on the OUTSIDE face of every wall and extruded positively from
            # there, so the south and west openings went into the wall and the north and east
            # ones stood proud of it — and it rendered as a house with blocks stuck to two of
            # its faces. Caught by looking at the picture, which is the second time in this
            # phase that a geometry defect was invisible to every number.
            plane, at, outline = _face_extrude(face, u0, u1, z0, z1, ox, oy, W, D, t_ext, fp=fp)
            # THE OPENING'S ID IS THE RECT'S OWN AND IS NOT REBUILT HERE. `opening_rects` has
            # named every rectangle since WP-12.2 (`S-0-ground`, `S-3-door`); WP-12.1 rebuilt
            # that name out of four fields, and when WP-12.6 came to dress the opening it keyed
            # the sash and its bars off `r["id"]` instead — so one opening had two names, the
            # frame's and its own dressing's, and no assertion comparing them could hold. Found
            # by a mutation that dropped a frame and left its bars hanging in the wall plane
            # while the guard written to catch exactly that stayed green.
            out.append(_solid(
                r["id"], "opening-frame",
                {"type": "extrude", "plane": plane, "at": round(at, 3),
                 "thickness": round(t_ext, 3),
                 "outline": [[round(a, 3), round(b, 3)] for a, b in outline]},
                "profile", "paper-lit",
                {"record": r["source"], "also": [f"elevation.faces.{face}.placed"]},
                "derived", face=face, level=_lvl.get(r.get("storey")),
                note="the opening's extent, drawn in the face plane at the reveal. It is a "
                     "FRAME and not a hole: this layer does no boolean subtraction, so the "
                     "wall behind it is the box the section describes"))
    out.extend(_dress_openings(elev, states, kept, ox, oy, W, D, t_ext, _lvl, fp=fp))
    # A LIGHT PATTERN THE KIT FORBIDS IS DRAWN AND SAID, as the sheet and the DXF say it (the audit
    # of WP-16.8's own diff, auditor D): the bars below are the lights `sash_at` gives at each
    # width, and this layer drew them with no word where the kit forbids the pattern
    for _pt, _words in EL.forbidden_lights(elev, [r for rs in kept.values() for r in rs]):
        states.judged(f"the {_pt} sash lights", _words, "elevation.forbidden_lights")
    return out


# The muntin bar is drawn SQUARE — its width in the sash plane is the only dimension the record
# states for it, and how far a bar stands proud of the glass is not a number this corpus holds.
# Said here rather than left as a bare `bw` at the call site.
_BAR_IS_SQUARE = True


def _dress_openings(elev, states, rects_by_face, ox, oy, W, D, t_ext, levels=None, fp=None):
    """Sash bars, shutters and the sill, on every drawn opening (WP-12.6).

    EVERY NUMBER IS THE RECORD'S OWN. `lights_across`, `lights_high_per_sash`,
    `shutter_leaf_width_in` and `shutter_panel_count` are the OPENING's, read off the rect
    `elevation.opening_rects` hands every surface -- `sash_at` at the width the window is drawn
    (WP-14.3; until then they were the storey record's, taken at another width) -- so a window
    drawn here cannot disagree with the elevation plate beside it about how many lights it has.
    `muntin_width_in` and `shutters_carried` are the storey's, read off the rect's `record`.

    THE SASH IS `elevation.sash_layout`'S (WP-14.3), the one layout the elevation plate and the
    DXF draw: two stiles, a top rail, a bottom rail and each sash's meeting rail as `sash`, and in
    each sash `lights_across - 1` vertical and `lights_high - 1` horizontal muntins dividing the
    glass the frame leaves, as `muntin`. It replaced bars laid across the whole opening -- a
    division of the opening, with the meeting rail standing in as one of the horizontals -- which
    is not the sash the record states.

    THE SILL IS REFUSED, AND THAT IS THE FINDING. `window_sill.projection_in` resolves to a BAND
    on `tidewater-georgian` — `[0, 1]` in, because a child `extends` replaced the ancestor's
    derivation — and only 2 of 159 kits state the parameter at all. That is
    `oq/a-child-band-replaces-an-ancestor-derivation` reaching its first consumer: WP-11.4 raised
    it as a data observation with nothing reading it, and a drawing is the thing that cannot draw
    a band. A sill at the band's midpoint is a measurement nobody authored.
    """
    out = []
    for face, rects in rects_by_face.items():
        for r in rects:
            rec = r.get("record")
            if r.get("kind") != "window" or not rec:
                continue
            u0, u1 = r["x0_in"] / 12.0, r["x1_in"] / 12.0
            z0, z1 = r["sill_in"] / 12.0, r["head_in"] / 12.0
            # THE OPENING'S OWN LIGHTS (WP-14.3): `opening_rects` computes them at the width the
            # rectangle is drawn, which is the plan's placed width, and the elevation plate reads
            # the same two fields off the same rect. The storey record's were taken at the width
            # the storey was sized at, so reading them here divided a window into another
            # window's lights. The muntin's WIDTH is a property of the sash and stays the storey's.
            across, high = r.get("lights_across"), r.get("lights_high_per_sash")
            bar = rec.get("muntin_width_in")
            src = {"record": f"elevation.storey_windows[{r['storey']}].muntin_width_in",
                   "also": [f"elevation.opening_rects({face}).{r['id']}.lights_across",
                            f"elevation.opening_rects({face}).{r['id']}.lights_high_per_sash"]}
            if not across or not high or not bar:
                states.cannot(f"the sash bars in {r['id']}",
                              r.get("sash_unjudged") or
                              "the opening states no light count or its storey no muntin width, "
                              "so the number of lights is not a fact this record holds",
                              f"elevation.opening_rects({face}).{r['id']}", cls="opening")
                continue
            bw = bar / 12.0
            plane, at, _ = _face_extrude(face, u0, u1, z0, z1, ox, oy, W, D, t_ext, fp=fp)

            at_out = _on_the_outside_face(face, at, t_ext, bw)
            lvl = (levels or {}).get(r.get("storey"))

            def _bar(sid, a, b, c, d, cls):
                _, _, ol = _face_extrude(face, a, b, c, d, ox, oy, W, D, t_ext, fp=fp)
                return _solid(sid, cls,
                              {"type": "extrude", "plane": plane, "at": round(at_out, 3),
                               "thickness": round(bw, 4),
                               "outline": [[round(x, 3), round(y, 3)] for x, y in ol]},
                              "fine", "paper-lit", src, "measured", face=face, level=lvl)

            # THE SASH, AS THE MEMBERS THAT MAKE IT (WP-14.3): `elevation.sash_layout`, the one
            # layout the elevation plate and the DXF draw. Until then this laid `across - 1`
            # verticals across the WHOLE opening and `2 x high - 1` horizontals, the middle one
            # standing for the meeting rail -- a division of the opening, where the record states
            # a sash: 2 in stiles, a 2 in top rail, a 3 in bottom rail, each sash's 1 1/4 in
            # meeting rail, and 7/8 in muntins dividing the GLASS those members leave. Stiles and
            # rails are the `sash`, muntins are `muntin`, which is the schema's own vocabulary.
            # THE JAMB IS NOT MODELLED, and said once below: sash-light gives it as "about 1 1/2
            # in" across both, it stands inside the opening frame this layer already draws, and
            # an approximate member is not a solid this layer states.
            # A SASH THAT CANNOT BE LAID OUT IS SAID, AND DOES NOT TAKE THE SHUTTERS WITH IT: a
            # refused layout, or a rect carrying none, files its reason and the leaves beside the
            # opening are still the record's own. `opening_rects` lays out every window it hands
            # over, so a rect without one did not come from it -- that is said too, never drawn
            # as a window with no sash in it.
            lay = r.get("sash")
            names = {("stile", "L"): "stile-l", ("stile", "R"): "stile-r",
                     ("top-rail", None): "rail-top", ("bottom-rail", None): "rail-bottom",
                     ("meeting-rail", None): None}
            if not lay or lay.get("refused"):
                states.cannot(f"the sash in {r['id']}",
                              (lay or {}).get("refused") or
                              "the opening carries no sash layout, and elevation.opening_rects "
                              "lays one out for every window it hands to a surface",
                              f"elevation.opening_rects({face}).{r['id']}.sash", cls="opening")
                lay = {}
            for part in lay.get("members") or []:
                if part["kind"] == "jamb":
                    continue
                name = names.get((part["kind"], part.get("side")))
                if part["kind"] == "meeting-rail":
                    name = f"meeting-{part['sash']}"
                out.append(_bar(f"{r['id']}-{name}", part["x0"] / 12.0, part["x1"] / 12.0,
                                part["y0"] / 12.0, part["y1"] / 12.0, "sash"))
            for part in lay.get("muntins") or []:
                out.append(_bar(f"{r['id']}-muntin-{part['sash']}-{part['dir']}{part['n']}",
                                part["x0"] / 12.0, part["x1"] / 12.0,
                                part["y0"] / 12.0, part["y1"] / 12.0, "muntin"))

            # THE SHUTTERS, where the style carries them. A leaf is drawn OPEN and flat against
            # the wall beside its own jamb, which is the only position the record determines: a
            # closed leaf would assert something about the day the drawing represents, and no
            # record states one.
            # `shutters_carried` IS PER STOREY WINDOW and not on the elevation.
            # `elevation.py` sets it at 1843 as `sw["shutters_carried"]`; reading it off `elev`
            # returns None on every house, and the first draft of this function did exactly that
            # — so no shutter would ever have been drawn, on any plan, silently. It was found by
            # printing the class census before and after, and by nothing else: the sash bars
            # appeared, the picture looked dressed, and a whole class was absent from it.
            lw_in = r.get("shutter_leaf_width_in")
            if rec.get("shutters_carried") and lw_in:
                lw = lw_in / 12.0
                lh = (r.get("shutter_leaf_height_in") or (r["head_in"] - r["sill_in"])) / 12.0
                for side, (a, b) in (("l", (u0 - lw, u0)), ("r", (u1, u1 + lw))):
                    _, _, ol = _face_extrude(face, a, b, z0, z0 + lh, ox, oy, W, D, t_ext, fp=fp)
                    out.append(_solid(
                        f"{r['id']}-shutter-{side}", "shutter",
                        {"type": "extrude", "plane": plane, "at": round(at_out, 3),
                         "thickness": round(bw, 4),
                         "outline": [[round(x, 3), round(y, 3)] for x, y in ol]},
                        # THREE INVENTED NAMES IN A ROW, and the schema caught every one:
                        # `sash-bar`/`meeting-rail` for the class, `hidden` for the ink, and
                        # `sepia` for this tone. `scene.schema.json` already names the whole
                        # vocabulary — read the enum before naming anything.
                        "seen", "sepia-pale",
                        {"record": f"elevation.opening_rects({face}).{r['id']}.shutter_leaf_width_in",
                         "also": [f"elevation.storey_windows[{r['storey']}].shutters_carried"]},
                        # `editorial` AND NOT `measured`, BECAUSE ONE OF ITS THREE DIMENSIONS
                        # IS NOT THE RECORD'S (WP-12.8). The leaf's width and height are
                        # stated; its THICKNESS is nowhere in the corpus, and the first version
                        # drew it at `bw` -- the MUNTIN's width, a dimension belonging to a
                        # different member -- while calling the whole solid measured. A
                        # borrowed number wearing a measurement's label is the one thing this
                        # layer's header forbids. The depth is still the bar's, because a leaf
                        # has to have one to be a solid at all; what changes is that the record
                        # now says so.
                        "editorial", face=face, level=lvl,
                        note=f"drawn open; {r.get('shutter_panel_count')} panels a leaf. Its "
                             "width and height are the record's; its THICKNESS is not stated "
                             "anywhere in this corpus and is drawn at the sash bar's"))
            elif rec.get("shutters_carried") and r.get("shutters_refused"):
                # A PAIR THE WALL CANNOT CARRY IS SAID, NOT DROPPED (WP-14.6). `opening_rects`
                # refuses a window's leaves where they would lie over a neighbour or its leaves,
                # and the plate says so in its legend; the model, which draws off the same rect,
                # dropped them with nothing in `not_modelled` -- a style that carries shutters
                # and a window standing bare, with no reason anywhere in the record.
                states.cannot(f"the shutters of {r['id']}", r["shutters_refused"],
                              f"elevation.opening_rects({face}).{r['id']}.shutters_refused",
                              cls="shutter")
    # THE WINDOW SURROUND, refused where the plate refuses it and for the same reason (WP-14.3).
    ws = (elev or {}).get("window_surround") or {}
    if ws.get("why") and any(r.get("kind") == "window" for rs in rects_by_face.values() for r in rs):
        states.cannot("the window surrounds", ws["why"], "elevation.window_surround", cls="opening")
    # GATED ON THE WINDOWS AND NOT ON THE DICT (WP-12.8). `rects_by_face` is built for all four
    # faces unconditionally, so `if rects_by_face:` is `if {"S": [], "N": [], "E": [], "W": []}`
    # — always true — and would file "the sills under every window" against a house with no
    # windows at all. That is precisely WP-12.6's own dormer defect, in the function immediately
    # below the one it was found in and in the same commit: a refusal about something that does
    # not exist is the fake-unjudged collapse wearing its other face. Latent rather than live —
    # the five shipped plans that draw no opening refuse their elevation before reaching here —
    # so `tests/test_scene_dressed.py` drives it.
    if any(r.get("kind") == "window" and (r.get("sash") or {}).get("members")
           for rs in rects_by_face.values() for r in rs):
        states.cannot("the jambs of every window",
                      "sash-light gives the jamb, pulley stile and parting bead as 'about 1 1/2 "
                      "in' across both sides; the elevation plate and the DXF draw it at half that "
                      "a side and say so, and this layer does not model an approximate member as "
                      "a solid -- it stands inside the opening frame already drawn",
                      "elevation.SASH_JAMB_IN", cls="opening")
    if any(r.get("kind") == "window" for rs in rects_by_face.values() for r in rs):
        states.cannot("the sills under every window",
                      "`window_sill.projection_in` resolves to a BAND rather than a figure on "
                      "the nodes this corpus draws (tidewater-georgian states [0, 1] in, a child "
                      "`extends` that replaced the ancestor's derivation), and only 2 of 159 "
                      "kits state the parameter at all. A sill drawn at the midpoint of a band "
                      "is a measurement nobody authored — see "
                      "oq/a-child-band-replaces-an-ancestor-derivation",
                      "kit.window_sill.projection_in", cls="opening")
    return out


def _entrance(elev, section, states):
    """The doorcase — its surround, its sidelights and its entablature (WP-12.7).

    THE COMPOSITION IS EXACTLY DOOR + TWO CASINGS + TWO SIDELIGHTS, AND THAT IS MEASURED RATHER
    THAN ASSUMED. On `tidewater-georgian-careful` 42.099 + 2 x 7.017 + 2 x 14.033 = 84.199, which
    is `entrance_composition_width_in` TO THE THOUSANDTH; on the spec Colonial the same sum lands
    within 0.001 in. **Substituting the stated `pilaster_width_in` for the casing gives 88.875
    against 84.199** — so a pilaster is NOT a member of this doorcase, and drawing one would put
    a member on the front that the record's own arithmetic excludes. `pilaster_width_in` is the
    ORDER's pilaster, and `order_at_the_eave` reads the pilaster slot to answer a question about
    the WALL; its own docstring warns in as many words against reading a neighbouring signal as
    evidence that a member is present here.

    THE DOOR'S RECTANGLE IS `opening_rects`' OWN — this is the fourth caller of the one function
    WP-12.2 lifted, and the surround takes the door's own id as its prefix so a reader can trace
    it to the opening it dresses, which is WP-12.6's rule after one opening turned out to have
    two names.

    THE SURROUND'S RELIEF IS NOT MODELLED AND THE REASON IS A SECOND READER. `elev.entrance`
    publishes `casing_width_in` and no projection; the cascade DOES state one
    (`casing.backband_projection_in`, 1 1/16 in from `trim-classical`) and reading the kit here
    would make this file a second reader of a slot `elevation.py` already resolves half of —
    which is how `plan_check`'s style layer came to be blind to 879 forbidden bindings. So the
    surround is a `plane` on the wall face: its EXTENT is the record's and its relief is refused
    by name.

    THE ENTABLATURE IS THE ONE PART FULLY DIMENSIONED IN BOTH AXES. Each member carries a height,
    a projection and its own `y_bottom_in`/`y_top_in`, and they sum to `entablature_height_in`.
    A member whose projection is ZERO is drawn as a `plane` and not as an extrusion of no
    thickness — the Gibbs frieze really is flush with the naked, and a degenerate solid would say
    something the record does not.
    """
    out = []
    ent = (elev or {}).get("entrance") or {}
    face = (elev or {}).get("entrance_face")
    if not ent or not face:
        return out
    fp = section.get("footprint") or {}
    W, D = fp.get("width_ft"), fp.get("depth_ft")
    t_ext = ((section.get("wall") or {}).get("exterior_in") or 0) / 12.0
    ox = oy = -t_ext
    EL = _mod("elevation")
    # THE DOOR CARRYING `entrance`, the one condition the SVG and the DXF test (WP-14.3). This
    # took the FIRST door on the face, which is the entrance on every shipped plan by the order
    # `opening_rects` happens to emit and would dress a back door the day it is not.
    door = next((r for r in EL.opening_rects(elev, face)["rects"]
                 if r.get("kind") == "door" and r.get("entrance")), None)
    if door is None:
        states.cannot("the doorcase", "the elevation states no door on the entrance front, so "
                      "there is no opening for a surround to dress",
                      f"elevation.faces.{face}", cls="entrance")
        return out
    if "garage" in str(door.get("type") or "").lower():
        states.cannot("the doorcase", "the entrance front's only door is a garage door, and no "
                      "doorcase, sidelight or transom frames one; the plate draws it as its "
                      "opening and says so",
                      f"elevation.opening_rects({face}).{door['id']}.type", cls="entrance")
        return out

    # The doorcase stands on the storey its door does -- see `_openings` on why this join has
    # to be made by hand (WP-12.8): `opening_rects` names a storey by id and `solid.level` is
    # an integer.
    door_level = {st.get("id"): st.get("index")
                  for st in (section.get("storeys") or [])}.get(door.get("storey"))
    # A DOORCASE THE KIT FORBIDS IS THE DOOR'S PLAIN CASING (WP-16.4, R3), on the plate, in the
    # CAD file and here: the doorcase's own casing carried round the head at its own width, and
    # no entablature over it (`elev.entrance.entablature_members` is empty). Said below, naming
    # the node that wrote the ban.
    plain = bool(ent.get("doorcase_refused_by"))
    cw = ((ent.get("plain_casing_width_in") if plain else ent.get("casing_width_in")) or 0) / 12.0
    x0, x1 = door["x0_in"] / 12.0, door["x1_in"] / 12.0
    z0, z1 = door["sill_in"] / 12.0, door["head_in"] / 12.0
    band = cw if plain else (ent.get("entablature_height_in")
                             or ent.get("surround_height_above_opening_in") or 0) / 12.0
    # THE DOORCASE STANDS ON THE TRANSOM WHERE ONE IS DRAWN (WP-14.3), as it does on the plate:
    # the casing runs up past it and the entablature sits on top. `zt` is the head of the whole
    # opening, door and transom; the sidelights stand to the door's own head, `z1`.
    tr = ent.get("transom") or {}
    zt = z1 + ((tr.get("height_in") or 0.0) / 12.0 if tr.get("drawn") else 0.0)

    def _plane(sid, cls, u0, u1, za, zb, note, src):
        pl, at, outline = _face_extrude(face, u0, u1, za, zb, ox, oy, W, D, t_ext, fp=fp)
        # ON THE OUTSIDE FACE, WHICH `at` IS ONLY ON S AND W (WP-12.8). A flush member has no
        # thickness to set back, so it takes the outside face itself. `spec-builder-colonial`
        # is approached from the N, and its surround, both sidelights and its flush frieze were
        # drawn at 30.747 against a north wall whose outside face is 31.417 — the entire
        # doorcase inside the house, under a blank wall carrying two projecting mouldings.
        at_out = _on_the_outside_face(face, at, t_ext)
        verts = []
        for a, b in outline:
            v = [0.0, 0.0, 0.0]
            v[0 if pl == "xz" else 1] = round(a, 3)
            v[2] = round(b, 3)
            v[1 if pl == "xz" else 0] = round(at_out, 3)
            verts.append(v)
        return _solid(sid, cls, {"type": "plane", "vertices": verts}, "profile", "paper-lit",
                      {"record": src}, "derived", face=face, level=door_level, note=note)

    if plain:
        states.cannot("the doorcase", "the style's resolved kit forbids it: " +
                      EL.ban_words(ent["doorcase_refused_by"]) + ". The door keeps the "
                      "doorcase's own casing, without its pilasters or its entablature",
                      "elevation.entrance.doorcase_refused_by", cls="entrance")
    if ent.get("sidelights_refused_by"):
        states.cannot("the sidelights and the transom" if ent.get("transom_forbidden_by_kit")
                      else "the sidelights",
                      "the style's resolved kit forbids them: " +
                      EL.ban_words(ent["sidelights_refused_by"]),
                      "elevation.entrance.sidelights_refused_by", cls="entrance")
    if cw > 0:
        out.append(_plane(
            f"{door['id']}-surround", "surround", x0 - cw, x1 + cw, z0, zt + band,
            ("the door's plain casing, carried round the head at its own width: the doorcase is "
             "refused, and this is the face area the casing occupies. Its RELIEF is not modelled"
             if plain else
             "the casing and the band above it, drawn as the face area the composition occupies. "
             "Its RELIEF is not modelled: `elev.entrance` states the width and no projection"),
            "elevation.entrance.plain_casing_width_in" if plain else
            "elevation.entrance.casing_width_in"))
        states.cannot("the surround's relief",
                      "`elev.entrance` publishes `casing_width_in` and no projection. The cascade "
                      "states `casing.backband_projection_in`, but reading the kit here would "
                      "make this file a second reader of a slot the elevation already resolves "
                      "half of, and one rule with two readers is this corpus's commonest defect",
                      "elevation.entrance.casing_width_in", cls="entrance")

    if ent.get("sidelights_present") and ent.get("sidelight_width_in") and door.get("sidelights_drawn", True):
        sw = ent["sidelight_width_in"] / 12.0
        for side, a in (("left", x0 - cw - sw), ("right", x1 + cw)):
            out.append(_plane(
                f"{door['id']}-sidelight-{side}", "surround", a, a + sw, z0, z1,
                "a sidelight of the composition. Drawn as a face area rather than an opening "
                "frame: it is not one of `opening_rects`' rectangles",
                "elevation.entrance.sidelight_width_in"))
    elif door.get("sidelights_refused"):
        # REFUSED ON THE PLATE, AND SO REFUSED HERE IN WORDS (audit, 27 Sep 2026). `_clearances`
        # refuses a pair that would stand over a neighbouring opening and the plate says
        # SIDELIGHTS NOT DRAWN; this layer honoured `sidelights_drawn` and said nothing, so the
        # model read as a doorcase that never had sidelights -- the silent absence a refusal must
        # never look like. The reason is the record's own, republished, not composed again.
        states.cannot("the sidelights", door["sidelights_refused"],
                      f"elevation.opening_rects({face}).{door['id']}.sidelights_refused",
                      cls="entrance")

    # THE TRANSOM (WP-14.3). The plate draws the rectangular transom the style's kit makes
    # canonical, at opening-proportion's height -- which that rule marks JUDGMENT -- and says so
    # in its legend. This layer follows the chimney's precedent for a judged figure: it draws the
    # transom's OUTLINE in construction ink and no glass, because a solid at a judged height is
    # the one place a reader could not tell a decision from a measurement. Where the kit's
    # canonical form is a fanlight, the plate refuses it and so does this, for the same reason.
    # (Until WP-14.3 the plate drew no transom and this refused it for THAT reason:
    # `oq/the-record-dimensions-a-transom-and-no-drawing-draws-one`.)
    if tr.get("drawn"):
        pl, at, outline = _face_extrude(face, x0, x1, z1, zt, ox, oy, W, D, t_ext, fp=fp)
        at_out = _on_the_outside_face(face, at, t_ext)
        verts = []
        for a, b in list(outline) + [outline[0]]:
            v = [0.0, 0.0, 0.0]
            v[0 if pl == "xz" else 1] = round(a, 3)
            v[2] = round(b, 3)
            v[1 if pl == "xz" else 0] = round(at_out, 3)
            verts.append(v)
        out.append(_solid(f"{door['id']}-transom", "surround", {"type": "plane", "vertices": verts},
                          "construction", "paper-mat",
                          {"record": "elevation.entrance.transom",
                           "also": ["opening-proportion transom_sidelight/height"]},
                          "judgment", face=face, level=door_level,
                          note=f"the transom's outline: {tr['height_in']} in high, a judgment, "
                               f"{tr['lights']} lights. Its glass is not modelled"))
        states.judged("the transom over the entrance door",
                      f"opening-proportion states its height as module x 0.44 and marks it "
                      f"judgment -- 'the measured spread is enormous'. The elevation plate draws "
                      f"it at {tr['height_in']} in and says so; this draws its outline and no "
                      f"glass",
                      "elevation.entrance.transom")
    elif tr.get("why"):
        states.cannot("the transom over the entrance door", tr["why"],
                      "elevation.entrance.transom", cls="entrance")

    for m in ent.get("entablature_members") or []:
        h0 = zt + (m.get("y_bottom_in") or 0) / 12.0
        h1 = zt + (m.get("y_top_in") or 0) / 12.0
        unpublished = m.get("projection_in") is None
        pr = (m.get("projection_in") or 0) / 12.0
        cx = (x0 + x1) / 2.0
        cwid = (ent.get("entrance_composition_width_in") or 0) / 12.0 or (x1 - x0)
        u0, u1 = cx - cwid / 2.0, cx + cwid / 2.0
        src = {"record": f"elevation.entrance.entablature_members[{m.get('id')}]"}
        if pr <= 0:
            # A projection nobody published is not a projection of 0 (WP-14.2): the member is laid
            # on the naked either way, and the note says which of the two it is.
            out.append(_plane(f"{door['id']}-{m['id']}", "entablature", u0, u1, h0, h1,
                              (f"{m.get('name')} -- laid on the naked because its record "
                               "publishes no projection, which is not a projection of 0")
                              if unpublished else
                              (f"{m.get('name')} -- flush with the naked, which is what its own "
                               "projection of 0 states"),
                              f"elevation.entrance.entablature_members[{m.get('id')}]"))
            continue
        pl, at, outline = _face_extrude(face, u0, u1, h0, h1, ox, oy, W, D, t_ext, fp=fp)
        # the member stands PROUD, so it starts at the wall's outer face and runs outward
        lo = at - pr if face in ("S", "W") else at + t_ext
        out.append(_solid(
            f"{door['id']}-{m['id']}", "entablature",
            {"type": "extrude", "plane": pl, "at": round(lo, 3), "thickness": round(pr, 3),
             "outline": [[round(a, 3), round(b, 3)] for a, b in outline]},
            "profile", "paper-lit", src, "derived", face=face, level=door_level,
            note=f"{m.get('name')}, projecting {m.get('projection_in')} in from the naked"))
    return out


def _entrance_agreement(plan, elev, section, states):
    """Do the two records of the front door agree about where it is? (WP-12.7)

    THIS EXISTS BECAUSE THE MODEL IS THE FIRST PICTURE WITH BOTH IN IT. The doorcase is drawn
    from `elevation.opening_rects` and the stoop from `plan.threshold`, and on the approach view
    the stoop stands five and a half feet east of the door it serves. Each record is right on its
    own and nothing had ever drawn the two together — which is WP-12.1's own finding repeated:
    *"invisible for as long as no surface drew a roof and a room in one picture"*.

    Measured on both shipped plans:

        tidewater-georgian-careful   elevation 32.79 ft   placement 38.21 ft   5.42 ft apart
        spec-builder-colonial        elevation 25.67 ft   placement 47.00 ft   21.33 ft apart

    `elevation._face_bays` writes `kinds[mid] = "door"` — the entrance door goes in the MIDDLE
    BAY of the front, always — while `openings.place` seats the real door where the porch room's
    own wall allows. On the spec Colonial the drawn front door stands over the GARAGE.

    AND THE CHECKER CONVICTS THE HALF THAT IS NOT DRAWN. `plan_check` already emits
    `drawn-door-off-the-centre-bay`, serious, off `axis.door_bay` — so the corpus criticises the
    PLACEMENT for a displacement the DRAWING silently corrects, and the plate a reader turns to
    is evidence against the finding beside it.

    NOTHING IS MOVED HERE. Correcting the elevation moves sixteen shipped plates and needs a
    ruling first (WP-11.7 says the facade is a RESULT, which argues for the placement; WP-11.3
    swept and deleted a centre-bay score, which argues against moving the placement). Both are
    drawn where their own records put them and the disagreement is stated:
    `oq/the-elevation-draws-the-front-door-where-the-composition-wants-it`.

    THE PLACED POSITION IS `axis.door_bay`'s AND NOT A FOURTH READING. That function is the
    corpus's one reader of where the front door is, and it is what `plan_check` convicts on, so
    this cannot disagree with the finding it is about.
    """
    ent_face = (elev or {}).get("entrance_face")
    if not elev or elev.get("error") or not ent_face:
        return
    EL, AX = _mod("elevation"), _mod("axis")
    # THE ENTRANCE BY ITS OWN FLAG, not the first door along the face (WP-16.3): the first door in
    # u order is a different door once a face is drawn as seen from outside, and `_entrance`
    # already picks the entrance this way.
    rects = EL.opening_rects(elev, ent_face)["rects"]
    door = next((r for r in rects if r.get("kind") == "door" and r.get("entrance")), None) \
        or next((r for r in rects if r.get("kind") == "door"), None)
    if door is None:
        return
    # The centre in feet. Written as two steps because 24 is a HALVING and a CONVERSION
    # collapsed into one number, and a bare 24.0 in this file reads as a dimension --
    # which the source guard says, correctly, on its first run.
    #
    # AND THEN INTO THE MODEL FRAME, WHICH IS THE WHOLE OF WP-12.8's CORRECTION HERE. The
    # elevation's `u` runs from the OUTSIDE face's left edge; `axis.door_bay`'s `position_ft`
    # is a placed door's coordinate in the CLEAR plan frame, which is the scene's own. The two
    # are one exterior wall thickness apart, and the first version compared them raw -- so the
    # figures WP-12.7 published are each short by `t_ext` (Tidewater 5.42 against a true 6.71,
    # the spec Colonial 21.33 against 22.00), and, far worse, **a house whose two records agree
    # exactly would be reported as disagreeing by one wall thickness**. `_openings` applies
    # this same shift at `ox = oy = -t_ext` on every rectangle it draws; this comparison did
    # not. A disclosure that convicts a record that agrees is worse than no disclosure.
    t_ext = (((section or {}).get("wall") or {}).get("exterior_in") or 0) / 12.0
    # BACK TO THE PLAN THROUGH THE ELEVATION'S OWN INVERSE (WP-16.3). This was `u - t_ext`, the
    # inverse of the unmirrored datum written out by hand, which on a face drawn as seen from
    # outside is the door's distance from the wrong end.
    _fp = (section or {}).get("footprint") or {}
    _Wc = _fp.get("clear_width_ft", (_fp.get("width_ft") or 0.0) - 2 * t_ext)
    _Dc = _fp.get("clear_depth_ft", (_fp.get("depth_ft") or 0.0) - 2 * t_ext)
    drawn = EL.face_along_ft(ent_face, ((door["x0_in"] + door["x1_in"]) / 2) / 12,
                             _Wc, _Dc, t_ext,
                             outside_ft=EL.face_span_outside_ft(ent_face, _fp) if _fp else None)
    try:
        bay = AX.door_bay(plan) or {}
    except Exception as err:                       # noqa: BLE001 - reported, never swallowed
        states.cannot("whether the doorcase and the stoop are in one place",
                      f"the placed door could not be read: {err}",
                      "axis.door_bay", cls="entrance")
        return
    placed = bay.get("position_ft")
    if placed is None:
        # A COMPARISON THAT COULD NOT BE MADE IS NOT A COMPARISON THAT DISAGREED (WP-12.8).
        # The first version gave all three states the same `what`, and the `what` is what the
        # plate prints: over the sixteen plans that is ELEVEN entries reading as eleven
        # disagreements, of which **four** are disagreements and **seven** are houses whose
        # placement seats no exterior door on the entrance front at all. Collapsing an
        # unjudged state into a failed one is the same dishonesty as the reverse, in the
        # flattering direction for nobody -- it reports a defect three times its true size.
        # The measured disagreement keeps the assertive `what`; the two states that could not
        # evaluate say so in theirs.
        states.cannot("whether the doorcase and the stoop are in one place",
                      "the placement seats no exterior door on the entrance front, so the "
                      "drawn doorcase cannot be held against one: "
                      + str(bay.get("why") or bay.get("verdict")),
                      "axis.door_bay", cls="entrance")
        return
    gap = abs(drawn - placed)
    # Compared at a TENTH OF A FOOT rather than against an invented tolerance, for the reason
    # the stoop's risers are: two records of one door that agree will agree to the precision
    # either of them is written at, and the disagreements this exists for are 5.42 ft and
    # 21.33 ft. A threshold chosen by hand here would be a dimension with no source.
    if round(drawn, 1) == round(placed, 1):
        return
    states.cannot(
        "the doorcase and the stoop in one place",
        f"the elevation draws the front door centred at {drawn:.2f} ft along the {ent_face} "
        f"face and the placement seats it at {placed:.2f} ft in '{bay.get('room')}' — both in "
        f"the scene's own frame, the elevation's own u taken back through its datum "
        f"(`elevation.face_along_ft`, the {t_ext:.3f} ft exterior wall) — "
        f"{gap:.2f} ft apart. `_face_bays` puts the entrance in the middle bay of the front "
        "whatever the placement did, so the doorcase is drawn where the composition wants it "
        "and the stoop under where the house has it. Both are drawn; their agreement is not "
        "modelled",
        "elevation.faces.%s.kinds vs axis.door_bay" % ent_face, cls="entrance")


def _porch(plan, section, states):
    """The stoop, and every threshold refusal the record already carries (WP-12.7).

    THERE IS NO DECK AND NO PORCH ROOF, AND THAT IS THE RECORD RATHER THAN A GAP. The PRD says
    "the porch: deck and roof already in 12.1"; measured, **both shipped plans place their
    `entry-porch` INSIDE the footprint** (Tidewater 5.4 x 9 at (35.51, 0) in a 65.58 x 40.75
    block; the spec Colonial 6 x 6 at (44.0, 24.75) in 51.33 x 32.08). A porch inside the
    footprint stands on the ground slab `_slabs` already draws and under the main roof `_roof`
    already draws. Drawing a deck there would put a second floor structure inside the house, and
    a porch roof would assert a roof the record does not state. `deck` and `porch-roof` stay
    unused classes.

    AND R4 IS NOT DERIVED HERE, BECAUSE THE RECORD ALREADY DECIDED IT. The PRD asks this package
    to place porch columns "where a bound pack states an intercolumniation ... else refuse and
    name the missing rule" — and `build/threshold.py` has refused exactly that since WP-11.4, on
    both plans, by name: *"'tidewater-georgian' states no canonical portico (canonical porch
    type: stoop-only), and its `portico_bays` of 1 is conditioned by its own slot rule"*. So this
    function READS `plan.threshold.unplaced` and republishes each reason. Writing a second
    refusal would have been a second reader of one rule, which is this repository's most-repeated
    defect, and following the brief literally is what would have produced it.

    THE STOOP'S TREADS RECONCILE AND ITS RISERS DO NOT. `(riser_count - 1) x tread_depth_in` is
    2.1667 ft against a flight depth of 2.167 — the top riser lands on the platform, which is the
    porch room itself. But `riser_count x riser_height_in` is **1.719 ft against a
    `grade_to_floor_ft` of 2.0**: the flight stops 3.4 in below the floor it serves. That is
    `oq/a-child-band-replaces-an-ancestor-derivation` reaching its SECOND consumer — WP-12.6's
    sill was the first — because `tidewater-georgian` `extends` `riser_count_from_grade` with a
    [3, 6] band and the ancestor's `ceil(part * 2.4 / 6.75)` derivation is lost in the resolved
    kit. The shortfall is REPORTED and the risers are drawn at the heights the record states; a
    fourth riser invented to close the gap would be a measurement nobody wrote down.
    """
    out = []
    thr = (plan or {}).get("threshold") or {}
    # A RECORD THAT NEVER WENT THROUGH THE THRESHOLD PASS IS AN UNJUDGED STATE, NOT AN EMPTY
    # ONE (WP-12.8). `openings.place` skips `threshold.entrance_pass` entirely on its "no
    # footprint on this record" early return, and `corpus._placed` hands back a pre-placed
    # record untouched -- so a caller can post a plan with no `threshold` at all and the first
    # version drew nothing, refused nothing and said nothing. `_dormers` two functions up is
    # scrupulous about exactly this distinction and this was not.
    if not thr:
        states.cannot("the entrance threshold",
                      "this record carries no `threshold` block at all, so nothing states a "
                      "stoop, a flight or a portico to draw or to refuse -- "
                      "`openings.place` skips `threshold.entrance_pass` where the record "
                      "states no footprint",
                      "plan.threshold", cls="threshold")
        return out
    for u in thr.get("unplaced") or []:
        states.cannot(u.get("what") or "a threshold element",
                      u.get("reason") or "the record states no reason",
                      f"plan.threshold.unplaced[{u.get('rule')}]", cls="threshold")

    # WP-19.1. AN ENTRY PORCH NOW STANDS OUTSIDE THE BLOCK, on `plan.appendages`, and this
    # layer draws neither its floor nor its roof. While the porch was a room inside the
    # footprint its floor was the ground slab and its roof the main roof, which is why nothing
    # was missing; outside the block it has neither, and that is said rather than left blank.
    for n, ap in enumerate((plan.get("appendages") or {}).get("placed") or []):
        if ap.get("kind") == "porch":
            states.cannot(f"the entry porch {ap.get('name') or ap.get('room')}",
                          "the record appends it outside the block as a roofed platform with "
                          f"no walls ({ap.get('rect')}); this layer draws no deck and no porch "
                          "roof, and no record states the porch roof's form",
                          f"plan.appendages.placed[{n}]", cls="threshold")

    g0 = next((st for st in (section.get("storeys") or []) if st.get("index") == 0), None) or {}
    floor = g0.get("grade_to_floor_ft")
    for n, st in enumerate(thr.get("steps") or []):
        f = st.get("flight") or {}
        rc, rh = st.get("riser_count"), st.get("riser_height_in")
        td = st.get("tread_depth_in")
        # THE GUARD READS EVERY FIELD THE BODY READS (WP-12.8). The first version checked four
        # and the body then indexed `f["y_ft"]`, `f["x_ft"]` and `f["width_ft"]` directly, so a
        # flight stating a depth and no position raised `KeyError: 'y_ft'` out of
        # `build_scene` -- surfaced by the route's blanket except as
        # `{"error": "KeyError: 'y_ft'"}`, which tells a caller nothing about their record.
        # A guard one field narrower than its body is not a guard.
        if not (rc and rh and td) or any(f.get(k) is None
                                         for k in ("x_ft", "y_ft", "width_ft", "depth_ft")):
            states.cannot(f"the flight at the {st.get('wall')} door of {st.get('room')}",
                          "the record places a flight without a riser count, a riser height, a "
                          "tread depth or a rectangle to stand on, and a step drawn from a "
                          "number nobody wrote down is what this corpus refuses",
                          f"plan.threshold.steps[{n}]", cls="threshold")
            continue
        # A NON-POSITIVE TREAD IS NOT A TREAD, AND THE FALSY TEST ABOVE DOES NOT SAY SO
        # (WP-12.8). `not td` rejects 0 and None and admits -1.0, and the loop below breaks on
        # `inner - lo <= 0` -- a difference that GROWS with a negative tread, so the break can
        # never fire and the loop runs `riser_count - 1` times. Measured through
        # `POST /api/scene`: a 56 KB body carrying `tread_depth_in: -1.0` and
        # `riser_count: 100000` builds 99,999 solids, and 1e-9 with 500,000 builds 499,999 --
        # remote memory exhaustion on a route the infrastructure audit measures as one
        # serialised core. It is also simply wrong before it is unsafe: a negative tread draws
        # boxes of negative size, which no viewer can mean anything by.
        if td <= 0 or rh <= 0 or (f.get("depth_ft") or 0) <= 0 or (f.get("width_ft") or 0) <= 0:
            states.cannot(f"the flight at the {st.get('wall')} door of {st.get('room')}",
                          f"the record states a tread of {td} in, a rise of {rh} in and a "
                          f"flight {f.get('width_ft')} x {f.get('depth_ft')} ft -- a step whose "
                          "tread, rise, width or depth is not positive is not a step, and this "
                          "layer will not draw a box of negative size to represent one",
                          f"plan.threshold.steps[{n}]", cls="threshold")
            continue
        rise = rc * rh / 12.0
        # Compared at the record's own precision rather than against an invented tolerance:
        # every figure in a placed record is written through `round(v, 3)`, and a stoop is
        # stated in hundredths of a foot.
        if floor is not None and round(rise, 2) != round(floor, 2):
            states.cannot(f"the top {abs(floor - rise) * 12:.1f} in of the flight at the "
                          f"{st.get('wall')} door of {st.get('room')}",
                          f"{rc} risers of {rh} in rise {rise:.3f} ft against a stated "
                          f"grade_to_floor_ft of {floor} -- the flight does not reach the floor "
                          "it serves, and a riser nobody stated may not be invented to close it",
                          f"plan.threshold.steps[{n}].riser_count", cls="threshold")
        # The flight holds `rc - 1` treads: the top riser lands on the PLATFORM, which is the
        # porch room. Verified on the shipped record, where (3 - 1) x 13 in is the flight's own
        # 2.167 ft depth exactly.
        inner = f["y_ft"] + f["depth_ft"] if st.get("wall") == "S" else f["y_ft"]
        # THE PLATFORM IS A THING THE RECORD HOLDS AND THIS LAYER DOES NOT DRAW (WP-12.8).
        # `threshold._one_stoop` writes `entry["platform"]` whenever `platform_is_the_room` is
        # false -- the landing between the top riser and the door, where the entrance is not
        # carried by an `entry-porch` room. `_porch` read only `flight`, so a band the record
        # states was neither drawn nor named, which is the one thing this module's header
        # forbids. Unreachable from the corpus: **1 of 16 records produces a step at all** and
        # its entrance IS a porch room, so this is driven by a test rather than measured.
        if st.get("platform"):
            states.cannot(f"the platform at the {st.get('wall')} door of {st.get('room')}",
                          "the record states a landing between the top riser and the door "
                          f"({st['platform']}) and this layer draws the flight only -- a "
                          "platform is a deck, and no shipped record carries one to draw it "
                          "against",
                          f"plan.threshold.steps[{n}].platform", cls="threshold")
        # THREE BOUNDS, AND ONLY THE LAST OF THEM IS A GUARD. `rc` is the record's own count;
        # `depth` below stops at the flight's own stated depth; and `_MAX_DRAWN_RISERS` bounds
        # the work when a record states dimensions small enough to defeat both. The excess is
        # REFUSED BY NAME rather than silently truncated, because a stoop drawn with 63 of its
        # 100,000 risers and no note is a drawing that lies about its record.
        drawn_to = min(rc, _MAX_DRAWN_RISERS + 1)
        if rc > _MAX_DRAWN_RISERS + 1:
            states.cannot(f"the flight at the {st.get('wall')} door of {st.get('room')}",
                          f"the record states {rc} risers. This layer draws at most "
                          f"{_MAX_DRAWN_RISERS}, which is a bound on the work and not a "
                          "statement about stairs -- see "
                          "oq/a-room-count-cap-on-the-heavy-routes",
                          f"plan.threshold.steps[{n}].riser_count", cls="threshold")
        for k in range(1, drawn_to):
            lo = f["y_ft"] + (k - 1) * td / 12.0 if st.get("wall") == "S" else None
            if lo is None:
                break
            depth = inner - lo
            if round(depth, 2) <= 0:
                break
            out.append(_solid(
                # THE STEP'S OWN INDEX IS IN THE ID (WP-12.8). `threshold.entrance_pass`
                # appends one step per (room, door) pair on the entrance face, so a room with
                # two exterior doors on the front produced two flights with colliding solid
                # ids -- driven, `['stoop-porch-1', 'stoop-porch-2', 'stoop-porch-1',
                # 'stoop-porch-2']`. The schema says an id is unique within a scene and nothing
                # enforces it; all sixteen shipped records are clean, so this is unreachable
                # from the corpus and is driven by a test.
                f"stoop-{st.get('room')}-{n}-{k}", "deck",
                {"type": "box", "origin": [round(f["x_ft"], 3), round(lo, 3), 0.0],
                 "size": [round(f["width_ft"], 3), round(depth, 3), round(k * rh / 12.0, 3)]},
                "cut", "paper-deep", {"record": f"plan.threshold.steps[{n}].flight",
                                      "also": [f"plan.threshold.steps[{n}].riser_height_in"]},
                "derived", level=0,
                note=f"riser {k} of {rc} at {rh} in, on a tread of {td} in"))
        if st.get("wall") != "S":
            states.cannot(f"the flight at the {st.get('wall')} door of {st.get('room')}",
                          "this layer lays a flight only on a south face; the record places one "
                          "on the " + str(st.get("wall")) + " face and the step geometry is not "
                          "written for it",
                          f"plan.threshold.steps[{n}].wall", cls="threshold")
    return out


def _dormers(elev, states):
    """The dormers, or the record's own reason there are none to draw (WP-12.6).

    IT READS THE DORMER RECORD'S OWN FIELDS, AND THE PLAN SAID THEY DO NOT EXIST.
    `PLAN-OF-ACTION.md`'s WP-12.6 line says to read `refused` / `placed_count` /
    `placement_shortfall_note` because "there is no `placeable` and no `not_drawn_reason`, which
    the PRD assumed". **That correction is false.** Both fields are on the dormer record
    (`elevation.py` 1971-1980) and `render_elevation.py` has read them since the day they landed;
    all six names are on the one record. Following the plan would have re-derived `placeable`'s
    judgment from `refused` — a second reader of one question, which is the defect this corpus
    meets more often than any other.

    AND IT READ THE WRONG ONE OF THEM FOR THE WHOLE OF THIS PACKAGE'S FIRST DRAFT. The key is
    `dormers`, PLURAL — `build_elevation` writes it at `elevation.py` 2012 and
    `render_elevation.py` has read `elev.get("dormers")` in both its readers all along. This
    function read `dormer`, so it returned `{}` on every record in the corpus and drew, refused
    and disclosed nothing. It was invisible to its own three tests, because all three DRIVE it
    with a hand-built dict — and that dict carried the same wrong key as the code, so the test
    and the defect agreed with each other. `test_the_key_this_function_reads_is_the_key_the
    _elevation_writes` takes the name off a real elevation now instead of a literal.

    That is the SECOND field this package read off the wrong record — `shutters_carried` is set
    per storey window and not on the elevation, and drew no shutter anywhere until a census of
    solid classes caught it. Both were silent, and neither was found by reading.

    FOUR STATES, AND THE FOURTH IS THE ONE BOTH SHIPPED PLANS ARE IN. Stated with a count and
    placeable -> drawn (Stage B; the geometry wants the roof surface). Stated with a count and
    NOT placeable -> a `not_modelled` entry carrying the record's OWN `not_drawn_reason`, because
    `spec-builder-colonial`'s roof has no judged pitch and no judged ridge, so there is no
    surface to stand a dormer on — while the count still reaches the fault corpus, which once
    judged three dormers on a sheet that drew none. Not stated at all -> nothing, and no
    reassuring zero. **Stated with a count of ZERO -> also nothing**, and that is not the same
    silence: the record has considered dormers and says the house has none.

    The first version gated on `stated` alone and filed *"the dormer solids could not be
    modelled"* against both shipped plans, each of which states `count: 0`. A refusal about
    something that does not exist is the fake-unjudged shape wearing its other face — it reads
    as a gap in this layer where the record is in fact complete — and it is exactly as dishonest
    as a fake pass. `elevation.py` 1954 is the authority: `placeable` and `not_drawn_reason` are
    written only `if dorm.get("count")`, so a count of zero can never reach the branch below and
    gating anywhere but on the count invents a state the writer does not have.
    """
    dorm = (elev or {}).get("dormers") or {}
    if not dorm.get("stated") or dorm.get("refused") or not dorm.get("count"):
        return []
    if dorm.get("placeable") is False:
        states.cannot("the dormers the record states",
                      dorm.get("not_drawn_reason") or "the record states no reason",
                      "elevation.dormers.not_drawn_reason", cls="dormer")
        return []
    short = dorm.get("placement_shortfall_note")
    if short:
        states.cannot("some of the dormers the record states", short,
                      "elevation.dormers.placement_shortfall_note", cls="dormer")
    states.cannot("the dormer solids", "WP-12.6 states the dormer's THREE refusal states and "
                  "draws none: the cheeks, face and own roof stand on the roof surface, which "
                  "this layer models as two planes rather than as a solid to sit a box on",
                  "elevation.dormers", cls="dormer")
    return []


def _roof(plan, section, roof, states, elev=None):
    """The roof volume, and — where this file cannot construct it — the refusal.

    GABLE ONLY, and the boundary is the record's rather than this file's convenience.
    `roof.py` gives a ridge with its axis, extent and height for the gable family, and for a
    hip it gives `hip_lines` in PLAN ONLY with height "implied"; for a gambrel it gives break
    offsets; for a cross-gable it says in its own note that no valley geometry exists because
    the plan layer has never placed a second volume to cut one against. So a hip, a gambrel
    and a cross are NAMED here, with the form, rather than approximated by a gable — which is
    what a reader would never be able to tell from a drawing.
    """
    main = roof.get("main") or {}
    form = main.get("form")
    ridge = main.get("ridge") or {}
    z_ridge = ridge.get("grade_to_ridge_ft")
    z_eave = main.get("grade_to_eave_ft")
    fp = section.get("footprint") or {}
    W, D = fp.get("width_ft"), fp.get("depth_ft")
    out = []

    # THE ROOF IS DERIVED FOR THE MAIN BLOCK ALONE, AND ON A TAGGED RECORD THAT LEAVES A MASS
    # STANDING WITH NO ROOF OVER IT AT ALL.
    #
    # `roof.py` reads `section.footprint`, which is the MAIN BLOCK's rectangle, and this file
    # follows it. The walls and the slabs do not: `_walls` takes each wall's own `element` and
    # `_slabs` takes `export_ifc.slab_boxes`, which is per element per storey. So a plan with a
    # dependency gets that dependency's walls and its floor and NOTHING above them -- the
    # eighth layer to read the main block as the whole building, after the six WP-11.9 taught
    # and the drawing WP-11.14 did.
    #
    # It is NOT fixed here, because a per-element roof needs a stated ridge relation between
    # two masses that no record in this corpus carries -- which is the half of
    # `oq/a-massing-element-is-placed-and-nothing-below-the-placer-knows-it` that WP-11.6 left
    # open in as many words. What is fixed is the SILENCE: an unroofed mass was being drawn
    # with nothing anywhere saying so, and a reader looking at the model would have read it as
    # the building rather than as the part of it this layer can construct.
    #
    # `footprint.blocks` is null on a one-rectangle plan, so fifteen of the sixteen shipped
    # records take no entry and nothing about them moves.
    for _b in ((plan.get("footprint") or {}).get("blocks") or []):
        if (_b.get("role") or "main") == "main":
            continue
        states.cannot(
            f"roof planes over the {_b.get('role')} element {_b.get('id')!r}",
            "roof.py derives one roof from `section.footprint`, which is the main block's "
            "rectangle; a second mass needs a stated ridge relation to the first and no "
            "record in this corpus carries one. The mass is drawn with its walls and its "
            "floor and no roof: "
            "oq/a-massing-element-is-placed-and-nothing-below-the-placer-knows-it",
            "footprint.blocks", cls="roof")

    # THE ROOF RECORD AND THE PLAN RECORD DO NOT SHARE AN ORIGIN, AND THIS LAYER IS THE FIRST
    # THING THAT HAD TO PUT THEM IN ONE PICTURE.
    #
    # `roof_outline` and `elevation_profile` lay the roof out from (0, 0) over the OUTSIDE
    # footprint — 0 to 65.58 by 0 to 40.75 on the Tidewater plan — while `wall_lines` lays the
    # walls out from (0, 0) over the CLEAR one, 0 to 63 by 0 to 38.17. Both call their corner
    # the origin and the two corners are half an exterior wall apart, so read literally the
    # roof sits 1.29 ft east and north of the house it covers.
    #
    # It has never mattered, because the plan sheet draws rooms and the roof plan draws a roof
    # and no surface has ever drawn both. In three dimensions they must coexist, and the offset
    # becomes a roof visibly sliding off its walls.
    #
    # `export_ifc.slab_boxes` already answers it — its slabs are CENTRED on the clear
    # rectangle, at origin (-t, -t) — so this follows that convention rather than inventing a
    # third: the plan frame is the authority (the plan schema defines the origin as the block's
    # SW corner) and the outside envelope is centred on it. Which record should MOVE is
    # `oq/the-roof-record-and-the-plan-record-do-not-share-an-origin`.
    #
    # (That citation is on ONE LINE for a reason worth knowing: `check_citations.py` reads line
    # by line, so a slug wrapped across a newline is cited as its truncated left half, which
    # names no entry. This session found that shape in the Phase 12 PRD in the morning, wrote
    # it down as a trap, and committed it here in the afternoon.)
    t_ext_ft = ((section.get("wall") or {}).get("exterior_in") or 0) / 12.0
    ox = oy = -t_ext_ft
    if form not in ("gable", "side-gable", "front-gable"):
        states.cannot(f"roof planes for form {form!r}",
                      (main.get("note") or "").strip() or
                      f"roof.py states the form and its pitch; the planes of a {form} are "
                      f"not dimensioned by any record this layer reads",
                      "roof.main", cls="roof")
        return out
    if z_ridge is None or z_eave is None or W is None or D is None:
        states.cannot("roof planes",
                      "the roof record carries no ridge or eave height",
                      "roof.main.ridge.grade_to_ridge_ft", cls="roof")
        return out
    # The two slopes, as prisms with the true pitched polygon. `export_ifc.py` emits these as
    # rotated slabs; a prism carries the same surface without a rotation the viewer would
    # have to reproduce, and the polygon is read straight off the face silhouette below.
    axis = ridge.get("axis")
    ridge_pos = ridge.get("position_ft")

    # A SLOPE IS NOT A PRISM, AND THE FIRST VERSION OF THIS DREW A FLAT-TOPPED BOX.
    #
    # `prism` extrudes one polygon vertically between two heights, so a roof plane written as a
    # prism from the eave height to the ridge height is a BOX that spans the roof's rise — the
    # right footprint, the right two heights, and no slope anywhere in it. Every agreement
    # figure this layer computes was satisfied by it, because all three measure the PLAN extent,
    # and the house rendered as a two-storey block with a lid.
    #
    # It was caught by drawing the scene and looking at it, which is this project's own most
    # expensive lesson (WP-9.6: "Lucas found it by looking at the sheet; nothing in the suite
    # could"). A sloping plane needs a per-vertex height, so it gets a primitive of its own —
    # `plane`, four vertices in 3D — rather than being coerced into one that cannot hold it.
    def _plane(n, verts, extra=None):
        out.append(_solid(
            f"roof-plane-{n}", "roof-plane",
            {"type": "plane", "vertices": [[round(a, 3), round(b, 3), round(c, 3)]
                                           for a, b, c in verts]},
            "profile", "paper-deep",
            {"record": "roof.main.ridge",
             "also": ["roof.main.pitch_rise_per_12", "section.roof.grade_to_eave_ft"]},
            "derived", note="two eave corners at the eave height and two ridge corners at the "
                            "ridge height: the slope is in the vertices, not in a rotation"))

    if axis == "x":       # ridge runs along x, slopes fall to y = 0 and y = D
        for n, y0 in enumerate((0.0, D)):
            _plane(n, [(ox, oy + y0, z_eave), (ox + W, oy + y0, z_eave),
                       (ox + W, oy + ridge_pos, z_ridge), (ox, oy + ridge_pos, z_ridge)])
    else:                  # ridge runs along y, slopes fall to x = 0 and x = W
        for n, x0 in enumerate((0.0, W)):
            _plane(n, [(ox + x0, oy, z_eave), (ox + x0, oy + D, z_eave),
                       (ox + ridge_pos, oy + D, z_ridge), (ox + ridge_pos, oy, z_ridge)])
    # The gable ends: the wall above the eave, as the face's own silhouette polygon.
    profiles = roof.get("elevation_profiles") or {}
    gable_faces = ("E", "W") if axis == "x" else ("S", "N")
    for f in gable_faces:
        prof = profiles.get(f)
        if not prof:
            states.cannot(f"gable on face {f}", "the roof record carries no silhouette for "
                          "this face", f"roof.elevation_profiles.{f}", cls="roof")
            continue
        out.append(_solid(
            f"gable-{f}", "gable",
            # A gable stands on the face it names: an E or W gable is a constant-X plane
            # and sits at an x, an N or S gable is a constant-Y plane and sits at a y. The
            # first version took `D` for the E face — the DEPTH as an x coordinate — which
            # put the east gable inside the house, and it was caught by reading the number
            # against the wall extent rather than by reading the expression.
            # `at` is the LOW face and the extrusion runs +axis, as for every opening above.
            {"type": "extrude", "plane": "yz" if f in ("E", "W") else "xz",
             "at": round((ox if f == "W" else oy if f == "S"
                          else ox + W - t_ext_ft if f == "E" else oy + D - t_ext_ft), 3),
             "thickness": round(t_ext_ft, 3),
             "outline": [[round(u + (oy if f in ("E", "W") else ox), 3), round(v, 3)]
                         for u, v in prof]},
            "cut", "salmon",
            {"record": f"roof.elevation_profiles.{f}"}, "derived", face=f))
    # A ROOF FORM THE KIT DECIDED BY A JUDGMENT IS A JUDGMENT HERE TOO (T3; WP-16.8, the audit of
    # Phase 16, auditors C and D): the planes above are drawn in that form, and the elevation and
    # the roof plan say whose call it is; this layer said nothing. `disclosures.roof_form_judgment`,
    # the one spelling, off the roof record's own reading.
    _rj = _mod("disclosures").roof_form_judgment(roof)
    if _rj:
        states.judged("the roof form", _rj, "roof.form_reading")
    # THE RAKE THE ELEVATION DRAWS IS NOT MODELLED, AND THIS LAYER SAYS SO (WP-16.9). The gable
    # faces draw the rake the style's kit states past the wall (`elevation.rake_for`); the roof
    # record these planes are built from stops at the gable wall and dimensions no rake. Named
    # only where the elevation really draws a member: a kit keeping the edge flush, or forbidding
    # the rake, leaves nothing unmodelled, and a refusal about nothing is the fake-unjudged shape
    _rk = (elev or {}).get("rake") or {}
    if _rk.get("draws") in ("rake", "plain") and _rk.get("members"):
        states.cannot("the rake at each gable end",
                      "the elevation's gable faces draw it from the style's kit ("
                      + " ".join(str(_rk.get("words") or "").split()).lower()
                      + "); the roof record stops at the gable wall and dimensions no rake, so this "
                        "layer has nothing to build it from",
                      "elevation.rake", cls="roof")
    return out


def _envelope_bands(elev, states):
    """THE BANDS THE ELEVATION DRAWS ON THE WALL AND THIS LAYER DOES NOT BUILD, NAMED (WP-16.8, the
    audit of Phase 16, auditor C). The eave cornice and its frieze, the gable end's returns and end
    profiles (WP-16.5), the water table and the belt course: the sheet and the DXF draw them from
    `elevation.cornice_marks` and `elevation.band_marks`, and the model's walls ran plain
    to the eave with nothing in `not_modelled`, which is the omission this file's first rule
    forbids. Named only where the elevation draws the band, so a refused or undimensioned one takes
    no line here (the elevation says why it is not drawn): a refusal about nothing is the
    fake-unjudged shape."""
    if not elev or elev.get("error") or not elev.get("faces"):
        return
    EL = _mod("elevation")
    marks = [EL.cornice_marks(elev, f) for f in elev["faces"]]
    why = ("the elevation draws it from the record; this layer builds no solid for it, so the "
           "model's wall runs plain past it")
    if any(cm.get("cornice") for cm in marks):
        states.cannot("the eave cornice", why, "elevation.cornice_marks", cls="envelope")
    if any(cm.get("frieze") for cm in marks):
        states.cannot("the frieze under the eave cornice", why, "elevation.cornice_marks",
                      cls="envelope")
    if any(r.get("cornice") or r.get("frieze") for cm in marks for r in cm.get("returns") or []):
        states.cannot("the cornice returns at the gable ends", why, "elevation.cornice_marks",
                      cls="envelope")
    if any(cm.get("end_profiles") for cm in marks):
        states.cannot("the cornice's end profiles at the gable corners", why,
                      "elevation.cornice_marks", cls="envelope")
    # WHETHER THE ELEVATION DRAWS EACH BAND IS `elevation.band_marks`' answer, never this file's:
    # its first version tested the belt's own depth alone and named a belt course on every
    # one-storey house, where the sheet draws none -- a disclosure of a band nobody drew
    bm = EL.band_marks(elev)
    if bm["water_table"]:
        states.cannot("the water table", why, "elevation.band_marks", cls="envelope")
    if bm["belt"]:
        states.cannot("the belt course", why, "elevation.band_marks", cls="envelope")


def _chimneys(roof, elev, section, states):
    """The stacks: a SOLID where the plan size is stated, an AXIS and a named judgment where it
    is not (WP-12.6).

    THIS FUNCTION IS SPECIFIED BY THE REFUSAL IT REPLACES. `_roof` has carried, since WP-12.1,
    the sentence *"the stack's plan size is a judgment the corpus declines to settle
    (brick-course states 22 in with judgment: true — 'the mason will build 18 or 27'), so a solid
    here would be an invented dimension; WP-12.6 draws an axis line and names the judgment."*
    This is that, and the refusal is deleted rather than left beside its own fix — which is
    WP-6.4's rule that "until X lands" is a lie the moment X lands.

    A JUDGMENT IS NOT A REFUSAL AND THE RECORD KEEPS THEM APART. `not_modelled` means the record
    holds a thing this layer did not draw; `judgment` means the corpus itself declines to settle
    the number. Collapsing the second into the first would say the corpus is silent where it has
    in fact spoken and said "the mason decides" — and a reader owed that distinction is exactly
    the reader who is choosing a brick.
    """
    ch = (roof.get("chimneys") or {})
    positions = ch.get("positions") or []
    if not positions:
        # A HOUSE WHOSE MASSING CALLS FOR STACKS AND HAS NONE IS A REFUSAL, NOT A SILENCE
        # (WP-12.8). The first version returned an empty list here and said nothing, and on
        # `spec-builder-colonial` — a shipped plan — that is a four-over-four whose hearth is
        # `gable-end-paired` and whose roof record carries the reason IN FULL:
        # *"Placement source calls for gable-end chimneys ..., but the main roof has no judged
        # ridge height to measure a chimney's total height against -- unjudged, not placed."*
        # The record had spoken and the scene dropped it, so the model read as a house that
        # simply has no fires. This republishes the roof's own sentence rather than composing a
        # second one, which is `_porch`'s rule for `plan.threshold.unplaced` applied one layer
        # over. `applicable: false` — a massing that calls for no stack at all — is NOT a
        # refusal and stays silent, because there is nothing there to be missing.
        if ch.get("applicable"):
            states.cannot("the chimney stacks",
                          ch.get("note") or "the roof record places no stack and gives no reason",
                          "roof.chimneys.note", cls="chimney")
        return []
    plan_in = (elev or {}).get("chimney_stack_plan_in")
    is_judgment = bool((elev or {}).get("chimney_stack_plan_judgment"))
    # THE RIDGE IS NOT READ HERE AND THE CHECK ON IT IS GONE (WP-12.8). The first version
    # refused on `roof.main.ridge.grade_to_ridge_ft is None` and then did its arithmetic on a
    # key that does not exist; with `total_height_grade_ft` read directly the ridge is not a
    # quantity this function consumes, and a refusal stated on a number nobody reads can fire
    # when the height is perfectly available and stay silent when it is not. `roof.py` emits a
    # position only where it has a ridge — a roof that judges none reports it through
    # `chimneys.note`, which the empty-positions branch above now republishes, and that is the
    # route the spec Colonial actually takes.
    fp = section.get("footprint") or {}
    t_ext = ((section.get("wall") or {}).get("exterior_in") or 0) / 12.0
    out = []
    for i, pos in enumerate(positions):
        x = pos.get("x_ft")
        y = pos.get("y_ft")
        if x is None or y is None:
            states.cannot(f"chimney stack {i}", "the roof record places it on no axis",
                          f"roof.chimneys.positions[{i}]", cls="chimney")
            continue
        # `total_height_grade_ft`, WHICH IS THE NAME `roof.py` ACTUALLY WRITES (WP-12.8).
        # The first version read `grade_to_cap_ft` — a key nothing in this repository writes —
        # and fell through `or` onto an editorial 2.0 ft above the ridge on EVERY stack on
        # EVERY plan. Measured on `tidewater-georgian-careful`: the record states 47.03 ft
        # (ridge 39.03 + 8.0 above it, from `tidewater-georgian`'s own
        # `height_above_ridge_band` of [72, 120] in) and the axis was drawn to 41.03. Three
        # things at once, and each is one this phase exists to prevent: an INVENTED number
        # displacing a stated one; a stack standing 2.0 ft above the ridge against the style
        # constraint `chimney_height_above_ridge_ft` that the same roof record judges
        # `at-least 6, ok: True`, so the model broke a rule the record passes; and
        # `render_elevation.py` reading `total_height_grade_ft` for the same stack, so the
        # plate and the model were two buildings six feet apart — WP-12.0's own subject.
        #
        # A MISSING HEIGHT IS REFUSED AND NOT INVENTED. `roof.py` writes the key on every
        # position it emits, so the refusal is unreachable from this corpus and is driven by a
        # hand-built record in `tests/test_scene_chimney.py` — WP-11.10's rule for a branch the
        # corpus cannot reach. It is kept rather than dropped because it is a FALLBACK about a
        # malformed record and not a check: what it must never do is guess a height.
        top = pos.get("total_height_grade_ft")
        if top is None:
            states.cannot(f"chimney stack {i}",
                          "the roof record states no `total_height_grade_ft` for it, and how "
                          "far a stack stands above a ridge is not this layer's to invent",
                          f"roof.chimneys.positions[{i}].total_height_grade_ft", cls="chimney")
            continue
        # THE PLACEMENT'S SQUARE, WHICH EVERY SURFACE DRAWS (WP-14.6, audit F4). `roof.py` carries
        # the square `threshold._stack_rect` seats -- an exterior stack wholly outboard of the
        # gable wall, an interior one inboard -- in the roof's frame, one wall thickness from this
        # one. This function centred its box and its axis on the flue's point on the wall's
        # outside face, so the model stood every stack half inside the wall while the plan sheet,
        # the roof plan and the elevation (now) put it on one side of it.
        sq = pos.get("plan_rect_ft")
        if sq:
            ax_x = round((sq[0] + sq[2]) / 2.0 - t_ext, 3)
            ax_y = round((sq[1] + sq[3]) / 2.0 - t_ext, 3)
        else:
            ax_x, ax_y = round(x - t_ext, 3), round(y - t_ext, 3)
        if is_judgment or not plan_in:
            # THE AXIS, and nothing wider. A line has no plan size, which is precisely the fact
            # the corpus is declining to settle. It stands at the centre of the square the
            # placement seats where there is one, and on the flue's own point where there is not:
            # a position the record states either way, and no size.
            out.append(_solid(
                f"chimney-{i}-axis", "chimney",
                {"type": "plane", "vertices": [[ax_x, ax_y, 0.0],
                                               [ax_x, ax_y, round(top, 3)]]},
                # `construction` and not `hidden`: the schema's ink enum is
                # cut/profile/seen/fine/construction and `hidden` is a word I invented. An axis
                # IS a construction line, which is the enum's own name for it.
                "construction", "paper-mat",
                {"record": f"roof.chimneys.positions[{i}]",
                 "also": ["elevation.chimney_stack_plan_judgment"]},
                "judgment", note="the stack's axis; its plan size is a judgment the corpus "
                                 "declines to settle, so no solid is drawn"))
            states.judged(f"chimney stack {i}",
                          f"the plan size is stated as {plan_in} in with judgment: true — "
                          "brick-course's own note is that the mason will build 18 or 27. The "
                          "axis is drawn and the mass is not. THE ELEVATION PLATE DRAWS THE "
                          f"MASS at {plan_in} in and discloses the judgment in its legend "
                          "instead; the two layers disclose one judgment two ways, and a "
                          "reader comparing the plate with the model should know that before "
                          "reading the difference as a disagreement about the house.",
                          "elevation.chimney_stack_plan_in")
            continue
        if not sq:
            # A BOX NEEDS A SEAT AND THE PLACEMENT GAVE NONE: which side of its wall a stack
            # stands on is the plan's fact, and a box centred on the flue would stand half inside
            # the wall. Refused by name rather than seated by this layer.
            states.cannot(f"chimney stack {i}",
                          "the placement seats no square for it, and which side of the gable wall "
                          "a stack stands on is the plan's fact -- a box centred on the flue would "
                          "stand half inside the wall",
                          f"roof.chimneys.positions[{i}].plan_rect_ft", cls="chimney")
            continue
        out.append(_solid(
            f"chimney-{i}", "chimney",
            {"type": "box",
             "origin": [round(sq[0] - t_ext, 3), round(sq[1] - t_ext, 3), 0.0],
             "size": [round(sq[2] - sq[0], 3), round(sq[3] - sq[1], 3), round(top, 3)]},
            "cut", "salmon",
            {"record": f"roof.chimneys.positions[{i}]",
             "also": ["elevation.chimney_stack_plan_in"]},
            "measured"))
    return out


def _hearths(plan, section, states):
    """A fire is authored and never inferred (WP-11.4), so this reads `room.hearth[]` and
    draws only what is there. The breast rectangle is `hearths.breast`' — imported, because
    `render_plan.py` already draws that exact rectangle as poché and two spellings of one
    breast is how a plan and a model come to disagree about where a fire is."""
    hearths = _mod("hearths")
    # THE BREAST STANDS ON ITS OWN STOREY'S FLOOR AND NOT AT GRADE (WP-12.8). `hearths.breast`
    # is a PLAN rectangle and carries no z, and the first version wrote 0.0 -- so on
    # `tidewater-georgian-careful`, whose ground floor is 2.0 ft above grade, all three fires
    # lay two feet UNDER the house, on the ground, outside the building. Invisible in every
    # named orthographic view, where a flat rectangle under the floor slab is hidden by the
    # elevation or read as part of the plan cut; **plainly visible in the APPROACH**, as three
    # pale slabs on the lawn at the foot of the west and east walls. Found by rendering the
    # walk's own screenshot and looking at it -- eight packages running now -- and then
    # measured through `frame.js::project` rather than adjudicated from the picture, which is
    # WP-12.5's rule. The height stays a ZERO: the breast's projection is a judgment and this
    # fixes only the datum.
    storey_z = {st.get("index"): st.get("grade_to_floor_ft")
                for st in ((section or {}).get("storeys") or [])}
    out = []
    for lv in plan.get("levels") or []:
        # `index`, WHICH IS THE KEY THE PLAN SCHEMA STATES (WP-12.8). A plan level is
        # `{id, index, name, floor_to_ceiling_ft, rooms}` under `additionalProperties: false`,
        # so `level` is a key no record may carry -- `lv.get("level", 0) or 0` therefore tagged
        # EVERY hearth solid `level: 0`, an upper-storey fire included, and `three-scene.js`
        # picks an explode offset with `byLevel[solid.level]`. Latent on this corpus, where all
        # three authored hearths are on the ground floor, so `or 0` was right by luck: the same
        # class as WP-12.6's `shutters_carried` and `dormers`, met a third time in one layer.
        # A level that states no index makes no level claim: `_solid` omits the key rather than
        # asserting a storey the record does not give.
        idx = lv.get("index")
        for r in lv.get("rooms") or []:
            for n, h in enumerate(r.get("hearth") or []):
                b = hearths.breast(r, h)
                if not b or b.get("undrawable"):
                    states.cannot(f"hearth {r['id']}-{n}",
                                  (b or {}).get("why") or "the breast could not be placed "
                                  "against the wall the record names",
                                  f"levels[].rooms[{r['id']}].hearth[{n}]", cls="hearth")
                    continue
                out.append(_solid(
                    f"{r['id']}-hearth-{n}", "hearth",
                    {"type": "box",
                     "origin": [round(b["x_ft"], 3), round(b["y_ft"], 3),
                                round(storey_z.get(idx) or 0.0, 3)],
                     "size": [round(b["width_ft"], 3), round(b["depth_ft"], 3), 0.0]},
                    "cut", "salmon",
                    {"record": f"levels[].rooms[{r['id']}].hearth[{n}]",
                     "also": ["build/hearths.py::breast"]},
                    "editorial", level=idx, room=r["id"],
                    note="the breast's projection is a judgment; its height is not modelled "
                         "and the box carries a zero rather than an invented one. It stands "
                         "on its own storey's floor, which the section states"))
    return out


def _spaces(plan, section):
    """Every placed room as a prism, for picking. NEVER DRAWN — a space is how a click finds
    a record, and drawing it would put a box inside every wall in the model."""
    storeys = {st.get("index"): st for st in (section.get("storeys") or [])}
    out = []
    for n, lv in enumerate(plan.get("levels") or []):
        # `index` again (WP-12.8), and the fallback does not collapse a stated zero: the first
        # version's `lv.get("level", n) or n` was the enumerate POSITION every time, right by
        # coincidence on all sixteen shipped plans and wrong for the cellar the plan schema
        # documents at `index: -1`, or for any `levels` array not written in order.
        idx = lv.get("index")
        if idx is None:
            idx = n
        st = storeys.get(idx) or {}
        z = st.get("grade_to_floor_ft")
        h = st.get("ceiling_ft")
        for r in lv.get("rooms") or []:
            g = r.get("geometry")
            if not g:
                continue
            out.append({
                "id": r["id"], "type": r.get("type"), "name": r.get("name") or r["id"],
                "level": idx, "element": r.get("block") or "main",
                "geometry": {"type": "prism",
                             "polygon": [[g["x_ft"], g["y_ft"]],
                                         [g["x_ft"] + g["width_ft"], g["y_ft"]],
                                         [g["x_ft"] + g["width_ft"], g["y_ft"] + g["depth_ft"]],
                                         [g["x_ft"], g["y_ft"] + g["depth_ft"]]],
                             "z0": z, "z1": (None if z is None or h is None else round(z + h, 3))},
                "drawn_ft": [g["width_ft"], g["depth_ft"]],
                "declared_ft": [r.get("width_ft"), r.get("length_ft")],
                "source": f"levels[].rooms[{r['id']}].geometry"})
    return out


def _marks(plan):
    """The relaxation triangles, at the positions the placement recorded. `render_plan.py`
    and `derive.js` are held to one rule for these (P7, OQ 33); this reads the RECORD they
    both read rather than becoming a third placer of them."""
    rep = (plan.get("geometry_report") or {}).get("relaxations") or {}
    out, unlocated = [], []
    for i, m in enumerate(rep.get("marks") or []):
        if m.get("x_ft") is None and m.get("y_ft") is None:
            unlocated.append({"id": f"relaxation-{i}", "why": "the placement recorded this "
                              "cut with no position, so it is named and not placed",
                              "source": f"geometry_report.relaxations.marks[{i}]"})
            continue
        out.append({"id": f"relaxation-{i}",
                    "at": [m.get("x_ft"), m.get("y_ft"), None],
                    "axis": m.get("axis"), "off_ft": m.get("off_ft"),
                    "level": m.get("level"),
                    "source": f"geometry_report.relaxations.marks[{i}]"})
    return {"relaxations": out, "unlocated": unlocated,
            "count": rep.get("count"), "max_off_grid_ft": rep.get("max_off_grid_ft")}


# ---------------------------------------------------------------- the record

def build_scene(plan, section, roof, elev=None, *, kit=None, packs=None):
    """The scene, from a PLACED plan and the section, roof and elevation built on it.

    `elev` is accepted and read only for the faces' bay centres; it is optional because the
    elevation REFUSES outside the classical-front family, and a refusal there must cost the
    reader the facade and not the building.
    """
    states = _States()
    compass = _mod("compass")
    north = compass.plan_north(plan)

    fp = section.get("footprint") or {}
    W, D = fp.get("width_ft"), fp.get("depth_ft")
    # The one place this file states the exterior wall's thickness in feet, for the frame below.
    _t_ext_ft = ((section.get("wall") or {}).get("exterior_in") or 0) / 12.0
    solids = []
    solids += _slabs(plan, section, states)
    solids += _walls(section, states)
    solids += _openings(elev, section, states)
    solids += _roof(plan, section, roof, states, elev)
    _envelope_bands(elev, states)
    # A STACK IS NOT A ROOF PLANE AND IS NOT NESTED INSIDE ONE (WP-12.8). `_chimneys` was
    # called from `_roof`'s tail, and `_roof` returns early on a form it cannot dimension and on
    # a roof with no judged ridge -- so on `spec-builder-colonial`, whose massing is a
    # four-over-four with `gable-end-paired` hearths, the stacks were not undrawn but
    # UNCONSIDERED, and the layer said nothing about them at all. A stack stands on its own
    # record (`roof.chimneys`), which carries its own note about why it holds no position, and
    # it is read here beside the other layers rather than behind another layer's guard.
    solids += _chimneys(roof, elev, section, states)
    solids += _dormers(elev, states)
    solids += _hearths(plan, section, states)
    solids += _entrance(elev, section, states)
    solids += _porch(plan, section, states)
    _entrance_agreement(plan, elev, section, states)

    datums = _storey_datums(section, states)
    z_top = max([d["z_ft"] for d in datums] or [0.0])
    # THE FRAME IS THE UNION OF WHAT IS DRAWN, WHICH IS WHY IT IS NO LONGER A LIST OF SPECIAL
    # CASES. WP-12.1 stated `bounds` off the section's footprint and WP-12.2 found it the right
    # SIZE in the wrong PLACE, because no agreement figure reads it. WP-12.6 then had to grow it
    # over the chimneys by hand, because a stack stands above the ridge and the ridge is the
    # highest DATUM. WP-12.7 would have needed two more hand-written cases -- an entablature
    # cornice projecting 6.7 in OUT of the wall it dresses, and a stoop standing at y = -3.46,
    # three and a half feet clear of the house. **A frame maintained as a list of exceptions is
    # wrong the moment somebody draws a thing not on the list**, and the failure is invisible:
    # a viewer frames the model from `bounds` and simply clips what it does not know about.
    #
    # So the frame is computed from the solids themselves, and `_extent` RAISES on a primitive
    # it does not understand rather than returning nothing for it -- silently skipping one is
    # exactly how the frame would come to be too small again.
    # `tests/test_scene.py` keeps its OWN extent helper and asserts containment against it: the
    # two are independent readers of the same four primitives, so a primitive this one gets
    # wrong is caught by the other rather than ratified by it.
    #
    # THE ENVELOPE IS PUBLISHED BESIDE THE FRAME, BECAUSE THEY STOPPED BEING ONE NUMBER
    # (WP-12.8). While `bounds` came off `section.footprint` it WAS the outside face of the
    # exterior wall, and `frame.js::modelAt` reads it that way to register a flat elevation
    # plate over the model -- `u = 0` is the face's left edge. The union above is a different
    # quantity: it holds the stoop at y = -3.458 and the doorcase cornice at y = 31.872, so the
    # Tidewater E plate slid **2.166 ft** along its own horizontal and the spec Colonial's W
    # plate 0.459 ft, on both shipped plans, with every test green -- `plateTransform`
    # registers the whole plate off two points, so the error is a rigid slide of the drawing
    # rather than anything that looks broken. Two quantities under one name is this
    # repository's most-repeated defect; they have two names now, and `modelAt` reads the
    # envelope and REFUSES a scene that states none rather than falling back on the frame.
    env_lo = [-_t_ext_ft, -_t_ext_ft, 0.0]
    env_hi = [W - _t_ext_ft, D - _t_ext_ft, z_top]
    lo = list(env_lo)
    hi = list(env_hi)
    for _s in solids:
        # No try/except here. The first version wrote `except ValueError: raise`, which reads
        # as though it did something and is exactly a no-op; `_extent` now raises the named
        # `UnknownPrimitive` and it travels, which is the whole point of it raising at all.
        e0, e1 = _extent(_s["geometry"])
        for i in range(3):
            lo[i] = min(lo[i], e0[i])
            hi[i] = max(hi[i], e1[i])

    faces = {}
    for f in ("S", "N", "E", "W"):
        row = {"label": f"{ {'S': 'SOUTH', 'N': 'NORTH', 'E': 'EAST', 'W': 'WEST'}[f] } ELEVATION",
               "token": compass.face_token(f, north)}
        if elev and not elev.get("error"):
            if elev.get("entrance_face") == f:
                row["role"] = "THE ENTRANCE FRONT"
            fb = (elev.get("faces") or {}).get(f) or {}
            if fb:
                # `mirrored` says which way the centres run (WP-16.3): they are the face's own u,
                # from its left edge as seen from outside, and on N and W that is against the
                # plan's axis -- a reader laying them out in the model needs to know.
                row["bays"] = {"centres_ft": fb.get("centres_ft"), "kinds": fb.get("kinds"),
                               "mirrored": fb.get("mirrored"), "note": fb.get("note")}
                row["outside_width_ft"] = (fb.get("outside_width_in") or 0) / 12.0 or None
        faces[f] = row
    if not elev or elev.get("error") or not elev.get("faces"):
        states.cannot("the bay rhythm on every face",
                      (elev or {}).get("error") or "the elevation generator refuses outside "
                      "the classical-front family, so no face carries a bay layout",
                      "elevation.faces", cls="facade")

    grid = {"bays": (plan.get("footprint") or {}).get("bays"),
            "module_ft": (plan.get("footprint") or {}).get("bay_module_ft"),
            "source": "footprint"}

    spaces = _spaces(plan, section)
    counts = {"measured": 0, "editorial": 0, "derived": 0, "judgment": 0}
    for s in solids:
        counts[s["kind"]] = counts.get(s["kind"], 0) + 1

    n_nm = len(states.not_modelled)
    return {
        "scene_version": SCENE_VERSION,
        "plan_id": plan.get("id"), "style": plan.get("style"),
        "parti": plan.get("parti"), "massing": plan.get("massing"),
        "frame": {"units": "ft", "x": "east", "y": "north", "z": "up",
                  "origin": "main block SW corner at grade",
                  "north": {"plan_north_is_true_north": not north.get("stated"),
                            "bearing_deg": north.get("bearing_deg"),
                            "assumption": compass.assumption(north)}},
        "entrance_face": (elev or {}).get("entrance_face"),
        "faces": faces,
        # THE BOUNDS ARE THE OUTSIDE ENVELOPE AND THE ORIGIN IS THE CLEAR CORNER, so they start
        # NEGATIVE. WP-12.1 wrote `min: [0, 0, 0]` and `max: [W, D]` off the section's OUTSIDE
        # footprint while every solid in the scene is laid from the CLEAR SW corner — an
        # exterior wall grows outward to `-t`, and so do the slabs, the roof and now the
        # openings. So the stated frame was the right SIZE in the wrong PLACE, offset by one
        # exterior wall thickness (1.292 ft on the Tidewater plan): declared [0, 65.58] against
        # a drawn [-1.292, 64.292]. Nothing in the record disagreed with itself, because the
        # three agreement figures compare the walls, the slabs and the datums to each other and
        # none of them reads `bounds` — a viewer framing the model from it would have centred
        # the house half a foot off and nobody would have known why.
        #
        # Found by WP-12.2, from listening to the openings: they are the first solids whose own
        # `at` is printed in the record, and printing them beside `bounds` made the offset
        # legible. `tests/test_scene.py::test_every_solid_lies_inside_the_declared_bounds` is
        # the guard, and it is a CONTAINMENT rather than an equality for the reason the
        # agreement figures already carry: `section.footprint` is rounded to two places, so the
        # frame and the solids differ by up to 0.004 ft and rounding one to the other would be
        # OQ 48's error in a new place.
        "bounds": {"min": [round(v, 3) for v in lo], "max": [round(v, 3) for v in hi],
                   "envelope": {"min": [round(v, 3) for v in env_lo],
                                "max": [round(v, 3) for v in env_hi]}},
        "grid": grid,
        "storeys": [{"id": st.get("id"), "index": st.get("index"),
                     "floor_z_ft": st.get("grade_to_floor_ft"),
                     "ceiling_z_ft": (None if st.get("grade_to_floor_ft") is None
                                      or st.get("ceiling_ft") is None
                                      else round(st["grade_to_floor_ft"] + st["ceiling_ft"], 3)),
                     "storey_height_ft": st.get("storey_height_ft"),
                     "source": f"section.storeys[{st.get('index')}]"}
                    for st in (section.get("storeys") or [])],
        "datums": datums,
        "elements": [{"id": b.get("id"), "role": b.get("role"),
                      "rect": {"x_ft": b.get("x_ft"), "y_ft": b.get("y_ft"),
                               "width_ft": b.get("width_ft"), "depth_ft": b.get("depth_ft")}}
                     for b in ((plan.get("footprint") or {}).get("blocks") or
                               [{"id": "main", "role": "main", "x_ft": 0.0, "y_ft": 0.0,
                                 "width_ft": W, "depth_ft": D}])],
        "solids": solids,
        "spaces": spaces,
        "marks": _marks(plan),
        "cut_height_ft": CUT_HEIGHT_FT,
        "not_modelled": states.not_modelled,
        "judgment": states.judgment,
        "provenance_counts": counts,
        "solver": (plan.get("geometry_report") or {}).get("solver"),
        "note": (f"Nothing here is drawn that is not in the record. {n_nm} thing"
                 f"{'' if n_nm == 1 else 's'} the record holds "
                 f"{'is' if n_nm == 1 else 'are'} not modelled; "
                 f"{'it is' if n_nm == 1 else 'they are'} listed, not omitted."),
    }


# ---------------------------------------------------------------- CLI

def _build_from_plan(path, engine="auto", candidates=DEFAULT_CANDIDATES):
    """Returns `(scene, section, error)`.

    The section comes back BESIDE the scene rather than inside it. A first version stashed it
    under a `_section` key for the CLI's convenience, which would have put a key in the record
    that the schema does not admit and that every consumer would have had to know to ignore —
    a private field in a published document. The scene is the document; the section is the
    thing it was measured against; a tuple says so."""
    geometry = _mod("geometry")
    structure = _mod("structure")
    roof_m = _mod("roof")
    elevation = _mod("elevation")
    plan = json.load(open(path))
    placed = geometry.solve(plan, None, candidates, engine=engine)
    if "error" in placed:
        return None, None, placed["error"]
    section = structure.build_section(placed, None, geometry_result=placed)
    if "error" in section:
        return None, None, section["error"]
    roof = roof_m.build_roof(placed, None, section=section)
    if "error" in roof:
        return None, None, roof["error"]
    elev = elevation.build_elevation(placed, None, section=section, roof=roof)
    return build_scene(placed, section, roof, None if "error" in elev else elev), section, None


def agreement(scene, section):
    """The measurement the phase is held to (PRD §9 item 5): does the scene agree with the
    records it was built from? Each number is REPORTED whether or not it is zero, because a
    check that only speaks when it fails cannot be watched for drift.

    The three are not the same kind of claim, and saying so matters:

    - `envelope_vs_slab` compares two things this file derived from ONE rule by two routes
      (the wall boxes, and `export_ifc.slab_boxes`). It should be zero to rounding, and a
      residue means the two readings of the exterior thickness have parted.
    - `rooms_inside_envelope` is a CONTAINMENT, not an equality: every placed room must lie
      within the walls. A negative number is a room outside its own house.
    - `datums_vs_storeys` re-reads the section's own storey heights off the finished record.

    Rounding lives in all three: the wall boxes come from the clear footprint plus twice the
    exterior thickness, the slabs from `slab_boxes`' own arithmetic, and the roof from
    `section.footprint`, which is rounded to two places. So the agreement is a small number
    rather than an exact zero, and the number is printed rather than a tolerance being
    asserted and forgotten.
    """
    def ext(pred):
        xs, ys = [], []
        for s in scene["solids"]:
            if not pred(s):
                continue
            g = s["geometry"]
            if g["type"] == "box":
                o, z = g["origin"], g["size"]
                xs += [o[0], o[0] + z[0]]
                ys += [o[1], o[1] + z[1]]
            elif g["type"] == "prism":
                for a, b in g["polygon"]:
                    xs.append(a)
                    ys.append(b)
        return (min(xs), max(xs), min(ys), max(ys)) if xs else None

    walls = ext(lambda s: s["class"] == "wall" and s.get("face"))
    slabs = ext(lambda s: s["class"] == "slab")
    out = {}
    if walls and slabs:
        out["envelope_vs_slab_ft"] = round(max(abs(a - b) for a, b in zip(walls, slabs)), 4)
    rooms = [p for sp in scene["spaces"] for p in sp["geometry"]["polygon"]]
    if walls and rooms:
        out["rooms_inside_envelope_ft"] = round(min(
            [min(p[0] - walls[0], walls[1] - p[0]) for p in rooms] +
            [min(p[1] - walls[2], walls[3] - p[1]) for p in rooms]), 4)
    d = {x["class"]: x["z_ft"] for x in scene["datums"]}
    worst = 0.0
    for st in section.get("storeys") or []:
        z = st.get("grade_to_floor_ft")
        if z is None:
            continue
        got = next((x["z_ft"] for x in scene["datums"] if x["id"] == f"floor-{st['id']}"), None)
        if got is not None:
            worst = max(worst, abs(got - z))
    out["datums_vs_storeys_ft"] = round(worst, 4)
    return out


def _report(scene, section=None):
    """The §9 measurement contract: what this package is held to, before and after."""
    by_class = {}
    for s in scene["solids"]:
        by_class[s["class"]] = by_class.get(s["class"], 0) + 1
    print(f"scene {scene['plan_id']} · {scene['style']}")
    print(f"  solids {len(scene['solids'])}: " +
          ", ".join(f"{k} {v}" for k, v in sorted(by_class.items())))
    print(f"  spaces {len(scene['spaces'])}   datums {len(scene['datums'])}")
    print(f"  not modelled {len(scene['not_modelled'])}: " +
          "; ".join(sorted({n['class'] for n in scene['not_modelled']})))
    print(f"  judgment {len(scene['judgment'])}")
    print(f"  provenance {scene['provenance_counts']}")
    if section is not None:
        ag = agreement(scene, section)
        print("  agreement " + ", ".join(f"{k} {v}" for k, v in sorted(ag.items())))
    print(f"  payload {len(json.dumps(scene))} bytes")
    print(f"  {scene['note']}")


def selftest():
    """Run inside `validate.py` rather than as a 51st check, so `TOTAL_CHECKS` does not move
    (WP-11.6's precedent for a check that goes inside an existing checker)."""
    bad = 0
    for name in ("tidewater-georgian-careful", "spec-builder-colonial"):
        scene, section, err = _build_from_plan(os.path.join(ROOT, "plans", f"{name}.json"),
                                               engine="heuristic")
        if err:
            print(f"FAIL scene {name}: {err}", file=sys.stderr)
            bad += 1
            continue
        ag = agreement(scene, section) if section else {}
        if ag.get("rooms_inside_envelope_ft", 0) < 0:
            print(f"FAIL scene {name}: a placed room lies outside the envelope "
                  f"({ag['rooms_inside_envelope_ft']} ft)", file=sys.stderr)
            bad += 1
        ids = [s["id"] for s in scene["solids"]]
        if len(ids) != len(set(ids)):
            print(f"FAIL scene {name}: duplicate solid ids", file=sys.stderr)
            bad += 1
        for s in scene["solids"]:
            if not s.get("source", {}).get("record") or not s.get("kind"):
                print(f"FAIL scene {name}: {s['id']} carries no source or no kind",
                      file=sys.stderr)
                bad += 1
                break
        print(f"  {name}: {len(scene['solids'])} solid(s), {len(scene['spaces'])} space(s), "
              f"{len(scene['not_modelled'])} not modelled, agreement "
              + ", ".join(f"{k} {v}" for k, v in sorted(ag.items())))
    print("OK — scene" if not bad else f"FAIL — scene ({bad})")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("plan", help="a plan record, or the word 'selftest'")
    ap.add_argument("--engine", default="auto", choices=["auto", "cp", "heuristic"])
    ap.add_argument("--candidates", type=int, default=DEFAULT_CANDIDATES)
    ap.add_argument("--out", help="write the scene record here")
    a = ap.parse_args()
    if a.plan == "selftest":
        return selftest()
    scene, section, err = _build_from_plan(a.plan, engine=a.engine, candidates=a.candidates)
    if err:
        print(f"could not build a scene: {err}", file=sys.stderr)
        return 1
    _report(scene, section)
    if a.out:
        with open(a.out, "w") as fh:
            json.dump(scene, fh, indent=1)
        print(f"  wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
