"""What is DRAWN, not what was modelled — the layer WP-5.11 left unguarded.

WP-5.11 replaced a set of hand-tuned Beziers with real constructions and asserted them thoroughly:
convexity, tangency at a cyma's join, scale invariance, the datum rule. Every one of those tests
passes on the model. None of them looks at the path the renderer actually emits, and an
adversarial audit of that package found six construction and serialiser bugs that ship green
through all 34 checks, 970 tests, the selftest AND the browser walk — the headline being that
`svg_path()` emitted an inverted sweep flag, so every arc in the corpus was drawn as its own
mirror image about its chord.

That is the same disease as the `TestSegTo` block WP-5.11 deleted, one layer out. TestSegTo pinned
the control-point arithmetic of a curve that had silently degenerated to a straight line; these
tests pin the constructions of a curve that was silently being drawn backwards. In both cases the
model was interrogated and the drawing was not.

So this file starts from the emitted string and works backwards:

  * `_svg_arc_centre` is the W3C SVG 1.1 F.6.5 endpoint-to-centre parameterisation, taken
    from `tests/inkread.py` and never from the code under test, because a guard that shares an
    implementation with its subject cannot catch that implementation being wrong.
  * `drawn_points` renders a member through the real `svg_path()` and returns where the ink
    actually goes.
  * The convexity assertions then ask the only question that matters to a reader: on the SHEET,
    does an ovolo bulge out and a cavetto hollow in?

A cheaper version of this file would compare `svg_path()` output to a stored string. That is what
TestSegTo did, and it is why nobody noticed.
"""
import json
import math
import os
import re
import sys

import pytest

from conftest import ROOT

sys.path.insert(0, os.path.join(ROOT, "build"))
import modcache  # noqa: E402

PROF = modcache.load("profiles", os.path.join(ROOT, "build", "profiles.py"))
PE = modcache.load("proportion_engine", os.path.join(ROOT, "build", "proportion_engine.py"))

# A real plate's transforms: x scaled, y FLIPPED (model inches up, screen pixels down). Every
# drawing surface in this corpus does this, which is exactly why the sweep flag is easy to get
# backwards and impossible to notice from the model side.
K, OX, OY = 4.0, 100.0, 500.0
SX = lambda x: OX + x * K          # noqa: E731
SY = lambda y: OY - y * K          # noqa: E731


# THE ONE INDEPENDENT COPY OF W3C F.6.5 lives in `tests/inkread.py` now (WP-14.1). This file and
# `tests/test_sheet_coherence.py` each carried their own until then; the move was proved
# bit-identical to both on a seeded sweep of ten thousand arcs before either was deleted, and
# the independence argument is unchanged -- `inkread` imports nothing from `build/`.
from inkread import arc_centre as _svg_arc_centre  # noqa: E402


_TOK = re.compile(r"([MLA])\s*([-\d.,\s]+)")


def drawn_points(segments, start, n=24):
    """Every point the emitted path actually puts ink on, in SCREEN coordinates."""
    d = PROF.svg_path(segments, SX, SY, start=start)
    pts, cur = [], None
    for kind, body in _TOK.findall(d):
        nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", body)]
        if kind == "M":
            cur = (nums[0], nums[1])
            pts.append(cur)
        elif kind == "L":
            cur = (nums[0], nums[1])
            pts.append(cur)
        elif kind == "A":
            rx, ry, _rot, fa, fs, x2, y2 = nums[0], nums[1], nums[2], int(nums[3]), int(nums[4]), nums[5], nums[6]
            cx, cy, rx, ry, th1, dth = _svg_arc_centre(cur[0], cur[1], rx, ry, 0.0, fa, fs, x2, y2)
            for i in range(1, n + 1):
                th = th1 + dth * (i / n)
                pts.append((cx + rx * math.cos(th), cy + ry * math.sin(th)))
            cur = (x2, y2)
    return pts


def _member(profile, x_from=0.0, y0=0.0, x_face=4.0, y1=6.0, note=None):
    segs, _ = PROF.member_path(profile, x_from, y0, x_face, y1, note=note)
    return segs, PROF.arc_point(segs[0], 0.0) if segs and segs[0]["kind"] == "arc" else (x_from, y0)


def _side_of_chord(pts, p_start, p_end):
    """+1 where the drawn curve lies OUTBOARD of its own chord, -1 inboard, on the sheet.

    'Outboard' is +x in screen space, which is away from the wall/axis on every plate here."""
    out = []
    for x, y in pts:
        if abs(p_end[1] - p_start[1]) < 1e-9:
            continue
        t = (y - p_start[1]) / (p_end[1] - p_start[1])
        if not (0.02 < t < 0.98):
            continue
        chord_x = p_start[0] + (p_end[0] - p_start[0]) * t
        if abs(x - chord_x) > 1e-6:
            out.append(1 if x > chord_x else -1)
    return out


class TestTheDrawnArcIsTheArcThatWasModelled:
    """The round trip. An arc emitted and read back must land where the engine put it.

    This is the assertion that was missing, and the one that catches an inverted sweep flag —
    a bug invisible from the model side, invisible in the path string, and visible only if you
    ask where the ink goes."""

    @pytest.mark.parametrize("profile", ["ovolo", "cavetto", "cyma-recta", "cyma-reversa", "ogee",
                                         "torus", "astragal", "scotia", "apophyge", "echinus",
                                         "quarter-round", "bead"])
    def test_every_construction_draws_where_it_was_built(self, profile):
        segs, _ = PROF.member_path(profile, 0.0, 0.0, 4.0, 6.0)
        arcs = [s for s in segs if s["kind"] == "arc"]
        if not arcs:
            pytest.skip(f"{profile} draws no arc at this geometry")
        for i, seg in enumerate(arcs):
            model_mid = PROF.arc_point(seg, 0.5)
            want = (SX(model_mid[0]), SY(model_mid[1]))
            start = PROF.arc_point(seg, 0.0)
            got = drawn_points([seg], start, n=2)[1]   # the midpoint of a 2-step walk
            assert got[0] == pytest.approx(want[0], abs=0.05), (
                f"{profile} arc {i}: drawn at x={got[0]:.2f}, modelled at x={want[0]:.2f} — "
                f"the arc is being drawn as its own mirror about its chord")
            assert got[1] == pytest.approx(want[1], abs=0.05)

    def test_the_whole_corpus_round_trips(self):
        """Not one construction at one size: every arc of every order pack, as drawn.

        Judged by WHICH SIDE OF ITS OWN CHORD the ink lands on, because that is what mirroring
        is. Comparing positions exactly would fail on arcs that are numerically degenerate rather
        than wrong — chambers-tuscan's shaft conge is an ellipse of aspect 1341:1 spanning three
        thousandths of an inch, and reconstructing its parameter through the W3C rule loses half
        a pixel to float error while its side is never in doubt.

        An arc whose sagitta is under a fifth of a pixel cannot be told from a straight line on
        any sheet, so it is COUNTED AND NAMED rather than judged — could-not-evaluate kept
        distinct from passed, which is this corpus's first rule."""
        mirrored, unjudgeable = [], 0
        for pid, pack in PE.PACKS.items():
            if pack.get("kind") != "order-system":
                continue
            resolved = PE.resolve(pid)
            dim = PE.dimension(resolved, 36.0)
            geo = PROF.pack_geometry(dim, resolved.get("column"), dim.get("projection_datum"))
            for asm in geo["assemblies"]:
                for seg in asm["segments"]:
                    if seg["kind"] != "arc":
                        continue
                    p0, p1 = PROF.arc_point(seg, 0.0), PROF.arc_point(seg, 1.0)
                    model_mid = PROF.arc_point(seg, 0.5)
                    chord = ((p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0)
                    sagitta = math.hypot(model_mid[0] - chord[0], model_mid[1] - chord[1]) * K
                    if sagitta < 0.2:
                        unjudgeable += 1
                        continue
                    want_side = math.copysign(1.0, (model_mid[0] - chord[0]) or (chord[1] - model_mid[1]))
                    got = drawn_points([seg], p0, n=2)[1]
                    gchord = ((SX(p0[0]) + SX(p1[0])) / 2.0, (SY(p0[1]) + SY(p1[1])) / 2.0)
                    got_side = math.copysign(1.0, (got[0] - gchord[0]) or (gchord[1] - got[1]))
                    if want_side != got_side:
                        mirrored.append(f"{pid}/{asm['id']}")
                        break
        assert not mirrored, (
            f"{len(mirrored)} assemblies draw arcs on the wrong side of their own chord: "
            f"{sorted(set(mirrored))[:8]}")
        assert unjudgeable < 40, (
            f"{unjudgeable} arcs are too flat to judge — that is more than this corpus should "
            f"contain, and suggests projections are collapsing somewhere upstream")


class TestTheDrawnShapeIsTheClassicalShape:
    """Convexity, judged on the SHEET.

    The classical definitions, which are what a reader fluent in this language sees first:
      ovolo / echinus / quarter-round   convex — bulges out of its chord
      cavetto / apophyge / conge        concave — falls inside it
      cyma recta                        CONCAVE ABOVE, convex below (the crowning cymatium)
      cyma reversa / ogee               CONVEX ABOVE, concave below (the bed mould)
      torus / astragal / bead           a half round standing proud of its own plane
      scotia                            a hollow, and its throat is the deepest point
    """

    @pytest.mark.parametrize("profile", ["ovolo", "quarter-round", "echinus"])
    def test_a_convex_quarter_bulges_out_on_the_sheet(self, profile):
        segs, _ = PROF.member_path(profile, 0.0, 0.0, 4.0, 6.0)
        pts = drawn_points(segs, (0.0, 0.0))
        sides = _side_of_chord(pts, (SX(0.0), SY(0.0)), (SX(4.0), SY(6.0)))
        assert sides and all(s > 0 for s in sides), f"{profile} is drawn hollow"

    @pytest.mark.parametrize("profile", ["cavetto", "apophyge", "congé"])
    def test_a_concave_quarter_hollows_in_on_the_sheet(self, profile):
        segs, _ = PROF.member_path(profile, 0.0, 0.0, 4.0, 6.0)
        pts = drawn_points(segs, (0.0, 0.0))
        sides = _side_of_chord(pts, (SX(0.0), SY(0.0)), (SX(4.0), SY(6.0)))
        assert sides and all(s < 0 for s in sides), f"{profile} is drawn bulging"

    @pytest.mark.parametrize("profile", ["ovolo", "cavetto"])
    def test_a_receding_member_keeps_its_own_character(self, profile):
        """A member may draw BACK as it rises (above a corona, at the foot of a shaft). An ovolo
        that recedes is still convex; letting the sign of dx decide convexity turns every congé
        at the foot of a Tuscan shaft into a bulge."""
        segs, _ = PROF.member_path(profile, 6.0, 0.0, 2.0, 4.0)
        pts = drawn_points(segs, (6.0, 0.0))
        sides = _side_of_chord(pts, (SX(6.0), SY(0.0)), (SX(2.0), SY(4.0)))
        want = 1 if profile == "ovolo" else -1
        assert sides and all(s == want for s in sides), (
            f"a receding {profile} changed character: the sign of dx must not decide convexity")

    def test_cyma_recta_is_concave_above_and_convex_below(self):
        """The crowning cymatium. Britannica and Oxford both: the cyma recta has its CONCAVE part
        uppermost. Getting this backwards draws every cornice in the corpus upside down in its
        curves and is invisible to any test that only asks whether two arcs meet smoothly."""
        segs, _ = PROF.member_path("cyma-recta", 0.0, 0.0, 4.0, 8.0)
        pts = drawn_points(segs, (0.0, 0.0))
        p0, p1 = (SX(0.0), SY(0.0)), (SX(4.0), SY(8.0))
        lower = [p for p in pts if p[1] > (p0[1] + p1[1]) / 2]     # screen y down: larger = lower
        upper = [p for p in pts if p[1] < (p0[1] + p1[1]) / 2]
        assert all(s > 0 for s in _side_of_chord(lower, p0, p1)), "cyma recta: lower half is not convex"
        assert all(s < 0 for s in _side_of_chord(upper, p0, p1)), "cyma recta: upper half is not concave"

    @pytest.mark.parametrize("profile", ["cyma-reversa", "ogee"])
    def test_cyma_reversa_is_convex_above_and_concave_below(self, profile):
        segs, _ = PROF.member_path(profile, 0.0, 0.0, 4.0, 8.0)
        pts = drawn_points(segs, (0.0, 0.0))
        p0, p1 = (SX(0.0), SY(0.0)), (SX(4.0), SY(8.0))
        lower = [p for p in pts if p[1] > (p0[1] + p1[1]) / 2]
        upper = [p for p in pts if p[1] < (p0[1] + p1[1]) / 2]
        assert all(s < 0 for s in _side_of_chord(lower, p0, p1)), f"{profile}: lower half is not concave"
        assert all(s > 0 for s in _side_of_chord(upper, p0, p1)), f"{profile}: upper half is not convex"

    @pytest.mark.parametrize("profile", ["torus", "astragal", "bead"])
    def test_a_half_round_stands_proud_of_its_own_plane(self, profile):
        """A torus is a roll, and it stands proud of ITS OWN springing plane — not necessarily of
        the member below it, which may well project further and leave the roll set back. Drawn
        inward it is a groove bitten into that member, which is what a signed bulge produces when
        a pack records the face inboard of where the pen currently stands."""
        for x_from, x_face in ((2.0, 5.0), (5.0, 2.0), (3.0, 3.0)):
            segs, _ = PROF.member_path(profile, x_from, 0.0, x_face, 6.0)
            arcs = [s for s in segs if s["kind"] == "arc"]
            assert arcs, f"{profile} drew no roll at all"
            springs = [PROF.arc_point(arcs[0], 0.0), PROF.arc_point(arcs[-1], 1.0)]
            crown = max(PROF.arc_point(a, t / 8)[0] for a in arcs for t in range(9))
            assert crown > max(p[0] for p in springs) + 1e-6, (
                f"{profile} from {x_from} to {x_face} is drawn as a hollow, not a roll")
            assert springs[0][0] == pytest.approx(springs[1][0], abs=1e-6), (
                f"{profile} does not return to the plane it sprang from")

    def test_a_scotia_has_a_throat_and_not_a_beak(self):
        """The deepest point of a scotia is a throat: the curve turns through it. Two arcs meeting
        with opposing horizontal tangents give a cusp — a beak sticking into the hollow."""
        segs, _ = PROF.member_path("scotia", 4.0, 0.0, 4.0, 6.0)
        pts = drawn_points(segs, (4.0, 0.0), n=48)
        xs = [p[0] for p in pts]
        i = xs.index(min(xs))
        assert 2 < i < len(pts) - 3, "the scotia's deepest point is at one of its ends"
        # Around a throat the curve advances in y monotonically; at a cusp it stalls and reverses.
        ys = [p[1] for p in pts[i - 2:i + 3]]
        steps = [b - a for a, b in zip(ys, ys[1:])]
        assert all(s < 0 for s in steps) or all(s > 0 for s in steps), (
            "the scotia reverses direction at its deepest point — that is a beak, not a throat")


class TestTheCadFileAndTheSheetAgreeOnTheCurve:
    """docs/export.md says the cornice in the CAD file is the same curve as the cornice on the
    sheet rather than a polygon approximating it. That claim is only true if the two serialisers
    agree about which way the arc turns — and they derive it independently."""

    @pytest.mark.parametrize("profile", ["ovolo", "cavetto", "cyma-recta", "cyma-reversa", "torus"])
    def test_dxf_bulges_and_svg_arcs_describe_the_same_curve(self, profile):
        segs, _ = PROF.member_path(profile, 0.0, 0.0, 4.0, 6.0)
        arcs = [s for s in segs if s["kind"] == "arc" and abs(s["rx"] - s["ry"]) < 1e-6]
        for seg in arcs:
            start = PROF.arc_point(seg, 0.0)
            end = PROF.arc_point(seg, 1.0)
            pts = PROF.dxf_points([seg], start)
            bulge = pts[0][2]
            # A bulge is tan(theta/4) of the included angle, signed CCW-positive in MODEL space.
            # Reconstruct the arc's midpoint from the bulge and compare to the model's own.
            cx, cy = (start[0] + end[0]) / 2.0, (start[1] + end[1]) / 2.0
            dx, dy = (end[0] - start[0]) / 2.0, (end[1] - start[1]) / 2.0
            # A positive bulge is a counter-clockwise arc, and its sagitta stands off the chord
            # to the RIGHT of the direction of travel — the half-chord turned -90 degrees, not
            # +90. Checked against a plain CCW quarter circle before it was trusted here.
            mid = (cx + dy * bulge, cy - dx * bulge)
            want = PROF.arc_point(seg, 0.5)
            assert mid[0] == pytest.approx(want[0], abs=1e-6), (
                f"{profile}: the DXF bulge and the model disagree about which way the arc turns")
            assert mid[1] == pytest.approx(want[1], abs=1e-6)


class TestTheRoofIsOnTheSheet:
    """WP-5.13. The front elevation of a side-gable house had no roof on it at all.

    `roof.py::elevation_profile` returned two points, both at the eave, for a long face, on the
    reasoning that "the ridge is behind the near roof plane, not visible". That is a PERSPECTIVE
    argument applied to an ORTHOGRAPHIC projection: the near plane slopes away from the viewer and
    parallel projection maps it to a full-width band from eave to ridge. The Tidewater reference
    sheet was 14.22 ft short — the whole roof — which is why a five-bay Georgian read as a box.

    Nothing caught it because every roof test asked the RECORD for the ridge height, and the
    record had it right. Only the profile was wrong, and only the drawing consumed the profile."""

    # `section=`, NOT POSITIONAL, and the keyword is the whole of a defect WP-11.2 exposed.
    # `build_roof(plan, parti=None, section=None)` binds a positional second argument to
    # PARTI, so `build_roof(plan, st.build_section(plan))` handed the section in as the parti
    # and build_roof then derived a SECOND section of its own from it. Two buildings, one
    # test -- WP-6.4's finding inside a test written after it. It was invisible for as long as
    # nothing in a parti reached the footprint: both sections came out identical. WP-11.2 made
    # the parti's bay module reach `derive_footprint`, and the roof was then built over a
    # 70.0 x 34.4 ft house while the assertions read the footprint of a 63.0 x 38.2 one.
    def _profiles(self):
        rf = modcache.load("roof", os.path.join(ROOT, "build", "roof.py"))
        st = modcache.load("structure", os.path.join(ROOT, "build", "structure.py"))
        import json as _j
        plan = _j.load(open(os.path.join(ROOT, "plans", "tidewater-georgian-careful.json")))
        return rf, st, plan

    def test_a_side_gable_front_reaches_the_ridge(self):
        rf, st, plan = self._profiles()
        roof = rf.build_roof(plan, section=st.build_section(plan))
        ridge_ft = max(h for _, h in roof["elevation_profiles"]["E"])   # the gable end knows it
        front = roof["elevation_profiles"]["S"]
        assert max(h for _, h in front) == pytest.approx(ridge_ft, abs=0.01), (
            "the front elevation stops at the eave: the roof is missing from the sheet")
        assert len(front) >= 4, "a roof plane is an area, not a line"

    def test_a_hip_front_is_a_trapezoid_whose_ridge_is_length_minus_depth(self):
        """The one construction that settles a hip: for an equal-pitch hip the ridge is exactly
        (length - depth), because each hip runs in at 45 degrees in PLAN. If the drawn ridge is
        any other length the hips are not at the roof's own pitch and the silhouette is a
        different building."""
        import copy
        import json as _j
        rf, st, plan = self._profiles()
        hip = copy.deepcopy(plan)
        hip["declared"]["roof_form"] = "hip"
        roof = rf.build_roof(hip, section=st.build_section(hip))
        front = roof["elevation_profiles"]["S"]
        top = max(h for _, h in front)
        at_ridge = [x for x, h in front if abs(h - top) < 1e-6]
        assert len(at_ridge) == 2, "a hip front should meet the ridge along a run, not at a point"
        fp = st.build_section(hip)["footprint"]
        assert max(at_ridge) - min(at_ridge) == pytest.approx(
            fp["width_ft"] - fp["depth_ft"], abs=0.05), "the hip ridge is not (length - depth)"

    def test_the_gable_end_is_still_a_triangle(self):
        rf, st, plan = self._profiles()
        roof = rf.build_roof(plan, section=st.build_section(plan))
        end = roof["elevation_profiles"]["E"]
        top = max(h for _, h in end)
        assert len([x for x, h in end if abs(h - top) < 1e-6]) == 1, "a gable end peaks at a point"


class TestTheGaugedArchIsDrawnAsBrickwork:
    """HABS 4.6.2 names round, jack and flat arches as the one place individual bricks are drawn
    even where the rest of the wall carries only coursing. A gauged arch drawn as a plain block is
    the detail a fluent reader checks first on a Chesapeake front."""

    def _svg(self, tmp_path):
        import json as _j
        e = modcache.load("elevation", os.path.join(ROOT, "build", "elevation.py"))
        r = modcache.load("render_elevation", os.path.join(ROOT, "build", "render_elevation.py"))
        plan = _j.load(open(os.path.join(ROOT, "plans", "tidewater-georgian-careful.json")))
        elev = e.build_elevation(plan)
        out = str(tmp_path / "e.svg")
        r.render_elevation(elev, out)
        return open(out).read(), elev

    def test_every_arch_carries_radiating_voussoir_joints(self, tmp_path):
        import re
        svg, elev = self._svg(tmp_path)
        arches = len(re.findall(r'class="arch', svg))
        joints = len(re.findall(r'class="vsr', svg))
        assert arches, "no arch is drawn at all"
        per = joints / arches
        # A voussoir is a rubbed brick on edge, so its soffit width is one course. Over these
        # openings that is eleven to fifteen bricks; anything far outside says the count is being
        # taken off the wrong dimension (off the arch DEPTH it came out at five: eight-inch
        # voussoirs, which are not bricks).
        assert 9 <= per <= 17, f"{per:.1f} joints per arch: the voussoirs are not brick-sized"

    def test_the_flat_arch_splays_to_its_skewback(self, tmp_path):
        """A gauged flat arch's extrados is WIDER than its soffit -- the skewbacks are cut at 60
        degrees, so the arch runs out past the opening by depth/tan(60) at each end. Drawn square
        it hides the joint that makes a flat arch stand up, and the outer voussoir joints run off
        into the wall with nothing to stop them."""
        import re
        svg, elev = self._svg(tmp_path)
        # RE-CUT (WP-14.3): the soffit is the circular segment the arch is set out on, drawn as
        # an SVG arc, where it was a quadratic Bezier -- a parabola through the same three points.
        # Only the arc form is accepted, so a return to the parabola fails here as well as in V7.
        m = re.search(r'class="arch[^"]*" d="M ([\d.]+),([\d.]+) A [\d.]+,[\d.]+ [\d.]+ [01] [01] '
                      r'([\d.]+),[\d.]+ L ([\d.]+),([\d.]+) L ([\d.]+),', svg)
        assert m, "no flat-arch path found in the expected form"
        x_soffit_l, x_soffit_r = float(m.group(1)), float(m.group(3))
        x_ext_r, x_ext_l = float(m.group(4)), float(m.group(6))
        assert x_ext_r > x_soffit_r + 1.0, "the extrados does not splay to the right"
        assert x_ext_l < x_soffit_l - 1.0, "the extrados does not splay to the left"
        splay = ((x_ext_r - x_soffit_r) + (x_soffit_l - x_ext_l)) / 2.0
        depth = float(m.group(2)) - float(m.group(5))
        assert splay == pytest.approx(depth / math.tan(math.radians(60.0)), rel=0.05), (
            "the skewback is not at 60 degrees")


class TestRelieflsDrawnInLineNotInTone:
    """WP-5.13. A projection drawn at its true width against a flat wall is still a flat wall on
    the sheet — which is most of why this elevation read as a diagram rather than a building.

    The convention is not decorative and it is not free-hand: the light comes over the viewer's
    left shoulder at 45 degrees, so every projecting member is lit on its top and left and dark on
    its underside and right, and the depth of the cast shadow equals the member's own projection
    exactly. HABS prohibits shading in elevation outright and blesses this instead — accenting the
    shadowed edge is the line-only way to get relief.

    Guarded because it is the class of thing that silently stops happening: nothing else in the
    suite would notice if every shade line vanished, and the drawing would go back to flat."""

    def _svg(self, tmp_path, plan_id="tidewater-georgian-careful"):
        import json as _j
        e = modcache.load("elevation", os.path.join(ROOT, "build", "elevation.py"))
        r = modcache.load("render_elevation", os.path.join(ROOT, "build", "render_elevation.py"))
        elev = e.build_elevation(_one_element(
            _j.load(open(os.path.join(ROOT, "plans", f"{plan_id}.json")))))   # WP-13.5
        out = str(tmp_path / f"{plan_id}.svg")
        r.render_elevation(elev, out)
        return open(out).read(), elev

    def test_every_projecting_band_carries_a_shade_line(self, tmp_path):
        import re
        svg, elev = self._svg(tmp_path)
        n = len(re.findall(r'class="shade', svg))
        # water table, belt course, cornice -- the three bands that project from the wall plane
        assert n >= 3, f"only {n} shade lines: the projecting bands are drawn flat"

    def test_a_masonry_reveal_shades_its_head_and_left_jamb(self, tmp_path):
        """The recess is what makes a brick elevation read as a mass with holes in it. Light from
        the upper left puts the shadow on the head and the LEFT jamb — not the right, which is the
        lit side, and drawing it there would light the building from the wrong quarter."""
        import re
        svg, elev = self._svg(tmp_path)
        band = elev["storey_windows"][0].get("reveal_band_in")
        assert band, "the masonry kit states a reveal and the record dropped it"
        # nine openings, each contributing a head and a jamb, on top of the three bands
        assert len(re.findall(r'class="shade', svg)) >= 3 + 2 * 9

    def test_a_frame_wall_gets_no_reveal_shadow(self, tmp_path):
        """A frame house has an architrave standing PROUD of the sheathing, not a recess cut into
        a 13 1/2 in wall. Drawing a reveal shadow on it would assert a detail of the wrong
        construction — and the corpus says so: `reveal_frame` carries no figure for this style."""
        import re
        svg, elev = self._svg(tmp_path, "spec-builder-colonial")
        assert not elev["storey_windows"][0].get("reveal_band_in")
        assert len(re.findall(r'class="shade', svg)) <= 4, (
            "a frame wall is being given a masonry reveal's shadow")


class TestNoOpeningIsDrawnWhereAStackStands:
    """OQ 85, closed 27 Aug 2026 (WP-5.14).

    `roof.py` puts this house's stacks at `y_ft` 21.33 on a gable end 42.66 ft deep — its exact
    centre line — and `_face_bays()` independently spaces an odd bay count evenly, which puts a
    window centre at 21.33 too. Two records built from different rules, never compared, so the
    elevation drew a window where a chimney stands. It was found by drawing the stack from grade
    for one revision; no test of either record could see it, because each is right on its own.
    """

    def _rec(self, style_plan="tidewater-georgian-careful"):
        """THE STACKS DRIVEN ONTO THE GABLE END'S CENTRE LINE (WP-14.6). This built the elevation
        from the DECLARED record and read its blind bay -- and the only reason a stack stood on
        the centre line at all was a defect: `build_roof` read the fires off the record it was
        handed and not off the placement its own section was built on, so a declared draft's
        stacks fell back to the centre-line rule under a note saying the plan "carries no
        placement". With that fixed the stacks stand over their stated flues, exactly as they
        have on every placed record since WP-11.4, and no record in this corpus produces a blind
        bay -- which CLAUDE.md has said since WP-12.2 and which is why every guard on the blind
        bay must be DRIVEN. The roof's stacks are moved onto the centre line here, the premise is
        asserted, and the elevation is built on that roof."""
        import copy as _c
        import json as _j
        e = modcache.load("elevation", os.path.join(ROOT, "build", "elevation.py"))
        rf = modcache.load("roof", os.path.join(ROOT, "build", "roof.py"))
        st = modcache.load("structure", os.path.join(ROOT, "build", "structure.py"))
        plan = _one_element(_j.load(open(os.path.join(ROOT, "plans", f"{style_plan}.json"))))  # WP-13.5
        section = st.build_section(plan)
        roof = _c.deepcopy(rf.build_roof(plan, section=section))
        mid = section["footprint"]["depth_ft"] / 2.0
        for c in roof["chimneys"]["positions"]:
            c["y_ft"] = mid
            if c.get("plan_rect_ft"):
                h = (c["plan_rect_ft"][3] - c["plan_rect_ft"][1]) / 2.0
                c["plan_rect_ft"] = [c["plan_rect_ft"][0], mid - h, c["plan_rect_ft"][2], mid + h]
        assert roof["chimneys"]["positions"], "the fixture is blind: this roof places no stack"
        # WP-19.1 (30 Nov 2026): the drive also gives each gable end a stack. On this
        # one-rectangle reading the passage now stands as a strip on the east end, the
        # library's east wall is 12 ft inboard, and the roof places the west stack alone (its
        # own note refuses the east flue for want of a fire on a boundary wall). The class is
        # about a stack on each gable end's centre line, so a wall with no stack takes a copy
        # of the placed one, reflected to that wall. The copy is the fixture's and not the
        # roof's; the roof's own count is asserted so the drive cannot go unnoticed.
        # WP-19.1, round three (30 Nov 2026): the paragraph above describes rounds one and two.
        # The through passage is centred on the 63 ft front now (x = 25.5 to 37.5), the library
        # is back on the east end with its fire on the boundary wall, and the roof places both
        # stacks itself, over the two flues the plan states. So the loop below adds nothing on
        # this tree. It is kept because the class needs a stack on each gable end whatever the
        # placement does, and `stacks_the_roof_placed` says which case a run is in.
        W_out = section["footprint"]["width_ft"]
        placed_on = {"W" if c["x_ft"] < W_out / 2.0 else "E" for c in roof["chimneys"]["positions"]}
        self.stacks_the_roof_placed = len(roof["chimneys"]["positions"])
        for wall in sorted({"W", "E"} - placed_on):
            c = _c.deepcopy(roof["chimneys"]["positions"][0])
            x0, y0, x1, y1 = c["plan_rect_ft"]
            c["x_ft"] = round(W_out - c["x_ft"], 2)
            c["plan_rect_ft"] = [round(W_out - x1, 3), y0, round(W_out - x0, 3), y1]
            roof["chimneys"]["positions"].append(c)
        assert {"W" if c["x_ft"] < W_out / 2.0 else "E"
                for c in roof["chimneys"]["positions"]} == {"W", "E"}, "the premise: a stack on each gable end"
        return e.build_elevation(plan, section=section, roof=roof)

    def test_the_gable_end_centre_bay_is_blind_and_the_flanks_are_not(self):
        rec = self._rec()
        for f in ("E", "W"):
            kinds = rec["faces"][f]["kinds"]
            assert kinds == ["window", "blind", "window"], f"{f}: {kinds}"
            # The NUMBER is not the subject here -- the subject is that the blind bay's centre and
            # the stack's axis are ONE number, which is what OQ 85 closed. So this reads the
            # roof's own stack axis, which the fixture put on the centre line.
            axes = sorted({round(c["y_ft"], 3) for c in rec["roof_record"]["chimneys"]["positions"]
                           if c.get("y_ft") is not None})
            assert axes, "the fixture is blind: this roof places no stack with an axis"
            assert rec["faces"][f]["blind_bay_centres_ft"] == [pytest.approx(axes[0], abs=0.01)]
            assert rec["faces"][f].get("blind_bay_reason")

    def test_the_undriven_record_stands_its_stacks_over_its_flues_and_blinds_nothing(self):
        """The other half, and the reason the fixture above is driven: the record as it is
        stands both stacks over the flues its placement states -- the section's own placement,
        read by the roof -- and so blinds no bay on any face."""
        import json as _j
        e = modcache.load("elevation", os.path.join(ROOT, "build", "elevation.py"))
        rec = e.build_elevation(_one_element(
            _j.load(open(os.path.join(ROOT, "plans", "tidewater-georgian-careful.json")))))
        flues = (rec["section"]["geometry"].get("hearths") or {}).get("flues") or []
        assert flues, "the premise: this placement states the flues its stacks stand over"
        assert "carries no placement" not in (rec["roof_record"]["chimneys"].get("note") or "")
        assert rec["roof_record"]["chimneys"].get("from_stated_hearths") is True
        for f in "SNEW":
            assert "blind" not in rec["faces"][f]["kinds"], f

    def test_the_long_faces_lose_nothing(self):
        """The rule must be a collision test, not "gable ends have a blind centre". Both stacks
        are at mid-DEPTH, so they stand in the gable walls and in neither long wall, and the front
        keeps all five bays."""
        rec = self._rec()
        for f in ("S", "N"):
            assert "blind" not in rec["faces"][f]["kinds"], f
            assert rec["faces"][f].get("blind_bay_centres_ft") is None

    def test_the_blind_bay_draws_no_opening_at_either_storey(self, tmp_path):
        """An exterior end stack runs the full height of the wall, so BOTH storeys lose the
        opening. Asserted off the emitted SVG, and the bay count is asserted first so a selector
        matching nothing cannot pass this vacuously."""
        import re
        r = modcache.load("render_elevation", os.path.join(ROOT, "build", "render_elevation.py"))
        rec = self._rec()
        # WP-19.1 (30 Nov 2026): held on both gable ends, and at least one must draw openings.
        # The east face draws none on this reading now (the passage's strip stands there and
        # the placer refuses its two declared windows), so a count taken on E alone was 0
        # against 0. The west face draws three, and a fourth, the drawing room's window at
        # 19.6 ft, stands on the driven stack's axis and is refused for it: the rule now has a
        # placed window to refuse where it had only a rhythm bay.
        e = modcache.load("elevation", os.path.join(ROOT, "build", "elevation.py"))
        judged = 0
        for face in ("E", "W"):
            judged += self._the_face_draws_nothing_on_its_stack(r, e, rec, face, tmp_path)
        assert judged >= 1, "the premise: a gable end that draws openings beside its stack"
        # WP-19.1, round three (30 Nov 2026): read on both gable ends where it read W alone, and
        # the comment above describes rounds one and two. With the passage centred the rooms on
        # the two ends are different rooms. Both faces draw openings now (E two, the breakfast
        # room's; W three). The window on a driven stack is the library's ground window on the E
        # face, 16.37 to 19.87 ft against the stack at 19.80 ft, refused with cause `stack`. On
        # W the drawing room is no longer on the gable wall, so its window there is the
        # placer's refusal and no window stands on that stack.
        on_stack = [(f, x) for f in ("E", "W")
                    for x in e.opening_rects(rec, f)["refused"] if x.get("cause") == "stack"]
        assert on_stack, "the premise: a placed window stands on the driven stack and is refused"

    def _the_face_draws_nothing_on_its_stack(self, r, e, rec, face, tmp_path):
        import re
        out = str(tmp_path / f"{face}.svg")
        r.render_elevation(rec, out, face=face)
        svg = open(out).read()
        assert len(rec["faces"][face]["centres_ft"]) == 3, "three bays, or this test proves nothing"
        # x AND width, because the first version compared a LEFT EDGE against a bay CENTRE with a
        # 24 px threshold — and an opening is 33.8-38.6 in wide, so a window drawn dead on the
        # stack's axis has a left edge 34-39 px away and passed. Proven by no-op'ing the blinder:
        # all six openings appeared, the centre bay was glazed, and every iteration still passed.
        opens = [(float(a), float(b)) for a, b in
                 re.findall(r'<rect class="op"[^>]*x="([-\d.]+)"[^>]*width="([-\d.]+)"', svg)]
        # RE-CUT AT WP-13.3: the E face draws the plan's PLACED windows on that wall, not two
        # per glazed rhythm bay, so the count is the elevation's own rectangles for the face
        # (positive first, so a selector matching nothing cannot pass), and a placed window a
        # stack stands on is refused before it is drawn (`opening_on_a_stack`, OQ 85's rule
        # reaching a placed opening).
        rects = e.opening_rects(rec, face)["rects"]
        assert len(opens) == len(rects), (
            f"{len(opens)} drawn against {len(rects)} placed-and-drawn openings on {face}")
        blind_ft = rec["faces"][face]["blind_bay_centres_ft"][0]
        blind_px = 46.0 + blind_ft * 24.0                    # the same pad and scale the sheet uses
        stack_half_px = rec["faces"][face]["stack_half_width_ft"] * 24.0
        for x, w in opens:
            assert x + w < blind_px - stack_half_px or x > blind_px + stack_half_px, (
                f"an opening spans {x:.1f}-{x + w:.1f} px, across the stack's own axis ({blind_px:.1f})")
        assert "BAY BLIND WHERE A STACK STANDS ON IT" in svg
        return 1 if rects else 0

    def test_the_generator_publishes_that_it_resolved_the_collision(self):
        """A measured zero, not an absence. The count is what `window-on-the-chimney-axis` tests,
        so any other producer — an ingested drawing, a hand-authored record — gets checked against
        the same rule instead of being trusted."""
        m = self._rec()["measurements"]
        assert m["count_of_openings_on_the_axis_of_a_chimney_stack"] == 0
        # WP-19.1 (30 Nov 2026): two stacks are on the driven record, one the roof placed and
        # one the fixture reflected onto the east gable (see `_rec`). The roof's own count on
        # this reading is 1, and it was 2 before the passage took the east end.
        assert m["visible_chimney_count"] == 2
        # WP-19.1, round three (30 Nov 2026): 1 -> 2, the count before WP-19.1 again. The
        # passage is centred, the library's fire is back on the east boundary wall, and the roof
        # places both stacks; the fixture reflects none (see `_rec`). The comment above is true
        # of rounds one and two only.
        assert self.stacks_the_roof_placed == 2, "the premise moved: re-read `_rec`'s drive"

    def test_a_door_on_a_stack_axis_is_not_blinded_but_IS_reported(self):
        """The one bay the blinding rule deliberately does not touch, and the half of that
        decision that was never written down or tested.

        A door on a stack's axis is exactly as impossible as a window on one, but deleting an
        entrance is not a decision this generator may take on its own — the entrance is the
        composition's subject, and a facade silently missing its door is a worse drawing than one
        showing a conflict. So the bay is left alone AND the collision still reaches the
        measurement, so `window-on-the-chimney-axis` fires and a human decides. Refusing to
        resolve is not the same as failing to report."""
        import copy
        import json as _j
        e = modcache.load("elevation", os.path.join(ROOT, "build", "elevation.py"))
        plan = _one_element(   # WP-13.5
            _j.load(open(os.path.join(ROOT, "plans", "tidewater-georgian-careful.json"))))
        base = e.build_elevation(plan)
        face = base["entrance_face"]
        # WP-19.1 (30 Nov 2026): the door's axis is read off the door the face draws. It was
        # read off the rhythm's door bay, which the placed front door happened to stand in
        # (32.79 ft). The elevation takes the front door from the passage's own door now, and
        # on this one-rectangle reading that is at 58.29 ft, so a stack driven onto the
        # rhythm's bay stands on no door and the count is rightly 0.
        # WP-19.1, round three (30 Nov 2026): the passage is centred on this reading now, so
        # its door is at 32.79 ft again, the rhythm's own door bay, and not at 58.29 ft. The
        # axis is still read off the drawn door, which holds wherever the passage is laid.
        doors = [r for r in e.opening_rects(base, face)["rects"]
                 if r["kind"] == "door" and r.get("entrance")]
        assert len(doors) == 1, "the premise: the front draws one entrance door"
        door_cx = doors[0]["cx_in"] / 12.0
        roof = copy.deepcopy(base["roof_record"])
        roof["chimneys"]["positions"] = [{"x_ft": door_cx, "y_ft": 0.0,
                                          "grade_to_ridge_ft": 39.66,
                                          "height_above_ridge_ft": 8.0,
                                          "total_height_grade_ft": 47.66}]
        rec = e.build_elevation(plan, roof=roof)
        f = rec["faces"][face]
        assert "blind" not in f["kinds"], "the entrance was silently deleted"
        assert f.get("blind_bay_centres_ft") is None
        assert [r["id"] for r in e.opening_rects(rec, face)["rects"]
                if r["kind"] == "door" and r.get("entrance")] == [doors[0]["id"]], \
            "the entrance door is no longer drawn"
        assert rec["measurements"]["count_of_openings_on_the_axis_of_a_chimney_stack"] == 1, (
            "the collision was neither resolved nor reported — it just vanished")

    def test_the_fault_fires_on_a_record_that_states_the_collision(self):
        """Without this the zero above could be produced by a rule that can never return anything
        else, which is a measurement that proves nothing."""
        import json as _j
        core = modcache.load("core", os.path.join(ROOT, "mcp_server", "core.py"))
        f = _j.load(open(os.path.join(ROOT, "faults", "window-on-the-chimney-axis.json")))
        hit = core._eval_test(f["test"], {"visible_chimney_count": 2,
                                          "count_of_openings_on_the_axis_of_a_chimney_stack": 1})
        assert hit["status"] == "evaluated" and hit["passes"] is False
        none = core._eval_test(f["test"], {"visible_chimney_count": 0,
                                           "count_of_openings_on_the_axis_of_a_chimney_stack": 1})
        assert none["status"] == "not_applicable", "a house with no chimney has no stack axis"


class TestTheStacksAreDrawnWhereTheRecordPutsThem:
    """WP-5.13, second half. The chimney block carried a twelve-line comment saying the front
    elevation COULD NOT show the stacks, because `roof.py`'s long-face silhouette was flat at the
    eave and modelled no roof mass above the cornice. That was true when it was written and
    stopped being true earlier in the same package — `elevation_profile` returns the near roof
    plane on a long face now, because parallel projection fills the band from eave to ridge.
    Prose asserting what the code no longer does is the failure this corpus polices hardest, and
    it was sitting in the renderer's own comment.

    Underneath it were two invented constants of exactly the class OQ 52 swept out of the
    measurements: the stack was drawn 3 ft from the gable wall's front corner and based 2 ft
    below the ridge, while the record states `y_ft` (21.33 here — mid-depth, on the ridge line)
    and `total_height_grade_ft`. On the sheet the 3 ft put a brick bar in the sky at the
    top-left corner, touching no roof at all, on every gable elevation this corpus has ever
    drawn."""

    def _stacks(self, svg):
        """Every stack drawn, as its outline's points and their box in px. A POLYGON since
        WP-14.6: on a gable face its foot follows the rake, which a rectangle cannot. A selector on
        `<rect>` would read no stack on every sheet that draws one -- the `class="ch"` lesson one
        attribute over -- so the count is asserted positively in every test below."""
        import re
        out = []
        for pts in re.findall(r'<polygon class="ch[^"]*" points="([^"]+)"', svg):
            p = [tuple(float(v) for v in pt.split(",")) for pt in pts.split()]
            xs, ys = [x for x, _y in p], [y for _x, y in p]
            out.append({"points": p, "x": min(xs), "width": max(xs) - min(xs),
                        "y": min(ys), "height": max(ys) - min(ys)})
        return out

    def _roof_top_px(self, svg, x):
        """The drawn roof silhouette's top at x, read off the roof polygon's own ink."""
        import re
        m = re.search(r'<polygon class="rf[^"]*" points="([^"]+)"', svg)
        pts = [tuple(float(v) for v in pt.split(",")) for pt in m.group(1).split()]
        ys = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if x1 != x2 and min(x1, x2) - 1e-6 <= x <= max(x1, x2) + 1e-6:
                ys.append(y1 + (y2 - y1) * (x - x1) / (x2 - x1))
        return min(ys) if ys else None

    def _draw(self, tmp_path, face, drive=None):
        """`drive(rec)` edits a COPY of the elevation record before it is drawn -- the far-stack
        test below takes the near stack off it."""
        import copy as _copy
        import json as _j
        e = modcache.load("elevation", os.path.join(ROOT, "build", "elevation.py"))
        r = modcache.load("render_elevation", os.path.join(ROOT, "build", "render_elevation.py"))
        plan = _j.load(open(os.path.join(ROOT, "plans", "tidewater-georgian-careful.json")))
        rec = e.build_elevation(plan)
        if drive is not None:
            rec = _copy.deepcopy(rec)
            drive(rec)
        out = str(tmp_path / f"{face}.svg")
        r.render_elevation(rec, out, face=face)
        return rec, open(out).read()

    def _ground_px(self, svg):
        """The ground line the sheet draws: its height in px, and where it starts and stops."""
        import re
        m = re.search(r'<line class="gl[^"]*" x1="([\d.-]+)" y1="([\d.-]+)" x2="([\d.-]+)"', svg)
        return float(m.group(2)), float(m.group(1)), float(m.group(3))

    def test_the_front_elevation_shows_both_end_stacks(self, tmp_path):
        """The kit calls the paired stacks "visible from a mile away and conclusive against New
        England", and the sheet everyone actually looks at drew neither."""
        rec, svg = self._draw(tmp_path, "S")
        stacks = self._stacks(svg)
        assert len(stacks) == 2, "two gable-end stacks, one at each end of the ridge"
        xs = sorted(r["x"] for r in stacks)
        assert xs[1] - xs[0] > 1000, "they are at opposite ends of the front, not stacked together"

    def test_a_gable_end_draws_one_stack_at_the_position_the_record_states(self, tmp_path):
        rec, svg = self._draw(tmp_path, "E")
        stacks = self._stacks(svg)
        # ONE OR TWO SINCE PHASE 17 (29 Oct 2026): the gridded service wing (ruling 4) puts the
        # drawing room back on the west gable, so the west stack stands at the mean of two fires'
        # axes and shows above the roof beside the near one instead of standing behind it. The
        # NEAR stack -- this face's own, outboard of the east wall, drawn from grade and so
        # reaching lowest on the sheet -- is the one whose position is held to the record.
        assert len(stacks) in (1, 2), "one stack per gable end; the record carries one at each"
        stacks = [max(stacks, key=lambda r: r["y"] + r["height"])]
        roof = rec["roof_record"]
        W = rec["footprint"]["width_ft"]
        y_ft = next(c["y_ft"] for c in roof["chimneys"]["positions"]
                    if c["plan_rect_ft"][0] >= W - 1e-6)
        depth_ft = rec["footprint"]["depth_ft"]
        # the drawn centre, back through the same 24 px/ft and 46 px pad the sheet uses
        centre_px = stacks[0]["x"] + stacks[0]["width"] / 2.0
        assert abs((centre_px - 46.0) / 24.0 - y_ft) < 0.2, (
            f"the stack is drawn at {(centre_px-46)/24:.2f} ft along the gable end and the record "
            f"puts it at {y_ft} ft — the 3 ft constant is back")
        # AND THAT POSITION IS THE FLUE THE PLACEMENT STATES (WP-14.6). This asserted "on this
        # house that position is the ridge line" -- which was the defect: the roof read the fires
        # off the declared record it was handed rather than off the placement its section was
        # built on, so a declared draft's stacks fell back to the gable's centre line, 12.3 ft
        # from the flue the plan sheet stands them over. The flue is read here from the SECTION's
        # own placement, one wall thickness into the roof's outside-to-outside frame.
        sec = rec["section"]
        flues = [fl for fl in (sec["geometry"].get("hearths") or {}).get("flues") or []
                 if fl.get("wall") in ("E", "W") and fl.get("position_ft") is not None]
        assert flues, "the premise: the placement states a gable-end flue"
        t_ft = sec["wall"]["exterior_in"] / 12.0
        assert any(abs(fl["position_ft"] + t_ft - y_ft) < 0.02 for fl in flues), (
            f"the stack stands at {y_ft} ft and no flue the placement states is there: "
            f"{[round(fl['position_ft'] + t_ft, 2) for fl in flues]}")
        assert abs(y_ft - depth_ft / 2.0) > 1.0, (
            "the premise of the re-cut: on this placement the flue is off the centre line, so a "
            "stack on the centre line is the old defect and not a coincidence")

    def test_an_exterior_stack_stands_on_the_ground_the_sheet_draws(self, tmp_path):
        """Phase 15, WP-15.5. Lucas, reading the drawn Tidewater front (27 Sep 2026): "the chimney
        continuing all the way down to the ground rather than just stopping". Both of this plan's
        stacks stand outboard of their gable walls, so on the front, on the back and on each
        stack's own gable face nothing of the house is in front of it: its foot is the ground line
        the sheet DRAWS, read off that line's ink and not off the grade figure the renderer used.
        The width stays the stack's own square -- the breast at its foot is stated nowhere, and the
        legend says so rather than drawing one."""
        for face, n in (("S", 2), ("N", 2), ("E", 1), ("W", 1)):
            _rec, svg = self._draw(tmp_path, face)
            stacks = self._stacks(svg)
            gy, gx1, gx2 = self._ground_px(svg)
            # PHASE 17 (29 Oct 2026): on a gable face the FAR stack shows above the roof now that the
            # west stack stands at the mean of two fires' axes (the gridded service wing, ruling 4).
            # It is drawn above the roof line only and stops short of the ground; the stacks that
            # reach the ground are the face's own, and those are counted.
            grounded = [st for st in stacks if abs(st["y"] + st["height"] - gy) < 0.1]
            above = [st for st in stacks if st not in grounded]
            assert len(grounded) == n, (face, len(grounded), len(stacks))
            assert face in ("E", "W") or not above, (face, "a long face draws a stack off the ground")
            assert len(above) <= 1 and all(st["y"] + st["height"] < gy - 1.0 for st in above), (face, above)
            stacks = grounded
            for st in stacks:
                assert abs(st["y"] + st["height"] - gy) < 0.1, (
                    f"{face}: a stack's foot at {st['y'] + st['height']:.1f} px, the ground line at {gy}")
                assert gx1 < st["x"] and gx2 > st["x"] + st["width"], (face, gx1, gx2, st)
            assert "EXTERIOR STACKS DRAWN FROM GRADE TO CAP" in svg, face
            assert "NO RULE IN THIS CORPUS STATES THE BREAST" in svg, face

    def test_no_stack_is_drawn_below_the_roof_it_comes_through(self, tmp_path):
        """Only the part above the roof is drawn of a stack the HOUSE hides.

        RE-CUT 27 Sep 2026 (Phase 15, WP-15.5). This read the Tidewater gable face's own stack and
        held it to the rake, with a docstring making it "a claim about EVIDENCE rather than about
        visibility: these stacks are exterior, so nothing hides the breast" -- which was the
        argument for drawing an exterior stack only above its roof line, and Lucas's reading of
        the sheet ended it (the test beside this one holds that stack to the ground now). What is
        left of the claim is VISIBILITY: a stack standing BEHIND the house shows only above it.
        On this plan the far stack stands on the same flue line as the near one and is hidden
        behind it, so the case is DRIVEN -- the near stack taken off the record, the far one read
        above the gable it rises behind."""
        def far_only(rec):
            W = rec["footprint"]["width_ft"]
            pos = rec["roof_record"]["chimneys"]["positions"]
            keep = [c for c in pos if c["plan_rect_ft"][2] <= 1e-6]
            assert len(keep) == 1 and len(pos) == 2, "the premise: a stack outboard of each gable"
            assert all(c["plan_rect_ft"][0] >= W - 1e-6 for c in pos if c not in keep)
            rec["roof_record"]["chimneys"]["positions"] = keep

        rec, svg = self._draw(tmp_path, "E", drive=far_only)
        stacks = self._stacks(svg)
        assert len(stacks) == 1, "the premise: the gable end draws the stack behind it"
        st = stacks[0]
        # THE FOOT FOLLOWS THE RAKE (WP-14.6, audit F13). This asserted the stack's height as
        # the part above the RIDGE, which was true of a stack straddling the ridge line and cut
        # level there -- and a level cut at the stack's centre floats it clear of the rake on the
        # low side and sinks it into the gable on the high side wherever the stack is not centred
        # on the ridge. Every foot vertex must lie on the roof the sheet DRAWS, read off the roof
        # polygon's own ink rather than off the profile the renderer used.
        feet = st["points"][2:]
        assert len(feet) >= 2, st
        for x, y in feet:
            rt = self._roof_top_px(svg, x)
            assert rt is not None and abs(rt - y) < 0.6, (
                f"a foot vertex at ({x:.1f}, {y:.1f}) px is {abs((rt or 0) - y) / 24:.2f} ft off "
                f"the drawn rake")
        # and where the rake falls across the stack the foot is not level
        ys = [y for _x, y in feet]
        assert max(ys) - min(ys) > 1.0, "a foot cut level across a sloping rake"
        # the top is the record's own height
        tops = [y for _x, y in st["points"][:2]]
        assert abs(tops[0] - tops[1]) < 1e-6
        # and it stands above the ground line, not on it: the far stack is behind the house
        gy, _a, _b = self._ground_px(svg)
        assert max(ys) < gy - 24.0
        assert "THE HOUSE HIDES THE REST" in svg.upper(), "the sheet must say what it is not drawing"


class TestDormersHaveThreeStatesAndTheThirdIsThePoint:
    """WP-5.13. Dormers were the last thing in this corpus that could not be stated at all.

    `build/roof.py::dormer_rhythm_check` read a field it had invented for itself
    (`declared_dormers`) because the plan schema had none, and `build/elevation.py` refused
    `dormer_count` outright — both for the same reason, stated in both files: an absent dormer and
    an UNSTATABLE one were indistinguishable, so any figure at all was a guess.

    `declared.dormer` separates them, and the separation is the whole feature:
        absent   the record does not say -> every dormer measurement withheld
        "none"   a house stated to have none -> dormer_count is a MEASURED zero
        {count}  a house that has them -> the full set

    The middle state is what the cape-central-chimney incident (OQ 59) was about: a refusal
    published as a zero, which then convicted a parti named for the very thing it had refused."""

    def _elev(self, declared):
        import copy
        import json as _j
        e = modcache.load("elevation", os.path.join(ROOT, "build", "elevation.py"))
        plan = _one_element(
            _j.load(open(os.path.join(ROOT, "plans", "tidewater-georgian-careful.json"))))
        plan = copy.deepcopy(plan)
        if declared == "DROP":
            plan["declared"].pop("dormer", None)
        else:
            plan["declared"]["dormer"] = declared
        return e.build_elevation(plan)

    def test_an_unstated_record_withholds_every_dormer_measurement(self):
        m = self._elev("DROP")["measurements"]
        for k in ("dormer_count", "sum_of_dormer_face_widths_in", "dormer_window_width_in"):
            assert k not in m, f"{k} was supplied for a plan that says nothing about dormers"

    def test_a_stated_none_is_a_measured_zero(self):
        m = self._elev("none")["measurements"]
        assert m["dormer_count"] == 0
        assert m["sum_of_dormer_face_widths_in"] == 0
        # ...but nothing PER-DORMER, because there is no dormer to measure
        assert "dormer_window_width_in" not in m
        assert "visible_cheek_width_in" not in m

    def test_both_shipped_plans_state_their_dormers(self):
        """They state none, and the reason is in each record's own note. A reference plan that
        stayed silent would leave the whole dormer layer untested on every run."""
        import json as _j
        for pid in ("tidewater-georgian-careful", "spec-builder-colonial"):
            plan = _j.load(open(os.path.join(ROOT, "plans", f"{pid}.json")))
            assert plan["declared"].get("dormer") == "none", pid

    def test_a_dormered_house_lands_inside_every_band_the_fault_corpus_states(self):
        """The fault corpus specifies a dormer completely, and the generator is built from it:
        window 0.75-1.0 of the sash below (`overscaled-dormer`), cheek at most 0.25 of the sash
        (`fat-cheek-dormer`), at least 12 in of roof in front and 18-36 preferred
        (`sunken-dormer`), faces together at most 0.4 of the building width (`dormer-wall`)."""
        elev = self._elev({"count": 3, "variant": "gabled"})
        d, m = elev["dormers"], elev["measurements"]
        below = m["window_width_directly_below_in"]
        assert 0.75 <= d["window_width_in"] / below <= 1.0
        assert 0.12 <= d["cheek_width_in"] / d["window_width_in"] <= 0.25
        # AND the rule that fault states in prose but does not encode in its test: "the finished
        # cheek width should not exceed the width of the window casing beside it". The kit band's
        # own midpoint breaks it on this house (6 in against a 4.21 in casing) and the drawing is
        # where that showed -- a strip of bare board outboard of the casing, two members where
        # the tradition wants one read as one.
        assert d["cheek_width_in"] <= d["casing_width_in"] + 1e-9
        assert 18.0 <= d["roof_run_in_front_in"] <= 36.0
        assert m["sum_of_dormer_face_widths_in"] / (elev["front"]["outside_width_in"]) <= 0.4
        assert d["count_parity_ok"] is True, "three is odd and the kit's parity rule says odd"

    def test_a_variant_the_style_forbids_is_refused_through_the_CASCADE(self):
        """`tidewater-georgian` binds the dormer slot EMPTY, exactly as it binds `shutter`, so the
        variants live on `georgian-colonial-american` and reach it only through the lineage.
        Checking the raw kit would let a shed dormer onto a Georgian front."""
        d = self._elev({"count": 3, "variant": "shed-dormer"})["dormers"]
        assert d.get("refused") is True
        assert "forbid" in d["note"].lower()

    def test_a_parity_breach_is_reported_and_not_refused(self):
        """An even count on a tradition that wants odd is a finding, not an invalid record. The
        corpus reports breaches; it does not refuse to draw the house."""
        d = self._elev({"count": 4, "variant": "gabled"})["dormers"]
        assert d["count"] == 4 and d.get("refused") is not True
        assert d["count_parity_ok"] is False

    # ---------------------------------------------------------------- the INK, not the record
    def _svg(self, tmp_path, declared, name="d.svg"):
        r = modcache.load("render_elevation", os.path.join(ROOT, "build", "render_elevation.py"))
        out = str(tmp_path / name)
        r.render_elevation(self._elev(declared), out)
        return open(out).read()

    @staticmethod
    def _polys(svg, cls, n=None):
        """Polygons of a class, optionally only those with n vertices.

        The vertex filter is not decoration: the MAIN roof carries the same `rf w-prof` class as a
        dormer roof, and it is a four-point band while a dormer's is a three-point gable. Counting
        without it made "three dormer roofs" read four and, worse, made "a pediment shows no roof
        plane" fail on the roof of the house."""
        import re
        out = []
        for m in re.finditer(r'<polygon class="' + cls + r'[^"]*" points="([^"]+)"', svg):
            pts = [tuple(float(v) for v in p.split(",")) for p in m.group(1).split()]
            if n is None or len(pts) == n:
                out.append(pts)
        return out

    def test_dormers_are_drawn_on_the_roof_plane(self, tmp_path):
        import re
        svg = self._svg(tmp_path, {"count": 3, "variant": "gabled"})
        assert len(re.findall(r'class="pf w-prof" x=', svg)) >= 3, "three faces, one per dormer"
        assert len(self._polys(svg, "rf w-prof", n=3)) == 3, "three dormer roofs at the main pitch"
        # and a house that states none draws none
        n = self._svg(tmp_path, "none", "n.svg")
        assert not self._polys(n, "rf w-prof", n=3)

    def test_a_gabled_dormer_draws_no_cornice_return(self, tmp_path):
        """A cornice RETURN runs perpendicular to the picture plane, so orthographic projection
        gives it no width — the same reason the cheeks vanish. It was drawn for one revision as
        two stubs standing above the level cornice at the eave corners: a real member seen in
        perspective, on an orthographic sheet.

        REWRITTEN 28 Aug 2026. The first version scanned for `<rect class="pf w-fine">`, a class
        the gabled path never emits — `pf w-fine` is only ever a POLYGON (the pediment's tympanum).
        The loop body never executed and the only live assertion was `assert roofs`. Re-adding the
        stubs in the class the renderer actually uses passed it. This version asserts over EVERY
        element drawn above the cornice line inside the dormer's own x-span, whatever its class,
        and permits only the set the docstring names: the roof polygon and its shingle lines."""
        import re
        svg = self._svg(tmp_path, {"count": 3, "variant": "gabled"})
        roofs = self._polys(svg, "rf w-prof", n=3)
        assert len(roofs) == 3, f"expected three dormer roofs, got {len(roofs)}"
        # every drawn element, with its class and a y to test, whatever the tag
        drawn = []
        for m in re.finditer(r'<(rect|polygon|line)\s+class="([^"]*)"([^>]*)/?>', svg):
            tag, cls, attrs = m.group(1), m.group(2), m.group(3)
            if tag == "rect":
                a = dict(re.findall(r'(\w+)="([-\d.]+)"', attrs))
                if "x" in a and "y" in a:
                    drawn.append((cls, float(a["x"]), float(a["x"]) + float(a.get("width", 0)),
                                  float(a["y"])))
            elif tag == "polygon":
                pts = re.search(r'points="([^"]+)"', attrs)
                if pts:
                    p = [tuple(float(v) for v in q.split(",")) for q in pts.group(1).split()]
                    drawn.append((cls, min(x for x, _ in p), max(x for x, _ in p),
                                  min(y for _, y in p)))
            else:
                a = dict(re.findall(r'(\w+)="([-\d.]+)"', attrs))
                if {"x1", "x2", "y1"} <= set(a):
                    drawn.append((cls, min(float(a["x1"]), float(a["x2"])),
                                  max(float(a["x1"]), float(a["x2"])), float(a["y1"])))
        assert drawn, "nothing parsed out of the sheet — this test would pass vacuously"
        ALLOWED = ("rf w-prof", "shingle")
        for pts in roofs:
            base_y = max(p[1] for p in pts)          # SVG y grows down: the cornice line
            x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
            for cls, ex0, ex1, ey in drawn:
                if cls in ALLOWED:
                    continue
                inside = ex0 >= x0 - 1 and ex1 <= x1 + 1
                if inside and ey < base_y - 1:
                    raise AssertionError(
                        f"'{cls}' is drawn above the dormer's cornice line at y={ey:.1f} "
                        f"(cornice at {base_y:.1f}), inside its own x-span — a cornice return in "
                        "perspective on an orthographic sheet")

    def test_a_pedimented_dormers_tympanum_sits_inside_its_raking_cornice(self, tmp_path):
        """The two canonical variants differ here and nowhere else. A pediment is an outer gable
        bounded by a raking cornice with the tympanum inside it, and the rake must be the SAME
        assembly as the level cornice — `raking-cornice-that-does-not-match` is a fault in this
        corpus precisely because it usually is not.

        The measurement that matters is PERPENDICULAR. An inner triangle offset in y alone gives
        a rake thinner than the level cornice by the cosine of the pitch, and thinner the steeper
        the pediment; two stroked lines give a notch at the apex and two tails below the eaves.
        Both were drawn before this test existed, and both passed every test of the record."""
        import math
        svg = self._svg(tmp_path, {"count": 3, "variant": "pedimented"}, "p.svg")
        outer = self._polys(svg, "pf w-prof", n=3)
        inner = self._polys(svg, "pf w-fine", n=3)
        assert outer and inner, "a pedimented dormer draws an outer gable and a tympanum"
        assert not self._polys(svg, "rf w-prof", n=3), "a pediment closes the gable; no dormer roof plane shows"
        # the level cornice's own thickness, from the record
        d = self._elev({"count": 3, "variant": "pedimented"})["dormers"]
        for o, i in zip(outer, inner):
            oap = min(o, key=lambda p: p[1])
            iap = min(i, key=lambda p: p[1])
            assert iap[1] > oap[1], "the tympanum's apex must sit BELOW the raking cornice's"
            ox0, ox1 = min(p[0] for p in o), max(p[0] for p in o)
            ix0, ix1 = min(p[0] for p in i), max(p[0] for p in i)
            assert ix0 > ox0 and ix1 < ox1, "the tympanum must be inset at the eaves too"
            # perpendicular thickness of the left rake, measured as the distance from the inner
            # eave corner to the outer rake line
            rise, run = oap[1] - o[0][1], oap[0] - ox0
            ln = math.hypot(run, rise) or 1.0
            perp = abs((ix0 - ox0) * rise) / ln
            assert perp > 0.5, "the raking cornice has no thickness at all"
            # and it equals the LEVEL cornice's thickness, which is what "the same assembly" means
            lvl = None
            import re as _re
            for m in _re.finditer(r'<rect class="pf w-prof"[^>]*y="([-\d.]+)"[^>]*height="([-\d.]+)"', svg):
                h = float(m.group(2))
                if abs(float(m.group(1)) - o[0][1]) < 0.6:
                    lvl = h
                    break
            assert lvl is not None, "no level cornice found under the pediment"
            assert abs(perp - lvl) < 0.75, (
                f"the raking cornice is {perp:.2f} px thick and the level cornice {lvl:.2f} px — "
                "a rake that is not the level cornice is the fault this corpus names")

    def test_the_dormer_sash_carries_all_its_glazing_bars(self, tmp_path):
        """\"6/6\" is six lights in EACH sash, not six in the window. Reading the first number as
        the whole opening put half the glazing bars in.

        REWRITTEN 28 Aug 2026. The first version computed the expected bar count, discarded it,
        and asserted on `class="mt w-med"` — the MEETING RAIL, which `_window` emits exactly once
        per window whatever the light counts are. So it asserted \"twelve windows are drawn\",
        which was true before the fix and after it. Proven: forcing the dormer sashes to 1x1
        deleted all 18 dormer glazing bars and the test still passed. It now counts the bars
        themselves, differentially against a sheet with no dormers."""
        import re
        d = self._elev({"count": 3, "variant": "gabled"})["dormers"]
        per = int(str(d["sash_pattern"]).split("/")[0])
        assert d["lights_across"] * d["lights_high_per_sash"] == per, (
            f'{d["sash_pattern"]}: {d["lights_across"]}x{d["lights_high_per_sash"]} is not {per}')
        # interior muntins per dormer: (across-1) verticals x 2 sashes + (high-1) horizontals x 2
        want = (d["lights_across"] - 1) * 2 + (d["lights_high_per_sash"] - 1) * 2
        assert want == 6, f"6/6 in a 2x3 sash is six bars per dormer, not {want}"
        bars = lambda svg: len(re.findall(r'class="mt"', svg))
        none_svg = self._svg(tmp_path, "none", "nb.svg")
        three_svg = self._svg(tmp_path, {"count": 3, "variant": "gabled"}, "wb.svg")
        assert bars(three_svg) == bars(none_svg) + 3 * want, (
            f"{bars(three_svg)} glazing bars with three dormers against "
            f"{bars(none_svg)} without — expected {bars(none_svg) + 3 * want}")
        # and the meeting rail is still there, which is a DIFFERENT claim about the same sash.
        # RE-CUT (WP-14.3). The rail was one line of no width, `class="mt w-med"`, and it is the
        # two members that make it now -- the upper sash's and the lower's, 1 1/4 in each at the
        # width sash-light states -- meeting on the one line that says the window is double-hung
        # (`mj`). A count of that line alone would pass with both members gone, so each line is
        # held to the pair of members it separates, read off the ink.
        from inkread import Ink

        def rails(svg):
            ink = Ink(svg)
            members = [it.bbox() for it in ink.items if "sf" in it.classes]
            held = 0
            for it in ink.items:
                if "mj" not in it.classes:
                    continue
                x0, y, x1, _y = it.bbox()
                spans = [b for b in members if abs(b[0] - x0) < 0.02 and abs(b[2] - x1) < 0.02]
                held += any(abs(b[3] - y) < 0.02 for b in spans) and \
                    any(abs(b[1] - y) < 0.02 for b in spans)
            return held
        assert rails(three_svg) == rails(none_svg) + 3, (rails(three_svg), rails(none_svg))

    def test_a_variant_the_record_did_not_choose_is_not_chosen_for_it(self):
        """Picking the first canonical variant is dict order dressed as a decision. Tidewater makes
        BOTH `gabled` and `pedimented` canonical, so a record that names neither has not chosen;
        the drawing shows the plain gabled form and the sheet says the variant is undeclared."""
        d = self._elev({"count": 3})["dormers"]
        assert d["variant"] is None
        assert sorted(d["variant_undeclared_choices"]) == ["gabled", "pedimented"]
        d2 = self._elev({"count": 3, "variant": "pedimented"})["dormers"]
        assert d2["variant"] == "pedimented" and d2["variant_undeclared_choices"] is None

    def test_a_variant_the_cascade_delivered_says_where_it_came_from(self):
        """OQ 51 in the KIT layer. A style that binds a slot nothing gets its nearest ancestor's
        record in full, and the drawing must say so rather than asserting the result.

        REWRITTEN 27 Aug 2026 (WP-5.14). This test used to pin `spec-builder-colonial`, whose
        `colonial-revival` bound `dormer` as `open` and therefore resolved a thatched cottage's
        dormer from `english-cottage-vernacular` — with `boxed-dormer`, the only dormer such a
        house is built with, FORBIDDEN. That instance was fixed (OQ 87), so pinning it would now
        assert the bug. Twenty-nine other styles still inherit a dormer slot the same way; the
        mechanism is tested on one of them, chosen from the corpus at test time rather than named,
        so this cannot go stale the same way twice."""
        rk = modcache.load("resolve_kit", os.path.join(ROOT, "build", "resolve_kit.py"))
        g = rk.load_graph()
        inherited = []
        for nid, n in g["nodes"].items():
            if n.get("rank") not in ("style", "variant"):
                continue
            try:
                chain = rk.chain_for(g, nid)
                slots, _ = rk.resolve_slots(g, chain, rk.scope_for(g, nid))
            except Exception:
                continue
            d = slots.get("dormer") or {}
            if d.get("_source") and d["_source"] != nid and d.get("variants"):
                inherited.append((nid, d["_source"]))
        assert len(inherited) > 5, (
            f"only {len(inherited)} styles inherit a dormer slot — if the cascade has been made "
            "opt-in (OQ 51/81), this test has served its purpose and should be retired, not tuned")
        # and the style that raised it now owns its own
        chain = rk.chain_for(g, "colonial-revival")
        slots, _ = rk.resolve_slots(g, chain, rk.scope_for(g, "colonial-revival"))
        assert slots["dormer"]["_source"] == "colonial-revival"

    def test_an_inherited_variant_is_disclosed_on_the_sheet(self, tmp_path):
        """The disclosure itself, driven directly: where the variant came from a node that is not
        the style, the legend says which node and names OQ 51."""
        import copy
        import json as _j
        e = modcache.load("elevation", os.path.join(ROOT, "build", "elevation.py"))
        r = modcache.load("render_elevation", os.path.join(ROOT, "build", "render_elevation.py"))
        plan = copy.deepcopy(_j.load(open(os.path.join(ROOT, "plans", "tidewater-georgian-careful.json"))))
        plan["declared"]["dormer"] = {"count": 3, "variant": "gabled"}
        rec = e.build_elevation(plan)
        # tidewater-georgian binds the slot empty; the spec lives on georgian-colonial-american
        assert rec["dormers"]["variant_source_node"] == "georgian-colonial-american"
        out = str(tmp_path / "inh.svg")
        r.render_elevation(rec, out)
        svg = open(out).read()
        assert "IS INHERITED FROM" in svg and "OQ 51" in svg

    def test_a_sash_pattern_the_kit_does_not_state_is_not_invented(self):
        """A glazing pattern nobody stated must not be asserted: `_dormer_lights` returns
        (None, None) and the sash is drawn as glass with the reason on the sheet."""
        e = modcache.load("elevation", os.path.join(ROOT, "build", "elevation.py"))
        assert e._dormer_lights(None) == (None, None)
        assert e._dormer_lights([]) == (None, None)
        assert e._dormer_lights(["not-a-pattern"]) == (None, None)
        # and a stated one is read as lights PER SASH, not as the whole opening
        assert e._dormer_lights(["6/6"]) == (2, 3)
        assert e._dormer_lights(["12/12"]) == (3, 4)

    def test_the_undeclared_sash_is_drawn_as_glass_and_the_sheet_says_so(self, tmp_path):
        """The END-TO-END half, restored 28 Aug 2026. The WP-5.14 rewrite moved this test off
        `colonial-revival` (correctly — that style states a pattern now) and in doing so retreated
        to a unit test of `_dormer_lights`, dropping the drawing assertion its own docstring
        promised. Neither the bare-glass sash nor the `DORMER SASH PATTERN UNDECLARED` legend was
        asserted anywhere in the suite, and **46 styles still resolve a dormer slot with no
        `sash_pattern`**, so the branch is live.

        The style is chosen from the corpus at test time rather than named, which is the lesson
        from the rewrite that broke it."""
        import copy
        import json as _j
        import re
        rk = modcache.load("resolve_kit", os.path.join(ROOT, "build", "resolve_kit.py"))
        e = modcache.load("elevation", os.path.join(ROOT, "build", "elevation.py"))
        r = modcache.load("render_elevation", os.path.join(ROOT, "build", "render_elevation.py"))
        g = rk.load_graph()
        # Keep looking until one both lacks a sash pattern AND is inside this generator's own
        # scope gate — a skipped test guards nothing, and picking the alphabetically first
        # candidate landed on a style the elevation layer refuses to draw.
        base = _j.load(open(os.path.join(ROOT, "plans", "spec-builder-colonial.json")))
        pick, rec = None, None
        for nid, node in sorted(g["nodes"].items()):
            if node.get("rank") not in ("style", "variant"):
                continue
            try:
                slots, _ = rk.resolve_slots(g, rk.chain_for(g, nid), rk.scope_for(g, nid))
            except Exception:
                continue
            d = slots.get("dormer") or {}
            if not d.get("variants") or (d.get("parameters") or {}).get("sash_pattern"):
                continue
            plan = copy.deepcopy(base)
            plan["style"] = nid
            plan["declared"]["dormer"] = {"count": 3}
            try:
                cand = e.build_elevation(plan)
            except Exception:
                continue
            if cand.get("applicable", True) and "error" not in cand and cand["dormers"].get("count"):
                pick, rec = nid, cand
                break
        assert pick, ("no style both lacks a dormer sash pattern and is drawable — if the corpus "
                      "has authored one everywhere, retire this test rather than tuning it")
        assert rec["dormers"]["sash_pattern"] is None
        assert rec["dormers"]["lights_across"] is None
        out = str(tmp_path / "bare.svg")
        r.render_elevation(rec, out)
        svg = open(out).read()
        assert "SASH PATTERN UNDECLARED" in svg, "the sheet drew bare glass and did not say why"

    def test_an_undeclared_variant_is_also_said_on_the_sheet(self, tmp_path):
        """Its neighbour `IS INHERITED FROM` is asserted and `DORMER VARIANT UNDECLARED` was not —
        an inconsistency rather than a decision. Tidewater makes two variants canonical, so a
        record naming neither has not chosen."""
        svg = self._svg(tmp_path, {"count": 3}, "undec.svg")
        assert "DORMER VARIANT UNDECLARED" in svg

    def test_dormers_the_roof_cannot_carry_are_declared_not_drawn_and_SAID(self, tmp_path):
        """A dormer needs a roof to stand on, and `spec-builder-colonial`'s roof record judges
        neither a pitch nor a ridge — so `elevation_profile` honestly returns a flat eave line
        with nothing invented above it. The renderer then skipped every dormer with no note while
        the measurements went on reporting three to the fault corpus: the critic judging three
        dormers on a sheet that drew none. Found by looking at the sheet, not by any test."""
        import copy
        import json as _j
        import re
        e = modcache.load("elevation", os.path.join(ROOT, "build", "elevation.py"))
        r = modcache.load("render_elevation", os.path.join(ROOT, "build", "render_elevation.py"))
        plan = copy.deepcopy(_j.load(open(os.path.join(ROOT, "plans", "spec-builder-colonial.json"))))
        plan["declared"]["dormer"] = {"count": 3, "variant": "boxed-dormer"}
        rec = e.build_elevation(plan)
        assert rec["dormers"]["count"] == 3, "the record still states them"
        assert rec["dormers"]["placeable"] is False
        assert "not_drawn_reason" in rec["dormers"]
        out = str(tmp_path / "np.svg")
        r.render_elevation(rec, out)
        svg = open(out).read()
        assert not self._polys(svg, "rf w-prof", n=3), "a dormer roof drawn on a roof nobody judged"
        assert "DECLARED BUT NOT DRAWN" in svg, (
            "three dormers vanished from the sheet and it said nothing")

    def test_a_roof_that_can_carry_them_draws_them_and_says_nothing(self):
        """The other half: the disclosure must not become permanent furniture."""
        elev = self._elev({"count": 3, "variant": "gabled"})
        assert elev["dormers"]["placeable"] is True
        assert "not_drawn_reason" not in elev["dormers"]

    def test_the_dormer_cornice_is_the_house_cornice_at_the_houses_own_ratio(self):
        """The kit's rule for this slot: dormers "carry the same order as the house at reduced
        scale". `cornice-that-is-a-fascia` states the ratio the house's own cornice obeys — one
        twelfth to one fourteenth of the wall it crowns. The dormer's cornice is that same ratio
        over the dormer's own face, so the rule is used twice rather than invented once."""
        elev = self._elev({"count": 3, "variant": "gabled"})
        d, m, c = elev["dormers"], elev["measurements"], elev["eave_cornice"]
        house_ratio = c["cornice_height_in"] / m["wall_height_water_table_to_cornice_in"]
        assert 0.0714 <= house_ratio <= 0.0833, "the house's own cornice must obey the rule first"
        face_in = d["window_height_in"] + 2 * d["casing_width_in"]
        assert abs(d["cornice_height_in"] - house_ratio * face_in) < 0.01
        assert d["cornice_projection_in"] > 0
        assert "reduced scale" in (d["cornice_source"] or "")


class TestEveryPlateStatesTheFrameItWasDrawnIn:
    """WP-12.4. The Round lays a 2D plate over the 3D model at the same view, and it can only do
    that if the plate says what its own pixels mean in feet. `data-frame` is that statement.

    THE POINT OF PINNING IT HERE RATHER THAN IN THE VIEWER is that the attribute is a claim the
    RENDERER makes about its own arithmetic, and the failure it guards against is the attribute
    and the ink drifting apart — which no test on the JavaScript side can see, because the
    JavaScript believes the attribute. So the assertions below hold the attribute against a
    number the same file emits by a different path.

    A PLAN CARRIES ONE PLATE PER LEVEL, side by side in one SVG, each with its own origin. That
    is why `plates` is a list: measured on the Tidewater plan the two origins are 44.0 and
    1177.2 px, so a single root frame would have described the ground floor and mis-registered
    the upper one by eleven hundred pixels — the whole width of a plate.
    """

    KEYS = {"id", "proj", "px_per_ft", "origin_px", "at_origin_ft"}
    # `data-plate-top` is PRINTED at one decimal and the frame carries full precision,
    # because a viewer registering a plate on a model needs the number and a reader of the
    # plate needs a legible one. So they agree to within that printing and not to the bit —
    # rounding the frame to match would throw away 0.05 px of registration to make a test
    # tidier, which is the WP-12.2 residue lesson in a new place.
    PRINTED_TOL_PX = 0.05 + 1e-9

    def _frame(self, svg):
        m = re.search(r"data-frame='([^']*)'", svg)
        assert m, "the plate states no data-frame"
        import json as _json
        return _json.loads(m.group(1).replace("&apos;", "'"))

    def _plates(self, svg):
        """Every plate a sheet states, with the building's own plates (in FEET) first. An
        elevation also states its eave inset as a plate in INCHES (WP-14.1), which is a profile
        at its own scale and is never registered on the model -- so it is checked for its own
        unit and returned after the feet plates, never mistaken for one of them."""
        f = self._frame(svg)
        assert isinstance(f.get("plates"), list) and f["plates"], "data-frame carries no plates"
        for p in f["plates"]:
            if p.get("unit") == "in":
                assert {"id", "proj", "px_per_in", "origin_px", "at_origin_in"} <= set(p), p
                assert p["proj"] == "profile" and p["px_per_in"] > 0
                continue
            assert self.KEYS <= set(p), f"a plate frame is missing {self.KEYS - set(p)}"
            assert isinstance(p["px_per_ft"], (int, float)) and p["px_per_ft"] > 0
            assert len(p["origin_px"]) == 2 and len(p["at_origin_ft"]) == 2
        feet = [p for p in f["plates"] if p.get("unit") != "in"]
        assert f["plates"][:len(feet)] == feet, "a plate in inches is listed before a plate in feet"
        return f["plates"]

    def test_the_plan_states_one_frame_per_level_and_agrees_with_its_own_plate_top(self, tmp_path):
        """`data-plate-top` and `data-frame.origin_px[1]` are two independent emissions about one
        edge — the plate's top. They must agree exactly, and if the origin hoist ever drifts they
        stop agreeing, which is the only cheap way to catch that from outside the file."""
        rp = modcache.load("render_plan", f"{ROOT}/build/render_plan.py")
        g = modcache.load("geometry", f"{ROOT}/build/geometry.py")
        plan = json.load(open(f"{ROOT}/plans/tidewater-georgian-careful.json"))
        placed = g.solve(plan, engine="heuristic")
        out = str(tmp_path / "plan.svg")
        rp.render(placed, out)
        svg = open(out).read()
        plates = self._plates(svg)
        tops = re.findall(r'data-plate="([^"]*)" data-plate-top="([^"]*)"', svg)
        assert len(tops) == len(plates) >= 2, (
            f"{len(plates)} frames against {len(tops)} plates — a level is drawn with no frame")
        by_id = {p["id"]: p for p in plates}
        for pid, top in tops:
            assert pid in by_id, f"the plate {pid!r} is drawn and has no frame"
            assert abs(by_id[pid]["origin_px"][1] - float(top)) <= self.PRINTED_TOL_PX, (
                f"{pid}: data-frame says the plate starts at {by_id[pid]['origin_px'][1]} and "
                f"data-plate-top says {top} — the attribute has drifted from the ink")
        # The levels stand side by side, so their origins must DIFFER on x. A frame that gave
        # them the same origin would lay every plate on the first one and look plausible.
        xs = [p["origin_px"][0] for p in plates]
        assert len(set(xs)) == len(xs), f"two plates claim one origin: {xs}"

    def test_the_frame_follows_the_plate_when_a_lot_pushes_it_down(self, tmp_path):
        """DRIVEN, and it has to be: NO PLAN IN THIS CORPUS STATES A LOT (0 of 16, swept), so
        `render_plan`'s whole site block — the setbacks and the four `extra_*` terms — is
        unreachable from the shipped records, and `oy` equals `top` on every plate this tree
        draws. A mutation replacing the frame's `oy` with `top` is therefore INVISIBLE on the
        corpus: measured, it left this class green.

        That is WP-10.1's lesson (choose a fixture that straddles the branch) meeting WP-8.11's
        (a guard that runs only where the bug cannot occur is not a guard). So the lot is stated
        by hand, and the premise is asserted below, so the day a plan grows one the fixture stops
        being the only route rather than quietly becoming redundant."""
        rp = modcache.load("render_plan", f"{ROOT}/build/render_plan.py")
        g = modcache.load("geometry", f"{ROOT}/build/geometry.py")
        plan = json.load(open(f"{ROOT}/plans/tidewater-georgian-careful.json"))
        placed = g.solve(plan, engine="heuristic")

        flat = str(tmp_path / "flat.svg")
        rp.render(placed, flat)
        base = self._plates(open(flat).read())[0]["origin_px"][1]

        # a lot deeper than the house, so `extra_top` is a real number rather than a zero
        placed = json.loads(json.dumps(placed))
        placed["site"] = {"lot_width_ft": 140.0, "lot_depth_ft": 120.0,
                          "setback_front_ft": 20.0, "setback_side_ft": 30.0}
        out = str(tmp_path / "lot.svg")
        rp.render(placed, out)
        svg = open(out).read()
        plates = self._plates(svg)
        assert plates[0]["origin_px"][1] > base + 1.0, (
            f"the lot must push the plate down the sheet: {base} -> {plates[0]['origin_px'][1]}; "
            "if it did not, this fixture no longer drives the branch it exists for")
        tops = re.findall(r'data-plate="([^"]*)" data-plate-top="([^"]*)"', svg)
        by_id = {p["id"]: p for p in plates}
        for pid, top in tops:
            assert abs(by_id[pid]["origin_px"][1] - float(top)) <= self.PRINTED_TOL_PX, (
                f"{pid}: with a lot stated, data-frame says {by_id[pid]['origin_px'][1]} and the "
                f"plate says {top} — the frame is reading the sheet margin, not the plate")

    def test_no_shipped_plan_states_a_lot_so_the_case_above_must_stay_driven(self):
        """The premise of the fixture above, asserted rather than assumed. If this ever fails, a
        plan has grown a lot and the driven case is no longer the only route — read it again."""
        import glob
        withlot = []
        for f in sorted(glob.glob(f"{ROOT}/plans/**/*.json", recursive=True)):
            r = json.load(open(f))
            site, ctx = r.get("site") or {}, r.get("context") or {}
            if (site.get("lot_width_ft") or ctx.get("lot_width_ft")) and \
               (site.get("lot_depth_ft") or ctx.get("lot_depth_ft")):
                withlot.append(os.path.basename(f))
        assert withlot == [], f"a plan now states a lot ({withlot}) — see the driven test above"

    def test_the_scale_is_the_scale_the_caller_asked_for(self, tmp_path):
        """DRIVEN at a non-default scale, because `px_per_ft` transcribed as the module's default
        would be right on every plate this corpus ships and wrong for anyone who passes one."""
        rp = modcache.load("render_plan", f"{ROOT}/build/render_plan.py")
        g = modcache.load("geometry", f"{ROOT}/build/geometry.py")
        plan = json.load(open(f"{ROOT}/plans/tidewater-georgian-careful.json"))
        placed = g.solve(plan, engine="heuristic")
        assert rp.PX_PER_FT != 9.0, "pick a scale the renderer does not already default to"
        out = str(tmp_path / "plan9.svg")
        rp.render(placed, out, scale=9.0)
        for p in self._plates(open(out).read()):
            assert p["px_per_ft"] == 9.0, f"{p['id']} states {p['px_per_ft']} at a 9.0 scale"

    def test_the_elevation_the_roof_and_the_section_each_state_theirs(self, tmp_path):
        """One shape across four renderers. The elevation's frame is also the one the Round reads
        most, because four of its six named views are elevations."""
        g = modcache.load("geometry", f"{ROOT}/build/geometry.py")
        st = modcache.load("structure", f"{ROOT}/build/structure.py")
        rf_m = modcache.load("roof", f"{ROOT}/build/roof.py")
        el_m = modcache.load("elevation", f"{ROOT}/build/elevation.py")
        re_r = modcache.load("render_elevation", f"{ROOT}/build/render_elevation.py")
        rs_r = modcache.load("render_section", f"{ROOT}/build/render_section.py")
        rr_r = modcache.load("render_roof", f"{ROOT}/build/render_roof.py")
        plan = json.load(open(f"{ROOT}/plans/tidewater-georgian-careful.json"))
        placed = g.solve(plan, engine="heuristic")
        sec = st.build_section(placed, None, geometry_result=placed)
        rf = rf_m.build_roof(placed, None, section=sec)
        ev = el_m.build_elevation(placed, None, section=sec, roof=rf)
        if "error" in ev:
            pytest.skip(f"COULD NOT EVALUATE: this plan builds no elevation ({ev['error']})")

        # every face, because render_elevation has taken a `face` since WP-3.2 and three of the
        # four were never looked at until WP-12.0
        for face in ("S", "N", "E", "W"):
            out = str(tmp_path / f"e{face}.svg")
            re_r.render_elevation(ev, out, face=face)
            ps = self._plates(open(out).read())
            # the face, then its eave inset (WP-14.1): a second plate at its own scale, in inches
            assert len(ps) == 2 and ps[0]["proj"] == "elevation" and ps[1]["id"] == "inset", ps
            assert ps[0]["id"] == face and ps[0]["face"] == face, (
                f"the {face} elevation's frame names {ps[0]['id']!r}")
            assert ps[0]["at_origin_ft"][0] == 0.0, "a face is measured from its own left edge"
            assert ps[0]["at_origin_ft"][1] > 0, "and its origin is the top of the drawn height"

        out = str(tmp_path / "roof.svg")
        rr_r.render_roof(rf, out)
        ps = self._plates(open(out).read())
        assert len(ps) == 1 and ps[0]["proj"] == "roof"

        out = str(tmp_path / "sec.svg")
        rs_r.render_section(sec, out)
        assert self._plates(open(out).read())[0]["proj"] == "section"

        # The bearing diagram is a plan-shaped drawing in the CLEAR frame rather than the outside
        # one, and `proj` is the only thing that tells a reader which — so it is pinned.
        out = str(tmp_path / "bear.svg")
        rs_r.render_bearing_diagram(sec, out)
        bp = self._plates(open(out).read())
        assert bp and all(p["proj"] == "bearing" for p in bp)
        assert len(bp) == len(sec["levels"]), "one frame per level, as the plan states"


# WP-13.2. The door arcs, read back the way the mouldings are read back above. `_LEAF` is the
# shape of what `render_plan.render()` emits per leaf: the arc, then the leaf line whose (x1, y1)
# is the hinge. The gate (`tests/test_sheet_coherence.py::_door_arcs`) reads the same two
# elements; this class holds the SVG renderer to the rule on a deterministic sheet so the defect
# is caught in this file's own suite, and by the record's swing as well as by the hinge.
_LEAF = re.compile(
    r'<path class="sw" d="M ([-\d.]+) ([-\d.]+) A ([\d.]+) [\d.]+ 0 0 ([01]) ([-\d.]+) ([-\d.]+)"/>'
    r'\s*<line class="dr" x1="([-\d.]+)" y1="([-\d.]+)" x2="([-\d.]+)" y2="([-\d.]+)"/>')

def _level_openings(rp, placed, i, lv):
    """`derive_openings` called the way `render_plan.render()` calls it -- the level's placed
    appendages and each room's own massing element -- because the sheet draws THAT derivation.
    On the reference plan the bare call derives 17 leaves and the sheet draws 18: the
    eighteenth is the breakfast-terrace door, which exists only once the terrace's rectangle is
    handed in. A guard that compared the sheet against the bare call would fail on a correct
    sheet, or be loosened until it did not. ONE spelling since WP-13.2: `openings_of_level`."""
    return rp.openings_of_level(placed, lv, i)


# WP-13.5, THE CONTAINER. The Tidewater record states three massing elements now. This file
class TestTheBearingSheetMarksASpanInsideItsOwnElement:
    """WP-14.6. The bearing diagram marks every clear span over capacity with a dashed bar across
    the bay that fails, and the bar used to stand across the MAIN BLOCK's middle whatever element
    the span was measured in -- so on the tagged Tidewater plan the west dependency's 21 ft span
    was marked at x = 22.5 ft, inside the main block, 13 ft east of the walls it spans between.
    `build_section` names each span's element and the renderer reads it now; nothing asserted
    where the bar stood (a mutation putting it back on the main block's middle left every test
    green), because the only test of this sheet asked that SOME bar was drawn. Read back through
    the plate's own frame (`tests/inkread.py`), never through the renderer's lambdas."""

    def test_each_marker_runs_the_span_inside_the_element_that_carries_it(self, tmp_path):
        import inkread as IR
        g = modcache.load("geometry", f"{ROOT}/build/geometry.py")
        st = modcache.load("structure", f"{ROOT}/build/structure.py")
        rs = modcache.load("render_section", f"{ROOT}/build/render_section.py")
        plan = json.load(open(f"{ROOT}/plans/tidewater-georgian-careful.json"))
        placed = g.solve(plan, engine="heuristic")
        sec = st.build_section(placed, None, geometry_result=placed)
        blocks = {b["id"]: b for b in sec["geometry"]["footprint"]["blocks"]}
        mid_x = blocks["main"]["x_ft"] + blocks["main"]["width_ft"] / 2.0

        def _off(sp):
            return (sp["axis"] == "y" and sp.get("element") in blocks
                    and not (blocks[sp["element"]]["x_ft"] <= mid_x
                             <= blocks[sp["element"]]["x_ft"] + blocks[sp["element"]]["width_ft"]))
        if not any(_off(sp) for lv in sec["levels"] for sp in lv.get("spans_exceeding_capacity", [])):
            # DRIVEN SINCE PHASE 17 (29 Oct 2026). The gridded service wing (ruling 4) is 23 ft deep
            # and laid out again, and its own y-span is no longer over capacity (21.28 ft on the
            # parent's 26.68 ft wing), so the shipped record has no span in an element the main
            # block's middle misses -- the specimen the mutation below needs. A span record of the
            # section's own shape, run across the service wing's depth, is added before the sheet
            # is drawn; the bar must stand inside the wing and not at the main block's middle.
            tpl = next(sp for lv in sec["levels"] for sp in lv.get("spans_exceeding_capacity", []))
            sv = blocks["service"]
            sec["levels"][0].setdefault("spans_exceeding_capacity", []).append(
                dict(tpl, axis="y", from_ft=sv["y_ft"], to_ft=sv["y_ft"] + sv["depth_ft"],
                     span_ft=sv["depth_ft"], element="service"))
        out = str(tmp_path / "bear.svg")
        rs.render_bearing_diagram(sec, out)
        ink = IR.Ink(open(out).read())
        plates = ink.frames()
        checked = 0
        for i, lv in enumerate(sec["levels"]):
            pl = plates[i]
            x_lo = pl["origin_px"][0]
            x_hi = x_lo + 10_000 if i == len(plates) - 1 else plates[i + 1]["origin_px"][0]
            bars = []
            for it in ink.items:
                if "bad" in it.classes and it.tag == "line":
                    b = it.bbox()
                    if x_lo - 1 <= b[0] < x_hi:
                        (u0, v1), (u1, v0) = IR.to_model(pl, b[0], b[1]), IR.to_model(pl, b[2], b[3])
                        bars.append((u0, v0, u1, v1))
            spans = lv.get("spans_exceeding_capacity", [])
            assert len(bars) == len(spans), (lv.get("id"), len(bars), len(spans))
            for sp in spans:
                eb = blocks.get(sp.get("element"))
                if not eb:
                    continue
                if sp["axis"] == "x":          # a horizontal bar, from one x-wall to the next
                    hit = [b for b in bars if abs(b[0] - sp["from_ft"]) < 0.1 and abs(b[2] - sp["to_ft"]) < 0.1]
                    across = [(b[1] + b[3]) / 2.0 for b in hit]
                    lo, hi = eb["y_ft"], eb["y_ft"] + eb["depth_ft"]
                else:                            # a vertical bar, from one y-wall to the next
                    hit = [b for b in bars if abs(b[1] - sp["from_ft"]) < 0.1 and abs(b[3] - sp["to_ft"]) < 0.1]
                    across = [(b[0] + b[2]) / 2.0 for b in hit]
                    lo, hi = eb["x_ft"], eb["x_ft"] + eb["width_ft"]
                assert hit, f"no bar runs the {sp['axis']}-span {sp['from_ft']}..{sp['to_ft']} ft"
                assert all(lo <= a <= hi for a in across), (
                    f"the {sp['span_ft']} ft span in `{sp['element']}` is marked at {across} ft, "
                    f"outside that element's {lo:.2f}..{hi:.2f} ft")
                checked += 1
        # THE PREMISE: some span sits in an element whose middle is not the main block's, or the
        # mutation this guards against would draw the same bar and this would pass by luck
        off = [sp for lv in sec["levels"] for sp in lv.get("spans_exceeding_capacity", []) if _off(sp)]
        assert checked and off, "no span stands in an element the main block's middle misses"


# measures the ELEVATION and the drawn ink, which are the main block's, so every fixture here
# reads the record as the ONE-ELEMENT house it was until that package -- the same strip
# `tests/test_one_bay_system.py` makes and for the same reason. The cost of the container on
# the elevation is asserted on the SHIPPED record by the Phase 13 gate, whose
# `test_the_elevations_openings_are_the_plans_placed_openings` rows are red on purpose
# (`oq/the-facade-layer-counts-a-dependencys-windows-as-bays-of-the-front`).
def _one_element(plan):
    for lv in plan.get("levels", []):
        for r in lv.get("rooms", []):
            r.pop("block", None)
            r.pop("hyphen", None)
    return plan


@pytest.fixture(scope="module")
def door_sheet(tmp_path_factory):
    """The reference plan on the SEARCH engine (deterministic), rendered in the register the
    workbench draws. Solved once for the class below."""
    rp = modcache.load("render_plan", f"{ROOT}/build/render_plan.py")
    g = modcache.load("geometry", f"{ROOT}/build/geometry.py")
    plan = _one_element(json.load(open(f"{ROOT}/plans/tidewater-georgian-careful.json")))
    g._SOLVE_CACHE.clear()
    placed = g.solve(plan, engine="heuristic")
    assert "error" not in placed, placed.get("error")
    out = str(tmp_path_factory.mktemp("doors") / "plan.svg")
    rp.render(placed, out, register="presentation")
    return placed, open(out).read()


class TestTheDoorArcIsCentredOnItsHinge:
    """The plan's door swings, held to the same rule as the mouldings: the emitted arc, read back
    through F.6.5, must have its centre where the leaf line says the hinge is.

    Until WP-13.2 `render_plan.py`'s `_door` chose the sweep flag by wall orientation --
    `(0 if swing_positive else 1) if horiz else (1 if swing_positive else 0)` -- and the `horiz`
    arm was inverted, so every leaf on a horizontal wall was drawn as its own mirror about the
    chord, hollowing back toward the hinge with its centre exactly r*sqrt(2) away. Lucas read it
    as "the door swings are mirrored"; the gate measured 8 of 18 on the search sheet and 12 of 28
    on the prover's, every one on a horizontal wall. Nothing in this suite looked at where the
    door ink went, which is the same gap this file was written to close for the cornice.

    Deterministic on purpose: the search engine, the reference plan. Measured after the fix on
    that sheet: 18 leaves, worst centre error 0.0 px, all four orientation-by-swing quadrants
    present (4 up, 4 down, 4 left, 6 right) -- and the quadrants are ASSERTED present below,
    because a sheet that happened to draw no horizontal door would have been green over the bug.
    """

    TOL_PX = 0.25    # the ink is printed at 0.1 px; the defect is r*sqrt(2), forty-odd px

    @pytest.fixture
    def sheet(self, door_sheet):
        return door_sheet

    @staticmethod
    def _leaves(svg):
        """(tip, r, sweep, far end, hinge, leaf end) per drawn leaf, in sheet px."""
        out = []
        for ex, ey, r, sw, tx, ty, hx, hy, lx, ly in _LEAF.findall(svg):
            out.append(((float(ex), float(ey)), float(r), int(sw), (float(tx), float(ty)),
                        (float(hx), float(hy)), (float(lx), float(ly))))
        return out

    @staticmethod
    def _quadrant(tip, hinge, far):
        horiz = abs(hinge[1] - far[1]) < 0.05           # the far jamb is level with the hinge
        if horiz:
            return "horizontal", ("up" if tip[1] < hinge[1] else "down")
        return "vertical", ("right" if tip[0] > hinge[0] else "left")

    def test_every_leaf_on_the_sheet_is_read_by_this_guard(self, sheet):
        """The vacuity pin: every `class="sw"` arc is followed by its leaf line, so the regex
        reads ALL the swings and not the subset that happened to match -- and the sheet draws
        every quadrant, so no sweep-flag arm goes untested."""
        _placed, svg = sheet
        drawn = svg.count('<path class="sw"')
        leaves = self._leaves(svg)
        assert drawn >= 6, f"only {drawn} door arcs on the sheet"
        assert len(leaves) == drawn, (
            f"{drawn} arcs are drawn and {len(leaves)} are followed by a leaf line -- an arc "
            f"this guard cannot see is an arc it cannot judge")
        seen = {self._quadrant(t, h, f) for t, _r, _s, f, h, _l in leaves}
        want = {("horizontal", "up"), ("horizontal", "down"), ("vertical", "left"), ("vertical", "right")}
        assert seen == want, (
            f"the sheet exercises {sorted(seen)} and not {sorted(want - seen)}: a sweep-flag arm "
            f"the sheet does not draw is an arm this guard does not test")

    def test_every_arc_is_centred_on_the_hinge_its_leaf_line_names(self, sheet):
        _placed, svg = sheet
        bad = []
        for tip, r, sw, far, hinge, _l in self._leaves(svg):
            cx, cy, _rx, _ry, _th1, dth = _svg_arc_centre(tip[0], tip[1], r, r, 0.0, 0, sw, far[0], far[1])
            err = math.hypot(cx - hinge[0], cy - hinge[1])
            if err > self.TOL_PX or abs(abs(dth) - math.pi / 2) > 0.02:
                q = self._quadrant(tip, hinge, far)
                bad.append(f"{q[0]} wall, swing {q[1]}: hinge {hinge}, centre ({cx:.1f},{cy:.1f}) "
                           f"off by {err:.1f} px (r={r:.1f}, r*sqrt2={r * math.sqrt(2):.1f}), "
                           f"sweep {math.degrees(dth):.0f} deg")
        assert not bad, f"{len(bad)} door arcs are drawn as their own mirror: " + "; ".join(bad[:6])

    def test_the_leaf_line_and_its_arc_agree_on_the_radius(self, sheet):
        """The leaf is drawn from the hinge to the tip and the arc from the tip to the far
        jamb; the two are one door only if the leaf's length is the arc's radius."""
        _placed, svg = sheet
        bad = [(hinge, r, round(math.hypot(l[0] - hinge[0], l[1] - hinge[1]), 2))
               for _t, r, _s, _f, hinge, l in self._leaves(svg)
               if abs(math.hypot(l[0] - hinge[0], l[1] - hinge[1]) - r) > self.TOL_PX]
        assert not bad, f"{len(bad)} leaves are not their arc's radius long: {bad[:4]}"

    def test_every_leaf_swings_to_the_side_the_record_says(self, sheet):
        """The DXF row of the gate, for the SVG: the tip lies on the side of the wall
        `derive_openings` names (`swing_positive` -- into the room the door goes TO; an
        exterior door inward). A centre on the hinge is necessary and not sufficient: a leaf
        drawn on the wrong side with a consistently flipped sweep is still centred.

        THE HINGE JAMB IS THE RECORD'S, since WP-13.2. `openings.py` writes `hinge: "low"` on
        every door it places (the jamb at the lower coordinate along the wall -- west, or
        SOUTH), `derive_openings` carries it, and the leaf is asserted hung from THAT jamb.
        Until then this renderer hung a vertical-wall single leaf from the NORTH jamb, the
        browser sheet did the same, and the DXF from the south: three drawings of one door
        from two jambs, and the first cut of this test pinned the renderer's own convention
        rather than a fact the record states."""
        placed, svg = sheet
        rp = modcache.load("render_plan", f"{ROOT}/build/render_plan.py")
        m = re.search(r"data-frame='([^']*)'", svg)
        assert m, "the plate states no data-frame"
        plates = json.loads(m.group(1).replace("&apos;", "'"))["plates"]
        levels = [lv for lv in placed["levels"] if any(r.get("geometry") for r in lv["rooms"])]
        assert len(plates) == len(levels)
        drawn = self._leaves(svg)
        expected = []                       # (hinge px, horiz, positive, label)
        for i, (plate, lv) in enumerate(zip(plates, levels)):
            ox, oy = plate["origin_px"]
            ax, ay = plate["at_origin_ft"]
            k = plate["px_per_ft"]
            op = _level_openings(rp, placed, i, lv)
            doors = [(d["pos_ft"], d["at_ft"], d["horiz"], d["width_ft"], d["type"],
                      d["swing_positive"], d.get("hinge") or "low", f"{d['from']}-{d['to']}")
                     for d in op["interior"]]
            doors += [(d["at_ft"], d["edge_ft"], d["wall"] in ("S", "N"), d["width_ft"], d["type"],
                       d["wall"] in ("S", "W"), d.get("hinge") or "low", f"{d['room']}-exterior")
                      for d in op["exterior"]]
            for pos, at, horiz, w, dtype, positive, hinge, label in doors:
                if dtype in rp.LEAFLESS:
                    continue
                half = w / 2
                if dtype == "double":
                    jambs = [(pos - half, at), (pos + half, at)] if horiz else [(at, pos - half), (at, pos + half)]
                else:
                    j = pos - half if hinge == "low" else pos + half
                    jambs = [(j, at)] if horiz else [(at, j)]
                for jx, jy in jambs:
                    expected.append(((ox + (jx - ax) * k, oy + (ay - jy) * k), horiz, positive, label))
        assert len(expected) >= 6, "COULD NOT EVALUATE: fewer than six leaves derived"
        assert len(drawn) == len(expected), (
            f"{len(drawn)} leaves drawn against {len(expected)} the record derives")
        bad = []
        for hinge_px, horiz, positive, label in expected:
            near = [d for d in drawn if math.hypot(d[4][0] - hinge_px[0], d[4][1] - hinge_px[1]) <= 0.6]
            if not near:
                bad.append(f"{label}: no leaf hinged at ({hinge_px[0]:.1f},{hinge_px[1]:.1f})")
                continue
            tip, _r, _s, _f, hinge, _l = near[0]
            drawn_positive = (tip[1] < hinge[1]) if horiz else (tip[0] > hinge[0])   # +y is UP the sheet
            if drawn_positive != positive:
                bad.append(f"{label}: the record swings {'positive' if positive else 'negative'} and the "
                           f"leaf is drawn {'positive' if drawn_positive else 'negative'}")
        assert not bad, f"{len(bad)} of {len(expected)} leaves swing against the record: " + "; ".join(bad[:6])
