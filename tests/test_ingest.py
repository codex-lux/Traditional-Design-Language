"""WP-5.5. The drafter-DXF extractor, and the discipline it inherits: extract
candidates, name every gap, never guess a record into existence.

Pinned here:
  * a drafter's file (arbitrary layers, mm units, plain closed polylines with
    text labels) yields candidates at the right sizes in feet, with name hints
    matched by containment and the human's remaining work listed by name;
  * a silent header goes to the room-scale heuristic and says the units are an
    inference; a genuinely ambiguous file is a refusal to pick, not a guess;
  * a non-rectangular polyline is taken as its bounding box and says so;
  * a TDL-emitted sheet short-circuits to WP-5.1's reader and returns the
    complete, cross-checked record;
  * the new `provenance` object (plan schema 0.2.0 — the structured provenance
    WP-2.1 asked for) validates, and a laundered method does not.
"""
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
if BUILD not in sys.path:
    sys.path.insert(0, BUILD)

import modcache as mc

ING = mc.load("ingest_dxf", os.path.join(BUILD, "ingest_dxf.py"))


def _drafter_doc(ezdxf, insunits):
    doc = ezdxf.new("R2018")
    doc.header["$INSUNITS"] = insunits
    msp = doc.modelspace()

    def room(x, y, w, h, name):
        msp.add_lwpolyline([(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
                           close=True, dxfattribs={"layer": "A-WALL"})
        t = msp.add_text(name, dxfattribs={"height": 200})
        t.set_placement((x + w / 2, y + h / 2))

    room(0, 0, 4500, 4000, "KITCHEN")        # 14.8 x 13.1 ft in mm
    room(4500, 0, 5500, 4000, "DINING")
    room(0, 4000, 10000, 5000, "LIVING")
    msp.add_line((0, 0), (10000, 0), dxfattribs={"layer": "A-WALL"})
    t = msp.add_text("SHEET A-1", dxfattribs={"height": 300})
    t.set_placement((14000, -2000))          # outside every room
    return doc


@pytest.fixture()
def drafter_mm(tmp_path):
    ezdxf = pytest.importorskip("ezdxf")
    p = str(tmp_path / "drafter.dxf")
    _drafter_doc(ezdxf, 4).saveas(p)
    return p


def test_extracts_candidates_with_named_gaps(drafter_mm):
    res = ING.extract(drafter_mm)
    assert res["complete"] is False
    rooms = res["candidates"]["rooms"]
    assert len(rooms) == 3
    hints = {r.get("name_hint") for r in rooms}
    assert hints == {"KITCHEN", "DINING", "LIVING"}
    kitchen = next(r for r in rooms if r.get("name_hint") == "KITCHEN")
    assert abs(kitchen["w"] - 4500 / 304.8) < 0.05        # mm -> ft
    assert res["units"]["units"] == "mm" and "header" in res["units"]["basis"]
    assert "SHEET A-1" in res["candidates"]["texts_unmatched"]
    gap_text = " ".join(res["gaps"])
    for named in ("room types", "style", "windows and doors", "wall topology"):
        assert named in gap_text, f"gap not named: {named}"


def test_silent_header_is_an_inference_said_so(tmp_path):
    ezdxf = pytest.importorskip("ezdxf")
    p = str(tmp_path / "unitless.dxf")
    _drafter_doc(ezdxf, 0).saveas(p)
    res = ING.extract(p)
    assert res["units"]["units"] == "mm"
    assert "inferred" in res["units"]["basis"]
    assert "inference" in res["units"]["note"]


def test_ambiguous_units_refuse_to_pick(tmp_path):
    ezdxf = pytest.importorskip("ezdxf")
    doc = ezdxf.new("R2018")
    doc.header["$INSUNITS"] = 0
    msp = doc.modelspace()
    # a 10 x 8 unit room is plausible as FEET (10 x 8 ft) and as METRES
    # (32.8 x 26.2 ft) alike — both score 1.0, no clear winner, so the
    # extractor must refuse to pick rather than prefer either
    msp.add_lwpolyline([(0, 0), (10, 0), (10, 8), (0, 8)], close=True)
    p = str(tmp_path / "ambiguous.dxf")
    doc.saveas(p)
    res = ING.extract(p)
    assert res.get("unimported") and "ambiguous" in res["error"]
    assert "scores" in res["units"]
    # …and stating the units resolves it without changing the data
    res2 = ING.extract(p, units="ft")
    assert res2["complete"] is False
    assert res2["units"]["basis"] == "stated by the caller"
    assert res2["candidates"]["rooms"][0]["w"] == 10


def test_non_rectangular_is_bounding_box_and_says_so(tmp_path):
    ezdxf = pytest.importorskip("ezdxf")
    doc = ezdxf.new("R2018")
    doc.header["$INSUNITS"] = 2   # feet
    msp = doc.modelspace()
    # an L-shaped room: half the bbox area
    msp.add_lwpolyline([(0, 0), (20, 0), (20, 8), (10, 8), (10, 16), (0, 16)], close=True)
    p = str(tmp_path / "ell.dxf")
    doc.saveas(p)
    res = ING.extract(p)
    r = res["candidates"]["rooms"][0]
    assert r["rectangular"] is False
    assert "bounding box" in r["note"]


def test_tdl_sheet_short_circuits_to_the_complete_record(tmp_path):
    """RE-CUT 16 Sep 2026. This exported `plans/tidewater-georgian-careful.json` and asserted
    `"error" not in out`. WP-13.4 taught the exporter to REFUSE a placement whose type facts do
    not hold, and that record is refused, so the guard died on a refusal rather than on anything
    about the short circuit -- and the property it exists for, that a DXF this system wrote
    carries the whole record and the importer takes it whole, went unguarded.

    The subject is the SHORT CIRCUIT, not the plan, so the fixture takes the first shipped
    record that actually exports. The premise is asserted: if none does, this is COULD NOT
    EVALUATE and says so, rather than passing on a file nobody wrote."""
    pytest.importorskip("ezdxf")
    import glob as _glob
    EX = mc.load("export_dxf", os.path.join(BUILD, "export_dxf.py"))
    chosen = None
    for pf in (sorted(_glob.glob(os.path.join(ROOT, "plans", "*.json")))
               + sorted(_glob.glob(os.path.join(ROOT, "plans", "reference", "*.json")))):
        rec = json.load(open(pf))
        if "levels" not in rec:
            continue
        dst = str(tmp_path / (rec["id"] + ".dxf"))
        out = EX.export_plan_dxf(json.loads(json.dumps(rec)), dst)
        if "error" not in out:
            chosen = (rec["id"], dst)
            break
    if chosen is None:
        pytest.skip("COULD NOT EVALUATE: every shipped record is refused, so no DXF this "
                    "system wrote exists to short-circuit on")
    rid, path = chosen
    res = ING.extract(path)
    assert res["complete"] is True and res["source"] == "tdl-dxf"
    assert res["record"]["id"] == rid


def test_lines_only_drawing_is_an_honest_refusal(tmp_path):
    ezdxf = pytest.importorskip("ezdxf")
    doc = ezdxf.new("R2018")
    msp = doc.modelspace()
    for seg in [((0, 0), (30, 0)), ((30, 0), (30, 20)), ((30, 20), (0, 20)), ((0, 20), (0, 0))]:
        msp.add_line(*seg)
    p = str(tmp_path / "lines.dxf")
    doc.saveas(p)
    res = ING.extract(p)
    assert res.get("unimported") and "closed polylines" in res["error"]


def test_refusal_without_ezdxf(monkeypatch, tmp_path):
    import builtins
    real = builtins.__import__

    def block(name, *a, **k):
        if name == "ezdxf" or name.startswith("ezdxf."):
            raise ImportError("blocked for the test")
        return real(name, *a, **k)

    monkeypatch.setattr(builtins, "__import__", block)
    res = ING.extract(str(tmp_path / "whatever.dxf"))
    assert res.get("unimported") is True and "not installed" in res["error"]


# ---------------------------------------------------------------- provenance

def test_provenance_validates_and_gates_method():
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.load(open(os.path.join(ROOT, "schema", "plan.schema.json")))
    # 0.2.0 (WP-5.5) added `provenance`; 0.3.0 (WP-6.2) admits the PLACED plan — geometry,
    # positioned openings, the stair — as record data. Moved with the bump rather than
    # loosened: this pin exists so a schema change cannot pass unnoticed, and pinning the
    # CURRENT version is what makes the next one show up here too.
    # 0.4.0 (WP-9.1/9.2): `unplaced` carries its figures as `needs`/`have` beside the prose, and
    # the record carries the loop's own `revision_report`.
    # 0.5.0 (OQ 40, 3 Sep 2026): a house may be composed of more than one massing element. A room
    # carries an optional `block`, and `footprint` an optional `blocks` -- both additive, so the
    # footprint scalars still describe the main block and every existing reader is untouched. This
    # pin did its job and caught the bump, which is the whole reason it names the current version.
    # 0.5.1 (WP-11.2, 4 Sep 2026): `footprint.wall` -- the assembly the house is built of, from its
    # own `declared.construction_type`, written by openings.place so BOTH renderers read one number
    # instead of the two literals derive.js carried. Additive, and stripped with the rest of the
    # footprint by `strip_placement`, so the DXF round trip returns the authored record unchanged.
    # It caught the bump again, which is exactly what naming the current version is for.
    # 0.6.0 (WP-11.3, 4 Sep 2026): `room.furniture_layout` -- where a dry room's furniture was
    # arranged, with the MARKS to draw it, so both renderers draw one answer and neither derives.
    # Additive and stripped by `strip_placement` with the fixtures. It caught the bump a fourth
    # time, and this time it caught something else with it: the schema edit that was to admit
    # `marks` reported success and changed nothing, so the solved record failed its own schema
    # and the workbench sat on "placing…" with a 200 and no placement.
    # 0.7.0 (WP-11.4, 4 Sep 2026): `threshold` and `hearths` -- the stoop at the entrance door
    # and the gable-end stacks in plan, both written by openings.place and both stripped by
    # `strip_placement`. And ONE FIX RATHER THAN AN ADDITION, which is why the bump is a minor
    # and not a patch: `geometry.void` now admits `heated`, which build/geometry.py has written
    # since OQ 55 and this schema forbade -- two of the fourteen reference plans had been
    # INVALID against the contract they were placed from for three phases, unnoticed because
    # nothing validates a placed plan except the API's own gate. It caught the bump a fifth time.
    # 0.8.0 (WP-11.6, 5 Sep 2026): `room.wet_stack_with`, and NOT an addition so much as a
    # SPLIT -- `stacks_over`'s own description had read "room id on the level below, for
    # plumbing and structure" since it was written, two duties in one field, and one shipped
    # record used it for a room on its OWN level. Three readers dropped that claim with a bare
    # `continue` and no note. `stacks_over` is structural and cross-level now; `wet_stack_with`
    # is the servicing half and takes any level including the claimant's own. Additive to the
    # schema and so a minor. IT CAUGHT THE BUMP A SIXTH TIME, and this time it caught it AFTER
    # the package had shipped -- the bump went in, every checker was run, and this assertion
    # was the only thing in the corpus that noticed, in the full suite, forty-five minutes in.
    # 0.9.0 (WP-11.10, 7 Sep 2026): `appendages` -- the terrace at grade. Additive, written by
    # openings.place and stripped by `strip_placement` with the threshold and the hearths. What is
    # worth carrying is what the field does NOT do: an at-grade appendage takes no rectangle in the
    # footprint and its ROOM keeps `geometry` absent, which is what leaves `structure.wall_lines`,
    # `plan_check`'s `rooms_unplaced` and `geometry`'s block sizing blind to it BY CONSTRUCTION
    # rather than by six more readers being taught. IT CAUGHT THE BUMP A SEVENTH TIME, again in
    # the full suite and again after every checker had already been run green.
    # 0.10.0 (the merge of the two Phase 11s, 8 Sep 2026): a version bump and not a field.
    # Both branches edited this schema -- one to 0.9.0 (`wet_stack_with`, `appendages`), the
    # other to 0.7.0 (`block`/`hyphen`, `footprint.wall`, `parti`) -- and the merged schema
    # carries every one of those fields, so it is neither. THIS TRIPWIRE HAS NOW CAUGHT A
    # SCHEMA CHANGE EIGHT TIMES and this is the first where the change was a merge.
    # 0.11.0 (WP-13.6, 16 Sep 2026): `furniture_layout[].corner`, AND THIS ONE IS THE OTHER
    # WAY ROUND -- the tripwire did not catch a bump, it caught a field admitted by NOBODY.
    # WP-13.6's first commit taught build/furniture.py to seat a corner item in a corner and
    # write `corner: true`; this object is `additionalProperties: false`; so thirteen of the
    # sixteen placed plans stopped validating against the contract they were placed from and
    # the tree went red in three tests that nothing else in the corpus duplicates. Every
    # checker in check_all.py was green over it, because a checker reads the AUTHORED record
    # and only three tests ever validate a PLACED one. That is the 0.7.0 finding exactly --
    # `geometry.void.heated`, two reference plans invalid for three phases -- met again by a
    # package that had this very entry to read. A pin on the version cannot see a field added
    # without one; what saw it was validating the output.
    # 0.12.0 (WP-13.6, the same day): `furniture_layout[].piece`, `of`, `by` and `back` -- the
    # four the grammar package itself writes. They were admitted BEFORE the commit, because the
    # entry above cost a day: the package's own gate now solves all sixteen plans on the
    # deterministic engine and validates each PLACED record against this schema, 16 of 16, and a
    # field the placer writes and this file does not name fails that gate rather than a reader.
    # 0.13.0 (WP-16.6, 1 Oct 2026): `unplaced.rule`, `parts` and `axes`, the two RULED reasons the
    # placer refuses a window for now (R5's pier floor, R6's axis below) and the openings below a
    # refused upper window was to stand on. Admitted before the commit, on the gate above: the
    # sixteen plans placed on the deterministic engine validate against this file, 16 of 16.
    # 0.14.0 (26 to 27 Nov 2026): `flank_laying`, a STATEMENT of the record and not a placement
    # output -- where a house's one flanking range stands along the main block's depth (ruled).
    # The composer writes it on a house with a dependency; no shipped record carries it, so the
    # sixteen placed records validate exactly as they did.
    # 0.15.0 (WP-19.1, 30 Nov 2026): `outward` and `open_side` on a door and `kind: porch` on
    # an appendage. Placement output, all three: an entry porch is appended outside the block.
    assert schema["version"] == "0.15.0"
    plan = json.load(open(os.path.join(ROOT, "plans", "tidewater-georgian-careful.json")))
    plan["provenance"] = {
        "source": "HABS VA-1234 sheet 2", "method": "traced",
        "transcription_confidence": "medium",
        "field_confidence": {"levels.0.rooms.kitchen.windows": "low"},
        "style_reasoning": "five-bay symmetry, river-front pediment",
        "traced_by": "test",
    }
    jsonschema.validate(plan, schema)
    plan["provenance"]["method"] = "guessed"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(plan, schema)
