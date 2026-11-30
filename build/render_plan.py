#!/usr/bin/env python3
"""Render a plan record with geometry to SVG. The drawing is a render of the data — if a
dimension is wrong the picture is wrong in the same way, which is the point."""
import json, os, importlib.util, math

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
C = _mod("plan_check", f"{ROOT}/build/plan_check.py").load_corpus()
DISC = _mod("disclosures", f"{ROOT}/build/disclosures.py")
HEARTH = _mod("hearths", f"{ROOT}/build/hearths.py")

_PARTIS = None
def _partis():
    """The parti records, by id, read once -- `disclosures.style_disagreement` uses them to
    ask whether the parti a plan names lists the style it is being judged as. Read lazily and
    cached because most sheets never carry a `parti` and a glob per render is a glob per
    render."""
    global _PARTIS
    if _PARTIS is None:
        import glob as _glob
        _PARTIS = {}
        for f in sorted(_glob.glob(f"{ROOT}/partis/*.json")):
            try:
                rec = json.load(open(f))
                _PARTIS[rec["id"]] = rec
            except Exception:
                continue
    return _PARTIS

SS = _mod("sheet_style", f"{ROOT}/build/sheet_style.py")

# The palette is build/sheet_style.py's now -- ONE spelling, not four. It carried a verbatim
# copy of the same ten-key dict, under a comment saying the duplication was the price of every
# build/*.py module being loadable standalone; modcache.load answers that, and the copies were
# the reason a colour could be changed in one renderer and not in its neighbours. `DARK` is
# byte-for-byte what stood here, proved over all ten sheets corpus.drawing() produces.
PAL = SS.DARK
FILL = SS.DARK_FILL

# ---------------------------------------------------------------- room lettering
# A room's name has to fit in the room. Until 26 Aug 2026 this renderer set every name
# on one line at 9.5px whatever the room's width, so a name wider than its room ran
# through the walls on both sides -- and the small-room branch answered that by printing
# `nm[:9]`, which does not shorten a name, it amputates one: "Butler's Pantry" was drawn
# "Butler's " and read as the room's actual name. The rule now is the draughtsman's:
# break the name across lines first, shrink it only as far as it stays readable, turn it
# to run with the room where the room is a slot, and never truncate it.
#
# Widths are ESTIMATED -- this renderer has no font metrics, and an estimate that is
# occasionally a few percent wide is a label with a little air around it, where the old
# fixed size was a label through a wall. The advances below are for the sans face the
# sheet sets its names in; the dimension line is monospaced and measures exactly.
# THE ADVANCE WIDTHS OF THE FACE THIS SHEET IS ACTUALLY SET IN (WP-11.5). The table below
# is the estimate that stood while the sheet carried no font -- five branches, one number
# for every capital -- and it is kept, because a tree with no committed asset still has to
# fit a label. `sheet_style.advance_widths()` is the measured alternative, read off the
# subset's own `hmtx`, and the difference is not decorative: EB Garamond's `I` is 0.34 em
# where the estimate says 0.28, its `W` 0.916 where the estimate says 0.86, and its `.` 0.23
# where the estimate says 0.28. `workbench/app/src/sheet/label.js` has measured the real
# glyphs in a canvas since WP-5.2; this is the Python side finally doing the same thing.
_WIDTHS = None


def _widths():
    global _WIDTHS
    if _WIDTHS is None:
        _WIDTHS = SS.advance_widths() or {}
    return _WIDTHS


def _adv(ch):
    w = _widths().get(ch)
    if w is not None:
        return w
    if ch in "iljI.,:;'|!": return 0.28
    if ch in "ft()[]r ": return 0.36
    if ch in "mwMW": return 0.86
    if ch.isupper() or ch.isdigit(): return 0.66
    return 0.53

# THE STANDARD'S OWN `--tr-room`, AND IT HAS TO ENTER THE FIT. Room names are set in
# letterspaced roman capitals -- `.3em` between every pair of letters -- which on a
# twelve-character name is three and a half more ems of width than the glyphs themselves.
# A fitter blind to it computes a size for a label a third narrower than the one it draws,
# which is the label-through-the-wall defect of 26 Aug 2026 arriving by a new road.
ROOM_TRACK = 0.30


def _text_w(text, size, mono=False, track=0.0):
    glyphs = 0.60 * len(text) if mono else sum(_adv(c) for c in text)
    # SVG puts the spacing after the LAST glyph too, which is why the caller nudges a
    # centred label right by half a track; the width it occupies is len(text) tracks.
    return size * (glyphs + track * len(text))

def _balance(words, n, track=0.0):
    """Split words into exactly n lines so the widest line is as narrow as it can be."""
    if n == 1: return [" ".join(words)]
    if n > len(words): return None
    best = None
    def walk(depth, start, cuts):
        nonlocal best
        if depth == n - 1:
            lines, prev = [], 0
            for c in cuts: lines.append(" ".join(words[prev:c])); prev = c
            lines.append(" ".join(words[prev:]))
            widest = max(_text_w(l, 1.0, track=track) for l in lines)
            if best is None or widest < best[0]: best = (widest, lines)
            return
        for c in range(start + 1, len(words) - (n - 2 - depth)):
            walk(depth + 1, c, cuts + [c])
    walk(0, 0, [])
    return best[1] if best else None

# The exhaustive split is C(W-1, n-1) arrangements, each costed over all W words -- O(W^3)
# at n=3. For a room name that is nothing; for a hostile one it is a CPU bomb, and a plan
# record arrives over HTTP from anyone who can reach /api/drawings. Measured here: 400
# words took 9.2 s, 800 took 73 s, and nothing in the schema bounds a room's name. Beyond
# MAX_WORDS the name is set as it stands rather than balanced -- it is still drawn whole,
# still shrunk to fit, and no longer worth a minute of somebody's server.
MAX_WORDS = 12

# MAX_WORDS bounds how many ARRANGEMENTS are searched. It does not bound how much text each
# arrangement is costed over, and _text_w walks every character of every line for each of the
# C(11,2)=55 arrangements a 12-word name still gets. So the 73-second bomb closed and a
# quieter one stayed open: measured here, twelve words of a thousand characters cost 74 ms and
# twelve words of twenty thousand cost 1466 ms — per room, with room count unbounded by the
# schema, on one POST /api/drawings.
#
# The cap is on the SEARCH, not on the text, because the rule above the function holds: a name
# is drawn whole or not at all. Past MAX_CHARS the name takes the same pre-chunked path a
# too-many-words name takes — still complete, still shrunk to fit, no longer costed 55 times.
MAX_CHARS = 400

def _fit_lines(text, max_w, max_h, preferred, floor, lead=1.2, max_lines=3, track=0.0):
    """(lines, size) for `text` inside max_w x max_h. The floor is a floor, not a
    target: a name that will not fit at it is still drawn, cramped and complete,
    because a reader can see cramped and cannot see truncated."""
    words = [w for w in str(text).split() if w]
    if not words: return None
    if len(words) > MAX_WORDS or sum(len(w) for w in words) > MAX_CHARS:
        # chunked into max_lines runs rather than balanced: linear, and a name this long
        # has no good arrangement anyway
        k = -(-len(words) // max_lines)
        words = [" ".join(words[i:i + k]) for i in range(0, len(words), k)]
    best = None
    for n in range(1, min(max_lines, len(words)) + 1):
        lines = _balance(words, n, track)
        if not lines: continue
        widest = max(_text_w(l, 1.0, track=track) for l in lines)
        size = min(preferred, max_w / widest if widest else preferred,
                   max_h / (n * lead) if n else preferred)
        if best is None or size > best[1]: best = (lines, size)
        if size >= preferred - 1e-6: break
    if best is None: return None
    return best[0], max(floor, best[1])

# One column of the record table, in sheet pixels. A floor rather than a share of the width:
# the widest row is a room name plus two dimension pairs and a percentage, and three columns of
# a narrow plate would run them into each other.
TABLE_COL_W = 260.0
# The clear space between one record-table column and the next. The pitch is the widest row
# PLUS this, so a reader can tell where one entry ends and the next begins; 260 is the floor
# the pitch may never fall below, not the pitch itself.
TABLE_COL_GUTTER = 14.0


def _fmt(x):
    ft = int(x); inch = round((x-ft)*12)
    if inch == 12: ft += 1; inch = 0
    return f"{ft}'-{inch}\"" if inch else f"{ft}'"


def _room_label(r, g, wall, scale, working, diverged_ids):
    """The room label's whole layout, in ONE place: what it says (name, dimension line, void
    tail, the ∗) and how it is fitted (lines, sizes, turned or flat), plus the extent of ink
    it occupies. Lifted out of the label loop by WP-13.2 so the furniture key can know where
    the name is WITHOUT a second account of the fit -- the key is placed before any plate is
    drawn, and the alternative was to re-derive `lay()` beside it, which is the second spelling
    this file forbids. The loop calls this and draws; `furniture_key_plan` calls this and
    avoids. Returns None where the room is too small to carry a name at all."""
    x, y, w, h = g["x_ft"], g["y_ft"], g["width_ft"], g["depth_ft"]
    nm = (r.get("name") or r["id"]).upper()
    # the label sits INSIDE the room, clear of the partitions that bound it, so the
    # box is the room less half a partition on each side
    inset = wall["partition_in"] / 12.0 * scale
    bw, bh = w*scale - inset - 6, h*scale - inset - 5
    if bw <= 4 or bh <= 5: return None
    tail = ""
    if g.get("void"):
        tail = "roofed, unheated" if g["void"].get("roofed") else "open to sky"
    # ∗ — DRAWN at a size the record does not declare. It is NOT part of `dim`, and
    # that is the point: tests/test_drawn_labels.py freezes this line because OQ 55's
    # void disclosure once rode on it, and anything that LENGTHENS the string shrinks
    # the fitted size until the dimension drops out of every narrow room.
    star = "∗" if (working and r["id"] in diverged_ids) else ""
    dim = f'{_fmt(min(w,h))} x {_fmt(max(w,h))} · {g["area_sf"]} sf'
    show_dim = working

    def lay(box_w, box_h):
        tsize = min(6.5, box_w / (0.60 * len(tail))) if tail else 0
        tsize = max(4.6, tsize) if tail else 0
        dsize = min(8.0, box_w / (0.60 * len(dim))) if show_dim else 0
        want = show_dim and dsize >= 5.6 and box_h >= 26 + (tsize * 1.5 if tail else 0)
        reserve = (dsize * 1.5 if want else 0) + (tsize * 1.5 if tail else 0)
        fit = _fit_lines(nm, box_w, box_h - reserve, 11.0, 6.0, track=ROOM_TRACK)
        if not fit: return None
        lines, size = fit
        show = want and size >= 7.0
        return lines, size, (dsize if show else None), tsize, \
            len(lines) * size * 1.2 + (dsize * 1.5 if show else 0) \
            + (tsize * 1.5 if tail else 0)

    flat = lay(bw, bh)
    turned = lay(bh, bw) if h > w * 1.3 else None
    use = turned if (turned and (not flat or turned[1] > flat[1] * 1.15)) else flat
    if not use: return None
    lines, size, dsize, tsize, block = use
    # the ink's extent, as the fitter estimated it: the widest of the name's lines, the
    # dimension line and its ∗, and the tail; the block's height; swapped for a turned label
    ink_w = max(_text_w(ln, size, track=ROOM_TRACK) for ln in lines)
    if dsize:
        ink_w = max(ink_w, _text_w(dim, dsize, mono=True) + (0.9 * dsize if star else 0))
    if tail:
        ink_w = max(ink_w, _text_w(tail, tsize, mono=True))
    ink_h = block
    if use is turned:
        ink_w, ink_h = ink_h, ink_w
    return {"lines": lines, "size": size, "dsize": dsize, "tsize": tsize, "block": block,
            "turned": use is turned, "star": star, "dim": dim, "tail": tail,
            "ink_w": ink_w, "ink_h": ink_h}


# ---------------------------------------------------------------- the furniture key (WP-13.2)
# EVERY FURNITURE MARK CARRIES ITS NAME ON THE PLATE. Until this package a furniture mark was
# a rectangle with a <title> tooltip -- invisible in print, in a PDF and on the sheet Lucas
# read, where fifty-six of fifty-six placed items were unnamed. What a draughtsman does is a
# numeral on the mark and a key. Every item this plate draws takes a small numeral inside
# its own rectangle (or beside it, on the room side, where the rectangle is too thin to hold
# one), and the room carries a KEY: one line per item, the numeral and the item's own name AS
# RECORDED, whole and never abbreviated, in the mono face the schedule is set in, in a clear
# corner of the room. The fitter chooses the corner and the size, flat first and turned only
# where turning earns a materially larger letter -- the room labels' own rule. Where no
# corner of the room can hold the key at the smallest legible size, flat or turned, the key
# goes to the margin schedule under the room's name, and that is a REFUSAL the plate states
# rather than a silence. The <title> tooltips stay on the marks. Fixtures get the same
# treatment, in the same numbering, because a reader does not care which pass drew a basin.
KEY_PREFERRED_PX = 6.0   # never larger than a room name at its own floor (`_fit_lines`, 6.0)
KEY_FLOOR_PX = 4.6       # the smallest lettering this sheet already sets: the void tail's floor
KEY_LEAD = 1.25
KEY_PAD_PX = 3.0         # air between the key and the wall body, and between it and other ink
NUMERAL_PX = 5.5         # the numeral on the mark; beside the mark where the mark cannot hold it

_COUNT_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
                "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}


def key_count(name):
    """A count the RECORD states in an item's own name, read by a closed rule and never
    guessed: 'pair' is two; a name that opens with a number word or a numeral is that many,
    UNLESS it states a band ('six to eight side chairs') or joins a second item ('two chairs
    and a table'), in which case it is unjudged. None is unjudged and never one. The key line
    carries the name whole, so the record's own words -- 'pair', 'seats 4', 'six to eight' --
    reach the reader whatever this returns; this is the machine-readable half, published as
    `data-count` on the line where the record states no `of` of its own. Until WP-13.6 a
    mark was drawn ONCE whatever the count
    (`oq/a-furniture-footprint-is-sometimes-one-and-sometimes-the-group`); a catalogue item
    authored `footprint_of: piece` with a `count` is drawn that many times now, the entries
    carry `piece`/`of`, and the key names the type once with the number drawn (`key_lines`)
    rather than once per piece -- which is how a draughtsman keys a set of chairs, and what
    lets one numeral stand on every piece."""
    words = [w.strip(",.;:()/'\"") for w in (name or "").lower().split()]
    words = [w for w in words if w]
    if not words: return None
    if "pair" in words: return 2
    if "to" in words or "and" in words: return None
    if words[0] in _COUNT_WORDS: return _COUNT_WORDS[words[0]]
    if words[0].isdigit(): return int(words[0])
    return None


def _key_groups(room):
    """[(numeral, [entries], kind)] for every mark this plate draws in `room`, numbered in
    drawing order -- the wet fixtures first, because the fixture pass draws first, then the
    furniture. An unplaced fixture and a furniture entry with no marks are not on the plate
    and take no numeral: a numeral for a thing that is not drawn would be a key to nothing.

    THE PIECES OF ONE COUNTED ITEM SHARE A NUMERAL (WP-13.6): consecutive drawn entries of one
    item carrying `piece` -- the two nightstands, the eight chairs a table seats -- are ONE
    key line and one numeral, stood on every piece, which is how a draughtsman keys a set and
    what keeps a dining room's key eight lines shorter than its chairs."""
    out, n = [], 0
    for f in (room.get("fixture_layout") or []):
        if f.get("unplaced") or f.get("x_ft") is None: continue
        n += 1
        out.append((n, [f], "fixture"))
    for f in (room.get("furniture_layout") or []):
        if not f.get("marks"): continue
        if out and out[-1][2] == "furniture" and f.get("piece") and out[-1][1][0].get("piece") \
                and out[-1][1][0].get("item") == f.get("item"):
            out[-1][1].append(f)
            continue
        n += 1
        out.append((n, [f], "furniture"))
    return out


def key_entries(room):
    """(numeral, entry, kind) per key line -- the FIRST piece of a counted item stands for
    the group, and `key_pieces` gives every piece under that numeral."""
    return [(n, fs[0], kind) for n, fs, kind in _key_groups(room)]


def key_pieces(room):
    """{numeral: [every drawn piece]} -- the rectangles a numeral stands on."""
    return {n: fs for n, fs, _kind in _key_groups(room)}


def key_suffix(f, drawn):
    """What a counted item's key line says after its name: ` xN` for the N pieces drawn, or
    ` xK OF N` where the record asked for N and only K could be seated -- so the plate says
    the shortfall in the line a reader looks at, and not only in the schedule's count."""
    of = f.get("of")
    if not f.get("piece") or not of:
        return ""
    return f" x{drawn}" if drawn >= of else f" x{drawn} OF {of}"


def key_lines(entries, pieces=None):
    """One line per entry: the numeral and the item's name as recorded, whitespace
    normalised, set in capitals like everything else lettered on this sheet, and for a counted
    item the number of pieces drawn (`key_suffix`). Never abbreviated: a key that shortens a
    name is a key to a different item. `pieces` is `key_pieces(room)`; without it a counted
    entry is keyed as the one piece handed in."""
    out = []
    for n, f, _kind in entries:
        drawn = len((pieces or {}).get(n) or [f])
        out.append(f'{n} {" ".join(str(f["item"]).split()).upper()}{key_suffix(f, drawn)}')
    return out


def key_block_px(lines, size, lead=KEY_LEAD):
    """(width, height) of a key block in sheet px, flat, in the mono face."""
    return (max(_text_w(ln, size, mono=True) for ln in lines), len(lines) * size * lead)


def _clear(box, obstacles, pad):
    x0, y0, x1, y1 = box
    for ox0, oy0, ox1, oy1 in obstacles:
        if x0 < ox1 + pad and x1 > ox0 - pad and y0 < oy1 + pad and y1 > oy0 - pad:
            return False
    return True


def clear_floor(room_px, bands_px):
    """The room's box less the wall bodies drawn on its edges: an interior band is centred on
    the shared line and takes half its thickness from this room, so the FLOOR a key may stand
    on starts inside it. Each side is shrunk by the deepest band intruding on it; a band that
    only touches (the exterior envelope, drawn outward) shrinks nothing. Bands are read here
    rather than listed among the obstacles because every corner of every room has one, and a
    corner tried flush to the room's edge would be refused by its own wall every time."""
    x0, y0, x1, y1 = room_px
    left = right = top = bottom = 0.0
    for bx0, by0, bx1, by1 in bands_px:
        # the part of the band inside the room: a thin VERTICAL strip is a wall on the left
        # or right, a thin HORIZONTAL one a wall on the top or bottom -- decided by the
        # strip's own shape, because a band along the top of a room also crosses its left
        # edge and would otherwise read as a wall the whole width of the room
        ox0, oy0, ox1, oy1 = max(bx0, x0), max(by0, y0), min(bx1, x1), min(by1, y1)
        if ox1 <= ox0 or oy1 <= oy0:
            continue                                   # touching or clear: no intrusion
        if (ox1 - ox0) < (oy1 - oy0):                  # vertical strip
            if ox0 <= x0 + 1e-6: left = max(left, ox1 - x0)
            if ox1 >= x1 - 1e-6: right = max(right, x1 - ox0)
        else:                                          # horizontal strip
            if oy0 <= y0 + 1e-6: top = max(top, oy1 - y0)
            if oy1 >= y1 - 1e-6: bottom = max(bottom, y1 - oy0)
    return (x0 + left, y0 + top, x1 - right, y1 - bottom)


# A key may be pushed off its corner by the marks that stand there: a sofa in the corner of
# the drawing room, a bookcase down the wall. The push is a short search -- at most this
# many positions tried per corner -- from the corner inward, nearest first, so the key sits
# against whatever it had to clear rather than somewhere plausible in the middle of the room.
KEY_PUSH_STATES = 48


def _place(corner, bw, bh, floor_px, obstacles, pad):
    """The nearest clear position to `corner` for a bw x bh block, pushed inward past the
    obstacles in its way, or None. Returns (x0, y0, distance from the corner)."""
    rx0, ry0, rx1, ry1 = floor_px
    sx = 1 if corner[1] == "W" else -1              # the direction "inward" along x
    sy = 1 if corner[0] == "N" else -1
    start = (rx0 if sx > 0 else rx1 - bw, ry0 if sy > 0 else ry1 - bh)
    seen, frontier = {start}, [start]
    tried = 0
    while frontier and tried < KEY_PUSH_STATES:
        frontier.sort(key=lambda p: abs(p[0] - start[0]) + abs(p[1] - start[1]))
        x0, y0 = frontier.pop(0)
        tried += 1
        if x0 < rx0 - 1e-6 or y0 < ry0 - 1e-6 or x0 + bw > rx1 + 1e-6 or y0 + bh > ry1 + 1e-6:
            continue
        hit = None
        for o in obstacles:
            if x0 < o[2] + pad and x0 + bw > o[0] - pad and y0 < o[3] + pad and y0 + bh > o[1] - pad:
                hit = o
                break
        if hit is None:
            return (x0, y0, abs(x0 - start[0]) + abs(y0 - start[1]))
        # push past the obstacle along either axis, away from the corner
        nx = (hit[2] + pad) if sx > 0 else (hit[0] - pad - bw)
        ny = (hit[3] + pad) if sy > 0 else (hit[1] - pad - bh)
        for cand in ((nx, y0), (x0, ny)):
            cand = (round(cand[0], 3), round(cand[1], 3))
            if cand not in seen:
                seen.add(cand)
                frontier.append(cand)
    return None


def fit_key(room_px, obstacles, lines, preferred=KEY_PREFERRED_PX, floor=KEY_FLOOR_PX,
            lead=KEY_LEAD, pad=KEY_PAD_PX):
    """Where a room's key goes -- or None, and None is a refusal the caller must state.

    `room_px` is the room's clear FLOOR (x0, y0, x1, y1), y down -- the room less the wall
    bodies on its edges (`clear_floor`); `obstacles` are boxes in the same frame the key may
    not cover -- the marks, the fixtures, the breast, the stair, the door swings as drawn, and
    the room's own label. At every size from the preferred down to the floor the four corners
    are tried, each pushed inward past whatever stands in it (`_place`), and the nearest
    clear place at the largest size wins; a TURNED key (read from the foot of the sheet, as
    a room name turned to run with a slot room is) is taken only where it earns a materially
    larger letter or where nothing flat fits at all -- the same rule the room labels are held
    to. Returns {corner, turned, size, x0, y0, x1, y1} or None."""
    rx0, ry0, rx1, ry1 = room_px
    rx0, ry0, rx1, ry1 = rx0 + pad, ry0 + pad, rx1 - pad, ry1 - pad
    if rx1 <= rx0 or ry1 <= ry0 or not lines:
        return None
    steps = int(round((preferred - floor) / 0.2))
    sizes = [round(preferred - 0.2 * k, 2) for k in range(steps + 1)]

    def _try(turned):
        for size in sizes:
            bw, bh = key_block_px(lines, size, lead)
            if turned:
                bw, bh = bh, bw
            if bw > rx1 - rx0 or bh > ry1 - ry0:
                continue
            best = None
            for corner in ("NW", "NE", "SW", "SE"):
                got = _place(corner, bw, bh, (rx0, ry0, rx1, ry1), obstacles, pad)
                if got and (best is None or got[2] < best[1][2]):
                    best = (corner, got)
            if best:
                corner, (x0, y0, _d) = best
                return {"corner": corner, "turned": turned, "size": size,
                        "x0": x0, "y0": y0, "x1": x0 + bw, "y1": y0 + bh}
        return None

    flat = _try(False)
    turned = _try(True)
    if turned and (not flat or turned["size"] > flat["size"] * 1.15):
        return turned
    return flat


def numeral_at(item_px, wall_side, n, room_px, size=NUMERAL_PX, avoid=()):
    """Where an item's numeral goes: centred INSIDE its own rectangle where the rectangle can
    hold it, else BESIDE it on the room side -- off the wall the item was seated against, or
    above a freestanding one -- so the numeral stands on the floor and not in the wall. A
    beside-numeral that would leave the room is put on the opposite side instead. `avoid`
    lists ink the numeral should not sit on -- the room's own label, which is drawn OVER a
    freestanding table at the room's centre -- and an inside-numeral that would land on it
    goes beside the mark instead, where a clear side exists; where none does it stays inside,
    because the mark is the one place a numeral can never be read as somebody else's.
    Returns (x, y_baseline, text-anchor, size, box)."""
    x0, y0, x1, y1 = item_px
    dw = _text_w(str(n), size, mono=True)
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    inside = None
    if (x1 - x0) >= dw + 2.0 and (y1 - y0) >= size + 1.0:
        inside = (cx, cy + 0.35 * size, "middle", size,
                  (cx - dw / 2, cy - 0.5 * size, cx + dw / 2, cy + 0.5 * size))
        if _clear(inside[4], avoid, 0.0):
            return inside
    pad = 1.5

    def below():   # seated on the north wall: the room is below it (y down)
        by = y1 + pad + 0.75 * size
        return (cx, by, "middle", size, (cx - dw / 2, y1 + pad, cx + dw / 2, by + 0.25 * size))

    def above():   # seated on the south wall, or freestanding
        by = y0 - pad - 0.25 * size
        return (cx, by, "middle", size, (cx - dw / 2, by - 0.75 * size, cx + dw / 2, y0 - pad))

    def right():   # seated on the west wall
        return (x1 + pad, cy + 0.35 * size, "start", size,
                (x1 + pad, cy - 0.5 * size, x1 + pad + dw, cy + 0.5 * size))

    def left():    # seated on the east wall
        return (x0 - pad, cy + 0.35 * size, "end", size,
                (x0 - pad - dw, cy - 0.5 * size, x0 - pad, cy + 0.5 * size))

    order = {"N": (below, above), "S": (above, below), "W": (right, left),
             "E": (left, right)}.get(wall_side, (above, below))
    rx0, ry0, rx1, ry1 = room_px
    for cand in order:
        c = cand()
        bx0, by0, bx1, by1 = c[4]
        if bx0 >= rx0 and by0 >= ry0 and bx1 <= rx1 and by1 <= ry1 and _clear(c[4], avoid, 0.0):
            return c
    return inside or order[0]()


def furniture_key_plan(levels, level_openings, level_bands, plan, wall, W, H, scale, working,
                       diverged_ids):
    """Every room's furniture key, fitted or refused to the margin, BEFORE the sheet is sized:
    the margin schedule's height is fixed before any plate is drawn, and a refusal that
    arrives after that has nowhere to go but off the canvas.

    Returns (plan, margin). `plan[i][room_id]` carries the entries, the key lines, each
    numeral's place and the key's placement (or None); `margin` is [(room label, lines)] for
    every room no corner of which holds its key, in level order. Everything is in the ROOM'S
    OWN frame -- px from its NW corner, y down -- so nothing here depends on where the plate
    lands, and the drawing pass adds the plate's origin and nothing else."""
    st = plan.get("stair") or {}
    out, margin = [], []
    for i, lv in enumerate(levels):
        here = {}
        op = level_openings[i]
        # every door leaf on this level sweeps a square of its own width, AS DRAWN -- the same
        # `swing_positive` the leaf is drawn from, so the key avoids the arc the reader sees
        swings = []
        for d in op["interior"]:
            w_, hw, at, pos = d["width_ft"], d["width_ft"] / 2.0, d["at_ft"], d["pos_ft"]
            if d["horiz"]:
                swings.append((pos - hw, at, w_, w_) if d["swing_positive"] else (pos - hw, at - w_, w_, w_))
            else:
                swings.append((at, pos - hw, w_, w_) if d["swing_positive"] else (at - w_, pos - hw, w_, w_))
        for d in op["exterior"]:
            wl, p_, w_ = d["wall"], d["at_ft"], d["width_ft"]
            horiz = wl in ("S", "N")
            e = d.get("edge_ft")
            if e is None:
                e = (0.0 if wl == "S" else H) if horiz else (0.0 if wl == "W" else W)
            if horiz:
                swings.append((p_ - w_ / 2.0, e if wl == "S" else e - w_, w_, w_))
            else:
                swings.append((e if wl == "W" else e - w_, p_ - w_ / 2.0, w_, w_))
        stair_rects = []
        if st and (st.get("level") or 0) == i:
            stair_rects = [st["well"]] if st.get("well") else list(st.get("flights") or [])
        for r in lv["rooms"]:
            g = r.get("geometry")
            if not g or g.get("void"):
                continue
            entries = key_entries(r)
            if not entries:
                continue
            x, y, w, h = g["x_ft"], g["y_ft"], g["width_ft"], g["depth_ft"]

            def loc(mx, my, mw, mh):
                return ((mx - x) * scale, (y + h - my - mh) * scale,
                        (mx + mw - x) * scale, (y + h - my) * scale)

            room_px = (0.0, 0.0, w * scale, h * scale)
            pieces = key_pieces(r)
            obstacles = [loc(f["x_ft"], f["y_ft"], f["width_ft"], f["depth_ft"])
                         for n, _f, _k in entries for f in pieces[n]]
            for hh in (r.get("hearth") or []):
                b = HEARTH.breast(r, hh)
                if b and not b.get("undrawable"):
                    obstacles.append(loc(b["x_ft"], b["y_ft"], b["width_ft"], b["depth_ft"]))
            for rect in stair_rects:
                obstacles.append(loc(rect["x_ft"], rect["y_ft"], rect["width_ft"], rect["depth_ft"]))
            for sw in swings:
                obstacles.append(loc(*sw))
            floor_px = clear_floor(room_px, [loc(bd["x_ft"], bd["y_ft"], bd["width_ft"], bd["depth_ft"])
                                             for bd in level_bands[i]])
            lab = _room_label(r, g, wall, scale, working, diverged_ids)
            label_box = []
            if lab:
                cx, cy = w * scale / 2.0, h * scale / 2.0
                label_box = [(cx - lab["ink_w"] / 2.0, cy - lab["ink_h"] / 2.0,
                              cx + lab["ink_w"] / 2.0, cy + lab["ink_h"] / 2.0)]
                obstacles.extend(label_box)
            numerals = []
            for n, _f, _kind in entries:
                for f in pieces[n]:          # one numeral on EVERY piece of a counted item
                    nb = numeral_at(loc(f["x_ft"], f["y_ft"], f["width_ft"], f["depth_ft"]),
                                    f.get("wall"), n, room_px, avoid=label_box)
                    numerals.append((n, nb))
                    obstacles.append(nb[4])
            lines = key_lines(entries, pieces)
            fit = fit_key(floor_px, obstacles, lines)
            here[r["id"]] = {"entries": entries, "lines": lines, "numerals": numerals, "fit": fit}
            if fit is None:
                margin.append(((r.get("name") or r["id"]).upper(), lines))
        out.append(here)
    return out, margin

# ---------------------------------------------------------------- the wall as a body
# WHAT CHANGED AND WHY. Until this package every wall on this sheet was a single stroke --
# `.wl` at 2.2 px for a room outline, 1 px for a partition -- and the word "thickness" did not
# appear in this file. A plan drawn that way has no figure-ground, so the reader was given room
# fills to tell rooms apart instead: seven washes keyed on what a room is FOR. That is a
# classification, not a drawing, and Graphic Standard No. 1 forbids it in as many words --
# "Duties are exclusive ... Color names things; it never outlines them."
#
# NOTHING HERE IS INVENTED. build/structure.py has computed all three thicknesses since WP-3.1
# and no drawing had ever read one: `wall_thickness(plan)` reads the plan's own
# `declared.construction_type` against construction/wall-assemblies.json (the Tidewater house
# declares `solid-masonry-two-wythe`, so 15.5 / 11.0 / 4.5 in), and `wall_lines()` +
# `bearing_lines()` return every segment on a level already tagged exterior, bearing or
# partition with its reason in its own `why`. So the sheet can now say which walls CARRY --
# a fact the record has held since WP-3.1 and no plate has ever shown.
#
# THE ROOMS ARE CLEAR EXTENTS AND THE PLACEMENT CARRIES NO WALL BANDS. `geometry.py` tiles the
# footprint exactly -- 2,405 sf of programme in a 2,405 sf block, the rooms covering 97.6% of
# it -- so the placement leaves no room for a wall to stand in. The exterior band is therefore
# drawn OUTWARD from the block, which is what `structure.outside_to_outside_footprint()`
# already means by "rooms keep clear dimensions while the footprint becomes outside-to-
# outside"; an interior band is drawn CENTRED on the shared line, taking half its thickness
# from each of the two rooms. A room's stated figure stays the record's and is NOT adjusted to
# match: the drawing shows a wall the placement does not allow for, and the sheet's own
# schedule says so rather than the label quietly changing under the reader. That is
# `oq/the-placement-carries-no-wall-bands`, and it belongs to the geometry layer.

def _wall_axis(wall, W, H):
    """structure.wall_lines()'s convention: "x" is a VERTICAL wall (constant x), "y" a
    horizontal one. Getting this backwards plants a wall's position into the other axis's
    list, which is the silent-span bug that file's own comment records."""
    if wall == "S": return ("y", 0.0)
    if wall == "N": return ("y", H)
    if wall == "W": return ("x", 0.0)
    return ("x", W)


def opening_gaps(op, W, H):
    """Every opening on this level as (axis, position_ft, lo_ft, hi_ft).

    A wall is a body now, so an opening is a HOLE in it and not a mark laid over a line. The
    spans come from `derive_openings` -- the same call the leaves and sills are drawn from, so
    a gap and the door that sits in it cannot disagree about where the opening is. That was
    the whole of WP-6.1's finding one level up: two passes that never looked at each other put
    a window and a door on the same coordinate."""
    gaps = []
    for d in op["interior"]:
        half = d["width_ft"] / 2.0
        gaps.append(("y" if d["horiz"] else "x", d["at_ft"], d["pos_ft"] - half, d["pos_ft"] + half))
    # AN EXTERIOR OPENING IS CUT OUT OF ITS OWN ELEMENT'S WALL (WP-14.4). This read
    # `_wall_axis(wall, W, H)` -- the FOOTPRINT's face -- for every exterior door and window, so on
    # the one shipped plan with a dependency the frames were drawn at the room's own face (WP-11.14
    # gave `_frame` the `edge_ft` the record carries) and the HOLE was cut at the main block's: the
    # dependency's kitchen windows stood on an uncut wall, and a hyphen door opened a 2.8 ft break
    # in the main block's west wall where the record places nothing. `edge_ft` is the room's own
    # element face, and on a one-rectangle house it is the footprint's face exactly -- so the
    # fifteen one-rectangle plans are unmoved by construction. WP-11.14's defect, surviving in the
    # one derivation it did not reach.
    for d in op["exterior"]:
        axis, pos = _wall_axis(d["wall"], W, H)
        pos = d["edge_ft"] if d.get("edge_ft") is not None else pos
        half = d["width_ft"] / 2.0
        gaps.append((axis, pos, d["at_ft"] - half, d["at_ft"] + half))
    for win in op["windows"]:
        axis, pos = _wall_axis(win["wall"], W, H)
        pos = win["edge_ft"] if win.get("edge_ft") is not None else pos
        half = win["width_ft"] / 2.0
        gaps.append((axis, pos, win["at_ft"] - half, win["at_ft"] + half))
    return gaps


def _runs(lo, hi, cuts, tol=0.02):
    """[lo, hi] with every cut taken out of it, in order. The complement, and nothing else."""
    cuts = sorted((max(lo, a), min(hi, b)) for a, b in cuts if b > lo + tol and a < hi - tol)
    out, cursor = [], lo
    for a, b in cuts:
        if a > cursor + tol: out.append((cursor, a))
        cursor = max(cursor, b)
    if hi > cursor + tol: out.append((cursor, hi))
    return out


# How near an opening's own wall position has to be to a wall line before the two are taken to
# be the same wall. `derive_openings` and `structure.wall_lines` compute a shared edge by two
# independent copies of one rule (structure.py's `_shared_segment` says so in its own
# docstring), each rounding to two places, so they agree to well inside this. It is a
# tolerance and not a search: a door 4 inches from a wall belongs to that wall; one 4 feet
# away belongs to no wall and is counted, not guessed at -- the same discipline
# `relaxation_marks` applies to a mark it cannot place.
GAP_TOL_FT = 0.35


JOIN_TOL_FT = 0.05
JOIN_WHY = ("the join between two massing elements: one wall, centred on the line both share, at "
            "the envelope's thickness")


def element_joins(blocks, tol=JOIN_TOL_FT):
    """Where two massing elements on one level share a face: [(axis, position_ft, lo_ft, hi_ft,
    i, j)], `axis` "x" for a line of constant x. `blocks` is the level's (x, y, w, h) list, as
    `wall_bands` takes it. Two elements join where one's face lies on the other's opposite face
    and the two overlap along it; `blocks_for` lays each element against the last one's edge, so
    a hyphen joins both elements it links and a detached dependency joins nothing."""
    out = []
    for i in range(len(blocks)):
        xi, yi, wi, hi_ = blocks[i]
        for j in range(i + 1, len(blocks)):
            xj, yj, wj, hj = blocks[j]
            for pi, pj in ((xi + wi, xj), (xi, xj + wj)):
                lo, hi = max(yi, yj), min(yi + hi_, yj + hj)
                if abs(pi - pj) <= tol and hi - lo > tol:
                    out.append(("x", pi, lo, hi, i, j))
            for pi, pj in ((yi + hi_, yj), (yi, yj + hj)):
                lo, hi = max(xi, xj), min(xi + wi, xj + wj)
                if abs(pi - pj) <= tol and hi - lo > tol:
                    out.append(("y", pi, lo, hi, i, j))
    return out


def wall_bands(level_rooms, blocks, W, H, bay_module_ft, wall, gaps):
    """Every wall on one level as a body: a rectangle, a thickness, an ink, openings cut out.

    THE EXTERIOR RING IS PER MASSING ELEMENT, not from `wall_lines`'s four boundary entries.
    Those four describe the MAIN BLOCK, and a house with a dependency has a second envelope of
    its own; drawing the main block's ring round a two-element house is the error
    `geometry_report.multi_element` exists to disclose, one layer further down. Interior
    segments still come from `wall_lines`, which sees every placed room whatever element it
    sits in.

    Returns {kind, x_ft, y_ft, width_ft, depth_ft, bearing, why} in model coordinates, plus a
    tally of the openings that matched no wall line, which the caller discloses."""
    ST = _structure()
    ext = wall["exterior_in"] / 12.0
    bear = wall["bearing_interior_in"] / 12.0
    part = wall["partition_in"] / 12.0
    bands, matched = [], set()

    def band(axis, face, centre, lo, hi, t, kind, why, bearing, block=None):
        """One wall line, cut into its solid runs. `face` is where the openings are measured
        (the room's own edge); `centre` is where the body's middle sits, which is the same
        thing for an interior wall and half a thickness outboard for an envelope."""
        mine = [(i, g) for i, g in enumerate(gaps)
                if g[0] == axis and abs(g[1] - face) <= GAP_TOL_FT]
        matched.update(i for i, _g in mine)
        for a, b in _runs(lo, hi, [(g[2], g[3]) for _i, g in mine]):
            # `wall` names WHICH of the three the assembly states, and `t_ft` carries the
            # thickness explicitly. A reader cannot recover either from the rectangle: a pier
            # between two windows is a run SHORTER than the wall is thick, so the short side of
            # the rectangle is its length and not its thickness. Found by the guard that was
            # written to check the thicknesses, on the first run.
            w_name = "exterior" if why == "exterior envelope" else (
                "join" if why == JOIN_WHY else
                "court" if kind == "masonry" and bearing and why.startswith("faces") else
                ("bearing" if bearing else "partition"))
            if axis == "x":
                bands.append({"kind": kind, "wall": w_name, "t_ft": t,
                              "x_ft": centre - t / 2, "y_ft": a, "width_ft": t,
                              "depth_ft": b - a, "bearing": bearing, "why": why, "block": block})
            else:
                bands.append({"kind": kind, "wall": w_name, "t_ft": t,
                              "x_ft": a, "y_ft": centre - t / 2, "width_ft": b - a,
                              "depth_ft": t, "bearing": bearing, "why": why, "block": block})

    # WHERE TWO ELEMENTS ABUT, THE WALL BETWEEN THEM IS DRAWN ONCE (WP-14.4). Each element's ring
    # was drawn outward from its own rooms, so at a hyphen -- which the corpus rules is an element
    # that ABUTS the two it joins (WP-11.9, ruling 3) -- the main block's west wall was drawn into
    # the hyphen's back hall, the hyphen's east wall into the main block's rooms, and `wall_lines`
    # drew a third body centred between them: three walls where the record has one join, each
    # 15.5 in, over room the record says is floor. Measured on `tidewater-georgian-careful`: 21
    # pairs of wall bodies drawn over one another, and none on the fifteen one-rectangle plans.
    # The join is drawn ONE body, centred on the line both elements share, at the ENVELOPE's
    # thickness -- the court wall's own convention a few lines below ("an interior LINE of the
    # block ... drawn centred, at the envelope's own thickness, which is what being on the
    # envelope means"), and the schedule's standing statement that a wall on a line two rooms
    # share takes half its thickness from each. The free spans keep the outward ring, and an
    # S or N run stops at the wall it meets instead of running through it.
    joins = element_joins(blocks)

    def _on_join(axis, pos, bi=None):
        return [(a, b) for ax, p, a, b, i, j in joins
                if ax == axis and abs(p - pos) <= JOIN_TOL_FT and (bi is None or bi in (i, j))]

    def _corner(bi, axis, pos, at, low_end):
        """How element `bi`'s corner on its face (`axis`, `pos`) at coordinate `at` meets the
        neighbours: free (a convex corner -- run past it by the wall's thickness), continues (a
        neighbour's face runs on past the corner, so its own wall is there -- stop short of it by
        the thickness), or flush (a neighbour's face ends at the corner too -- stop at it)."""
        for ax, p, a, b, i, j in joins:
            if ax != axis or abs(p - pos) > JOIN_TOL_FT or bi not in (i, j):
                continue
            if (low_end and a <= at + JOIN_TOL_FT) or (not low_end and b >= at - JOIN_TOL_FT):
                k = j if i == bi else i
                kx, ky, kw, kh = blocks[k]
                klo, khi = (ky, ky + kh) if axis == "x" else (kx, kx + kw)
                past = klo < at - JOIN_TOL_FT if low_end else khi > at + JOIN_TOL_FT
                return "continues" if past else "flush"
        return "free"

    for bi, (bx, by, bw, bh) in enumerate(blocks):
        # S and N run the full OUTER width so the four bands meet at the corners; W and E run
        # only the block's own depth, or each corner would be drawn twice and the cut line
        # struck through its own return. Each carries its element's index, so a reader -- and
        # the guard that this is one envelope PER ELEMENT and not one rectangle across the
        # hyphen gap -- can tell which envelope a band belongs to without deriving a scale.
        # On a one-rectangle house there are no joins, every span is the whole face and every
        # corner is free, which is the four bands exactly as they were.
        for face_y, centre in ((by, by - ext / 2), (by + bh, by + bh + ext / 2)):
            low = face_y == by
            for a, b in _runs(bx, bx + bw, _on_join("y", face_y, bi)):
                if abs(a - bx) <= JOIN_TOL_FT:
                    st = _corner(bi, "x", bx, by if low else by + bh, low)
                    a = a - ext if st == "free" else (a + ext if st == "continues" else a)
                else:
                    a = a + ext                       # a neighbour's wall starts here
                if abs(b - (bx + bw)) <= JOIN_TOL_FT:
                    st = _corner(bi, "x", bx + bw, by if low else by + bh, low)
                    b = b + ext if st == "free" else (b - ext if st == "continues" else b)
                else:
                    b = b - ext
                if b - a > 0.01:
                    band("y", face_y, centre, a, b, ext, "masonry", "exterior envelope", True, bi)
        for face_x, centre in ((bx, bx - ext / 2), (bx + bw, bx + bw + ext / 2)):
            for a, b in _runs(by, by + bh, _on_join("x", face_x, bi)):
                band("x", face_x, centre, a, b, ext, "masonry", "exterior envelope", True, bi)
    for ax, p, a, b, _i, _j in joins:
        band(ax, p, p, a, b, ext, "masonry", JOIN_WHY, True)

    for w in ST.bearing_lines(ST.wall_lines(level_rooms, W, H), bay_module_ft or 10.0):
        if w["role"] == "exterior":
            # the four boundary entries are the ring above, per element. A COURT wall is not:
            # OQ 55 made a wall facing an unroofed void an exterior wall, weather-facing and
            # bearing, and it is an interior LINE of the block -- so it is drawn centred, at
            # the envelope's own thickness, which is what being on the envelope means.
            if w.get("wall") != "court":
                continue
            band(w["axis"], w["position_ft"], w["position_ft"], w["lo_ft"], w["hi_ft"], ext,
                 "masonry", w.get("why") or "faces a court", True)
            continue
        t = bear if w.get("bearing") else part
        # a segment on a join is the join, drawn once above -- only what runs past it is its own
        for a, b in _runs(w["lo_ft"], w["hi_ft"], _on_join(w["axis"], w["position_ft"])):
            band(w["axis"], w["position_ft"], w["position_ft"], a, b, t,
                 "masonry" if w.get("bearing") else "partition", w.get("why") or "",
                 bool(w.get("bearing")))

    _trim_junctions(bands)
    return bands, [g for i, g in enumerate(gaps) if i not in matched]


def _trim_junctions(bands, tol=0.30):
    """A wall runs to the FACE of the wall it meets, not through it.

    Each interior segment comes out of `wall_lines` running to the shared room edge, which is
    the CENTRE of the wall it butts into -- so its end cap was drawn half a thickness inside
    the other wall's body, as a dark nub across an otherwise continuous face. Real poche
    interlocks and shows no such mark. Trimming the end back to the face is the honest fix and
    the cheap one: it does not move a wall, it stops drawing a line inside another wall's body.

    Cheap in the other sense too -- this is O(n^2) over the ~30 wall segments of a level."""
    vert = [b for b in bands if b["depth_ft"] > b["width_ft"]]
    horiz = [b for b in bands if b["width_ft"] >= b["depth_ft"]]
    for a_, cross in ((vert, horiz), (horiz, vert)):
        for b in a_:
            along_lo = b["y_ft"] if b in vert else b["x_ft"]
            along_hi = along_lo + (b["depth_ft"] if b in vert else b["width_ft"])
            across = (b["x_ft"] + b["width_ft"] / 2) if b in vert else (b["y_ft"] + b["depth_ft"] / 2)
            for c in cross:
                c_lo = c["x_ft"] if b in vert else c["y_ft"]
                c_hi = c_lo + (c["width_ft"] if b in vert else c["depth_ft"])
                if not (c_lo - tol <= across <= c_hi + tol):
                    continue                      # they do not cross at all
                c_mid = (c["y_ft"] + c["depth_ft"] / 2) if b in vert else (c["x_ft"] + c["width_ft"] / 2)
                c_t = c["depth_ft"] if b in vert else c["width_ft"]
                if abs(along_lo - c_mid) <= tol:
                    along_lo = c_mid + c_t / 2
                if abs(along_hi - c_mid) <= tol:
                    along_hi = c_mid - c_t / 2
            if along_hi - along_lo <= 0.01:
                continue                          # a run shorter than the walls it joins: leave it
            if b in vert:
                b["y_ft"], b["depth_ft"] = along_lo, along_hi - along_lo
            else:
                b["x_ft"], b["width_ft"] = along_lo, along_hi - along_lo


# ---------------------------------------------------------------- the sheet
# TWO REGISTERS, RULED BY LUCAS 4 SEP 2026. A presentation sheet carries the drawing and the
# names; a working sheet adds the dimension strings, the divergence marks and the relaxation
# triangles on the field. Both come out of this one function and the title block says which,
# because a printed plate leaves its page prose behind -- the same argument WP-6.4 made for
# naming the ENGINE on the plate rather than beside it.
#
# THE DEFAULT IS `working`, WHICH IS THE CONSERVATIVE DIRECTION AND NOT AN OVERSIGHT. Every
# caller that does not choose gets every disclosure it got before, so no count and no mark can
# go missing because nobody said the word: `tests/test_measurement_honesty.py` counts one
# triangle per relaxation off a bare `render(out, path)`, and a sheet that silently dropped
# them when nobody chose would be WP-6.1's failure ("the drawing lying about the record")
# arriving through a default argument. The workbench asks for `presentation` explicitly,
# because that is the surface a person reads.
REGISTERS = ("presentation", "working")

# The plan scale. 13 px per foot is Graphic Standard No. 1's own `--px-per-ft`, and it is the
# smallest scale at which this sheet's grammar survives: at the previous 7 a 4.5 in partition
# is 2.6 px of body between two 3 px cut lines, so the poche this package exists to draw would
# have been more ink than wall. At 13 the partition is 4.9 px, the bearing wall 11.9 and the
# envelope 16.8, which is the ladder a reader is meant to see.
PX_PER_FT = 13.0


# The wall assembly comes from build/assemblies.py, a LEAF, and the wall LINES from
# build/structure.py, which is not one -- it loads plan_check.py and geometry.py at module
# level and geometry.py loads this file inside its own CLI. So the assembly (which every
# render needs) is a cheap leaf read and the segments (which only a placed level needs) are
# fetched lazily, and a renderer is never in the import path of the solver that calls it.
ASSEMBLIES = _mod("assemblies", f"{ROOT}/build/assemblies.py")


def _structure():
    """build/structure.py, lazily -- for `wall_lines`/`bearing_lines` only."""
    return _mod("structure", f"{ROOT}/build/structure.py")


def _style_block(register):
    """The sheet's own <style>, in Graphic Standard No. 1.

    EVERY PROPERTY SET HERE MUST NOT BE SET AS AN ATTRIBUTE ON ANY ELEMENT CARRYING THE CLASS.
    `tests/test_drawn_labels.py::test_no_class_rule_silently_beats_a_presentation_attribute`
    asserts the general form, because a computed value written as a presentation attribute
    loses to a class rule in the same document and is computed, discarded and never seen --
    five sites in this file were found that way. So a class carries what never varies and
    `style=` carries what does."""
    L, W_, T = SS.LIGHT, SS.LW, SS.TRACK
    return (
        f'<style>'
        # WP-11.5. The face itself, subset and carried, before anything that asks for it.
        # Empty where no asset is committed, and the margin schedule then says the sheet is
        # set in whatever the reader's machine has.
        f'{SS.font_face_rule()}'
        f'text{{font-family:{SS.FACE};fill:{L["ink2"]}}}'
        # the letter: one voice, roman capitals, spaced. "Emphasis is achieved by spacing and
        # size, as on a carved frieze."
        f'.nm{{font-size:11px;fill:{L["ink"]};letter-spacing:{T["room"]}}}'
        f'.dm{{font-size:8px;fill:{L["ink2"]};font-family:{SS.MONO}}}'
        f'.hd{{font-size:21px;fill:{L["ink"]};letter-spacing:{T["drawing"]}}}'
        f'.lb{{font-family:{SS.MONO};font-size:8.5px;letter-spacing:{T["caps"]};fill:{L["ink2"]}}}'
        # the wall as a body: coal skin, salmon flesh. The rect's own outline IS the two wall
        # faces and, at the end of a run, the jamb return into the opening -- so a gap cut in
        # a band returns itself and nothing has to draw a return separately.
        f'.pm{{fill:{SS.POCHE["masonry"]};stroke:{L["coal"]};stroke-width:{W_["cut"]};stroke-linejoin:miter}}'
        f'.pp{{fill:{SS.POCHE["partition"]};stroke:{L["coal"]};stroke-width:{W_["cut"]};stroke-linejoin:miter}}'
        # openings
        f'.sill{{stroke:{L["ink"]};stroke-width:{W_["medium"]};fill:none}}'
        f'.win{{stroke:{L["ink2"]};stroke-width:{W_["fine"]};fill:none}}'
        f'.dr{{stroke:{L["ink"]};stroke-width:{W_["medium"]};fill:none}}'
        f'.sw{{stroke:{L["hair"]};stroke-width:{W_["construction"]};fill:none}}'
        # the fine pen: fixtures, treads, hatching
        f'.fn{{stroke:{L["ink2"]};stroke-width:{W_["fine"]};fill:none}}'
             f'.fu{{stroke:{L["ink2"]};stroke-width:{W_["fine"]};fill:none}}'
        # construction: the bay grid and its extensions, left visible
        f'.gd{{stroke:{L["hair"]};stroke-width:{W_["construction"]};fill:none}}'
        # the sheet as an object
        f'.bd{{stroke:{L["rule"]};stroke-width:1;fill:none}}'
        f'.mk{{fill:{L["paper"]};stroke:{L["ink"]};stroke-width:{W_["fine"]}}}'
        # WP-11.4. The stoop is masonry and the stack is masonry, so both take the wall's own
        # body -- the same poché and the same cut line, because they are the same trade and
        # the reader must not have to learn a second convention for a second brick.
        f'.st{{fill:{SS.POCHE["masonry"]};stroke:{L["coal"]};stroke-width:{W_["cut"]};stroke-linejoin:miter}}'
        f'.ns{{stroke:{L["ink"]};stroke-width:{W_["medium"]};fill:none}}'
        # WP-11.10. An at-grade appendage is a FLOOR and not a mass: the paper is the terrace,
        # exactly as the paper is every room, and its edge is drawn in the fine pen rather
        # than as a cut. Giving it the wall's body would say the house is that shape, which is
        # the one thing `rooms/terrace.json`'s own note is at pains to deny.
        f'.ap{{stroke:{L["ink2"]};stroke-width:{W_["fine"]};fill:none}}'
        f'</style>')


def appendage_rects(plan):
    """Every rectangle WP-11.10 puts outside the block, in the `room.geometry` shape.

    An at-grade appendage is NOT a massing element and takes no rectangle in the footprint,
    so it reaches the plate through this list and through nothing else -- `lv["rooms"]` has
    no geometry for it and must not grow any. Read from `plan["appendages"]`, which
    `build/appendages.py` wrote; derived here from nothing."""
    return [dict(a["rect"], area_sf=round(a["rect"]["width_ft"] * a["rect"]["depth_ft"]))
            for a in ((plan.get("appendages") or {}).get("placed") or [])]


def threshold_rects(plan):
    """Every rectangle WP-11.4 puts outside the block, in the `room.geometry` shape, so the
    plate's own extent code can hold them without knowing what they are. Read from the record
    and derived from nothing: build/threshold.py placed them and this file draws them."""
    out = appendage_rects(plan)
    th = plan.get("threshold") or {}
    for st in (th.get("steps") or []):
        for k in ("platform", "flight"):
            if st.get(k):
                out.append(st[k])
    for sk in ((plan.get("hearths") or {}).get("stacks") or []):
        out.append(sk)
    return out


# ---------------------------------------------------------------- the dimension run (WP-13.2)
# PORTED FROM workbench/app/src/sheet/Sheet.jsx::DimRun, the browser sheet's own run, so the
# two sheets of one record dimension it the same way: a run line in the construction pen, an
# oblique tick at every stop in the fine pen, and a feet-and-inches figure over every segment
# -- "ticks, primes, never decimal feet". The figure is `_fmt`'s, the one spelling the room
# dimension strings and the title already use. Until this the Python sheet carried a bay
# figure above the plate and nothing under it, so the only thing a reader could step a
# dimension off was the scale bar -- whose zero stood on the plate's margin.
#
# THE SIZES ARE IN PX AND DO NOT SCALE WITH THE PLATE. A pen is a pen (sheet_style.py) and a
# tick is a sheet mark, not a model one; the JSX states its tick in feet only because its
# whole plate is drawn in model units under one transform.
DIM_RUN_OFF_PX = (14.0, 36.0)   # the bay run and the overall run, below the plate's extent
DIM_BAND_PX = 44.0              # what the two runs and their overshoot take under each plate;
                                # `foot_h` grows by it so the foot and the canvas follow
DIM_TICK_PX = 4.0               # half of the oblique tick
DIM_FIG_FLOOR_PX = 6.0          # the smallest figure set; it is never dropped or truncated


def dim_run(X, y, stops, size=8.0, floor=DIM_FIG_FLOOR_PX):
    """One horizontal dimension run at sheet `y`: the line, a tick at each stop, a figure per
    segment. `stops` are model x in feet, ascending; `X` is the plate's own affine, the same
    function the bay figures are struck from. Returns SVG strings.

    A figure wider than its segment at the class size is set smaller, to a floor, and drawn
    whole in every case -- the rule the room labels are held to (tests/test_drawn_labels.py):
    a figure over its own ticks is legible where a missing one is a silence. The size goes in
    `style=`, never as an attribute, because `.dm` sets font-size and would win."""
    t = DIM_TICK_PX
    out = [f'<line class="gd" x1="{X(stops[0]):.1f}" y1="{y:.1f}" '
           f'x2="{X(stops[-1]):.1f}" y2="{y:.1f}"/>']
    for m in stops:
        x = X(m)
        out.append(f'<line class="fn" x1="{x - t:.1f}" y1="{y + t:.1f}" '
                   f'x2="{x + t:.1f}" y2="{y - t:.1f}"/>')
    for a, b in zip(stops, stops[1:]):
        label = _fmt(b - a)
        seg = (X(b) - X(a)) - 2 * t
        fs = size
        if _text_w(label, fs, mono=True) > seg:
            fs = max(floor, seg / _text_w(label, 1.0, mono=True))
        st = f' style="font-size:{fs:.2f}px"' if fs != size else ""
        out.append(f'<text class="dm" x="{(X(a) + X(b)) / 2:.1f}" y="{y - 3.0:.1f}" '
                   f'text-anchor="middle"{st}>{_esc(label)}</text>')
    return out


def render(plan, path, scale=PX_PER_FT, register="working"):
    if register not in REGISTERS:
        raise SystemExit(f"register must be one of {REGISTERS}, not {register!r}")
    working = register == "working"
    L = SS.LIGHT
    levels = [lv for lv in plan["levels"] if any("geometry" in r for r in lv["rooms"])]
    if not levels: raise SystemExit("no geometry on this plan — run build/geometry.py first")
    fp = plan.get("footprint", {})
    W, H = fp.get("width_ft", 40), fp.get("depth_ft", 30)

    # The wall assembly this house is built of, from its own declared construction_type. A
    # plan that declares none gets platform-frame WITH A NOTE saying so -- structure.py's
    # `wall_thickness` refuses to pick a number silently, and the note is printed in the
    # schedule rather than swallowed here.
    wall = ASSEMBLIES.wall_thickness(plan)
    ext_ft = wall["exterior_in"] / 12.0

    # THE DRAWN EXTENT IS NOT THE MAIN BLOCK'S (OQ 40, 3 Sep 2026). `W` and `H` are the main
    # block, and they must stay that: `derive_openings` below reads them to decide which walls
    # are exterior, and widening them there would put windows on interior walls. But the SHEET
    # has to hold every element, and a house with a dependency has rooms outside the main
    # rectangle -- west of it at negative x, or east of it beyond `width_ft`. It also has to
    # hold the exterior wall, which is drawn OUTSIDE the block it wraps: without the `ext_ft`
    # margin below, the envelope's own outer face is off the plate.
    _pts = [r["geometry"] for lv in plan["levels"] for r in lv["rooms"] if r.get("geometry")]
    # ...AND IT IS NOT THE ROOMS' EITHER, SINCE WP-11.4. The stoop stands outside the entrance
    # wall and an exterior stack outside its gable end -- both at negative coordinates or past
    # `width_ft` -- and a plate sized to the rooms would have cut them off the sheet without
    # any error anywhere. `tests/test_sheet_canvas.py` is the guard that would have caught it,
    # and this is what keeps it green.
    _pts = _pts + threshold_rects(plan)
    draw_x0 = min([g["x_ft"] for g in _pts] + [0.0]) - ext_ft if _pts else -ext_ft
    draw_y0 = min([g["y_ft"] for g in _pts] + [0.0]) - ext_ft if _pts else -ext_ft
    draw_W = (max([g["x_ft"] + g["width_ft"] for g in _pts] + [W]) if _pts else W) + ext_ft - draw_x0
    draw_H = (max([g["y_ft"] + g["depth_ft"] for g in _pts] + [H]) if _pts else H) + ext_ft - draw_y0

    # WP-11.10 / WP-11.14: the level's placed appendages (a terrace door is drawn, not reported
    # undrawable) and each room's own massing element (`elements.bounds_index`), keyed on the
    # level's own `index` and not on its position in `levels`, which is FILTERED to the levels
    # carrying geometry. ONE spelling since WP-13.2 -- `openings_of_level` -- because the DXF
    # exporter, two tests and the gate had each written this map out and one of them forgot the
    # appendages and was a leaf short of the sheet.
    _EL = _mod("elements", f"{ROOT}/build/elements.py")
    level_openings = [openings_of_level(plan, lv, i) for i, lv in enumerate(levels)]
    all_undrawable = [u for op in level_openings for u in op["undrawable"]]
    all_diverged = [d for lv in levels for d in declared_divergence(lv["rooms"])]
    all_diverged.sort(key=lambda d: -abs(d["pct"]))
    diverged_ids = {d["id"] for d in all_diverged}
    # WHAT THE RECORD ASKED FOR -- MAIN'S WP-11.1 TABLE, PORTED AT THE MERGE OF THE TWO
    # PHASE 11s (8 Sep 2026). It was lost when this file took this branch's side of the sheet,
    # and `tests/test_sheet_disclosures.py` -- main's own guard -- is what said so. The plate
    # prints the DRAWN figure, which it must: it is what was drawn. Without the table the
    # declaration it departed from appears only as a `∗` and a count in the margin schedule, so
    # a reader cannot tell a room the PLACEMENT ruined from a room the AUTHOR drew small -- and
    # on the shipped Tidewater plan that is most of the rooms. A TABLE under the plates rather
    # than a second line inside each room, deliberately: the label fitter reserves space for
    # every line it draws, so a per-room record line would shrink names until they dropped out,
    # and a room that loses its name to gain a disclosure has traded one silence for another.
    _decl_pair = {r["id"]: (r["width_ft"], r["length_ft"])
                  for lv in levels for r in lv["rooms"]
                  if r.get("width_ft") and r.get("length_ft")}
    _drawn_pair = {r["id"]: (r["geometry"]["width_ft"], r["geometry"]["depth_ft"])
                   for lv in levels for r in lv["rooms"] if r.get("geometry")}
    _name_unique = {}
    for _d in all_diverged:
        _name_unique[_d["name"]] = _name_unique.get(_d["name"], 0) + 1

    def _table_line(d):
        """One row of the record table, built HERE so the layout below measures the string the
        loop at the foot of this function actually draws. They were two expressions and the
        layout's was a constant."""
        g = _decl_pair.get(d["id"])
        asked = f'{_fmt(min(g))} x {_fmt(max(g))}' if g else "—"
        drew = _drawn_pair.get(d["id"])
        got = f'{_fmt(min(drew))} x {_fmt(max(drew))}' if drew else "—"
        # THE ID WHERE THE NAME IS NOT UNIQUE. Two rooms called "Closet" produced two rows a
        # reader could not tell apart, differing only in figures nobody could attribute.
        label = d["name"] if _name_unique.get(d["name"], 0) == 1 \
            else f'{d["name"]} ({d["id"]})'
        return (f'{label}: drawn {got}, record {asked} '
                f'({"+" if d["pct"] > 0 else ""}{d["pct"]:.0f}%)')

    _table_text = [_table_line(d) for d in all_diverged]
    _rx_all = (plan.get("geometry_report", {}).get("relaxations", {}) or {}).get("marks", [])
    _extent = building_extent(plan.get("footprint"), W, H)
    level_marks = [relaxation_marks(_rx_all, i, W, H, _extent) for i in range(len(levels))]
    all_unlocated = [m for _d, un in level_marks for m in un]

    # The wall bodies of every placed level: `wall_bodies` below, ONE spelling for this plate and
    # for the bench, which draws the same bands through `core.placement_summary` (WP-14.4).
    _bodies = wall_bodies(plan, level_openings=level_openings)
    level_bands = [b_["bands"] for b_ in _bodies]
    all_stray = [g_ for b_ in _bodies for g_ in b_["stray"]]

    # ------------------------------------------------------------- the schedule
    # THE DIAGNOSTICS LEAVE THE DRAWING FIELD AND NOT THE SHEET. Until this package six lines
    # of disclosure were set across the top of the plate, in the drawing's own space, and the
    # relaxation legend sat inside it. They are exactly the lines P7 requires ("a compromise is
    # counted AND appears on the drawing, at its location") and none of them is dropped -- they
    # are set in the title block below the border, in the typewritten margin, where a
    # draughtsman puts a note. The MARKS stay on the field, at their locations, in the working
    # register.
    gr = plan.get("geometry_report", {})
    # THE PLATE READS `disclosures.banner()` NOW, AND THE IMPORT AT LINE 20 IS NO LONGER DEAD
    # (WP-13.2). Until this package the schedule was spelled HERE: the relaxation count, the
    # infeasibility, the clear spans, and an engine line that printed PLACEMENT PROVED (CP-SAT)
    # AGAINST THE RECORD'S DECLARED FACTS in green on `solver.engine == "cp-sat"` ALONE -- the
    # gate measured it over a record reading `status: FEASIBLE — kept polish from the heuristic
    # hint (best of 2 hard-valid placements)`, `objective: 518.9`. `disclosures.py` had stopped
    # saying that in WP-11.1 and the bench's strip, which reads `banner()`, had been honest for
    # a fortnight while the printed plate was not: two surfaces, two spellings, and the one a
    # person prints was the wrong one. That is
    # `oq/the-plate-does-not-read-the-disclosure-module-it-imports`, closed here: every line
    # a RECORD can supply -- relaxations, infeasible, spans, walls set aside, the objective, the
    # alternative, the windows, the furniture, the declared stacks, the residual void, the
    # transfer beams, the stack judgment, the engine and the style -- is read from the one
    # spelling, and the three derivations that are the RENDERER's (undrawable doors, diverged
    # rooms, unlocated marks) are passed in as `banner()` expects rather than derived twice.
    # The tones are the module's three and the inks are the sheet's; a fourth tone would fail
    # here loudly rather than print in black.
    _TONE = {DISC.IRON: L["brick"], DISC.COPPER: L["salmon_deep"], DISC.VERD: L["green_deep"]}
    schedule = [(_TONE[ln["tone"]], ln["text"])
                for ln in DISC.banner(plan, undrawable=all_undrawable, diverged=all_diverged,
                                      unlocated=all_unlocated, styles=C.get("styles"),
                                      partis=_partis(), marked=working)]
    # What follows is the SHEET's own, not the placement's: the stair, an opening the band pass
    # could not find a wall for, the wall assembly the ink is drawn with, and the face it is set
    # in. The bench draws its own stair and its own walls and does not print these.
    _st = plan.get("stair") or {}
    if _st.get("unplaced"):
        schedule.append((L["salmon_deep"], "STAIR NOT DRAWN — " +
                         (str((_st.get("unplaced") or {}).get("reason") or "SEE RECORD")).upper()))
    if not fp.get("bay_module_ft"):
        # A RECORD CARRYING NO BAY MODULE GETS NO BAY GRID (WP-14.4). This drew a 10 ft grid and
        # labelled it, from `or 10`, on any record that did not state one -- a record ingested from
        # a drawing, or placed before the field existed -- and read the bearing walls off it. The
        # grid is not drawn; the walls still need a module to be told bearing from partition, so
        # they take the placer's own default and this line says so.
        # The sentence is `disclosures.no_bay_module`'s (audit, 27 Sep 2026): the bearing plate
        # and the DXF say the same fact with their own consequence, and 10.0 is `wall_bands`' own
        # default, the one the walls on this sheet were read off.
        schedule.append((L["salmon_deep"], DISC.no_bay_module(DISC.NO_BAY_GRID,
                                                              DISC.bearing_off_default(10.0))))
    if all_stray:
        # An opening whose wall the band pass could not find. It is still DRAWN as a leaf or a
        # sill by the passes below -- this says only that no wall body was opened for it, which
        # is a disagreement between two readings of one record and is exactly the class of
        # thing this sheet is built to state rather than to smooth over.
        schedule.append((L["brick"], f'{len(all_stray)} OPENING(S) ON NO WALL LINE OF THEIR OWN '
                         f'LEVEL — DRAWN, BUT NO WALL BODY IS OPENED FOR THEM'))
    # The wall the drawing is drawn with, always, because it is a reading of the record and not
    # a convention of the sheet -- and because a reader comparing a room's figure to the ink
    # has to know that the figure is the record's clear extent and the placement carries no
    # wall bands at all (`oq/the-placement-carries-no-wall-bands`).
    schedule.append((L["ink2"], f'WALLS {wall["construction_type"].upper().replace("-", " ")} — '
                     f'ENVELOPE {wall["exterior_in"]:g} IN OUTSIDE THE PLACED ROOMS, BEARING '
                     f'{wall["bearing_interior_in"]:g} IN AND PARTITIONS {wall["partition_in"]:g} IN '
                     f'CENTRED ON THEM; ROOM FIGURES ARE THE RECORD\'S CLEAR EXTENTS'))
    if wall.get("note"):
        schedule.append((L["salmon_deep"], wall["note"].upper()))

    # THE FACE THE SHEET IS SET IN, ON THE SHEET (WP-11.5). Graphic Standard No. 1 names one
    # serif voice and every plate had asked for it in a stack and carried nothing, so a
    # reader could not tell a sheet set in EB Garamond from one set in Georgia -- which is
    # half of the "three typefaces on one plate" that opened Phase 11. A carried face is
    # named with its version; a fallback says plainly that the reader's own machine chose.
    _face_state, _face_line = SS.face_status()
    schedule.append((L["ink2"] if _face_state == "EMBEDDED" else L["salmon_deep"],
                     f'FACE {_face_state} — {_face_line}'))

    # ------------------------------------------------------------- WP-2.4 site / lot geometry
    site = plan.get("site") or {}
    ctx = plan.get("context") or {}
    lot_w = site.get("lot_width_ft"); lot_w = lot_w if lot_w is not None else ctx.get("lot_width_ft")
    lot_d = site.get("lot_depth_ft"); lot_d = lot_d if lot_d is not None else ctx.get("lot_depth_ft")
    has_lot = bool(lot_w and lot_d)
    x_off = y_off = 0.0
    extra_left = extra_right = extra_top = extra_bottom = 0.0
    setback_side = setback_front = setback_rear = None
    if has_lot:
        setback_side = site.get("setback_side_ft")
        x_off = setback_side if setback_side is not None else max(0.0, (lot_w - W) / 2)
        setback_front = site.get("setback_front_ft") or 0.0
        setback_rear = site.get("setback_rear_ft")
        y_off = setback_front
        extra_left = x_off * scale
        extra_right = max(0.0, lot_w - draw_W - x_off) * scale
        extra_bottom = y_off * scale
        extra_top = max(0.0, lot_d - draw_H - y_off) * scale

    # ------------------------------------------------------------- the sheet as an object
    # "Nothing sits flush to the sheet edge: the drawing lives inside a ruled border, and the
    # border inside a margin." The title block is a band at the foot of the border and the
    # schedule is set in it, which is where a note belongs on a drawing somebody prints.
    M, BP, gap = SS.SHEET["margin"], SS.SHEET["border_pad"], SS.SHEET["gap"]
    pw, ph = draw_W * scale, draw_H * scale
    panel_w = pw + extra_left + extra_right
    head_h = 54.0                                  # title and its subtitle inside the border
    grid_h = 24.0                                  # the bay figures above each plate
    # WP-13.2: the two dimension runs under each plate sit ABOVE the scale bar, in a band of
    # DIM_BAND_PX; the foot grows by it, so `total_h` and the table's `ty` follow without a
    # second spelling of the sum. `tests/test_dimension_run.py` holds the foot's order.
    foot_h = 58.0 + DIM_BAND_PX                    # the runs, then scale bar and compass
    total_w = M * 2 + BP * 2 + len(levels) * panel_w + (len(levels) - 1) * gap

    # THE FURNITURE KEY IS FITTED HERE, BEFORE THE MARGIN IS SIZED (WP-13.2). A room no corner
    # of which can hold its key sends the key to this schedule under the room's name, and the
    # schedule's height is fixed a few lines down -- a refusal arriving after that would be
    # drawn off the canvas, which is the silence the key exists to end. The plates draw from
    # `key_plan` and add nothing to it.
    key_plan, key_margin = furniture_key_plan(levels, level_openings, level_bands, plan, wall,
                                              W, H, scale, working, diverged_ids)
    for _kname, _klines in key_margin:
        schedule.append((L["salmon_deep"], f'FURNITURE KEY, {_kname} — NO CORNER OF THE ROOM '
                         f'HOLDS IT AT {KEY_FLOOR_PX:g} PX, FLAT OR TURNED: {"; ".join(_klines)}'))

    # THE SCHEDULE WRAPS, AND THE BAND GROWS TO HOLD IT. Set as one line each, the undrawable-
    # door list and the stair's own refusal ran off the right edge and past the border -- the
    # note the reader most needs, half of it not on the sheet. Nothing is shortened to make it
    # fit: the same rule the room labels are held to (a name is drawn whole or not at all)
    # applies to a disclosure, and a disclosure cut off mid-sentence is worse than a label cut
    # off mid-word because the reader cannot see that it was cut.
    sched_w = total_w - 2 * M - 2 * BP
    wrapped = []
    for ink, line in schedule:
        words, cur = line.split(" "), ""
        _is_key = line.startswith("FURNITURE KEY, ")
        for word in words:
            trial = (cur + " " + word).strip()
            if cur and _text_w(trial, 8.5, mono=True, track=0.22) > sched_w:
                # WP-19.1 (30 Nov 2026): a furniture key's numeral goes to the next row with
                # its name. Broken after the numeral, the row ended "; 4" and the next began
                # "NIGHTSTAND", so the numeral on the mark named nothing a reader could find.
                _head, _sep, _last = cur.rpartition(" ")
                if _is_key and _last.isdigit() and _head:
                    wrapped.append((ink, _head)); cur = _last + " " + word
                else:
                    wrapped.append((ink, cur)); cur = word
            else:
                cur = trial
        wrapped.append((ink, cur))
    schedule = wrapped
    # THE △'S DEFINITION IS A ROW OF THE SCHEDULE AND THE BAND HOLDS IT (WP-14.6, audit F10). It
    # is drawn one row below the last line in the working register, and the band had no row for
    # it, so the record table's heading was printed 4.7 px above it: the two lines overprinted
    # on every working sheet with a relaxation and a diverged room. Only the working register
    # draws it, so a presentation sheet is laid out exactly as it was.
    _legend_row = 1 if (working and (gr.get("relaxations", {}) or {}).get("count")) else 0
    # the legend's baseline stands 3 px below its row (`ly + 3`), so its row takes 14 + 3, and the
    # table's heading then keeps the 14 px every schedule row keeps from the next
    sched_h = 14.0 * len(schedule) + 14.0 + (19.0 if _legend_row else 0.0)
    # THE TABLE'S HEIGHT IS COMPUTED, NEVER A FIXED ALLOWANCE. A fixed one under the plates is
    # how a third of an upper floor came to be drawn outside this canvas (WP-9.6), and the
    # table is the last thing on the sheet, so anything it overruns is simply not drawn.
    # THE COLUMN PITCH IS MEASURED FROM THE ROWS, NOT ASSUMED (16 Sep 2026). `TABLE_COL_W` was
    # a flat 260 px and nothing measured the text against it, so every row longer than that
    # overprinted its neighbour's first characters: on the shipped Tidewater sheet TWENTY OF
    # TWENTY-FOUR rows overran, the widest at 316.8 px, and the plate read
    # "record 17' x 20' (+45%)ntry: drawn 5'-9" x 9'" -- a table that silently ate the front of
    # "Butler's Pantry". Found by rendering the sheet and looking at it, which is this
    # repository's own highest-yield technique and the only thing that has ever caught one of
    # these; no assertion in the tree reads this block's geometry. `TABLE_COL_W` survives as
    # the FLOOR, so a sheet whose rows are all short lays out exactly as it did.
    _table_col_w = max(TABLE_COL_W,
                       max((_text_w(t, 8.0, mono=True) for t in _table_text), default=0.0)
                       + TABLE_COL_GUTTER)
    _table_cols = max(1, int((total_w - 2 * (M + BP)) // _table_col_w))
    _table_rows = -(-len(all_diverged) // _table_cols) if all_diverged else 0
    table_h = (18.0 + 11.0 * _table_rows) if all_diverged else 0.0
    top = M + BP + head_h + grid_h
    total_h = top + extra_top + ph + extra_bottom + foot_h + sched_h + table_h + BP + M

    # ONE SPELLING OF THE PLATE'S ORIGIN (WP-12.4). `data-frame` states the affine this
    # renderer actually uses, and the level loop below reads the SAME function, so the
    # attribute and the ink cannot drift. That is the whole reason the Round can lay this
    # plate over the model and trust it to land on the house rather than near it.
    #
    # The attribute states this file's own arithmetic and NOTHING about the model frame --
    # which model axis runs along a face, and which way, is the camera's business and lives
    # under test in workbench/app/src/round/frame.js. A renderer that also claimed a model
    # mapping would be a second authority over the one thing that convention decides, and
    # the two would disagree about the north elevation on the day somebody mirrored it.
    #
    # A PLAN CARRIES SEVERAL PLATES SIDE BY SIDE, so `plates` is a list: one entry per level,
    # each with its own origin. A single root frame would describe the ground floor and
    # silently mis-register every plate to the right of it.
    def _plate_origin(i):
        return (M + BP + i * (panel_w + gap) + extra_left, top + extra_top)

    _frames = {"plates": [
        {"id": lv.get("id") or str(i), "proj": "plan", "level": lv.get("index", i),
         "px_per_ft": scale,
         "origin_px": [round(_plate_origin(i)[0], 3), round(_plate_origin(i)[1], 3)],
         "at_origin_ft": [round(draw_x0, 3), round(draw_H + draw_y0, 3)]}
        for i, lv in enumerate(levels)]}
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w:.0f}" height="{total_h:.0f}" '
         f'viewBox="0 0 {total_w:.0f} {total_h:.0f}" data-frame=\'{SS.frame_attr(_frames)}\' '
         f'style="background:{L["paper"]}">']
    s.append(_style_block(register))
    # OQ 55: the hatch a reserved void that is open to the sky is filled with.
    s.append(f'<defs><pattern id="openvoid" width="9" height="9" patternUnits="userSpaceOnUse" '
             f'patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="9" '
             f'stroke="{L["hair"]}" stroke-width="0.9" opacity="0.7"/></pattern></defs>')
    # the ruled border, and a hairline inside it
    s.append(f'<rect class="bd" x="{M:.1f}" y="{M:.1f}" width="{total_w - 2*M:.1f}" '
             f'height="{total_h - 2*M:.1f}"/>')
    s.append(f'<rect class="bd" x="{M+4:.1f}" y="{M+4:.1f}" width="{total_w - 2*M - 8:.1f}" '
             f'height="{total_h - 2*M - 8:.1f}" style="stroke:{L["rule_soft"]}"/>')
    s.append(f'<text class="hd" x="{M+BP:.1f}" y="{M+BP+22:.1f}">{_esc((plan["name"] or "").upper())}</text>')
    _date = (ctx.get("date_of_representation") or "")
    s.append(f'<text class="lb" x="{M+BP:.1f}" y="{M+BP+42:.1f}">'
             f'{_esc((plan.get("style","") or "").upper().replace("-", " "))} · '
             # every figure the PLACEMENT wrote is escaped as text (the audit of Phase 17): the
             # footprint is a placed key, and a record a client posts is drawn by this function
             f'{_esc(str(fp.get("bays","?")))} BAYS OF {_esc(str(fp.get("bay_module_ft","?")))} FT · '
             f'{_fmt(W)} x {_fmt(H)} CLEAR · {_esc(str(fp.get("area_sf","?")))} SF GROSS'
             f'{" · " + _esc(str(_date)) if _date else ""} · {register.upper()} REGISTER</text>')

    for i, lv in enumerate(levels):
        ox, oy = _plate_origin(i)          # the SAME function data-frame was built from
        X = lambda v, ox=ox: ox + (v - draw_x0) * scale
        Y = lambda v, oy=oy: oy + (draw_H + draw_y0 - v) * scale
        # `data-plate` carries the plate's own top edge. The levels of one house are drawn
        # side by side and share one top margin, and until WP-9.6 they did not: a room-label
        # local named `top` overwrote the SHEET's top margin, so the first plate was placed
        # from the real margin and every plate after it from wherever the last room's label
        # began -- a third of the upper floor outside the viewBox and not drawn. The guard for
        # that measured the paper-ground rect, which this package removed (the room is the
        # paper now), so the plate states its own origin instead of being inferred from a fill.
        s.append(f'<text class="lb" data-plate="{_attr(lv.get("id") or str(i))}" '
                 f'data-plate-top="{oy:.1f}" x="{ox:.1f}" y="{oy-10:.1f}">'
                 f'{_esc((lv.get("name") or lv["id"]).upper())}</text>')
        if has_lot:
            lx0, ly0, lx1, ly1 = -x_off, -y_off, lot_w - x_off, lot_d - y_off
            s.append(f'<rect class="gd" x="{X(lx0):.1f}" y="{Y(ly1):.1f}" width="{(lx1-lx0)*scale:.1f}" '
                     f'height="{(ly1-ly0)*scale:.1f}" style="stroke-dasharray:{SS.DASH["extent"]}"/>')
            s.append(f'<text class="dm" x="{X(lx0):.1f}" y="{(Y(ly1)-6):.1f}">LOT {_fmt(lot_w)} x {_fmt(lot_d)}</text>')
            sf = setback_front or 0.0
            ss_ = setback_side if setback_side is not None else x_off
            sr = setback_rear if setback_rear is not None else max(0.0, ly1 - H)
            ex0, ey0, ex1, ey1 = ss_ - x_off, sf - y_off, (lot_w - ss_) - x_off, (lot_d - sr) - y_off
            s.append(f'<rect class="gd" x="{X(ex0):.1f}" y="{Y(ey1):.1f}" width="{(ex1-ex0)*scale:.1f}" '
                     f'height="{(ey1-ey0)*scale:.1f}" style="stroke:{L["salmon_deep"]};'
                     f'stroke-dasharray:{SS.DASH["hidden"]}"/>')

        # THE GRID IS EVIDENCE, AND IT IS DRAWN AS CONSTRUCTION. The bay lines used to be
        # dashed inside the block and stopped at its edge; the exemplars this sheet is measured
        # against project every structural line thinly past the walls, which is how a reader
        # sees the discipline the plan was composed on rather than only the marks where it was
        # broken. The line is left visible -- that is what the construction weight is FOR.
        #
        # ...AND IT IS THE EXTENSION LINE OF THE DIMENSION RUN UNDER THE PLATE (WP-13.2). Each
        # bay line runs on past the plate to the runs' overshoot, so the tick on the run stands
        # on the very line the figure above it names; the two stops no bay line reaches -- the
        # clear faces at 0 and W -- get an extension line of their own, from the clear face
        # down. The band sits under everything the plate draws, the lot's front strip
        # included (`extra_bottom`), so a stoop or a setback never has a run through it.
        #
        # THE FIGURE ABOVE THE PLATE CARRIES NO PRIME, DELIBERATELY. Sheet.jsx:449 writes
        # `9′`; the gate reads this figure with a regex that ends `(\d+)</text>`
        # (tests/test_sheet_coherence.py, `_FIG`), and a gate row may not be loosened to
        # pass. The unit is stated by the run under the plate instead, whose figures are
        # feet-and-inches. If the gate's reader is ever widened, the prime goes here.
        bm = fp.get("bay_module_ft")
        stops, b = [0.0], bm
        while bm and b < W - 0.01:          # no module stated: no bay lines (the schedule says so)
            stops.append(b); b += bm
        stops.append(float(W))
        band_top = Y(draw_y0) + extra_bottom
        band_bot = band_top + DIM_RUN_OFF_PX[1] + DIM_TICK_PX
        for n, b in enumerate(stops[1:-1], 1):
            # `data-bay`: a bay line is told from the other construction lines sharing `.gd` by
            # what it IS, so "no module, no bay line" can be asserted as none (WP-14.6, G5)
            s.append(f'<line class="gd" data-bay="{n}" x1="{X(b):.1f}" y1="{Y(draw_y0 + draw_H) - 16:.1f}" '
                     f'x2="{X(b):.1f}" y2="{band_bot:.1f}"/>')
            s.append(f'<text class="dm" x="{X(b):.1f}" y="{Y(draw_y0 + draw_H) - 20:.1f}" '
                     f'text-anchor="middle" style="font-size:7px;fill:{L["hair"]}">{n * bm:g}</text>')
        for m in (0.0, float(W)):
            s.append(f'<line class="gd" x1="{X(m):.1f}" y1="{Y(0.0):.1f}" '
                     f'x2="{X(m):.1f}" y2="{band_bot:.1f}"/>')
        lvid = _attr(lv.get("id") or str(i))
        s.append(f'<g data-run="bays" data-level="{lvid}">')
        s.extend(dim_run(X, band_top + DIM_RUN_OFF_PX[0], stops))
        s.append('</g>')
        s.append(f'<g data-run="overall" data-level="{lvid}">')
        s.extend(dim_run(X, band_top + DIM_RUN_OFF_PX[1], [0.0, float(W)]))
        s.append('</g>')
        # THE SCALE BAR'S ZERO STANDS ON THIS FUNCTION'S X(0.0) -- the ground plate's clear
        # face, the datum every bay figure above is struck from -- and the foot of the sheet
        # reads it from here rather than re-spelling the plate's affine (WP-13.2).
        if i == 0:
            ground_X = X

        # the reserved voids, under the walls: a court is drawn OPEN (OQ 55) -- the ground
        # colour and a hatch, so it reads as the outside it is and not as a room nobody labelled
        for r in lv["rooms"]:
            g = r.get("geometry")
            if not g or not g.get("void"): continue
            x, y, w, h = g["x_ft"], g["y_ft"], g["width_ft"], g["depth_ft"]
            if g["void"].get("roofed"):
                s.append(f'<rect x="{X(x):.1f}" y="{Y(y+h):.1f}" width="{w*scale:.1f}" '
                         f'height="{h*scale:.1f}" fill="{L["paper_mat"]}" stroke="none"/>')
            else:
                s.append(f'<rect x="{X(x):.1f}" y="{Y(y+h):.1f}" width="{w*scale:.1f}" '
                         f'height="{h*scale:.1f}" fill="url(#openvoid)" stroke="none"/>')

        # the walls, as bodies
        for bd in level_bands[i]:
            cls = "pm" if bd["kind"] == "masonry" else "pp"
            blk = f' data-block="{_attr(bd["block"])}"' if bd.get("block") is not None else ""
            # `data-t` IS THE THICKNESS, IN INCHES, AND THE RECTANGLE DOES NOT CARRY IT.
            # `wall_bands` says why twenty lines into its own body: a pier between two windows
            # is a run SHORTER than the wall is thick, so the short side of the rectangle is its
            # LENGTH. Until this the sheet published the rectangle and nothing else, and the one
            # guard over the thicknesses read `min(width, height)` -- which held while every run
            # was longer than it was thick and convicted the drawing the moment the merge's
            # placement produced a 0.365 ft masonry stub, reporting a bearing wall drawn thinner
            # than a partition. The band knew the answer and the plate had nowhere to put it.
            s.append(f'<rect class="{cls}" data-wall="{_attr(bd["wall"])}" '
                     f'data-t="{bd["t_ft"] * 12.0:.1f}"{blk} x="{X(bd["x_ft"]):.1f}" '
                     f'y="{Y(bd["y_ft"] + bd["depth_ft"]):.1f}" width="{bd["width_ft"]*scale:.1f}" '
                     f'height="{bd["depth_ft"]*scale:.1f}"><title>{_esc(bd["why"])}</title></rect>')

        # ---------------------------------------------------------- the stoop and the stacks
        # WP-11.4, from plan["threshold"] and plan["hearths"] and from nothing else. The
        # STACK is drawn on every plate because it passes through every floor; the STOOP
        # only on the ground, because it is at grade. Both in the wall's own body: they are
        # brick, and this drawing says so with the poché it already has for brick.
        for sk in ((plan.get("hearths") or {}).get("stacks") or []):
            s.append(f'<rect class="st" data-stack="{_attr(sk["wall"])}" x="{X(sk["x_ft"]):.1f}" '
                     f'y="{Y(sk["y_ft"] + sk["depth_ft"]):.1f}" '
                     f'width="{sk["width_ft"]*scale:.1f}" height="{sk["depth_ft"]*scale:.1f}">'
                     f'<title>{_esc("chimney stack, %s in square%s, %s to the %s gable end" % (sk["stack_plan_in"], " (a judgment, not a measurement)" if sk.get("stack_plan_judgment") else "", sk["side"], sk["wall"]))}</title></rect>')
        # ------------------------------------------------- the terrace at grade (WP-11.10)
        # Drawn OPEN -- an edge and a name, no poché and no wash -- which is what OQ 55's
        # reserved voids already do and what all four exemplar plans do with a terrace. On the
        # level the appendage's own record names, NOT hard-coded to the ground: every appendage
        # in this corpus is at grade and a hard-coded plate would HIDE a future one rather than
        # refuse it, which is the silent third state this repository keeps abolishing.
        for ap in [a for a in ((plan.get("appendages") or {}).get("placed") or [])
                   if a.get("level", 0) == lv.get("index", i)]:
            r_ = ap["rect"]
            s.append(f'<g data-appendage="{_attr(ap["room"])}" '
                     f'data-appendage-wall="{_attr(ap["wall"])}">')
            why = ("at grade, unroofed, appended to %s on its %s face"
                   % (", ".join(ap["serves"]), ap["wall"]))
            if ap.get("drawn_as"):
                # WP-19.1: an entry porch says what it is drawn as, on the record
                why = ap["drawn_as"]
            s.append(f'<rect class="ap" x="{X(r_["x_ft"]):.1f}" '
                     f'y="{Y(r_["y_ft"] + r_["depth_ft"]):.1f}" '
                     f'width="{r_["width_ft"]*scale:.1f}" '
                     f'height="{r_["depth_ft"]*scale:.1f}">'
                     f'<title>{_esc(why)}</title></rect>')
            nm_ = (ap.get("name") or ap["room"]).upper()
            if ap.get("kind") == "porch" and not (
                    r_["width_ft"] * scale > 8.5 * len(nm_) and r_["depth_ft"] * scale > 16):
                # WP-19.1. A PORCH'S NAME IS NEVER DROPPED. A stoop is narrower than its own
                # name (10.2 ft against "ENTRANCE PORTICO"), and a room with no name on the
                # sheet is a room the reader cannot find.
                # beside the platform on a front or rear porch, above it on a flank porch:
                # clear of the flight in front and of the dimension strings beyond it
                if ap["wall"] in ("S", "N"):
                    _anchor = "start"
                    _cx = X(r_["x_ft"] + r_["width_ft"]) + 8.0
                    _cy = Y(r_["y_ft"] + r_["depth_ft"] / 2) + 4.0
                else:
                    _anchor = "middle"
                    _cx = X(r_["x_ft"] + r_["width_ft"] / 2)
                    _cy = Y(r_["y_ft"] + r_["depth_ft"]) - 6.0
                s.append(f'<text class="nm" data-appendage-name="{_attr(ap["room"])}" '
                         f'text-anchor="{_anchor}" x="{_cx:.1f}" y="{_cy:.1f}">{_esc(nm_)}</text>')
            elif r_["width_ft"] * scale > 8.5 * len(nm_) and r_["depth_ft"] * scale > 16:
                s.append(f'<text class="nm" text-anchor="middle" '
                         f'x="{X(r_["x_ft"] + r_["width_ft"]/2):.1f}" '
                         f'y="{Y(r_["y_ft"] + r_["depth_ft"]/2) + 4:.1f}">{_esc(nm_)}</text>')
            s.append('</g>')
        if i == 0:
            for st in ((plan.get("threshold") or {}).get("steps") or []):
                # `data-threshold` names the ROOM, as it does in the browser sheet, so a
                # selector written for one renderer finds the same thing in the other; the
                # part is on the rect inside it.
                s.append(f'<g data-threshold="{_attr(st["room"])}">')
                for key, why in (("platform", "stoop platform"),
                                 ("flight", "%s risers at %s in, treads %s in"
                                  % (st["riser_count"], st["riser_height_in"], st["tread_depth_in"]))):
                    r_ = st.get(key)
                    if not r_: continue
                    s.append(f'<rect class="st" data-part="{key}" x="{X(r_["x_ft"]):.1f}" '
                             f'y="{Y(r_["y_ft"] + r_["depth_ft"]):.1f}" '
                             f'width="{r_["width_ft"]*scale:.1f}" height="{r_["depth_ft"]*scale:.1f}">'
                             f'<title>{_esc(why)}</title></rect>')
                for ns in (st.get("nosings") or []):
                    x1, y1, x2, y2 = ns["line"]
                    s.append(f'<line class="ns" x1="{X(x1):.1f}" y1="{Y(y1):.1f}" '
                             f'x2="{X(x2):.1f}" y2="{Y(y2):.1f}"/>')
                s.append('</g>')

        # ---------------------------------------------------------- labels
        # Wrapped, shrunk and where necessary turned to fit the room; never truncated. The
        # names are set in roman capitals and letterspaced, which is the standard's own
        # `--tr-room` and the case every exemplar plan uses -- the previous sheet set them in
        # mixed case with no tracking, in whatever sans the reader's machine substituted for a
        # webfont the SVG never carried.
        for r in lv["rooms"]:
            g = r.get("geometry")
            if not g: continue
            x, y, w, h = g["x_ft"], g["y_ft"], g["width_ft"], g["depth_ft"]
            cx, cy = X(x + w/2), Y(y + h/2)
            # WHAT THE LABEL SAYS AND HOW IT IS FITTED LIVE IN `_room_label` (WP-13.2), one
            # function with two callers: this loop draws it, and `furniture_key_plan` keeps the
            # furniture key clear of it before any plate is drawn. The fit itself is unchanged.
            lab = _room_label(r, g, wall, scale, working, diverged_ids)
            if not lab: continue
            lines, size, dsize, tsize, block = (lab["lines"], lab["size"], lab["dsize"],
                                                lab["tsize"], lab["block"])
            star, dim, tail = lab["star"], lab["dim"], lab["tail"]
            gx = f'<g transform="rotate(-90 {cx:.1f} {cy:.1f})">' if lab["turned"] else '<g>'
            s.append(gx)
            # NAMED `label_top`, AND THE NAME IS THE WHOLE FIX. This was `top`, the SHEET'S TOP
            # MARGIN, read by both `total_h` and `oy`; reassigning it here positioned the first
            # plate from the real margin and every plate after it from wherever the last room's
            # label began. A third of the upper floor was outside the viewBox and simply not
            # drawn. Lucas found it by looking at the sheet; nothing in the suite could.
            label_top = cy - block/2
            # `li`, NOT `i`: the plate loop is `for i, lv in enumerate(levels)` and this inner
            # loop REBOUND IT, so `level_marks[i]` below read the wrong level's marks.
            for li, ln in enumerate(lines):
                # style=, not font-size=: a presentation attribute loses to `.nm`, so a fitted
                # size written as an attribute is computed, ignored, and the label overflows.
                # And the x is nudged by half a track: SVG adds letter-spacing after the LAST
                # glyph too, which walks a centred label left by exactly that much.
                s.append(f'<text class="nm" x="{cx + ROOM_TRACK * size / 2:.1f}" '
                         f'y="{label_top + (li + 0.72) * size * 1.2:.1f}" '
                         f'style="font-size:{size:.2f}px" text-anchor="middle">{_esc(ln)}</text>')
            below = label_top + len(lines) * size * 1.2
            if dsize:
                s.append(f'<text class="dm" x="{cx:.1f}" y="{below + dsize:.1f}" '
                         f'style="font-size:{dsize:.2f}px" text-anchor="middle">{_esc(dim)}</text>')
                if star:
                    sx = cx + 0.30 * dsize * len(dim) + 0.30 * dsize
                    s.append(f'<text class="dm" x="{sx:.1f}" y="{below + dsize:.1f}" '
                             f'style="font-size:{dsize:.2f}px;fill:{L["salmon_deep"]}">{star}</text>')
                below += dsize * 1.5
            elif star:
                s.append(f'<text class="dm" x="{cx:.1f}" y="{below + 5.0:.1f}" '
                         f'style="font-size:5.00px;fill:{L["salmon_deep"]}" '
                         f'text-anchor="middle">{star}</text>')
            if tail:
                s.append(f'<text class="dm" x="{cx:.1f}" y="{below + tsize:.1f}" '
                         f'style="font-size:{tsize:.2f}px;fill:{L["ink3"]}" '
                         f'text-anchor="middle">{_esc(tail)}</text>')
            s.append('</g>')

        # ------------------------------------------------------------- the fire
        # PORTED FROM MAIN AT THE MERGE (its WP-11.4), into this branch's sheet standard.
        # Main added a drawn fireplace against the renderer WP-11.1 replaced, so its own colours
        # (`PAL["rule"]`, `PAL["ink"]`, `PAL["copper"]`) name a palette this file no longer has.
        # The MARK is main's and the INK is Graphic Standard No. 1's: a chimney breast is
        # masonry, so it is drawn in the masonry poche class rather than as a thin outline,
        # which would make it read as a cupboard. Dropping it would have been a silent loss of
        # a feature the other branch shipped, which is what a merge must not do.
        #
        # Drawn BEFORE the openings so a window tick reads over the breast rather than under it.
        # A hearth the record states on an `interior` wall is NOT DRAWN and is counted instead:
        # the record names the wall it is opposite and this renderer does not know which of four
        # sides that is, and putting it on a plausible one is the invention this layer exists
        # to stop.
        #
        # AND A FIRE THE PLACEMENT REFUSED IS NOT DRAWN EITHER (WP-13.2). `threshold.hearth_pass`
        # judges every stated breast against the room's own element box and writes the verdict
        # to `plan["hearths"]["breasts"]`; on the CP-SAT sheet the drawing and dining rooms'
        # declared W walls were released by the solver and this block drew their fires 19 and
        # 25 ft inboard of the west face with no flue behind them. The verdict is READ here and
        # not re-derived: one judge, and the plate draws what it allowed. In the WORKING
        # register the refusal is drawn as a dashed ghost where the declared wall would have put
        # the breast, carrying the reason -- the register that already carries the △ and the ∗
        # -- and in the presentation register nothing is drawn and the record carries it.
        _verdict = {(row.get("level"), row.get("room"), row.get("index")): row
                    for row in ((plan.get("hearths") or {}).get("breasts") or [])}
        for r in lv["rooms"]:
            for _hn, h in enumerate(r.get("hearth") or []):
                _v = _verdict.get((lv.get("index", i), r["id"], _hn))
                if _v is not None and not _v.get("drawn"):
                    if working and _v.get("x_ft") is not None:
                        s.append(f'<rect data-hearth-refused="{_attr(r["id"])}" '
                                 f'x="{X(_v["x_ft"]):.1f}" y="{Y(_v["y_ft"] + _v["depth_ft"]):.1f}" '
                                 f'width="{_v["width_ft"] * scale:.1f}" '
                                 f'height="{_v["depth_ft"] * scale:.1f}" fill="none" '
                                 f'stroke="{L["salmon_deep"]}" stroke-width="{SS.LW["fine"]}" '
                                 f'stroke-dasharray="3 2">'
                                 f'<title>{_esc(r.get("name") or r["id"])}: fireplace NOT DRAWN -- '
                                 f'{_esc(_v.get("why") or "refused by the placement")}</title></rect>')
                    continue
                b = HEARTH.breast(r, h)
                if not b or b.get("undrawable"):
                    continue
                bx, by = X(b["x_ft"]), Y(b["y_ft"] + b["depth_ft"])
                bw, bh = b["width_ft"] * scale, b["depth_ft"] * scale
                # AN UNSTATED OPENING IS SAID AS ONE (audit, 27 Sep 2026; auditor D, F11): the
                # tooltip printed "? in opening" over a line drawn at a literal 36 in
                _open = (f'{h["width_in"]} in opening' if h.get("width_in") else
                         f'opening not stated, drawn at {HEARTH.DEFAULT_OPENING_IN:g} in '
                         f'(hearths.DEFAULT_OPENING_IN, Morris Rule II at a 12 ft cube)')
                s.append(f'<rect class="pm" x="{bx:.1f}" y="{by:.1f}" '
                         f'width="{bw:.1f}" height="{bh:.1f}">'
                         f'<title>{_esc(r.get("name") or r["id"])}: fireplace, '
                         f'{_open}, breast '
                         # THE ATTRIBUTION IS PART OF THE FIGURE, and the first port of this
                         # block dropped it -- `— judgment` where main wrote
                         # `— Morris 1734, judgment`. A judgment with no basis named is exactly
                         # what this corpus's own rule forbids one line further than a figure
                         # with no source: `build/arrangement.py` states the basis in as many
                         # words ("its projection is Morris 1734 ... carrying judgment: true"),
                         # and the tooltip a reader hovers is where they meet it.
                         f'{b["projection_in"]} in — Morris 1734, judgment</title></rect>')
                # the opening itself, as a gap in the face of the breast
                # hearths.py's own named default for DRAWING a breast whose opening no record
                # states -- one spelling of it, and the tooltip above says it was taken
                _ow = (h.get("width_in") or HEARTH.DEFAULT_OPENING_IN) / 12.0
                if b["wall"] in ("E", "W"):
                    oy0 = Y(b["y_ft"] + b["depth_ft"] - (b["depth_ft"] - _ow) / 2.0)
                    ox = X(b["x_ft"] + (b["width_ft"] if b["wall"] == "W" else 0))
                    s.append(f'<line x1="{ox:.1f}" y1="{oy0:.1f}" x2="{ox:.1f}" '
                             f'y2="{oy0 + _ow * scale:.1f}" stroke="{L["salmon_deep"]}" '
                             f'stroke-width="{SS.LW["medium"]}"/>')
                else:
                    ox0 = X(b["x_ft"] + (b["width_ft"] - _ow) / 2.0)
                    oy = Y(b["y_ft"] + (b["depth_ft"] if b["wall"] == "S" else 0))
                    s.append(f'<line x1="{ox0:.1f}" y1="{oy:.1f}" '
                             f'x2="{ox0 + _ow * scale:.1f}" y2="{oy:.1f}" '
                             f'stroke="{L["salmon_deep"]}" stroke-width="{SS.LW["medium"]}"/>')

        # ---------------------------------------------------------- openings
        # A WINDOW IS A BREAK IN THE WALL, NOT A BAR LAID ON IT. Until this package a window
        # was one 2.6 px line in gilt struck along the wall line -- colour outlining a thing,
        # which the standard forbids, and a mark that said nothing about the wall it is in. The
        # body is already opened for it above; what is drawn here is the sill outside the wall
        # and the glazing on its centre line, which is what the two lines of a sash are.
        op = level_openings[i]

        def _frame(wl, at, half_px, glazed, edge=None):
            """The three lines that make an opening READ as an opening.

            The wall body already has a hole cut in it and the hole's own ends are the jamb
            returns. What was missing is the frame: without it a window is a gap with a mark
            beside it, which is what a reader sees as a wall that stops and starts for no
            reason. INNER face, OUTER face, and -- for a window -- the glazing on the centre
            line, which is the two lines of a sash. A door gets the first two and its leaf,
            because a door is an opening you pass through and a window is one you do not."""
            t = ext_ft * scale
            # WP-11.14: `edge` is the room's OWN face, off the record. Falling back to the
            # footprint's is what drew two of the tagged plan's exterior doors, with their
            # sills and swings, in open space north of the building.
            if wl in ("S", "N"):
                cx0 = X(at); y0 = Y(edge if edge is not None else (0 if wl == "S" else H))
                out = t if wl == "S" else -t          # outward from the block
                s.append(f'<line class="dr" x1="{cx0-half_px:.1f}" y1="{y0:.1f}" '
                         f'x2="{cx0+half_px:.1f}" y2="{y0:.1f}"/>')
                s.append(f'<line class="sill" x1="{cx0-half_px-2:.1f}" y1="{y0+out:.1f}" '
                         f'x2="{cx0+half_px+2:.1f}" y2="{y0+out:.1f}"/>')
                if glazed:
                    s.append(f'<line class="win" x1="{cx0-half_px:.1f}" y1="{y0+out/2:.1f}" '
                             f'x2="{cx0+half_px:.1f}" y2="{y0+out/2:.1f}"/>')
            else:
                cy0 = Y(at); x0 = X(edge if edge is not None else (0 if wl == "W" else W))
                out = -t if wl == "W" else t
                s.append(f'<line class="dr" x1="{x0:.1f}" y1="{cy0-half_px:.1f}" '
                         f'x2="{x0:.1f}" y2="{cy0+half_px:.1f}"/>')
                s.append(f'<line class="sill" x1="{x0+out:.1f}" y1="{cy0-half_px-2:.1f}" '
                         f'x2="{x0+out:.1f}" y2="{cy0+half_px+2:.1f}"/>')
                if glazed:
                    s.append(f'<line class="win" x1="{x0+out/2:.1f}" y1="{cy0-half_px:.1f}" '
                             f'x2="{x0+out/2:.1f}" y2="{cy0+half_px:.1f}"/>')

        for win in op["windows"]:
            _frame(win["wall"], win["at_ft"], win["width_ft"] * scale / 2, True,
                   win.get("edge_ft"))

        def _door(px, py, horiz, width, dtype, swing_positive, hinge="low"):
            """One opening drawn as the KIND of opening it is. Until WP-6.1 `type` was read by
            no renderer at all, so a pair of doors and a cased opening were both drawn as one
            enormous hinged leaf -- what a reader saw as 'a massive door' with 'no rhyme or
            reason' to its size. The leaf is the medium pen and the arc the construction pen,
            which is the weight ladder doing the work colour used to be asked to do.

            `hinge` is the RECORD's (`openings.py` writes `hinge: "low"` on every door it
            places, and until WP-13.2 nothing read it): "low" is the jamb at the lower
            coordinate ALONG the wall -- west on a horizontal wall, SOUTH on a vertical one.
            This renderer hinged a vertical-wall single leaf on the NORTH jamb, the browser
            sheet did the same, and the DXF hinged it on the south; three drawings of one door
            from two jambs. A is the low jamb and B the high one, in model terms -- on screen a
            vertical wall's low jamb is the LARGER y."""
            half = width * scale / 2
            if horiz: ax0, ay0, bx0, by0 = X(px)-half, Y(py), X(px)+half, Y(py)
            else:     ax0, ay0, bx0, by0 = X(px), Y(py)+half, X(px), Y(py)-half

            def jambs():
                t = ext_ft * scale / 2
                for jx, jy in ((ax0, ay0), (bx0, by0)):
                    if horiz: s.append(f'<line class="dr" x1="{jx:.1f}" y1="{jy-t:.1f}" x2="{jx:.1f}" y2="{jy+t:.1f}"/>')
                    else:     s.append(f'<line class="dr" x1="{jx-t:.1f}" y1="{jy:.1f}" x2="{jx+t:.1f}" y2="{jy:.1f}"/>')

            def leaf(hx, hy, radius, tox, toy):
                if horiz: ex, ey = hx, hy + (-radius if swing_positive else radius)
                else:     ex, ey = hx + (radius if swing_positive else -radius), hy
                s.append(f'<path class="sw" d="M {ex:.1f} {ey:.1f} A {radius:.1f} {radius:.1f} '
                         f'0 0 {sweep_flag((hx, hy), (ex, ey), (tox, toy))} {tox:.1f} {toy:.1f}"/>')
                s.append(f'<line class="dr" x1="{hx:.1f}" y1="{hy:.1f}" x2="{ex:.1f}" y2="{ey:.1f}"/>')

            # WP-13.2. The sweep flag was a TABLE -- `(0 if swing_positive else 1) if horiz
            # else (1 if swing_positive else 0)` from WP-6.1 to Phase 13 -- and the horizontal
            # arm was inverted, so every leaf on a horizontal wall was drawn as its own mirror
            # about the chord, hollowing back toward the hinge with its W3C centre exactly
            # r*sqrt(2) from it: 8 of 18 arcs on the search sheet, 12 of 28 on the prover's.
            # The one-line fix collapsed the table to `1 if swing_positive else 0`; then the
            # hinge became the record's jamb (see the docstring) and the table would have needed
            # a fourth row. It is DERIVED now, by `sweep_flag`, from where the hinge, the tip
            # and the far jamb actually are -- one rule for every leaf, held by
            # tests/test_drawn_geometry.py's W3C round-trip on the emitted ink and by the gate.
            # `workbench/app/src/sheet/Sheet.jsx::Leaf` derives it the same way.
            if dtype == "double":
                mx, my = (ax0 + bx0) / 2, (ay0 + by0) / 2
                leaf(ax0, ay0, half, mx, my)
                leaf(bx0, by0, half, mx, my)
            elif dtype in ("cased-opening", "open"):
                jambs()                                    # a lining and no leaf
            elif dtype == "pocket":
                jambs()
                if horiz: s.append(f'<line class="sw" x1="{ax0-2*half:.1f}" y1="{ay0:.1f}" x2="{ax0:.1f}" y2="{ay0:.1f}" style="stroke-dasharray:{SS.DASH["extent"]}"/>')
                else:     s.append(f'<line class="sw" x1="{bx0:.1f}" y1="{by0-2*half:.1f}" x2="{bx0:.1f}" y2="{by0:.1f}" style="stroke-dasharray:{SS.DASH["extent"]}"/>')
            elif dtype in ("garage", "bulkhead"):
                jambs()
                dash = f' style="stroke-dasharray:{SS.DASH["hidden"]}"' if dtype == "bulkhead" else ''
                s.append(f'<line class="dr" x1="{ax0:.1f}" y1="{ay0:.1f}" x2="{bx0:.1f}" y2="{by0:.1f}"{dash}/>')
            elif hinge == "high":
                leaf(bx0, by0, 2 * half, ax0, ay0)
            else:
                leaf(ax0, ay0, 2 * half, bx0, by0)

        for d in op["interior"]:
            px, py = (d["pos_ft"], d["at_ft"]) if d["horiz"] else (d["at_ft"], d["pos_ft"])
            _door(px, py, d["horiz"], d["width_ft"], d["type"], d["swing_positive"],
                  d.get("hinge") or "low")
        for d in op["exterior"]:
            wl, p_ = d["wall"], d["at_ft"]
            horiz = wl in ("S", "N")
            # WP-11.14: across the wall from the ROOM's own face, not the footprint's. `W` and
            # `H` remain the fallback for a 0.3.0 record whose entry carries no `edge_ft`, and
            # on a one-rectangle house the two coincide exactly.
            #
            # COMPUTED ONCE AND HANDED TO BOTH, which a mutation pass forced: the frame read
            # `d["edge_ft"]` and the leaf read a local, so reverting either still moved the
            # other and a test comparing two plates could not tell them apart. One opening has
            # one face; two readers of it is how a leaf and its own sill come to disagree.
            _e = d.get("edge_ft")
            if _e is None:
                _e = (0.0 if wl == "S" else H) if horiz else (0.0 if wl == "W" else W)
            _frame(wl, p_, d["width_ft"] * scale / 2, False, _e)
            px, py = (p_, _e) if horiz else (_e, p_)
            _door(px, py, horiz, d["width_ft"], d["type"], wl in ("S", "W"),
                  d.get("hinge") or "low")

        # ---------------------------------------------------------- the stair
        # Drawn from plan["stair"] and from nothing else (WP-6.2). Treads, a nosing on each,
        # and an arrow that says which way is up -- `up_direction` has been on the record since
        # WP-9.6 and no renderer read it, so a stair was a set of parallel lines with a count
        # of risers printed over them.
        st = plan.get("stair")
        if st and (st.get("level") or 0) == i and st.get("flights"):
            for fl in st["flights"]:
                fx, fy = fl["x_ft"], fl["y_ft"]
                fw, fd = fl["width_ft"], fl["depth_ft"]
                s.append(f'<rect class="fn" x="{X(fx):.1f}" y="{Y(fy+fd):.1f}" '
                         f'width="{fw*scale:.1f}" height="{fd*scale:.1f}"/>')
                n = max(1, fl.get("treads") or 1)
                horiz_run = fl["direction"] in ("E", "W")
                for t in range(1, n):
                    if horiz_run:
                        tx = fx + fw * (t / n)
                        s.append(f'<line class="fn" x1="{X(tx):.1f}" y1="{Y(fy):.1f}" '
                                 f'x2="{X(tx):.1f}" y2="{Y(fy+fd):.1f}"/>')
                    else:
                        ty = fy + fd * (t / n)
                        s.append(f'<line class="fn" x1="{X(fx):.1f}" y1="{Y(ty):.1f}" '
                                 f'x2="{X(fx+fw):.1f}" y2="{Y(ty):.1f}"/>')
            f0 = st["flights"][0]
            # the arrow runs the length of the first flight, in its own stated direction
            d0 = f0["direction"]
            ax_, ay_ = X(f0["x_ft"] + f0["width_ft"]/2), Y(f0["y_ft"] + f0["depth_ft"]/2)
            run = (f0["width_ft"] if d0 in ("E", "W") else f0["depth_ft"]) * scale * 0.34
            dx, dy = {"N": (0, -1), "S": (0, 1), "E": (1, 0), "W": (-1, 0)}.get(d0, (0, -1))
            hx, hy = ax_ + dx*run, ay_ + dy*run
            s.append(f'<line class="dr" x1="{ax_-dx*run:.1f}" y1="{ay_-dy*run:.1f}" '
                     f'x2="{hx:.1f}" y2="{hy:.1f}"/>')
            s.append(f'<path class="dr" d="M {hx - dx*5 - dy*3:.1f} {hy - dy*5 + dx*3:.1f} '
                     f'L {hx:.1f} {hy:.1f} L {hx - dx*5 + dy*3:.1f} {hy - dy*5 - dx*3:.1f}"/>')
            s.append(f'<text class="dm" x="{ax_ - dy*10:.1f}" y="{ay_ + dx*10 + 3:.1f}" '
                     f'text-anchor="middle">UP {st["risers"]}R</text>')
        elif st and (st.get("level") or 0) == i and st.get("unplaced"):
            # THE NOTE USED TO BE SET ACROSS THE ROOM'S OWN NAME. It was centred on the stair
            # well, and a stair well is inside a stair hall, so on the shipped Tidewater sheet
            # "STAIR NOT DRAWN — SEE RECORD" was drawn straight through "STAIR HALL" and
            # neither could be read. The disclosure is a note, so it goes where the notes go --
            # the schedule below the border -- and what stays on the field is the well itself,
            # drawn as the reserved void it is: hatched, with no stair in it, which is a
            # truer picture than a sentence lying across a label.
            g0 = st.get("well") or {}
            if g0:
                s.append(f'<rect class="gd" x="{X(g0["x_ft"]):.1f}" '
                         f'y="{Y(g0["y_ft"] + g0["depth_ft"]):.1f}" '
                         f'width="{g0["width_ft"]*scale:.1f}" height="{g0["depth_ft"]*scale:.1f}" '
                         f'style="stroke-dasharray:{SS.DASH["extent"]}"><title>the stair well: '
                         f'{_esc(str((st.get("unplaced") or {}).get("reason") or ""))}</title></rect>')

        # fixtures, from room["fixture_layout"] and from nothing else
        for r in lv["rooms"]:
            for f in (r.get("fixture_layout") or []):
                if f.get("unplaced") or f.get("x_ft") is None: continue
                s.append(f'<rect class="fn" x="{X(f["x_ft"]):.1f}" y="{Y(f["y_ft"]+f["depth_ft"]):.1f}" '
                         f'width="{f["width_ft"]*scale:.1f}" height="{f["depth_ft"]*scale:.1f}" '
                         f'style="stroke-dasharray:{SS.DASH["extent"]}"><title>{_esc(f["item"])}</title></rect>')

        # furniture, from room["furniture_layout"] and from nothing else (WP-11.3). The fine
        # pen, SOLID -- the fixtures keep their dash, so a reader can tell a derived wet
        # fixture from a derived furniture arrangement without a legend. The shapes are
        # furniture/symbols.json's, mapped into each item's own rectangle by
        # build/furniture.py::marks_for; this renderer computes no geometry of its own, which
        # is what lets the browser sheet draw the same marks from the same one answer.
        for r in lv["rooms"]:
            for f in (r.get("furniture_layout") or []):
                for m in (f.get("marks") or []):
                    if "rect" in m:
                        mx, my, mw, mh = m["rect"]
                        s.append(f'<rect class="fu" x="{X(mx):.1f}" y="{Y(my + mh):.1f}" '
                                 f'width="{mw * scale:.1f}" height="{mh * scale:.1f}">'
                                 f'<title>{_esc(f["item"])}</title></rect>')
                    elif "line" in m:
                        x1, y1, x2, y2 = m["line"]
                        s.append(f'<line class="fu" x1="{X(x1):.1f}" y1="{Y(y1):.1f}" '
                                 f'x2="{X(x2):.1f}" y2="{Y(y2):.1f}"/>')
                    elif "circle" in m:
                        cx_, cy_, rr = m["circle"]
                        s.append(f'<circle class="fu" cx="{X(cx_):.1f}" cy="{Y(cy_):.1f}" '
                                 f'r="{rr * scale:.1f}"><title>{_esc(f["item"])}</title></circle>')

        # ---------------------------------------------------------- the key (WP-13.2)
        # A NUMERAL ON EVERY MARK AND A KEY IN THE ROOM, so a printed plate names what it
        # draws. Fitted by `furniture_key_plan` before the sheet was sized (a refused key is
        # already in the margin schedule); this pass only adds the plate's origin. `.dm` is the
        # sheet's small mono lettering -- the dimension line, the stair's UP, the scale figures
        # -- and the key takes it with its size in `style=`, which is where a fitted size wins
        # (tests/test_drawn_labels.py). A key line carries NO <title>: the line IS the
        # disclosure, and a child element would hide its text from any reader of the ink.
        for r in lv["rooms"]:
            kr = key_plan[i].get(r["id"])
            if not kr:
                continue
            g = r["geometry"]
            ox_, oy_ = X(g["x_ft"]), Y(g["y_ft"] + g["depth_ft"])    # the room's NW corner
            for n, (nx, ny, anchor, nsize, _box) in kr["numerals"]:
                s.append(f'<text class="dm" data-key-numeral="{n}" data-key-room="{_attr(r["id"])}" '
                         f'x="{ox_ + nx:.1f}" y="{oy_ + ny:.1f}" text-anchor="{anchor}" '
                         f'style="font-size:{nsize:.2f}px">{n}</text>')
            fit = kr["fit"]
            if not fit:
                continue          # refused: in the margin schedule, under the room's name
            size = fit["size"]
            for k, (line, (n, f, _kind)) in enumerate(zip(kr["lines"], kr["entries"])):
                # the record's own `of` where a counted piece states one, else the name's word
                count = f.get("of") or key_count(f["item"])
                cnt = f' data-count="{_attr(count)}"' if count else ""
                if fit["turned"]:
                    # read from the foot of the sheet: the block stands on its bottom edge and
                    # each line is a column, glyph tops to the left, the first line leftmost
                    tx = ox_ + fit["x0"] + k * size * KEY_LEAD + 0.8 * size
                    ty = oy_ + fit["y1"]
                    s.append(f'<text class="dm" data-key="{_attr(r["id"])}" data-key-item="{n}"{cnt} '
                             f'x="{tx:.1f}" y="{ty:.1f}" transform="rotate(-90 {tx:.1f} {ty:.1f})" '
                             f'style="font-size:{size:.2f}px">{_esc(line)}</text>')
                else:
                    tx = ox_ + fit["x0"]
                    ty = oy_ + fit["y0"] + k * size * KEY_LEAD + 0.8 * size
                    s.append(f'<text class="dm" data-key="{_attr(r["id"])}" data-key-item="{n}"{cnt} '
                             f'x="{tx:.1f}" y="{ty:.1f}" style="font-size:{size:.2f}px">{_esc(line)}</text>')


        # ---------------------------------------------------------- P7, at its location
        # A compromise is counted AND appears on the drawing, at its location (OQ 33). The
        # count is in the schedule below the border; the MARKS stay here, on the cut line, in
        # the working register -- in ink and never in colour, because colour in this drawing
        # names a material and does not flag a condition.
        if working:
            drawn_mk, _unlocated_mk = level_marks[i]
            for mk, runs, at_along in drawn_mk:
                vert = mk.get("axis") == "x"
                at = mk.get("at_ft", 0.0)
                for lo, hi in runs:
                    if vert: x1 = x2 = X(at); y1, y2 = Y(lo), Y(hi)
                    else:    y1 = y2 = Y(at); x1, x2 = X(lo), X(hi)
                    s.append(f'<line class="gd" x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" '
                             f'y2="{y2:.1f}" style="stroke:{L["ink2"]};stroke-dasharray:3 3"/>')
                gx0, gy0 = (X(at), Y(at_along)) if vert else (X(at_along), Y(at))
                s.append(f'<path class="mk" d="M {gx0:.1f} {gy0-4.5:.1f} L {gx0+4.0:.1f} '
                         f'{gy0+3.0:.1f} L {gx0-4.0:.1f} {gy0+3.0:.1f} Z"><title>'
                         f'{_esc(str(mk.get("off_ft")))} ft off the bay line</title></path>')

    # ------------------------------------------------------------- the foot of the sheet
    foot_y = top + extra_top + ph + extra_bottom + DIM_BAND_PX + 26
    # A GRAPHIC SCALE, not a line with a number beside it. Alternating cells so a reader can
    # step a dimension off the sheet, which is what a scale bar is for and what one line is not.
    #
    # ITS ZERO STANDS ON THE GROUND PLATE'S CLEAR FACE, x = 0 (WP-13.2). It stood at `M + BP`,
    # the sheet's hard left margin -- the plate's own origin and model x = -4.42 ft on the
    # Tidewater sheet, the drawn-extent margin, which is nothing drawn -- ruled 26 px straight
    # under the plan on the sheet's strongest alignment, so a reader laying a straightedge from
    # its 0 to the first bay line read 13.4 ft against a figure that says 9. `ground_X` is the
    # SAME function the bay figures are struck from, bound in the level loop above; a second
    # spelling of the affine here is exactly how the two would drift again.
    sx0 = ground_X(0.0)
    cell = 5 * scale                       # five feet a cell
    for k in range(4):
        s.append(f'<rect x="{sx0 + k*cell:.1f}" y="{foot_y:.1f}" width="{cell:.1f}" height="5" '
                 f'fill="{L["ink"] if k % 2 == 0 else L["paper"]}" stroke="{L["ink"]}" stroke-width="0.6"/>')
    for k, ft in ((0, 0), (2, 10), (4, 20)):
        s.append(f'<text class="dm" x="{sx0 + k*cell:.1f}" y="{foot_y + 16:.1f}" '
                 f'text-anchor="middle">{ft}</text>')
    s.append(f'<text class="dm" x="{sx0 + 4*cell + 10:.1f}" y="{foot_y + 16:.1f}">FT</text>')

    # A COMPASS ROSE. The room rectangles are axis-aligned to the model frame and not to true
    # north, so an honest rose points up and SAYS what bearing that up direction has on the
    # ground -- `street_bearing_deg` is reported, never used to rotate the drawing.
    nx, ny = total_w - M - BP - 22, foot_y + 4
    s.append(f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="13" fill="none" stroke="{L["hair"]}" stroke-width="0.7"/>')
    s.append(f'<path d="M {nx:.1f} {ny-13:.1f} L {nx+4:.1f} {ny:.1f} L {nx:.1f} {ny+13:.1f} '
             f'L {nx-4:.1f} {ny:.1f} Z" fill="{L["ink"]}" stroke="none"/>')
    s.append(f'<path d="M {nx:.1f} {ny+13:.1f} L {nx+4:.1f} {ny:.1f} L {nx-4:.1f} {ny:.1f} Z" '
             f'fill="{L["paper"]}" stroke="{L["ink"]}" stroke-width="0.6"/>')
    for lbl, ddx, ddy in (("N", 0, -19), ("S", 0, 22), ("E", 19, 3), ("W", -19, 3)):
        s.append(f'<text class="dm" x="{nx+ddx:.1f}" y="{ny+ddy:.1f}" text-anchor="middle" '
                 f'style="font-size:7px">{lbl}</text>')
    street_bearing = site.get("street_bearing_deg") if has_lot else None
    cap = "NORTH IS UP" + (f" · STREET BEARS {street_bearing:.0f}°" if street_bearing is not None else "")
    # BESIDE the rose, not under it: under it the caption sat on the title block's own rule and
    # the two were drawn through each other.
    s.append(f'<text class="lb" x="{nx - 34:.1f}" y="{ny + 3:.1f}" text-anchor="end">{cap}</text>')

    # ------------------------------------------------------------- the title block
    sched_y = foot_y + 52
    s.append(f'<line x1="{M+BP:.1f}" y1="{sched_y - 14:.1f}" x2="{total_w-M-BP:.1f}" '
             f'y2="{sched_y - 14:.1f}" stroke="{L["rule"]}" stroke-width="1"/>')
    for k, (ink, line) in enumerate(schedule):
        s.append(f'<text class="lb" x="{M+BP:.1f}" y="{sched_y + 14*k:.1f}" '
                 f'style="fill:{ink}">{_esc(line)}</text>')
    # WP-6.1: the △ has been drawn since OQ 33 and was defined only in running prose, so a
    # reader meeting one on the drawing had nothing to read it BY and reported it as arrows
    # that "seem to point to anything and everything". A symbol a drawing uses is a symbol the
    # drawing defines, and the definition belongs in the margin with the rest of the notes.
    if _legend_row:
        ly = sched_y + 14 * len(schedule)
        s.append(f'<path class="mk" d="M {M+BP+4:.1f} {ly-4.5:.1f} L {M+BP+8:.1f} {ly+3.0:.1f} '
                 f'L {M+BP:.1f} {ly+3.0:.1f} Z"/>')
        s.append(f'<text class="lb" x="{M+BP+16:.1f}" y="{ly+3:.1f}">'
                 f'A CUT OFF THE BAY LINE — NO BEARING WALL UNDER IT</text>')

    # ------------------------------------------------------------- what the record asked for
    # Drawn in BOTH registers, and that is the ruling this port carries rather than an
    # oversight: the `∗` on the field is a working mark and this table is what the mark MEANS.
    # A presentation sheet that keeps the mark and drops its explanation is the state WP-6.1
    # found the relaxation triangle in -- a symbol a drawing uses with nothing to read it by.
    if all_diverged:
        ty = top + extra_top + ph + extra_bottom + foot_h + sched_h + 4.0
        s.append(f'<text class="lb" x="{M+BP:.1f}" y="{ty:.0f}" style="fill:{L["salmon_deep"]}">'
                 f'WHAT THE RECORD ASKED FOR — ∗ ROOMS, DRAWN AGAINST DECLARED</text>')
        for n, line in enumerate(_table_text):
            cx0 = M + BP + (n // max(1, _table_rows)) * _table_col_w
            cy0 = ty + 15 + (n % max(1, _table_rows)) * 11
            s.append(f'<text class="dm" x="{cx0:.1f}" y="{cy0:.1f}">{_esc(line)}</text>')
    s.append('</svg>')
    open(path, "w").write("\n".join(s))
    return path


# ------------------------------------------------------------------ opening geometry
# WP-6.1. These five numbers and four helpers are the whole of what an opening needs to be
# drawn, and they are duplicated ON PURPOSE in workbench/app/src/sheet/derive.js -- the two
# renderers of one record must not quietly disagree, and until this package they did, about
# exterior doors (this file drew none), about door width (this file hardcoded 3 ft) and
# about door TYPE (neither read it). tests/fixtures/sheet_symbols/*.json is the contract
# they are both held to; a change here that is not made there fails two suites.
JAMB_FT = 0.35              # the reveal either side of a leaf
MIN_SOLID_FT = 1.0          # masonry between two openings on one wall
DEFAULT_DOOR_FT = 3.0
DEFAULT_EXT_DOOR_FT = 3.5

def required_wall_ft(width_ft):
    """A door is the leaf AND its jambs; a wall run shorter than this cannot hold it.

    Replaces a flat 3.2 ft test that refused to DRAW a door the solver would PROVE on
    2 ft, so a closet door held as a fact and appeared in no drawing (OQ 41/63). A closet
    door is genuinely narrower than a parlour's, and now draws at its own width."""
    return width_ft + 2 * JAMB_FT

def _shared_run(a, b, tol=0.4):
    """Where two rooms touch, and over how much run: (at, lo, hi, horiz) or None.
    Whether the run is ENOUGH is the caller's question -- it depends on the door."""
    ax, ay, aw, ah = a["x_ft"], a["y_ft"], a["width_ft"], a["depth_ft"]
    bx, by, bw, bh = b["x_ft"], b["y_ft"], b["width_ft"], b["depth_ft"]
    if abs((ax+aw)-bx) <= tol or abs((bx+bw)-ax) <= tol:
        x = bx if abs((ax+aw)-bx) <= tol else ax
        lo, hi = max(ay, by), min(ay+ah, by+bh)
        if hi > lo: return (x, lo, hi, False)
    if abs((ay+ah)-by) <= tol or abs((by+bh)-ay) <= tol:
        y = by if abs((ay+ah)-by) <= tol else ay
        lo, hi = max(ax, bx), min(ax+aw, bx+bw)
        if hi > lo: return (y, lo, hi, True)
    return None

def _shared(a, b, tol=0.4, need=None, width_ft=None):
    """((px, py), horiz) at the middle of the shared run, or None if it will not hold the
    door. `width_ft` states the leaf so the test is the door's own; `need` overrides the
    run outright. Callers that pass neither keep the historical 3.2 ft floor."""
    if need is None:
        need = required_wall_ft(width_ft) if width_ft else 3.2
    seg = _shared_run(a, b, tol)
    if not seg: return None
    at, lo, hi, horiz = seg
    if hi - lo < need: return None
    return (((lo+hi)/2, at), True) if horiz else ((at, (lo+hi)/2), False)

def _edge_of(g, wall, box=None):
    """Where an EXTERIOR opening in this room's `wall` is drawn across the wall. WP-11.14.

    The element's own face where the room's element is known, and the room's face otherwise --
    and that order is the point rather than a default. `render()` draws the exterior poché
    OUTWARD from the element's edge, so an opening cut in that wall belongs on the element's
    face; a room may sit up to `tol` inside it and still be a boundary room. On every shipped
    plan the rooms tile the block exactly, so the two coincide and this is the identity.

    The INTERIOR branch of `derive_openings` uses the room's own shared face, correctly, and
    that asymmetry is why this is a named function: the two questions look identical and are
    not, and a first version of this package answered them with one expression.
    """
    if box:
        bx, by, bW, bH = box
        return {"S": by, "N": by + bH, "W": bx, "E": bx + bW}[wall]
    return {"S": g["y_ft"], "N": g["y_ft"] + g["depth_ft"],
            "W": g["x_ft"], "E": g["x_ft"] + g["width_ft"]}[wall]


def _boundary_wall(g, wall, W, H, tol=0.6, box=None):
    """The run of a room's edge on its OWN element's boundary: (wall, lo, hi, edge_ft).

    WP-11.14. `box` is `(x, y, W, H)` of the massing element the room stands in, from
    `elements.bounds_index` -- the same reader `openings.py` has used since WP-11.9. Without
    it this function asked whether the room touched the FOOTPRINT, which on a one-rectangle
    house is the same question and on a dependency is a different one: a room at x = -30 with
    the block at 0..40 satisfied `x <= tol` for reasons of sign rather than of geometry, and
    matched nothing on its other three faces. Measured on a hand-tagged Tidewater, five
    windows standing on their own element's face were dropped as off-footprint and drawn
    nowhere at all.

    `edge_ft` is the fourth return and it is what WP-11.13 found missing: the coordinate of
    the face ITSELF, so the drawing does not have to re-derive it from a rectangle it no
    longer has. `render()` drew every exterior opening at the footprint's edge -- two doors
    of the tagged plan landed 12.00 and 8.98 ft north of the rooms they belong to, in open
    space -- because the entry carried a position ALONG the wall and nothing across it.
    """
    x, y, w, h = g["x_ft"], g["y_ft"], g["width_ft"], g["depth_ft"]
    bx, by, bW, bH = box if box else (0.0, 0.0, W, H)
    if wall == "S" and y <= by + tol: return ("S", x, x + w, by)
    if wall == "N" and y + h >= by + bH - tol: return ("N", x, x + w, by + bH)
    if wall == "W" and x <= bx + tol: return ("W", y, y + h, bx)
    if wall == "E" and x + w >= bx + bW - tol: return ("E", y, y + h, bx + bW)
    return None

def _free_intervals(lo, hi, blocked):
    free = [(lo, hi)]
    for a, b in blocked:
        nxt = []
        for s, e in free:
            if b <= s or a >= e: nxt.append((s, e)); continue
            if a > s: nxt.append((s, min(a, e)))
            if b < e: nxt.append((max(b, s), e))
        free = nxt
    return [(s, e) for s, e in free if e - s > 1e-6]

def _distribute(free, n, unit_w):
    """k+1 of n+1 spacing -- but over the run the doors have LEFT, not over the whole
    wall. Spacing windows without looking at the doors is how the Tidewater sheet drew a
    window on top of the centre passage's front door and the kitchen's back door."""
    centres = [(s + unit_w/2, e - unit_w/2) for s, e in free]
    centres = [(s, e) for s, e in centres if e - s >= -1e-9]
    if not centres: return []
    total = sum(max(0.0, e - s) for s, e in centres)
    out = []
    for k in range(n):
        t = total * ((k + 1) / (n + 1))
        acc, pos = 0.0, centres[0][0]
        for s, e in centres:
            ln = max(0.0, e - s)
            if t <= acc + ln + 1e-9: pos = s + (t - acc); break
            acc += ln
        out.append(pos)
    kept = []
    for p in out:
        if not kept or p - kept[-1] >= unit_w + MIN_SOLID_FT - 1e-9: kept.append(p)
    return kept

_WALL_AXIS = {"N": "x", "S": "x", "E": "y", "W": "y"}


def _placed_at(d, r, W, H):
    """Where the RECORD says this opening is, if it says. Since plan schema 0.3.0 (WP-6.2)
    build/openings.py writes a wall and a centreline onto every opening it can place, and a
    renderer that reads them is a renderer that draws the plan rather than one that guesses
    a plan of its own. Returns None when the record is silent, and the caller falls back to
    the old invention -- which is what a hand-authored 0.2.0 record still gets."""
    wall, pos = d.get("wall"), d.get("position_ft")
    if wall not in _WALL_AXIS or pos is None:
        return None
    return wall, float(pos)


# The door types that have no leaf and so no swing: a lining, a slot, a line. ONE spelling,
# read by `_door`, by `export_dxf`'s leaves and by the gate; until WP-13.2 the tuple was
# spelled in four places.
LEAFLESS = ("cased-opening", "open", "pocket", "garage", "bulkhead")


def sweep_flag(hinge, tip, far):
    """The SVG arc sweep flag for a leaf drawn from its open TIP to the FAR jamb about the
    HINGE, in SCREEN space (y down). 1 when the quarter-turn from tip to far runs with
    increasing angle -- clockwise as a reader sees it -- which is the sign of the cross
    product. Derived, never tabled: the table this replaced had four rows and one of them was
    wrong for seven phases (`_door`'s own comment)."""
    (hx, hy), (tx, ty), (fx, fy) = hinge, tip, far
    return 1 if (tx - hx) * (fy - hy) - (ty - hy) * (fx - hx) > 0 else 0


def wall_bodies(plan, level_openings=None):
    """Every wall on every placed level as a body, the way the plate draws it (WP-14.4).

    [{"level": index, "bands": [...], "stray": [...]}], one entry per level that carries geometry,
    in the record's order. `bands` is `wall_bands`' own list -- rectangles in model feet, each with
    its kind, its wall name, its stated thickness and its element -- and `stray` the openings the
    band pass found no wall for. The plate draws these, and `core.placement_summary` serves them
    to the bench, which drew one ring round the footprint instead: on the one shipped plan with a
    dependency that is a house whose wing and hyphen have no walls at all. One spelling, so the
    bench cannot draw a second opinion of the plate's walls."""
    fp = plan.get("footprint", {})
    W, H = fp.get("width_ft", 40), fp.get("depth_ft", 30)
    wall = ASSEMBLIES.wall_thickness(plan)
    levels = [lv for lv in plan["levels"] if any("geometry" in r for r in lv["rooms"])]
    if level_openings is None:
        level_openings = [openings_of_level(plan, lv, i) for i, lv in enumerate(levels)]
    _EL = _mod("elements", f"{ROOT}/build/elements.py")
    blocks = [(b["x_ft"], b["y_ft"], b["width_ft"], b["depth_ft"]) for b in (fp.get("blocks") or [])] \
        or [(0.0, 0.0, W, H)]
    # AN ELEMENT WITH NO ROOMS ON THIS LEVEL GETS NO ENVELOPE ON THIS LEVEL (WP-11.9). The
    # renderer drew every element's ring on every plate, so a house with a ground-floor
    # dependency had a 30 ft poche rectangle enclosing nothing on its UPPER plate -- an envelope
    # around no rooms, which says the house has a storey it does not have. Found by rendering a
    # tagged record and LOOKING at it, after the same defect had been fixed in
    # `structure.build_section` and `export_ifc` the same afternoon; the renderer is the third
    # place it lived and the only one no count would have caught. On a one-rectangle house every
    # room is in element zero and this is the single ring, as before.
    # WP-11.15: this was a FIFTH spelling of the rule -- a hand-rolled containment test with
    # its own 0.5 literal, written here because `blocks` is a list of tuples rather than
    # element dicts. An audit found it live while the guard added that same day asserted no
    # such copy existed, which is what a source-text selector is worth. It reads the one
    # spelling now; `elements.TOL` is the tolerance, in one place, so this cannot drift from
    # `element_of` again.
    #
    # `or blocks` is KEPT deliberately and is not the `or None` defect one file over: there,
    # an empty list became the MAIN BLOCK and hid a span; here it becomes EVERY element, which
    # draws a ring that may enclose nothing rather than silently dropping one that encloses
    # rooms. Same choice, same direction, for the same reason.
    def _blocks_here(rooms):
        if len(blocks) < 2:
            return blocks
        here = [_EL.bounds_of(e) for e in _EL.elements_on_level(plan, rooms)]
        return here or blocks
    out = []
    for i, lv in enumerate(levels):
        gaps = opening_gaps(level_openings[i], W, H)
        bands, stray = wall_bands(lv["rooms"], _blocks_here(lv["rooms"]), W, H,
                                  fp.get("bay_module_ft"), wall, gaps)
        out.append({"level": lv.get("index", i), "bands": bands, "stray": stray})
    return out


def openings_of_level(plan, lv, index=None):
    """The openings of ONE placed level, derived the way `render()` derives them: with the
    level's placed at-grade appendages (a terrace has no geometry and lives in
    `plan.appendages.placed`; without it the breakfast-terrace door is a leaf the sheet draws
    and a bare `derive_openings` call cannot see) and each room's own massing element
    (`elements.bounds_index`). WP-13.2 found this three-line map spelled in four places --
    `render()`, the DXF exporter and two tests -- and a caller that forgot the appendages was
    one leaf short of the sheet. `index` is the level's position where the record states no
    `index`."""
    fp = plan["footprint"]
    W, H = fp["width_ft"], fp["depth_ft"]
    apx = {}
    for a in ((plan.get("appendages") or {}).get("placed") or []):
        apx.setdefault(a.get("level", 0), {})[a["room"]] = a["rect"]
    if index is None:
        # the level's own `index`, else its position in the record's FULL list (a caller may
        # hand in a level from a filtered list, so the position in that list is not it)
        index = next((i for i, l in enumerate(plan.get("levels") or []) if l is lv), 0)
    idx = lv.get("index", index)
    el = _mod("elements", f"{ROOT}/build/elements.py")
    return derive_openings(lv["rooms"], W, H, appendages=apx.get(idx),
                           bounds=el.bounds_index(plan, lv["rooms"]))


def derive_openings(rooms, W, H, tol=0.6, appendages=None, bounds=None):
    """Every opening of one level, resolved to where it is drawn -- and every declared
    opening that CANNOT be drawn, with the reason. The second half is the point: a door
    with no drawable shared wall used to be `continue`d over in silence by this renderer
    and by the workbench's, so the Tidewater kitchen's five declared interior doors were
    drawn as none and the sheet said nothing. Only the DXF exporter has ever owned up.

    Where the record carries a placed position (schema 0.3.0), it is READ. Where it does
    not, the position is invented as it always was and `inferred_positions` counts it, so
    the sheet can say which kind of drawing the reader is looking at.

    `rooms` is a list of the level's room records, each carrying `geometry`.

    WP-11.10. `appendages` is `{room_id: rect}` for the at-grade appendages placed OUTSIDE the
    block on this level -- a terrace, today. An appendage's room carries no `geometry` (that is
    the whole mechanism of the ruling; see `build/appendages.py`), so the lookup below found no
    room and called the placed door *"the other room is not placed on this level"*: the record
    said the door was seated and the sheet said it could not be drawn. Two records of one door,
    which is WP-6.1's own finding. The rectangle is needed for the lookup and for the swing
    direction and for nothing else. `workbench/app/src/sheet/derive.js::doors` takes the same
    argument in the same place; the two are held to one answer by
    `tests/fixtures/sheet_symbols/`, and to this branch by a hand-built pair --
    `tests/test_appendages.py` and `derive.test.mjs` -- because the frozen fixture predates the
    pass and regenerating it would be eight hundred lines of solver noise (its own README)."""
    idx = {r["id"]: r for r in rooms if r.get("geometry")}
    for _rid, _rect in (appendages or {}).items():
        idx.setdefault(_rid, {"id": _rid, "geometry": dict(_rect)})
    interior, exterior, undrawable = [], [], []
    inferred_widths = 0
    inferred_positions = 0
    handled = set()
    for r in rooms:
        a = r.get("geometry")
        if not a: continue
        used_walls = set()
        for d in (r.get("doors") or []):
            to = d["to"]
            # WP-19.1: a door onto an appended porch is an outside door of the house, drawn
            # in the exterior wall with the exterior leaf
            is_ext = to == "exterior" or bool(d.get("outward"))
            declared_w = d.get("width_ft")
            width = declared_w or (DEFAULT_EXT_DOOR_FT if is_ext else DEFAULT_DOOR_FT)
            if declared_w is None: inferred_widths += 1
            dtype = d.get("type") or "swing"
            # an opening the placement pass could not seat says so in the record, and the
            # drawing repeats it rather than quietly leaving a wall blank
            if d.get("unplaced"):
                key = tuple(sorted((r["id"], to)))
                if not is_ext and key in handled: continue
                if not is_ext: handled.add(key)
                undrawable.append({"from": r["id"], "to": to, "width_ft": width,
                                   "type": dtype, "reason": d["unplaced"]["reason"]})
                continue
            seat_rec = _placed_at(d, r, W, H)
            if is_ext and seat_rec:
                wall, pos = seat_rec
                used_walls.add(wall)
                exterior.append({"room": r["id"], "wall": wall, "width_ft": width,
                                 "type": dtype, "at_ft": round(pos, 3),
                                 # WP-11.14: the coordinate ACROSS the wall, from the room's own
                                 # rectangle. `at_ft` on an exterior entry is the position ALONG
                                 # the wall -- the same key means the perpendicular on an
                                 # INTERIOR entry, which is why there was nowhere to put this
                                 # and the drawing fell back to the footprint's edge.
                                 "edge_ft": round(
                                     _edge_of(a, wall, (bounds or {}).get(r["id"])), 3),
                                 "inferred_wall": False,
                                 "inferred_width": declared_w is None,
                                 # WP-13.2: the jamb the leaf hangs from, the RECORD's word
                                 # ("low" is the lower coordinate along the wall), read by all
                                 # three drawings of the door
                                 "hinge": d.get("hinge") or "low"})
                continue
            if (not is_ext) and seat_rec:
                key = tuple(sorted((r["id"], to)))
                if key in handled: continue
                handled.add(key)
                if to not in idx:
                    undrawable.append({"from": r["id"], "to": to, "width_ft": width,
                                       "type": dtype,
                                       "reason": "the other room is not placed on this level"})
                    continue
                wall, pos = seat_rec
                horiz = wall in ("N", "S")
                b = idx[to]["geometry"]
                at = (a["y_ft"] + a["depth_ft"]) if wall == "N" else \
                     a["y_ft"] if wall == "S" else \
                     (a["x_ft"] + a["width_ft"]) if wall == "E" else a["x_ft"]
                swing = (b["y_ft"] + b["depth_ft"] / 2) > (a["y_ft"] + a["depth_ft"] / 2) if horiz \
                    else (b["x_ft"] + b["width_ft"] / 2) > (a["x_ft"] + a["width_ft"] / 2)
                interior.append({"pair": list(key), "from": r["id"], "to": to,
                                 "width_ft": width, "type": dtype, "at_ft": at,
                                 "pos_ft": round(pos, 3), "horiz": horiz,
                                 "swing_positive": bool(swing),
                                 "hinge": d.get("hinge") or "low"})
                continue
            inferred_positions += 1
            if is_ext:
                # the record has no field saying WHICH wall an exterior door is on (until
                # WP-6.2), so it is inferred: the first declared exterior wall this
                # placement put on the boundary, and never one already carrying a door
                seat = None
                for wl in (r.get("exterior_walls") or ["S", "N", "W", "E"]):
                    if wl in used_walls: continue
                    seat = _boundary_wall(a, wl, W, H, tol, (bounds or {}).get(r["id"]))
                    if seat: break
                if not seat:
                    undrawable.append({"from": r["id"], "to": "exterior", "width_ft": width,
                        "type": dtype,
                        "reason": "no declared exterior wall of this room is on its own "
                                  "massing element's boundary here"})
                    continue
                wl, lo, hi, edge = seat
                used_walls.add(wl)
                mid = (lo + hi) / 2
                exterior.append({"room": r["id"], "wall": wl, "width_ft": width, "type": dtype,
                                 "at_ft": mid, "edge_ft": round(edge, 3), "inferred_wall": True,
                                 "inferred_width": declared_w is None,
                                 "hinge": d.get("hinge") or "low"})
                continue
            key = tuple(sorted((r["id"], to)))
            if key in handled: continue
            handled.add(key)
            if to not in idx:
                undrawable.append({"from": r["id"], "to": to, "width_ft": width, "type": dtype,
                    "reason": "the other room is not placed on this level"})
                continue
            seg = _shared_run(a, idx[to]["geometry"])
            if not seg:
                undrawable.append({"from": r["id"], "to": to, "width_ft": width, "type": dtype,
                    "reason": "the placement leaves these two rooms no shared wall"})
                continue
            at, lo, hi, horiz = seg
            need = required_wall_ft(width)
            if hi - lo < need:
                undrawable.append({"from": r["id"], "to": to, "width_ft": width, "type": dtype,
                    "reason": f"they share {hi-lo:.1f} ft; this leaf and its jambs need {need:.1f} ft"})
                continue
            b = idx[to]["geometry"]
            if horiz:
                swing = (b["y_ft"] + b["depth_ft"]/2) > (a["y_ft"] + a["depth_ft"]/2)
            else:
                swing = (b["x_ft"] + b["width_ft"]/2) > (a["x_ft"] + a["width_ft"]/2)
            interior.append({"pair": list(key), "from": r["id"], "to": to, "width_ft": width,
                             "type": dtype, "at_ft": at, "pos_ft": (lo+hi)/2, "horiz": horiz,
                             "swing_positive": bool(swing),
                             "hinge": d.get("hinge") or "low"})
    # windows go into what the doors left
    blocked = {}
    for e in exterior:
        blocked.setdefault((e["room"], e["wall"]), []).append(
            (e["at_ft"] - e["width_ft"]/2 - MIN_SOLID_FT, e["at_ft"] + e["width_ft"]/2 + MIN_SOLID_FT))
    windows, off_footprint, crowded, refused = [], 0, 0, 0
    for r in rooms:
        a = r.get("geometry")
        if not a: continue
        for win in (r.get("windows") or []):
            n = win.get("count") or 1
            ww = win.get("width_ft") or 3
            seat = _boundary_wall(a, win.get("wall"), W, H, tol, (bounds or {}).get(r["id"]))
            if not seat:
                off_footprint += n
                continue
            wl, lo, hi, edge = seat
            # the record carries one centreline per unit; read them, do not re-space them
            if win.get("positions_ft"):
                pos = [float(p) for p in win["positions_ft"]]
                # A PARTIAL REFUSAL IS THE PLACER'S, NOT A RUN THIS FUNCTION FOUND FULL (WP-16.8, the
                # audit of Phase 16, auditor C). Since WP-16.6 the placer refuses a unit for the pier
                # floor (R5) or the axis below (R6) as well as for want of run, and the record says
                # which (`unplaced.rule`, `parts`); counted as `crowded`, the bench printed "had no
                # clear run left on their wall" over 18 units on 10 of the 16 shipped plans, 17 of
                # them refused for a ruled reason. `refused` claims no reason, and the served line
                # (`disclosures.windows_not_drawn`) says each one's. `crowded` is this function's
                # own inference on a declared record, below.
                missing = max(0, n - len(pos))
                if win.get("unplaced"):
                    refused += missing
                else:
                    crowded += missing
            elif win.get("unplaced"):
                # WP-13.2. A window the PLACER refused is not re-inferred. The branch below was
                # written for a DECLARED record -- one nobody has placed, whose windows carry no
                # position -- and it fired on a refused one too: `openings.py` had declined the
                # dining room's W sash for want of a run beside the chimney breast, written the
                # refusal onto the record, and this then drew the sash at the mid-wall anyway,
                # 100% inside the breast, while the schedule reported it undrawn. The record's
                # verdict stands; the count is returned so a caller can say how many.
                refused += n
                continue
            else:
                pos = _distribute(_free_intervals(lo, hi, blocked.get((r["id"], wl), [])), n, ww)
                crowded += n - len(pos)
                inferred_positions += len(pos)
            for p in pos:
                windows.append({"room": r["id"], "wall": wl, "width_ft": ww,
                                "at_ft": round(p, 3), "edge_ft": round(edge, 3)})
    return {"interior": interior, "exterior": exterior, "undrawable": undrawable,
            "windows": windows, "windows_off_footprint": off_footprint,
            "windows_crowded": crowded, "windows_refused": refused,
            "inferred_widths": inferred_widths, "inferred_positions": inferred_positions}

# The `.lb` face is monospaced at 8.5px with .14em of letter-spacing, so one character costs
# 8.5*0.60 + 8.5*0.14 px. A banner line longer than the plate is a disclosure the sheet does not
# make: the first WP-11.1 draft ran the undrawn-window line 160 characters and the canvas cut it
# mid-word, which is this repository's oldest class of defect (a mark inside no viewBox) wearing
# the clothes of the package sent to fix it. Wrapping, never truncating -- a disclosure that does
# not fit is still owed.
LB_ADVANCE_PX = 8.5 * (0.60 + 0.14)

def _wrap_banner(text, width_px):
    if width_px <= 0: return [text]
    per_row = max(20, int(width_px // LB_ADVANCE_PX))
    if len(text) <= per_row: return [text]
    rows, line = [], ""
    for word in text.split(" "):
        trial = f"{line} {word}".strip()
        if len(trial) > per_row and line:
            rows.append(line); line = "  " + word     # the continuation is indented, not flush
        else:
            line = trial
    if line: rows.append(line)
    return rows

def declared_divergence(rooms, tol_ft=0.5):
    """Rooms DRAWN at a size their own record does not declare. The sheet prints the placed
    rectangle -- it must, it is what was drawn -- and said nothing about the declaration it
    departed from, so a kitchen declared 16 x 20 and placed at 63% of that area read as a
    measurement of the declared room (OQ 54's silence, on the drawing rather than in the
    report)."""
    out = []
    for r in rooms:
        g = r.get("geometry")
        dw, dl = r.get("width_ft"), r.get("length_ft")
        if not g or not dw or not dl: continue
        short, lng = min(g["width_ft"], g["depth_ft"]), max(g["width_ft"], g["depth_ft"])
        dshort, dlng = min(dw, dl), max(dw, dl)
        if abs(short - dshort) <= tol_ft and abs(lng - dlng) <= tol_ft: continue
        da, pa = dw * dl, g["width_ft"] * g["depth_ft"]
        out.append({"id": r["id"], "name": r.get("name") or r["id"], "declared_sf": da,
                    "placed_sf": pa, "pct": ((pa - da) / da * 100) if da else 0.0})
    out.sort(key=lambda d: -abs(d["pct"]))
    return out

def building_extent(footprint, W, H):
    """`(x0, y0, x1, y1)`: the union of the record's massing elements, or the block `(0, 0, W, H)`
    where it states none. Kept in lockstep with `buildingExtent` in workbench/app/src/sheet/derive.js."""
    blocks = (footprint or {}).get("blocks") or []
    if not blocks:
        return (0.0, 0.0, float(W), float(H))
    return (min(b["x_ft"] for b in blocks), min(b["y_ft"] for b in blocks),
            max(b["x_ft"] + b["width_ft"] for b in blocks), max(b["y_ft"] + b["depth_ft"] for b in blocks))


def relaxation_marks(marks, level_index, W, H, extent=None):
    """Where a relaxation mark may be drawn -- and where it may not.

    A relaxation is one wall line that missed the structural bay. The heuristic records the
    cut it made, so its mark carries a from/to extent. The CP engine records only the line,
    and both renderers used to draw such a mark as a 5 ft tick CENTRED ON THE PLAN: on the
    Tidewater placement that put a dashed tick and a triangle inside the drawing room with
    no wall under either. Those are the "arrows over walls between spaces … they seem to
    point to anything and everything" of Lucas's review -- the mark was not over a wall.

    `runs` (geometry_cp.py) is the measured answer: the room faces that actually lie on that
    line, as disjoint intervals. A mark with runs is drawn along them, with the triangle on
    the longest. A mark with neither extent nor runs is returned in the second list and
    NOT drawn -- picking a plausible spot for it would be the same error in a smaller place.

    Kept in lockstep with `relaxationMarks` in workbench/app/src/sheet/derive.js.
    Returns ([(mark, [(lo, hi), ...], at_along), ...], [unlocated marks]).
    """
    drawn, unlocated = [], []
    for mk in (marks or []):
        if (mk.get("level") or 0) != level_index:
            continue
        if mk.get("from_ft") is not None and mk.get("to_ft") is not None:
            runs = [(mk["from_ft"], mk["to_ft"])]
        elif mk.get("runs"):
            runs = [tuple(r) for r in mk["runs"]]
        else:
            unlocated.append(mk); continue
        # CLIPPED TO THE BUILDING, NOT TO THE MAIN BLOCK (Phase 17, 29 Oct 2026). `[0, W]` is the
        # main block's own run, so a relaxation on a wing's wall -- the Tidewater record's at
        # y = 24.41, x -20.98 to -11.95, on the pantry's face -- clipped to nothing and was disclosed
        # as unlocated rather than drawn on the wall it is true of. `extent` is the union of the
        # massing elements; on a one-rectangle house it IS the block, and nothing moves.
        x0, y0, x1, y1 = extent or (0.0, 0.0, float(W), float(H))
        lo_, hi_ = (y0, y1) if mk.get("axis") == "x" else (x0, x1)
        clipped = [(max(lo_, min(a, b)), min(hi_, max(a, b))) for a, b in runs]
        clipped = [(a, b) for a, b in clipped if b - a > 0.05]
        if not clipped:
            unlocated.append(mk); continue
        lo, hi = max(clipped, key=lambda r: r[1] - r[0])
        drawn.append((mk, clipped, (lo + hi) / 2.0))
    return drawn, unlocated


def _esc(t): return (t or "").replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
_attr = SS.attr   # a double-quoted attribute's value; a text node keeps `_esc`
