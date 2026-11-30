"""Both routes name the placement they judged, in one spelling (30 Nov 2026).

The bench's critique panel assumed the critique judged the placement the sheet draws. It need not:
the bench posts the declared record and the critique places it again. `core.rooms_digest` is the
one fingerprint of where the rooms are; the evaluate route publishes it through
`placement_summary`, the critique route beside its counts, and workbench/app/src/critiqueOf.js
compares them. These hold the server half."""
import copy
import json
import os

from conftest import ROOT, load_plan


def _placed(core, engine="heuristic"):
    geo = core._mod("geometry", os.path.join(ROOT, "build", "geometry.py"))
    return geo.solve(copy.deepcopy(load_plan("tidewater-georgian-careful")), None, 60, engine=engine)


def test_the_digest_reads_where_the_rooms_are_and_nothing_else(core_module):
    placed = _placed(core_module)
    d = core_module.rooms_digest(placed)
    assert d and len(d) == 16
    same = json.loads(json.dumps(placed))
    same["geometry_report"]["solver"] = {"engine": "anything"}       # not where a room is
    assert core_module.rooms_digest(same) == d
    moved = json.loads(json.dumps(placed))
    r = next(r for r in moved["levels"][0]["rooms"] if r.get("geometry"))
    r["geometry"]["x_ft"] = float(r["geometry"]["x_ft"]) + 1.0
    assert core_module.rooms_digest(moved) != d


def test_an_unplaced_record_has_no_placement_to_name(core_module):
    assert core_module.rooms_digest(load_plan("tidewater-georgian-careful")) is None
    assert core_module.rooms_digest(None) is None


def test_evaluate_publishes_it_with_the_placement(core_module):
    placed = _placed(core_module)
    assert core_module.placement_summary(placed)["rooms_digest"] == core_module.rooms_digest(placed)


def test_a_critique_of_the_sheets_own_placement_names_the_same_one(core_module):
    """Handed the placed record and trusted to reuse it, the critique judges that house and says
    so in the evaluate route's spelling -- which is what lets the panel answer SAME."""
    placed = _placed(core_module)
    res = core_module.critique_plan(json.loads(json.dumps(placed)), engine="heuristic",
                                    candidates=60, trusted_placement=True)
    assert "error" not in res, res
    assert res["rooms_digest"] == core_module.rooms_digest(placed)
    assert res["check_summary"]["counts"], "the panel's own count reads these"


def test_a_critique_that_places_nothing_names_nothing(core_module):
    res = core_module.critique_plan(load_plan("tidewater-georgian-careful"), engine="heuristic",
                                    candidates=60, place=False)
    assert "error" not in res, res
    assert res["rooms_digest"] is None
