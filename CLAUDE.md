# Traditional Design Language — working notes for Claude Code

A system that encodes traditional architecture as a language: elements are the alphabet,

proportioning systems are the grammar, a style is a set of bindings and constraints on a
universal slot set, and a named-error corpus catches the things that read as wrong to
someone fluent. The aim is a compiler — brief in, buildable and coherent house out.

## Read these before doing anything

1. **`STATE-OF-THE-PROJECT.md`** — what exists, what is half-built, what is unstarted.
   Revised 24 Aug 2026 against verified counts. Part III is the honest list of gaps.
   Predates WP-5.2 — where it calls the workbench unbuilt, this file is the current word.
2. **`PLAN-OF-ACTION.md`** — the progress board at the top, then §1 "Operating rules for
   every agent" (non-negotiable), then the work package you are doing. Every WP carries a
   **Status** line. Original package text is left as written even where the work is done,
   so what was asked for stays legible beside what was delivered.
3. The `docs/*.md` file for the layer you are touching. `docs/model.md` and
   `docs/inheritance.md` are the two that explain the data model itself.

## The rules that matter most

- **The eleven decisions not to undo** are listed in `PLAN-OF-ACTION.md` §1. They are
  settled. Do not reopen or "improve around" them.
- **Unjudged is not passed.** Every checker must distinguish evaluated-and-failed,
  evaluated-and-passed, and could-not-evaluate, and never collapse the third into the second.
- **Sources or `kind: editorial`.** Never invent a source, date, or measurement. An
  unsupported call is marked `editorial` / `judgment: true` and says so in its own note.
  Laundering a guess as `measured` is the worst thing you can do to this corpus.
- **Ids are stable and never reused.** Wrong id → add the right one, mark the old
  `deprecated_in_favour_of`.
- **Prose stays beside the test.** Making a rule executable adds a `test`; it does not
  replace the human-readable `statement`.
- **Findings matter as much as code.** Finish a work package with a report in
  `docs/reports/<wp-id>-<slug>.md`: what was built, what was found, what was deliberately
  not done, and any new open question as a NEW FILE in `docs/open-questions/<nnn>-<slug>.md`
  (`docs/open-questions.md` is GENERATED — run `build/gen_open_questions.py`; and take the
  next id from the BASE BRANCH, never from the working tree, which collided four times).

## Verifying

```
python3 -m pip install -r requirements.txt   # ortools, jsonschema, pytest
python3 build/check_all.py     # every checker, then tests/ AND workbench/server/tests. Must be green.
                               # (the two CAD-export selftests report N/EV -- COULD NOT
                               #  EVALUATE -- without the optional ezdxf/ifcopenshell, and the
                               #  workbench suite the same without fastapi/httpx; that is a
                               #  named unjudged state, never a pass. AND WITH THE LIBRARIES
                               #  INSTALLED THE TWO SELFTESTS ARE N/EV TOO: WP-13.4's
                               #  refuse-to-draw refuses both shipped plans, so neither has a
                               #  drawable plan to round-trip -- measured 27 Sep 2026)
```

The data and every checker run on the standard library alone, deliberately — `requirements.txt`
covers only the tooling above the data. `check_all.py` runs the suite as `sys.executable -m
pytest` rather than the bare `pytest`: WP-2.3 found those were different interpreters here, and
sixteen tests were skipping while the run reported success.

**IT SHARDS SINCE WP-11.12, AND CI RUNS SIX OF THEM** — `python3 build/check_all.py --shard 2/6`
is one sixth of the same work, `--list-units --shard 1/6` prints the assignment and what each
unit is thought to cost, and a bare `check_all.py` is `--shard 1/1` and is byte-for-byte the run
it always was (a shard holding every test file runs `pytest tests/` verbatim rather than a file
list). **The split is by JOB and that is the point, not an implementation detail**: six test
files mutate repository data in place and restore it in a `finally`, so a thread- or
xdist-parallel suite in one checkout would let one worker read `assets/manifest.json` while
another has it truncated. Each shard is its own runner with its own checkout, and inside a shard
the tests run serially in one pytest process exactly as before. `build/check_costs.json` is a
HINT and not a claim — a stale second costs balance and can cost nothing else, because
`assign()` is total over `units()` whatever the table says.

Individual pieces: `build/validate.py`, `build/check_kits.py`, `build/check_constraints.py`,
`build/check_pack_bindings.py --strict`, `build/check_rooms.py`, `build/check_partis.py`,
`build/check_faults.py`, `build/check_addresses.py` compares what two co-binding packs MEAN at one address, using each rule's
`quantity` (OQ 48, closed at 0 collisions -- run it after adding any rule). `build/check_inheritance.py`
reports what the cascade delivers that nobody bound (OQ 51; `--roles`, `--slots <node>`, and
`--unendorsed` for the ruled work list in leverage order).
`build/check_counts.py` (fails the build when a number in this
file, in `STATE-OF-THE-PROJECT.md`, in `README.md` or in `docs/` disagrees with the data -- run it
with `--fix` to rewrite them), `build/proportion_engine.py selftest`. **When authoring or binding a pack, run
`build/pack_addresses.py <pack-id>`**: it lists every `(slot, dimension)` address the pack shares
with packs it co-binds with and prints both notes side by side. Several rules at one address is
usually right -- a menu within one pack, or two packs meaning the same quantity, which is what
precedence is for. Two packs meaning DIFFERENT quantities is a silent corruption and the fix is a
named dimension. Eight were found this way in WP-4.6; that is OQ 48. Useful while authoring:
`python3 build/resolve_kit.py <style-id> --verbose` shows a kit's full provenance chain, and
`python3 build/geometry.py <plan> --engine cp` places a plan by constraint rather than by search
(`build/geometry_cp.py`; `engine="auto"` is already the default everywhere).

## Where the work stands (30 Nov 2026)

**WP-19.1 PUT THE ENTRY PORCH OUTSIDE THE BLOCK, AND ON THE SEARCH THE PASSAGE BEHIND IT RUNS FROM
THE FRONT WALL TO THE REAR (30 Nov 2026).** Read
`docs/reports/wp-19.1-the-porch-outside-the-block.md` before touching
`stacking.is_appended_porch`, `appendages.appendage_pass`, `geometry.entrance_anchors`,
`geometry._through_strip`, `threshold.kit_porch` or a door's `outward`.
- **The record decides, not the kit.** `rooms/entry-porch.json` says the porch is *"the roofed
  platform in front of the door ... even though it has no walls"*. Its `void` block now says so in
  fields (`within_footprint: false`, `roofed`, `open_sided`). A porch cut into a block is a
  `loggia` or a `piazza`, and those keep their rectangle.
- **What moved in the code:**
  - the placer never sees the porch;
  - `build/appendages.py` places it outside, on the face of the room it doors into
    (`kind: porch` on `plan.appendages`);
  - the room behind it is anchored on the front. A room declaring both the front and the rear is
    laid first, as a strip across its element (`_through_strip`), and hosts a hyphen anchor in
    its slab. The rooms that anchor doors into are held on its side, and the slab is then
    filled only to what it can still hold. Where the diagram wants a centre bay the strip is
    centred on every candidate;
  - the prover pins that room to the porch's face with one hard literal;
  - the door between them carries `outward: true` and `to` still names the porch. A reader of an
    outside door tests `outward` beside `to == "exterior"`;
  - the porch's own door `to: exterior` carries `open_side` and is seated nowhere;
  - a second outside door is not seated beside the porch door. Plan schema 0.15.0.
- **A stoop-only kit sizes the platform.** Six styles make `stoop-only` their one canonical porch
  type, `tidewater-georgian` among them. There the porch room is drawn at the kit's stoop depth
  and platform width (10.2 x 4.0 ft on the shipped record) and is not measured as a porch.
- **Measured on the search engine against a worktree of `32de6a2`:**
  - 11 of 16 placements moved, and they are exactly the 11 plans with an entry-porch room;
  - 14 porches are placed outside and 2 are refused by name;
  - fatal 145 to 133, serious 698 to 665, minor 1064 to 1070;
  - the shipped Tidewater passage is 12 x 36 ft from the front wall to the rear, where it was
    38 x 12 ft along the house. Both its outside doors stand on its centre line. Its dining
    room is 16.5 x 24 ft on the west and north walls it declares. The critic reads fatal 4
    against the parent's 6, and serious 50 against 59.
- **Three plans read worse, and the report says why.** `bad-05` goes from 8 fatal to 23: its
  rooms were could-not-evaluate while the walk had no way in, and the porch is the way in now.
- **The cost on the shipped Tidewater record:** the butler's pantry shares 2.0 ft with the hyphen
  where its door needs 3.5. A pantry centred on the hyphen's band needs a room on each side and
  one behind it, and the slab beside a centred passage holds three rooms.
- **Built, measured and taken back:** the porch's area out of the brief's target. Every composed
  room grew about 3% and the prover then found no box for the composed double pile's service
  wing. The composer sizes as the parent does, and the porch's area still counts.
- **On the prover the passage starts at the front door and stops short of the rear** (10 x 24 ft
  in a 37 ft pile on a compose of the stock brief). That is WP-19.2's.
- **Raised:** `oq/four-styles-inherit-a-recessed-loggia-as-their-porch` (the Georgian Revival kit
  says its porch is carved out of the block, by `shingle-style`'s rule) and
  `oq/a-porch-on-a-flank-is-roofed-ground-the-lot-cap-does-not-count`.
- **Not done:** the porch's roof and columns, a wrapped porch's return, a porch's furniture, and
  the prover's passage reaching the rear.
- **36 mutations of the new guards, all red in the end.** Five were blind on the first run. Four
  got a driven test and the fifth was a dead line, removed.
- **The first whole build had 144 tests red, every one a pin or a premise the re-placement
  moved.** Each was confirmed green on the parent before it was re-cut. A digest was re-pinned
  only after a per-plan pass showed the moved plans were the 11 with a porch.
- **Asked and answered the same day: fix four, pin one.** The change re-placed the gate's four
  sheets, and five gate rows that had passed went red: the outward-opening row on all four, and
  the elevation row on the composer's candidate on the search. Lucas chose *"Fix four, pin one
  (Recommended)"*. So the opening seater now keeps an outward door or window off any run of wall
  another room stands against (`openings.adjoining_spans`), which WP-19.4 had planned. The frozen
  prover house's kitchen door is refused by name, citing the mudroom. The one elevation row was
  pinned on that answer and unpinned again when it passed.
- **Asked and answered again when the package was built: pin all four.** Four existing tests were
  red as its direct costs: the pantry's door through the hyphen, the prover's passage stopping
  short of the rear on some runs, furniture that does not fit its drawn room (72 to 85 on the long
  axis in walled rooms), and the route gate row on the composer's candidate on the search. Each
  pin names the package that removes it.
- **Asked and answered a third time: pin it.** Centring the through passage where the diagram
  wants a centre bay left `test_reinstate_outside_the_cores`' band test red on the prover, 5 runs
  of 5, where the parent passed 4 of 4. One scout step is undecided at its share, so more facts
  are released and the bands are not offered back. WP-19.2 must remove it. `known_red.json` names
  43 ids.
- **Its whole build, four shards in worktrees of `d9a6af1`: 4 failed, 4,304 passed, 49 skipped,
  27 pinned.** Two reds fail inside `ifcopenshell` on the parent too. One found a furniture key
  whose wrapped row ended on a bare numeral, on two shipped sheets as well; the renderer and the
  row's reader are fixed. One is the candidate's stacks row, whose 30 Nov pin this package had
  removed on an intermediate placement; the pin is restored. The build was not run whole again
  after those two fixes; the 806 tests that read a rendered plan sheet were.

**PHASE 19 -- THE HOUSE A FLUENT READER ACCEPTS -- IS OPEN: WP-19.0 AND WP-19.1 ARE BUILT (30 Nov
2026).**
Lucas read a composed Georgian Revival sheet and circled a stair with no landing and no upper
plate, a portico enclosed in the block beside a passage running along the long axis, a wall meeting
a doorway, and furniture set without circulation. Read `PLAN-OF-ACTION.md`'s Phase 19 section
before touching `openings.stair_pass`, `openings._place_interior`, `furniture.arrange_room`, a
porch's placement or a parti's schema.
- **Three rulings, asked as three questions and answered as one act, all as recommended:**
  - a parti gains an authored, editorial arrangement grid quoting its own exemplars;
  - the phase's gate rows are pinned in `tests/fixtures/known_red.json` when written, which amends
    "the list may only shrink" for those rows, once;
  - furniture is arranged as groups with clear routes, and fewer drawn pieces is accepted. This
    re-rules WP-13.6's refusal of clearance as a prohibition.
- **WP-19.0 is complete: six at-a-glance rows in `tests/test_sheet_coherence.py`.** On their
  first whole run 17 of 24 were red, and those 17 were pinned by id. Report:
  `docs/reports/wp-19.0-the-sheet-read-at-a-glance.md`.
  - Red on all four sheets: the stair, the enclosed porch and the loose furniture. The passage row
    is red on three, and the route row on both prover sheets.
  - The outward-opening row and the search engine's route rows pass, so each is driven by a
    hand-built record.
- **The wall in the doorway is an outward opening seated against an adjoining wing.** The
  wall-thickness hypothesis is refuted: 0 of 214 interior doors have a wall body in their clear zone.
  - A prover compose of the stock brief returned the native double pile first and not refused. Its
    kitchen's outside door opens onto the mudroom, whose wall ends inside the door's width.
  - 4 of its 28 outward openings face another room. A search-engine compose read 4 of 32.
  - That placement is frozen as `tests/fixtures/phase19/double-pile-prover.json` and one pinned row
    reads it. `known_red.json` names 44 ids.
- **`ortools` was not installed in the container the work began in**, so the first compose and the
  first run of the rows were the search engine's. Check `import ortools` before reading an `auto`
  result as the prover's.
- Lucas ruled that a fresh compose of the stock Georgian brief may stand for the house he read.

**CI'S KNOWN REDS ARE PINNED BY NAME, AND TWO STANDING RULINGS WERE REVERSED TO DO IT (30 Nov
2026).** Lucas asked why so many CI checks fail and then: *"proceed with what would make CI green
and ask me any questions directly as needed"*. Three questions were put to him as one act and
answered as another, all three as recommended. Read `tests/fixtures/known_red.json` and
`workbench/app/e2e/knownUnjudged.mjs` before adding a row to either.
- **The three rulings.**
  - **The coherence gate's failing rows are a known-red list.** This REVERSES the 15 Sep ruling
    ("no ratchet on the prover's figures"). `tests/fixtures/known_red.json` names 26 ids: 8 search
    rows (deterministic, red every run), 16 prover rows (red on some runs) and two prover-band
    rows (`test_solver`'s half bound, `test_axis`'s proved spine).
  - **Both non-composable partis are pinned** in `check_partis.KNOWN_RED`, keyed by parti, kind and
    fault: the side hall's `even-bay-front` and the cape's unjudged `chimney-omitted`.
  - **The walk's five could-not-evaluate checks are pinned by name.** This REVERSES the 16 Oct
    ruling ("leave it red") for those five only. A sixth unjudged check still exits 3.
- **A pin is never a pass.** `tests/conftest.py`'s hook reports a pinned failure as XFAIL with its
  reason, prints the pinned rows that failed, and names a pinned row that PASSED so its entry can be
  removed. A failure not on the list still fails the run. `check_partis.py` prints its pins under
  KNOWN RED and warns on a pin that no longer occurs. The walk prints the pinned five.
  `tests/test_known_red.py` drives the hook in a child pytest; three mutations of it, all red.
- **Three reds were not pins and were fixed:**
  - `tests/svg_census.py` had no registry row for the shell's own mark (`Chrome.jsx`), red on `main`
    since `5f5a2a7`. Registered out of scope.
  - `test_compose_budget.py` banned the literal `time_limit_s=_GEO.BUDGET_COMPOSE_S`, which the
    ruled 19 Nov repair uses. Re-cut onto the property: the first placement is asked under its
    share, and only the repair is placed at the whole budget, handed what is left of the set.
  - The walk's four engine-caption checks read the API's own evaluate, a different solve from the
    one the page drew. They read the page's own response now (`pageEvaluate`).
- **Two walk checks were wrong about the sheet, and one was the sheet's defect.**
  - The bench drew the `∗` beside the fitted dimension whether or not it fitted, and on an 8 ft
    porch it stood past the wall. `sheet/divergenceMark.js` decides: beside where it fits, else
    the room's corner. Two mutations, both red.
  - *The sheet states the doors it could not draw* asserted the line unconditionally, so it failed
    every draw with no undrawable door. It is held to the served placement now: the line is there
    exactly when a level-0 door carries `unplaced`.
- **The walk, alone on the machine on the final build: 729 ok, 0 failed, 5 could-not-evaluate
  pinned by name, exit 0.** On that draw the placement left no level-0 door unplaced and no room
  label left its room; neither branch of the two corrected checks is proved on the page by one run.
  **The app suite is 944 of 944** with the critique fix below. The coherence gate alone with the hook: 36 passed, 33 skipped,
  15 xfailed, and one pinned prover row (`careful-cp` stacks) passed and was named.
- **CI's walk then found a defect on the page, older than this work.** The bench's critique panel
  set its class counts beside the sheet's findings on its own comment's word that the solve cache
  made them one placement. It need not: the bench posts the declared record and the critique places
  it again, an undecided CP answer is not cached, and an explicit solve runs corrective rounds the
  critique does not. CI read 81 against 79 on `86fd925`. Both routes now name the placement they
  judged (`core.rooms_digest`, through `placement_summary` and `critique_plan`), and
  `src/critiqueOf.js` says SAME, OTHER or UNKNOWN. The panel says when its counts are of another
  placement. The walk holds the critique to its own count on every run and to the sheet only on
  SAME. Two mutations, both red. NOT done: making the critique judge the sheet's own placement,
  which needs the bench to hold the placed record (`oq/the-chip-driven-revision-is-judged-on-a-placement-the-sheet-does-not-draw`
  is the same shape).
- **Two more reds were the work's own or the clock's, found by CI and fixed:**
  - `test_parti_check_judges_the_product_house.py` drove the side hall's own `even-bay-front`
    through `rep.errors`, which the pin moved to KNOWN RED. It is driven on an unpinned fault now,
    with a twin holding the pinned one counted and printed. No sweep for readers of `rep.errors`
    was made before the pin was pushed.
  - A forced-cp test in `test_geometry.py` discarded `solve()`'s return and read the record, so an
    undecided prover (`unsolved`, UNKNOWN) was a KeyError. The same solve is FEASIBLE in 40.9 s
    alone, against a 40 s budget. UNKNOWN is COULD NOT EVALUATE now; any other error fails.
- **CI WAS GREEN, EVERY CHECK, ON `28d3695` AND ON `72d3122`** -- all six corpus shards, the
  aggregate, the workbench job, the walk, `deploy gate`, `docker build` and `open-question ids`.
  The readiness review recorded it red on `main`'s last five completed runs (30 Oct to 26 Nov). A second walk alone, on `28d3695`'s
  build, was 729 ok, 0 failed, and exercised the critique panel's OTHER branch: the critique had
  judged another placement and said so.
- **NOT done:** the pinned defects themselves. Every pinned row is a real gap. The list may only
  shrink; a pinned row reported as passed should leave it.

**THE WALK'S NEWCOMER-WORD CHECK FAILED BECAUSE THE PALETTE TOOK THE KEYBOARD FROM A TIMER, AND THE
**THE WALK'S NEWCOMER-WORD CHECK FAILED BECAUSE THE PALETTE TOOK THE KEYBOARD FROM A TIMER, AND THE
RANKING WAS NEVER WRONG (28 Nov 2026).** Lucas asked why *a newcomer word finds the fault corpus*
fails on `main`. Read `workbench/app/src/palette.test.mjs` before touching the palette's focus or
the walk's palette block.
- **The cause.** `CommandPalette.jsx` focused its input from a `setTimeout(..., 0)` inside a passive
  effect, so the dialog was in the document a few milliseconds before it could be typed into. The
  walk types the moment the dialog is visible. On a failing run all eight keys of the word landed
  on `<body>`, the query stayed empty, and the first row was the front door.
- **The search code is not at fault.** It is unchanged since Phase 17 and ranks the fault corpus
  first for the word. `e2e/search-unit.mjs` holds that.
- **The history, by CI run.** The check passed on `main` on five runs through `ea25d12`. It failed
  on six of six since `5f5a2a7`, the merge of PR #48 (Phase 18).
- **Which change in PR #48 tipped it is NOT established.** A build of `ea25d12` and this tree show
  the same race in isolation: the input held focus at the instant the dialog appeared 0 times of
  12 on each, and took it 3 to 6 ms later. The `ea25d12` build lost the first key 4 times of 45.
  The race is older than Phase 18. WP-14.23 met it and changed one walk block to `fill`.
- **Before the fix a reader could lose keys too.** Keys typed in the gap went to the page behind,
  where `keys.js` reads `/`, `?`, `[` and `]` as shortcuts.
- **The fix.** The input is focused in a layout effect, in the commit that shows the dialog. The
  query's reset moved into the same effect, so it cannot wipe what was just typed. Measured: the
  input held focus at entry 24 times of 24, and the first key was lost 0 times of 30.
- **The guards.** The walk reads `document.activeElement` from a mutation observer when the dialog
  enters the document, which is not a race. `palette.test.mjs` holds the shape where the walk does
  not run, and was red on the unfixed file. The newcomer-word check itself is unchanged.
- **The walk, alone on the machine on the final build: 726 passed and 3 failed.** All three are on
  the plan sheet and on this file's record: the porch's divergence mark, twice, and *the sheet
  states the doors it could not draw*. The walk exits on a failure before it tallies what it could
  not evaluate, so that count was not read.
- **The app suite is 930 of 930** (926 before). The server suite and `tests/` are untouched and
  were not run.


**THE REVIEW'S OPEN LIST WAS TAKEN UP THE SAME DAY, AND SEVEN OF ITS TEN ITEMS ARE CODE NOW (27 Nov
2026).** Lucas asked that the list be led, not handed back: *"i want you to actually take the lead
on executing that workplan"*. Read the review's §IX and `docs/deployment.md`'s section on it before
touching `workbench/server/accesslog.py`, `bind.py`, `rail.cached_prefix`,
`jobs.bridge_sync_stream`, `app/src/theme/faces.css` or the workflow's `walk`, `image` and
`deploy-gate` jobs. The verdict is unchanged: GO-WITH-CONDITIONS.
- **"That workplan" is read as the review's open list.** No document in the tree is called one.
  This is the session's reading, recorded as one.
- **What was built, one commit a finding, tests first:**
  - **The shell's two faces are bundled** (DR-10). `index.html` asks no outside host for anything
    and `SecurityHeaders.CSP` names none. A new outside host is added to that policy on purpose.
  - **CI starts the image, twice** (DR-11): `workbench/scripts/image_boot.sh`. With no password it
    must refuse to start. `workbench/scripts/boot_check.py <url>` is the same reader for any host.
  - **`POST /api/dev/reload` is a 404 on a public bind** (DR-13). `workbench/server/bind.py` is the
    one loopback list; the start-up refusal reads it too.
  - **The assistant's prefix carries a cache marker** (DR-09), and `tdl.rail` logs one usage line
    a turn. The prefix must stay the same bytes on every request: no date, id or unordered set.
  - **A reader who leaves stops the turn** (DR-16). A request already on the wire still completes.
  - **One line a request and `X-Request-ID` on every response** (DR-07). `accesslog.configure()`
    is what makes any `tdl.*` INFO line reach a log; `__main__` calls it.
  - **A `deploy gate` check, and the walk is its own job** (DR-03).
- **The deploy gate was this session's decision and was not put to Lucas as a question.** The walk
  still runs on every push, is still red, and nothing tolerates a failure. The 16 Oct
  ruling (no allowlist) stands. It is one commit to reverse.
- **What the work found:**
  - **Railway's "Wait for CI" reads a workflow run's conclusion, not a job's**, and skips the deploy
    if any workflow fails (its own documentation, read 27 Nov 2026). So while the research jobs are
    red by ruling, it deploys nothing, and `docs/deployment.md`'s old step 6 was wrong.
  - **The image had never been started anywhere.** Its first start was this branch's CI run. It
    refused with no password, came up gated at the commit, and runs as `workbench`.
  - **The usage line DR-09 added would have been written and never seen.** uvicorn's `log_level`
    sets uvicorn's loggers only, and the root logger drops INFO.
  - Two of DR-16's red tests left a thread blocked for good. That was the defect.
  - **The walk's red is not only the six unjudged checks, and this entry's first draft said it
    was.** On `main`'s `cc887ea` it failed four checks and exited 1. The job's first run here
    failed more: the bench's re-solve came back refused, which the walk's own note records from
    another runner on 19 Nov, and every sheet check after it read nothing. The next run, of the
    same code, failed the four engine-caption checks instead. Run here it failed six, all on
    this file's record for the plan sheet or on `main`'s four. One check is red in all four
    runs: *a newcomer word finds the fault corpus*.
    **Attribute the walk by its FAILED list against a run of the base, never by its exit code.**
- **Verified by running it:**
  - the faces and the tightened policy, in a browser, six routes: no outside request, no violation;
  - the abandoned turn through the real app under uvicorn with a stand-in model: 9 requests read
    to the end, 2 after a closed socket;
  - the cache request through the real SDK (1.17.0) and a mock transport. No request left the
    machine.
- **NOT verified:** that the API serves a cache read. That takes a billed turn. After the first
  one, `cache_read` above zero in the usage line is the cache working.
- **Still the owner's:** a spend limit on the key, how Railway decides to deploy, an error tracker,
  the login throttle on the deployed host (DR-08), and a privacy note, terms and a licence.
- **The server suite, Python 3.11 with the locked versions: 608 passed, 6 skipped** (560 and 6
  before). **The app suite is 926 of 926.** The whole corpus suite was not run here.
- **In CI on `ba8fae1`: `deploy gate`, the workbench job and `docker build` are green.** That is
  the workbench job's first green since the walk became red inside it. Corpus shards 3, 4 and 6
  are red, the same three as on `main`'s `cc887ea`.
  - *(Corrected the same evening.)* This line ended "this branch changes no file they test". That
    was attribution by shard, and it was false: tests in those shards read `CLAUDE.md`, `ci.yml`
    and paths under `workbench/`, all of which this branch changes.
  - **Read by test id, on `a76fdaf` against `main`'s `cc887ea`: 19 ids fail here and 18 there, and
    the 18 are the same ids.** The failing checkers are the same too: `check_partis.py`, and the
    DXF selftest could-not-evaluate. Four `careful-cp` gate rows fail on both with different figures.
  - The 19th is `test_axis.py`'s proved-spine test (`test_the_shipped_passage_is_on_centre_after_wp_11_2`).
    It asks the prover for the Tidewater placement and failed reading `on-centre`. Run alone here
    on this tree, twice back to back, it failed once and passed once. This branch changes nothing
    under `build/`, `tests/` or `plans/`. It is a prover-band row.
  - Its own message says `on-centre` is the house getting better, and to close
    `oq/the-prover-draws-a-centre-passage-that-does-not-go-through`. That is not taken here.

**A DEPLOYMENT-READINESS REVIEW WAS RUN ON `5f5a2a7` AND ITS VERDICT IS GO-WITH-CONDITIONS (27 Nov
2026).** Read `docs/deployment-readiness/2026-11-27-review.md` before deploying, or before
touching `workbench/server/__main__.py`, `app.SecurityHeaders`, the lock files or the Dockerfile's
install line. The verdict is for the private, password-gated, one-replica deployment
`docs/deployment.md` describes. It is NO-GO as an open public launch.
- **What was fixed, one commit a finding, each with a test that was red first:**
  - **A public bind with no password does not start** (`__main__.open_bind_refusal`).
    `WORKBENCH_ALLOW_OPEN=1` serves it open on purpose. A deployment running with no password
    today fails its next deploy with a message naming the variables.
  - **The image installs `workbench/requirements.lock`**, pinned with hashes for Python 3.11, and
    CI's workbench job installs `requirements-dev.lock`. `make lock` regenerates both.
    `requirements.txt` still states the floors.
  - **Every response carries security headers and pages carry a content security policy.** A new
    outside host the app loads from must be added to `SecurityHeaders.CSP`.
  - `/api/health` signed out no longer serves `allowed_origins`.
  - `tdl.jobs` and `tdl.rail` log a failed job and a failed assistant turn with a traceback.
  - A non-finite number is a 422. `.dockerignore` excludes `.env`.
- **What is the owner's, and why** (the review's §III):
  - **CI failed on `main` on each of the last five completed runs** (30 Oct to 26 Nov), by
    standing rulings, so a deploy gate on "CI green" cannot tell a regression from the known reds.
  - A spend limit on the Anthropic key. The server's caps slow spend and do not bound it.
  - The shell loads its faces from Google. The image is built in CI and never started.
    *(Both true when written and neither is now: see the entry above.)*
- **What was not checked:** the production host, the image build (no Docker daemon here), a live
  assistant turn, and the whole corpus suite.
- **The content policy was verified in a browser, not by reading**: 25 routes at two widths, the
  front door's plate, a plan sheet and the three.js model, with no violation. The two Google font
  hosts it allows could not be reached here and are unverified.

**PHASE 18'S OTHER TWELVE SURFACES ARE BUILT, AND THE PLAN PAGE'S DRAWING HAD STOOD UNDER FOUR
PANELS (27 Nov 2026).** Read `docs/reports/wp-18.1-the-rest-of-the-rooms.md` before touching an
index page, a record's page, a style's kit, the plan page's layout, a chip or a field, or a paper
ink. Lucas saw the first tranche and replied *"Looks good! Keep going"*.
- **The reply answered a message carrying two questions.** Whether the rest may follow, and whether
  words on paper should take the deeper inks (recommended). It is read as yes to both. The second
  is this session's reading, recorded as one, and is one block in `tokens.css` to reverse.
- **What is built:**
  - the library: elements and its five record pages, the glossary, a comparison, a style's kit,
    the proportions index, and the family tree's names;
  - the drafting room: the brief, the four empty stations, and the plan page with its sheet first;
  - the small controls (`Chip`, `ActionChip`, `FilterGroup`, `FilterInput`, `StylePicker`) in the
    reading face, each answering the pointer through a class;
  - six paper inks, and the word duties bound to them on paper.
- **What is NOT built** (the report's §V): the candidate set with candidates in it, the finding
  rows, the export cards, a tracing draft, the atlas. No rendered-contrast audit of the paper pages
  was run, and no adversarial audit of this phase's own diff has been made.
- **What the work found:**
  - **The plan page's sheet began 624 px down the pane** on the record measured, under what the
    placement gave up, the critique, the revision and the refinements. Those panels stand under
    the sheet now, open and in their order. `rooms.test.mjs` holds the order.
  - **The kit route serves ids and no names.** The table reads slot and style names from the names
    index. A kit's first screen went from 6,282 characters of Courier to 232.
  - **A link naming a slot opened a kit with the slot out of sight** once the rows stood under
    their groups. An opened slot is scrolled to.
  - **Rebinding a duty moved every guard that knew the pigment by its hex.** Seven went red on the
    paper inks. None was loosened. `grounds.test.mjs`'s thirty-four known paper rows and
    `inks.test.mjs`'s eleven clickable rows are both empty and held empty.
  - **A meter read 4,998 where the page showed 232.** A closed `<details>` reports a box for its
    hidden content. Read visibility with `checkVisibility()`, not with a rect.
  - **A count inside a heading is read as part of the word.** The walk holds a kind heading's text
    to the glossary's word. The element carrying the hook holds the word alone.
- **A walk run beside other work is not evidence.** Four engine-caption checks failed on a walk
  that shared the machine with a test run and passed on the next walk, alone.
- **A paper ink is computed, and the test recomputes it.** Each is its pigment mixed toward
  `--coal` by the least hundredth that reads 4.5 : 1 on all four papers. A drawing still names the
  pigment.

**PHASE 18 -- THE TWO ROOMS -- IS OPEN, AND ITS FIRST TRANCHE IS BUILT (26 Nov 2026).** Lucas read
the Phase 17 workbench a month on: *"it feels stale and there's a lot of information thrown at you
all at once and there's very little visual journey throughout."* Read
`docs/reports/wp-18.0-two-rooms.md` before touching a ground, the page head, the top bar, the front
door, the styles index, a dossier's layout or `theme/rooms.css`. `PLAN-OF-ACTION.md`'s Phase 18
section carries the packages.
- **Three rulings, each asked and answered as its own act on 26 Nov 2026.**
  - **Two rooms.** The library is a pattern book set on vellum and the house is the dark drafting
    room; the shell is dark in both. This AMENDS the 29 Oct ruling that put every surface on the
    instrument. `grounds.js::ROOM_OF` is the one table and the ground is derived from the room.
  - **Reader first.** Content leads a page. The page head is one control in the top bar and is
    never open unasked; the cold-link banner is one line; a machine id is printed once in a
    record's own head and shown on demand elsewhere (the `ids` control, kept per browser).
  - **A first tranche, then show.** The shell, the front door, the styles index, a style's dossier
    and the fault corpus are redrawn. The other twelve surfaces stood on the new shell, in their
    room, until Lucas saw the first tranche. *(27 Nov 2026: he did, and the entry above is what
    followed.)*
- **No token changed value in WP-18.0.** *(The paper inks of 27 Nov rebind ten word duties on
  paper.)* Phase 17 bound every duty on both grounds, which is why a page reads
  on vellum the day its row moves. `theme/rooms.css` is the layout of the two rooms. It declares no
  colour token and names no pigment, and `grounds.test.mjs` reads it with the readers it reads
  `tokens.css` with.
- **A hover state lives in a class, never in an inline style.** The interface was set in inline
  styles, so nothing answered the pointer. A row, a card and an act take a class from `rooms.css`.
- **The drafting room is loaded when it is entered.** The entry chunk stood at 690 KB of
  `check_frontend`'s 700 KB ceiling and is 395 KB now; nine surfaces are chunks of their own.
- **What the work found:**
  - **The dossier's period bar had been drawn for no style since WP-17.9 wrote it.** It read
    `rec.period`, and no route served a `period`. Its arithmetic was tested and its input was not.
    The dossier route serves the record's block now, and the walk counts the bar on the page.
    **A board row reading COMPLETE says a component exists, not that anything reaches it.**
  - once it drew, its floruit was filled with `--paper`, which is no ink at all on a page. A
    drawing file is exempt from the duty rule, and the exemption let a ground-specific pigment
    through;
  - **the shell's new attribute took the plan sheet's hook.** `data-room` on `#root` and `<main>`
    gave every reader of `[data-room]` two page-sized rooms called house. It is `data-in-room`.
    It was attributed by reading one bench on the base UI and the new UI against ONE server;
  - a guard that excuses a TOKEN excuses every site the token is set at. A live row's name set in
    `--text-disabled` stayed green. The stylesheet reader holds the excuse to a selector that says
    disabled; the `.jsx` reader's same hole is older and is not closed.
- **Measured at 1440 x 900 on a first visit, against a build of the base commit:** a page's own
  `<main>` begins at 86 px where it began at 378 to 427; a style's name at 147 against 417; the
  kit's first row at 307 against 691; machine ids on the styles index 0 against 164.
- **The app suite is 915 against 901, reconciled by name**: 15 added and 1 re-cut away (the guard
  that held every surface to the instrument). 24 mutations of the new guards: 23 red on the first
  run and 1 blind, which is the token excuse above, given a guard and re-run red.
- **The walk, alone on the machine on the final code, is 724 passed and 3 failed, and none is the
  package's.** All three are on the plan sheet, whose placement differs from draw to draw. Each was
  attributed by replaying ONE recorded evaluate answer on the base UI and the new UI.
  - The sheet's divergence mark leaves a porch drawn 8 ft wide, on both UIs. It is the sheet's
    defect, older than the phase, and is WP-18.2's.
  - *The sheet states the doors it could not draw* presumes an undrawable door, and 13 of 14 draws
    had none.
  - **To tell a UI change from a placement change, replay one recorded answer on both builds.** The
    solve is not cached and not reproducible, so two live reads compare two houses.
- **Put to Lucas on 26 Nov:** eight inks read below 4.5 : 1 as words on paper. They are older than
  Phase 17 and were held by identity, and the library on vellum made them far more visible. The
  report's §VII gives the computed paper inks. *(27 Nov 2026: taken, on the reading the entry
  above records.)*

**THE GARAGE IS ITS OWN MASS, THE ONE RANGE STANDS AT THE REAR, AND THE PROVER SIZES THE WING (26 to
27 Nov 2026).** Read `docs/reports/the-garage-is-its-own-mass-2026-11-26.md` before touching
`compose.attach_garage`, `geometry.flank_sizes`, `blocks_for`, `flank_laying`,
`geometry_cp.size_wings` or a record's `flank_laying`. On `briefs/family-georgian.json` the native
`centre-passage-double-pile` was refused PROVEN. It now holds every type fact.
- **Four rulings, each asked of Lucas and answered as a separate act**, recorded in
  `docs/open-questions/oq-the-double-piles-service-wing-cannot-tile-on-its-hyphens-face.md`
  (closed):
  1. the garage of a house with a service wing is its own mass beyond the wing, linked by the
     mudroom;
  2. the wing is sized for its door set;
  3. a house with dependencies on ONE flank stands that range against its rear wall
     (`groupings/dependency-and-hyphen.json`, hard: "where there is one, it does not sit on the
     entrance elevation"); paired ranges keep the axis;
  4. the prover finds the wing's box, smallest whole-foot box first.
- **Rulings 3 and 4 were not in the task.** They came from measuring the house after 1 and 2 were
  built, and the work stopped for them. The open question had said the main block held every fact
  in 7.4 s; that is not reproduced on this tree or on the parent. With the range centred the main
  block cannot hold its facts at the derived depth or 2, 4 or 6 ft deeper.
- **`flank_laying` is a statement of the record** (plan schema 0.14.0), `rear` or `axis`, absent
  meaning `axis`. `geometry.flank_laying` is the one reader: `rear` only where the record says so,
  the range is on one flank and the entrance front is N or S. The composer writes it on a house
  with a `block` tag.
- **THE SHIPPED TIDEWATER RECORD IS NOT MOVED, AGAINST THE PLAN LUCAS APPROVED.** Read off the
  flank alone, the rule moved it. Measured before anything was pinned: prover verdict unchanged;
  search worse (fatal 6 to 9, serious 59 to 65); 14 of 361 tests in the element files red. So the
  record does not state the laying: `oq/the-shipped-range-is-still-laid-on-the-axis`. One key on
  that record reverses the choice.
- **`geometry_cp.size_wings` poses each wing of several rooms ALONE**, with the wing's own tiling,
  bands, doors and links held, over a stated window of whole-foot boxes. `TILING`, `COVERAGE` and
  the bands are unchanged. The box rides on the footprint as `flank_box`; a wing so sized does not
  take `flank_grow_ft`. `solver.wing_sizing` and `solver.wing_sizing_note` say what was posed. They
  are NOT lines of `downgrade_rounds`, whose reader refuses an unknown line shape. The search
  engine has no prover and keeps the derived box.
- **An element of one room is that room's declared rectangle** and does not grow with the house.
  A hand-built fixture moved by it (a 12 x 14 ft breakfast room was laid 9 x 19).
- **Measured, `compose(family-georgian, 4)`, one run at a time:**
  - four workers, four runs: each 6 returned, 4 not refused, 2 drawable where judged, the native
    double pile first and the side hall second;
  - one worker, four runs: each 6 returned, 3 not refused, 1 drawable where judged; the double
    pile refused UNDECIDED.
- **The one-worker reason is the record the declared loop hands on.** That loop resizes thirteen
  rooms before the house is placed. Placed alone on one worker that record is undecided at all
  three depths at 60 s and at 120 s, so a longer budget is not the lever. The record as first
  composed holds every fact on one worker in 61 s.
  `oq/the-composed-double-pile-cannot-hold-its-facts-at-any-depth-tried`, amended.
- **A composed linen press is 2.9 ft long and its door needs 2.95 ft.** The declared loop widens it
  to 3.0 ft, so a whole compose seats the door and a bare `instantiate` then `solve` may not.
  `oq/a-composed-linen-press-is-shorter-than-its-own-door`.
- **Not changed and named:** `typefacts` labels a block by its role, so two dependencies read the
  same word; `export_ifc.slab_boxes` gives a link room its wing's slab; the mudroom link is 7 ft
  against the grouping's 12 to 20 ft.
- **18 mutations of the new guards, all landed and all red.** Test ids against the parent, by
  name: 20 added and 1 re-cut away.
- **Its whole build, four shards in worktrees of `1456830`, is 19 failed / 4,255 passed / 43
  skipped**, with the server suite (511 passed, 14 skipped) and the app suite (901) green.
  - 18 reds are red on a worktree of the parent `cc98832` by id: 13 gate rows, the parti check's
    test, `test_solver`'s half bound, `test_compose_budget`'s one-share test, and two IFC tests
    that fail inside `ifcopenshell`, which this container has and CI does not.
  - **ONE IS THIS WORK'S: `test_the_sheet_is_drawn_at_all[candidate-cp]`.** The gate places the
    composer's candidate on the prover at the 40 s batch budget. On the parent that house was
    proven impossible at once and the ladder returned a fact-released placement (four
    `candidate-cp` rows red). Now the house can hold, and at 40 s the hard steps do not finish:
    alone, two runs of three returned no placement at all. At the composer's 60 s it held four
    times of four. The +2 ft step is infeasible, slow to prove, and runs before the +4 ft step
    that holds. Not tuned: that loop is being rewritten on another branch.

**THE PROVER DECIDES, AND THE STOCK BRIEF'S OWN DIAGRAMS ARE MOSTLY IMPOSSIBLE AS COMPOSED (26 Nov
2026).** Read `docs/reports/the-prover-decides-2026-11-26.md` before touching `geometry_cp._line_grid`,
the portfolio's hard steps, `solver.all_facts`, `typefacts.refusal`'s `jointly_proven`, or the order
of `compose.compose`'s passes. Lucas read the deployed Workbench return 4 of 4 refused, "not proven:
out of time", on `briefs/family-georgian.json`.
- **The cause was three things.**
  - `_build` states tiling as a sum of area products, which propagates nothing, so the model could
    neither find a house nor prove there was none.
  - The hard steps were gated on more than one core: at `TDL_CP_WORKERS=1`, 5 of 5 composed
    diagrams were refused.
  - Two undecided natives each took a placement, a repair and a 120 s retry, the whole set.
- **The line grid** restates tiling on the lines the walls stand on: K = n + 1 lines an axis per
  (level, element), every room edge on one, every cell covered at most once, exactly once under
  that group's tiling literal. It is redundant with the ruled model and added after `_build`, so
  `tests/test_cp_elements.py`'s hashes do not move. `TDL_CP_LINE_GRID=0` is the control.
  - **It rides on the portfolio's hard steps ONLY.** On every solve site it left the shipped
    Tidewater record refused for four facts where the bare model refuses one, and on the undecided
    round's hard retry it left `spec-builder-colonial` unsolved. Do not widen it without measuring
    both shipped records. *(Corrected the same day, report §IX: "refuses one" was one run. On the
    final code, quiet box, two runs each, this tree and the parent both refuse it for hearth and
    tiling.)*
  - With it, of the 14 diagrams composed for the brief (4 workers, 25 s a step): 2 hold every fact
    (living hall 2.7 s, side hall 10.3 s), 6 are proven impossible in seconds, 6 are undecided.
- **The hard steps run on one worker where the grid is on** (`hard_steps`). The restores, the
  polish and the undecided round's hard retry keep WP-17.5's `workers > 1`.
- **`solver.all_facts`** is `held`, `proven-impossible` or `undecided`. Proven only where the
  walls-released step was INFEASIBLE at all three depths. **Ruled: such a refusal reads PROVEN
  (`jointly_proven`), is not retried, and a pool diagram so proven uses no pool-fill slot.** Each
  fact's own class is unchanged: no single fact was refuted alone.
- **The reinstatement pass has a window** (`ladder_window`, ruled, re-ruling a clause of R12). Its
  first version ended EARLIER than the old cap where the hard steps answer in a second, and the
  shipped Tidewater record kept 19 of 24 room bands released. The window ends at the later cap now.
- **The composer's passes are ordered**: a first placement for every asked candidate, the
  pool-fill, then the repairs and retries (`_revise_one(acts=)`, `_first`). That order is this
  package's own decision and was not put to Lucas.
- **The native double pile is still refused on this brief, proven.** Its main block holds every
  fact in 7.4 s; its service wing cannot tile in any box, because of its doors on the hyphen's
  16 ft face and the garage in the same wing:
  `oq/the-double-piles-service-wing-cannot-tile-on-its-hyphens-face`. Lucas ruled it reported and
  fixed separately, so his own acceptance bar (two drawable, the native double pile among them) is
  NOT met.
- **The first plan was refuted by its own first measurement.** Pinning the slicer's layouts and
  only sizing them: 0 of 2,171 distinct layout pairs admit even the basic facts. Not built.
- **Measured on the stock brief, one run each:** one worker before, 604 s, 0 of 4 not refused; one
  worker after, 550 s, 2 of 5 not refused, 0 drawable where judged; four workers after, 556 s, 3 of
  6 not refused and the side-hall town house drawable where judged, leading the set.
- **The pool-fill's free slot reads the refusal's own `proven`**, not the joint flag: the composed
  octagon is proven by the ladder's conflict set, and keyed on `jointly_proven` it used a slot and
  the cap stopped one diagram short of the side hall.
- **`/api/health` reports `prover`** (workers, line grid): the deploy's CPU count is no longer
  inferred.
- **The shipped Tidewater record's refusal reads PROVEN now.** Its hard steps come back INFEASIBLE
  at +0, +2 and +4 ft with every type fact and every band held, on both of two quiet runs. Its
  placement, its released pins (6 bands, 21 walls) and the facts it is refused for are the
  parent's; only the class moved, under the ruling above. `downgrade_rounds` can open with a
  "PROVEN --" portfolio line, and `tests/test_shape_pins.py`'s reader holds that line to
  `solver.all_facts`.
- **Its whole build, four shards in worktrees of `26c453a`, is 19 failed / 4,114 passed / 148
  skipped**, with the server and app suites green.
  - 16 reds are known: the gate's 14 rows, `test_parti_composability`, `test_solver`'s half bound.
    The gate's 14 ids are the same on this tree and on the parent commit, run alone.
  - `tests/test_compose_budget.py::test_the_set_loop_and_the_named_diagram_read_the_one_share`
    is red on the parent commit too. It reads the 19 Nov repair's own `time_limit_s` line. It is
    on no known list and is not changed.
  - `test_most_room_bands_come_back` failed in the shard and is the load's: alone, and under two
    extra busy processes, it passes 3 of 3 on both trees; under eight it fails 3 of 3 on both.
  - `test_shape_pins`' round-line reader and `test_refusal_routes`' key set were this package's
    own, and both are fixed.

**THERE ARE TWO PHASE 17s, AND WP-17.0 THROUGH 17.9 NAME TWO PACKAGES EACH (merged 30 Oct 2026).**
*The candidates that can be drawn* (this branch, WP-17.0 through 17.9) and *the Workbench redrawn as a
dark instrument with vellum plates* (PR #43, WP-17.0 through 17.15) ran in parallel from `6fcc665`.
Neither is renumbered, both boards' rows stand, and a report is cited by FILENAME, as the two Phase
14s, 11s and 9s already are. Read `docs/reports/the-merge-of-the-two-phase-17s-2026-10-30.md` before
trusting a figure either line published.

**PHASE 17 — THE CANDIDATES THAT CAN BE DRAWN — FIRST TRANCHE BUILT (29 Oct 2026).** Read
`docs/reports/wp-17.0-the-house-the-card-describes.md` before touching `compose.compose_to_the_type`, the
pool-fill, `geometry.declared_digest`, the prover's portfolio or `typefacts.bearing`. Lucas found every
candidate for his brief refused a drawing; the cause was one thing -- nothing upstream built a house to the
type's facts, and the prover could not decide what it was asked -- and he gave eight rulings the same day
(the report's §II). **On a quiet four-core box the composed foursquare is now drawable on his brief WHERE
JUDGED**: tiling, stacks and bearing held, every bearing wall on a ground wall over its whole run, every
room in band, every door placed, and the hearth UNJUDGED, because no composed house states a fire. It is
the first composed two-storey house this corpus may draw. *(Corrected 30 Oct 2026, the audit of Phase 17:
this sentence said "every fact held", and an unjudged fact is never held.)* The single-pile centre passage
and the five-part do not decide at the compose budget; the double pile is refused on most draws (one draw of
nine on Lucas's brief placed it after R13; *corrected 30 Oct 2026, report §XI: "proven infeasible as composed" was true of
the composition before R13*);
and the side hall, whose proof predated ruling 5, is placed drawable where judged at 110 s, above the
compose budget (`oq/the-side-hall-partis-stacks-cannot-co-hold-in-band`, amended).
- **A placement names the declared record it is of** (`solver.input_digest`); the bench and the Drawing Set
  keep a carried placement only where that digest still matches, so a candidate is drawn as composed and an
  edited record is re-solved.
- **A short set is filled from the pool** (`POOL_FILL_PLACEMENTS`), so a set can return more than asked; the
  app counts those apart and names them, and names every diagram passed over.
- **Bearing continuity covers a wall's whole run** (ruling 8) and newly refuses `good-05`.
- **The shipped Tidewater record still files `primarybath stacks_over butlers`** while its parti files it
  as a wet stack; re-filing it moved that placement and took the build's reds from 20 to 108. Reported,
  ceiling one: `oq/a-shipped-record-files-a-wet-stack-as-structural`.

**A REFUSAL BLAMED THE BRIEF FOR THE PLACER'S FAILURE, AND TWO REFUSED HOUSES LED THE SET (30 Oct 2026).**
Read `docs/reports/the-refusal-that-blamed-the-brief-2026-10-30.md` before touching `compose.rank_key`,
`typefacts.refusal_class`, `compose.retry_decision` or a refusal's wording. Lucas read two refused cards
with fatal 0 above four drawable ones with fatal 1, under a panel ending "the brief or the parti is what
changes" while the native five-part had only run out of prover time. *(Corrected 19 Nov 2026: the
report called that refusal the fallback search's, SEARCH; it was the prover's, UNDECIDED. See below.)*
He ruled two things, asked and answered as two acts:
- **Drawable first.** `rank_key` is (standing, judged fatals, unjudged fatals, score): placed, then not
  yet placed, then refused, whatever the fatal count. This reverses the 16 Oct key's order.
- **The composer retries an unproven refusal automatically.** A native diagram refused UNDECIDED or
  SEARCH is placed once more at 2x the compose budget, inside the set's budget, adopted only if not
  refused, and every branch is said on `card.retry` and in the decisions.
- **A fatal is a finding about a house that can be drawn; a refusal says nothing can be drawn.** Every
  refusal carries `class` (PROVEN / UNDECIDED / MISMATCH / SEARCH) from `typefacts.refusal_class`, the
  one spelling (`drawability._class_of` delegates). Only PROVEN says the brief or the parti must change;
  a refusal stating no class is never read as proven. The words are glossary records (`refusal-*`).
- **A disqualified card names its fatals** (`fatal_findings`), and the bearing sentence says capacity
  does not refuse.

**AND THE PLACED TIER WAS SPLIT, AND EVERY CP REFUSAL HAD BEEN CLASSED SEARCH (19 Nov 2026).** Read
the same report's §X before touching `compose.drawability_tier`, `candidateOrder.tierOf`, the rail's
refusal sentence or `geometry._finish`. Two rulings, asked and answered as two acts:
- **A placed house the acceptance instrument reads NOT DRAWABLE ranks below every drawable house and
  above every unplaced one.** The first key is `compose.drawability_tier`: drawable where judged,
  placed and not shown drawable, not yet placed, refused. A placed card is never read drawable on an
  absence. `placement_standing` is unchanged, and so are the pool-fill and R10's two counts.
- **A refused card stays unopenable** (WP-13.4 and the 16 Oct ruling, re-affirmed).

What else changed:
- **The assistant is told the refusal's class.** The client sends `refused.class` and `rail.py`
  writes `typefacts.class_sentence`; a client sending no `class` key gets its old prompt byte for byte.
- **`geometry._finish` judged the refusal before it wrote the solver block**, so every refusal of a
  CP-SAT placement read no engine and was classed SEARCH. The solver block is written first now. The
  30 Oct reading of the five-part ("the hill-climb drew it") was the instrument's.
- **The retry multiple is measured and stays 2.0.** On his brief, four draws at each of 1×, 1.5× and
  2×: the five-part 0 of 12 placed, the single pile 2 of 4 at 2× and none below. A longer budget
  scales every prover stage's share, so the reinstatement pass is shut whatever T is
  (`oq/the-reinstatement-pass-gets-no-time-after-an-undecided-portfolio`).
- **Three pre-existing reds join the known list, attributed against a clean worktree of `d9231d7`**:
  `tests/test_composition.py::TestSolveIntegration::test_service_rooms_land_toward_the_rear` and, in
  `tests/test_scene_entrance.py`, the flight's treads test and the checker-and-plate front-door bay
  test. **The known list is 23 ids**: the 18 gate rows, `test_solver`'s half bound,
  `test_parti_composability`, and these three. *(Corrected 19 Nov 2026, at the merge of main's
  `f59137b`: main's line fixed all three -- the service-room row by its reinstatement pass, the two
  entrance pins re-pinned to the placement that moved -- and they pass on the merged tree, run by
  id. **The known list is 20 ids again.**)*
- **The whole build on this tree is `3 of 54 checks failed`, and every `tests/` red is on that list
  by id** (22 failed / 4,057 passed / 134 skipped; one CP-band gate row passed). The server suite's
  one red was `c67cefa`'s own: `test_refusal_routes`' shape pin, never judged in that package's run
  because the suite skipped without fastapi. It is widened to `class`, `classes`, `proven`, held to
  `typefacts.REFUSAL_CLASSES`, and mutation-checked. **A pin skipped for want of a library is a pin
  nobody read: install fastapi before trusting the server suite's colour.**

**AND WP-17.9 AUDITED THE TRANCHE TWICE ON 30 OCT 2026: READ THE REPORT'S §X AND §XI BEFORE TRUSTING A
FIGURE ABOVE.** Rulings 9-14 are recorded as question-and-answer acts, and the report and
`PLAN-OF-ACTION.md`'s Phase 17 board carry them.

What the afternoon's adversarial pass changed:

- **A placement is carried only if THIS server process produced it.** `corpus.remember_placement` /
  `is_registered` keep a bounded LRU of full-record digests. `declared_digest` is unkeyed, and a
  forged record had been drawn on it.
- **The critique re-solves a placement nobody vouched for.** It reads `trusted_placement`, and
  `revise` vouches only for its own.
- **The tiling raster has a ceiling** (`typefacts.RASTER_CELLS_MAX`).
- **An undecided CP answer is not cached.** The Drawing Set keeps one house per set for ten minutes
  (`corpus._placed`'s recent map).
- **`drawability.assess` refuses more, and less.** It refuses a partly placed house, an unplaced door
  pair, and a room past the prover's own size pin (`geometry.SIZE_PIN_FLOOR`). It no longer refuses at
  the drawn layer's tenth: that gate first convicted every composed house the prover had held inside
  its pin.
- **The final draws, on the final code:**
  - Lucas's brief: 4 not refused, 2 drawable where judged, the native double pile and the side hall.
  - family-georgian: 3 not refused, 0 drawable where judged; its double pile is placed with 7 rooms
    past their band.
  - An earlier afternoon draw read 3/1 and 2/0.
- **The composer's declared loop ran under a 6 s wall clock**, so the house it ranked depended on what
  had run before it in the process. It is bounded by its work now (report §XI).
  - The morning's 4/3 was the better draw. CP under a wall clock decides the native diagrams about one
    time in nine on four cores, and that is the open problem, not a defect the audit could fix without
    loosening a fact.

**PHASE 17 -- THE WORKBENCH REDRAWN AS A DARK INSTRUMENT WITH VELLUM PLATES -- IS COMPLETE (29 Oct
2026).** Lucas read the Front Door (*"extraordinarily bland, dense and impossible to intuitively
navigate"*) and ruled the register from a design handoff, `docs/ui-redesign-2026-10-29.md`.
`PLAN-OF-ACTION.md`'s Phase 17 board names each package's report. Read
`docs/reports/wp-17.15-the-audit-of-phase-17.md` before touching a colour, a ground, the sidebar, the
hero or the journey's words.
- **Two grounds, not a theme.**
  - Primitives stay pigments.
  - Only the semantic duties (`--text-*`, `--surface-*`, `--border-*`, `--link`, `--sev-*`,
    `--refusal-text`) are rebound under `[data-ground="instrument"]` and restored under
    `[data-ground="vellum"]`.
  - `grounds.js` is the one reader. `Vellum.jsx` and `Plate.jsx` put content on paper.
  - Every surface is on the instrument, and the shell is the sidebar: the house on the bench as a
    spine of five stations, and the library. JourneyBar is retired into JourneySpine.
  - The rail opens only when summoned.
  - The Front Door's hero is the first drawable shipped record (`corpus.first_drawable`, asked
    good-03 first). It is never awaited: `pending`, then the plate, or `failed`.
- **THE DARK GROUND DID NOT READ, AND ONLY THE RENDERED PAGE SAID SO.** The token guard was green
  while about 800 words read below 4.5 : 1, the worst at 1.26.
  - Words reach the page by four routes that table did not read: a pigment set as a word, a
    severity duty never rebound, a drawing file's HTML caption, and a word on its own severity field.
  - The audit added three lit pigments (`--salmon-lit`, `--gilt-lit`, `--green-lit`) and the
    instrument's severity rebinds, and moved 82 `color:` sites onto duties.
  - `grounds.test.mjs` §6 to §8 hold every `color:` in every file, drawing files included, and every
    token any `color:` names, at its instrument value.
  - **A `color:` is type in every file; a drawing's ink is its `fill` and `stroke`.**
  - **Read a dark surface's contrast off the rendered page, not the token table.** Map- and
    prop-borne colours (`tone`, a `TONE` map) reach a word by routes no source scan reads.
- **The paper ground's pigment words are older than the phase and are not changed.**
  - They are `--sev-serious` 2.71, `--text-tertiary` and `--sev-info` 3.15, `--refusal-text` and
    `--sev-fatal` 3.50, `--sev-cleared` 3.78, and `--text-accent` and `--sev-minor` 4.09.
  - They are held by identity and amended into `oq/two-inks-set-as-small-text-read-below-aa`.
- **The guard missed lines 437 to 516 of `Transcription.jsx`.**
  - `accept="image/*"` opens a false comment for the naive `/\*[\s\S]*?\*\//` regex.
  - Six guards read that file through it, and all six read `sourceReader.stripComments` now.
  - A JS guard must strip comments with the shared lexer, never that regex.
- **Three claims were false of the tree:**
  - the binding bar's parts wore the kit's own binding words over resolved counts (now `slot-reach-*`);
  - "placed" said every type fact held, where it means none was broken;
  - the parting node depended on which style was named first (1,003 of 1,500 pairs). It is the least
    summed depth now.
- **The entry chunk crossed 700 KB on the shell's own growth.** Three surfaces load lazily; the
  ceiling was not raised.
- **The process note.** WP-17.2 to 17.14 landed in one commit, against the ruling's one package at a
  time, and the commit's message says what it had not verified.
- **A SECOND AUDIT OF THE WHOLE SESSION'S DIFF (30 Oct 2026, report §VII) FOUND ONE BLOCKING
  DEFECT.** Every definition popover's links were paper on paper. Its other findings:
  - the ladders (binding, variant, affinity, kind, edge, judgment) followed no ground;
  - a folded rail hid the refusal and Next;
  - a failed lazy chunk blanked the app;
  - the hero drew a placement nobody judged, and its startup warm never ran (Starlette ignores
    `on_event` beside a `lifespan`).

  All are fixed. `grounds.test.mjs` §9 to §12 hold:
  - **an element that paints paper marks itself vellum, by style or by class;**
  - every ladder duty reads 4.5 : 1 on the instrument;
  - a colour named through a variable or a map is followed to its const;
  - every mark reads 3 : 1.

**PHASE 16 — THE RULINGS OF 29 SEPTEMBER — IS COMPLETE (29 Sep – 3 Oct 2026).** Read `PLAN-OF-ACTION.md`'s
Phase 16 section before touching:

- the elevation's faces, the gable end or the eave cornice;
- the placer's windows;
- a fault's verdict;
- the composer's ranking.

**What Lucas ruled.** Lucas answered, as direct questions, the eleven questions Phase 15 and its
audit left open, and seven follow-ups the code raised. Each answer is recorded in its question's own
file, and that file stays `IN PROGRESS` until its package lands. `check_ids.py` counts `RULED` as
settled.

**What changed around the branch.**

- **PR #40 was merged into main on 28 Sep** (`73ea26d`). The branch restarted from main; its tree is
  `13efe99`'s, so the build baseline, the 22 known reds by id, carries over.
- **CI's corpus shards now install `ezdxf==1.4.4`.** That is the version `docs/fidelity.md` was
  generated with, so the DXF halves are judged on every push.
  - The DXF selftest stays could-not-evaluate: both shipped plans are refused a drawing. It is
    allowed only for that reason.
  - An N/EV saying ezdxf is not installed fails the job.

**The plates still wait on the network.** Lucas widens its access, and the plates are fetched when
the eight hosts answer.

**WP-16.1 CARRIED OUT R4, R12 AND R13, AND ITS LARGEST FINDING WAS NONE OF THEM: THE COMPOSER'S
AREA RECLAIM HAD NO ACCEPTANCE RULE (29 Sep 2026).** Read
`docs/reports/wp-16.1-the-governing-test-decides.md` before touching `core._judge`, a fault's
`applies_when`, `elevation.front.withheld`, `compose.rank_key` or `compose.reclaim`.

- **A fault is clear only where its governing test ran** (the primary, or the earned exception's
  bounds test). Otherwise it is could-not-evaluate, and the row carries the tests that ran as `ran`
  and what the governing test wanted as `governing_not_run`. A clear names its unrun secondaries.
  Over the sixteen shipped plans, all 3,273 verdicts are accounted for against `a4abb85`:
  - 134 clear -> could-not-evaluate (R4);
  - 8 clear and 12 present -> not applicable (the gates);
  - 15 present -> could-not-evaluate (R12).
- **`storey_count` was a constant 2**, and the three second-floor figures were the ground storey's
  on a one-storey house. So `top-heavy-second-storey` and `ungraduated-storeys` convicted six
  one-storey plans at a ratio of exactly 1.0. The count is the section's now, and both faults and the
  alignment fault are gated on `storey_count >= 2`. `overscaled-dormer` is gated on
  `dormer_count >= 1`.
- **`axis.front_complete` is the one reader of an incomplete front**, for every storey. The drawn
  layer read the ground storey alone. On an incomplete front the elevation still measures the
  mirror and the alignment, and withholds the five figures from the faults, naming each in
  `front.withheld`.
- **A could-not-evaluate row carries `withheld`, the elevation's per-house reason, beside
  `refused`**, the standing refusals. They are two fields because they are two claims.
- **`compose.rank_key` ranks judged fatals, then unjudged fatals, then the score.** On both shipped
  briefs it decides nothing yet, measured by re-sorting every scored candidate both ways.
  *(Corrected 2 Oct 2026, WP-16.8: false from `54f7e33` to `bb3c6de`. WP-16.5 moved the Georgian
  brief's fourth house to five-part-palladian on R13's second key; WP-16.9 moved it back.)*
  *(Corrected 16 Oct 2026: the key is judged fatals, the placement's standing, unjudged fatals, score,
  since Lucas ruled that a refused house ranks last within equal judged fatals; see the
  candidate-click entry.)*
- **THE RECLAIM.** `compose.compose` ran the area reclaim after the declared loop and kept whatever
  it produced. Measured at `a4abb85`, it raised fatals on 4 of the 13 Georgian candidates. After
  R4 and R12, the native diagram's one judged fatal was the reclaim's: "The Truss Default: 0.4066
  against at-least 0.45", from 23 rooms shortened. Both reclaims read `revise.raises_fatal_or_serious`
  now, and a rollback is said on the card (`reclaimed`) and in the decision log.
  - **The Georgian brief returns the native centre-passage double pile first.** Three known reds go
    green by id: `test_centre_passage_double_pile_ranks_first`,
    `test_top_candidate_has_zero_fatal` and `test_the_returned_set_is_native_dominated_not_merely_tidy`.
    The fourth, `test_single_pile_centre_passage_now_carries_two_real_elevation_fatals`, goes green by
    R12.
  - **It moves which house a person is offered first.** It is one commit and is flagged for Lucas.
- **`severity: not-applicable` is read by nothing** (156 pairs, 94 faults, 39 styles). It convicts
  good-03's Greek Revival roof on the Georgian pitch band, reached through the lineage:
  `oq/a-fault-marked-not-applicable-to-a-style-still-convicts-it`.
- **The `plan_check` result grew by about 9 KB a plan**, the evidence rows R4 asks for.
- **Its whole build is `3 of 54 checks failed`, and one red was its own.** `check_glossary` and
  eight glossary tests went red because a glossary record quotes `check_measurements`' note, and
  the package wrapped that sentence across two string literals. It is fixed in `de9a2de`. The
  pre-commit run took the targeted suites and not the 54 checks.
  - **The gate's candidate is a different house now**: `centre-passage-double-pile`, not
    `side-hall-townhouse`. So five candidate rows are new reds and five known ids went green.
    Seeded with the same declared record, `a4abb85` fails the same rows, message for message.
  - **The known list for the rest of Phase 16 is 22 ids again, and a different set**: 20 gate
    rows, `test_parti_composability` and `test_solver`'s half bound. Report §V names them.
    *(Corrected 1 Oct 2026: 20 ids since WP-16.9. The candidate's two window-against-a-stack rows
    are could-not-evaluate, because its plan places no stack on the hip B1 gives it.)*

**WP-16.2 CREDITS EVERY BAN TO THE NODE THAT WROTE IT AND CORRECTED 38 SLOT RECORDS IN THE STYLES'
OWN KITS, AND ITS LARGEST FINDING IS THAT THE BANS WERE SHIELDS OVER OQ 51 DELIVERIES (29-30 Sep
2026).** Read `docs/reports/wp-16.2-who-wrote-each-ban.md` before touching `resolve_kit.forbidden_by`,
a slot's `_bound_by` or a row's `_written_by`, or before binding a slot to lift an inherited ban.
- **Stage 1 (`a2aacc7`): `_source` names the NEAREST node to touch a slot, not the node that wrote
  its ban.** Where a style extended a slot an ancestor had forbidden a row in, the ban read as the
  style's own. `resolve_slots` records `_bound_by` per slot and `_written_by` per row now, and
  `forbidden_by(rec, words)` is the one reader of who forbids a feature. V2's split went 2/14/5 ->
  2/17/2. The gable-return ban on nine shipped plans is gothic-revival-american's bargeboard rule,
  and on bad-03, good-04 and good-06 american-farmhouse-vernacular's, never colonial-revival's.
- **Stage 2 corrects each wrong inherited ban in the receiving style's own kit**, on WP-8.3's
  template: the style binds the slot, every row quotes its own record or cites the answer as a
  judgment, and a dated note names the ban it replaces and the node that wrote it.
  - Where the records did not decide, Lucas answered ten direct questions, A1 to A10, on 30 Sep.
  - The questions and the answers are recorded as two acts in
    `oq/an-inherited-ban-decides-what-the-elevation-may-draw`, which stays IN PROGRESS until
    WP-16.4.
- **Three independent checks, and not one passed the records as written.** The nine: three
  amended, plus four companions. The twenty: thirteen amended, plus four companions. A10's record:
  amended.
  - **A companion refills the way a decline does.** minimal-traditional's belt-course companion
    reached neo-eclectic for minimal-traditional's reason. That is WP-8.7's refill met at slot level,
    and A10 is the round it forced.
  - **Two companion notes named the FAMILY as the path.** The cascade walks a node's family first
    (`_cascade[0]`), and the family bound nothing at the slot; each node descends from the writer
    directly. Reading the cascade's order as the lineage is an easy error; both were corrected,
    with asserts, before the records landed.
- **The bans were shields over OQ 51 deliveries.** 41 slots are freed over 20 styles, and 33 gain a
  governing pack, **20 of them a pack bound on an unrelated ancestor** (`timber-panel` through
  tudor, `stone-course` through italian-villa-vernacular, `palladio-tuscan` through
  italian-renaissance, among others).
  - `check_inheritance --strict` reads the same before and after, because its role meter counts no
    slot-level delivery.
  - `--forbidden` 712 -> 679, and `FORBIDDEN_RATCHET` with it. `STRANDING`'s `dimensioned_after`
    moved (4,931 -> 4,958) for the first time since the flips.
- **0 of 208 sheets move, and one fault verdict of 3,273 does**: good-05's
  `sidelights-as-storefront-glass` clears vacuously, at a published 0.0 on a front with no
  sidelights.
  - **Three styles draw sidelights their own kits now forbid, until WP-16.4**: cape-cod-colonial,
    saltbox-colonial and renaissance-revival-american. `doorcase.forbidden_of` reads whole-slot bans
    only, and these three forbid the sidelights ROW. No shipped plan uses them.
  - V2: 21 -> 17 styles, split **8 own / 5 inherited / 4 both**, so the refusal WP-16.4 lands will
    mostly name the style itself. Known disagreements 52 -> 48.
- **Raised, not fixed: `oq/a-course-depth-is-labelled-a-height-above-the-floor`.** `stone-course`'s
  and `vignola-composite`'s course depths carry the label of a height above the floor, on 77 nodes.
  `check_addresses.py` judges by label and cannot see it.
- **A control is a statement about the tree it was taken on.** A saved sheet-digest "control" read
  39 of 208 moved. It predated WP-16.3, and 39 is exactly WP-16.3's own movement. Re-derived on
  the control as it stands: 0.
- **A figure the fourth flip moved was never recorded.** ranch-style read 58 of 65 after WP-8.13
  while this file said 59 of 66: the tests were re-pinned and the prose was not, which is WP-8.14's
  shape. The dated correction is in the OQ 51 paragraph below, to this package's 60 of 67.

**WP-16.3 DREW THE NORTH AND WEST ELEVATIONS AS SEEN FROM OUTSIDE, AND ITS FINDING IS WHICH AXIS A
MIRROR TAKES (29 Sep 2026).** Read `docs/reports/wp-16.3-the-faces-drawn-as-seen.md` before
touching a face's `u`, a stack on a face, the scene's face extrusion or the Round's plates.
- **`FACE_MIRRORED` is True on N and W (R2), and every reader moved with it in one package:**
  - the bays;
  - the placed openings and their entrance tie;
  - the dormers' tie;
  - the stack axes and outlines;
  - the roof profile on the sheet and in the DXF;
  - the scene's face extrusion and its entrance check.

  The Round's code did not change; it reads `mirrored`, so all four plates register now.
- **A mirrored face is reflected about its DRAWN width**, `elevation.face_span_outside_ft`: the
  footprint's stated outside figure, rounded to two places, which the wall band and the roof are
  drawn to.
  - A first draft reflected about the exact clear span plus two walls. Every mirrored opening then
    stood 0.0033 ft off its wall.
  - Teaching the scene the exact span then moved every N and W roof by the same amount, and changed
    a measured wall by 0.05 in.
  - **A reflection about any axis but the one the drawing is drawn to is not a reflection of the
    drawing.**
- **roof.py, a door's `hinge` and `axis.bay_of` stay in the plan's frame, and each says so.** The
  opening ids on N and W renumber: 356 scene ids over six plans.
- **The census could not see the flip** (0 verdict moves): every check holds a drawing to its own
  record, and the record moved with it. `tests/test_faces_as_seen.py` holds one asymmetric opening
  to one model point on five surfaces, and builds each house both ways.
- **39 of 208 sheets moved** (`tests/render_digest.py`, which now hashes the DXF and the scene too).
  The scene is unmoved in model space, but for third-decimal ties.
- **Three readers were unreachable from the corpus, and only mutation found them:** the stack axes,
  the far gable's outline, and the first door on a face. Every shipped stack stands where a mirror
  leaves it, and every shipped entrance is the first door in its face's order. Each is driven now,
  and all 21 mutations are red.
- **Its pre-commit run took a targeted suite, and CI run 143 found the one red it missed (30 Sep
  2026).** The package made `drawn-door-off-the-centre-bay` say which end its bay count starts
  from ("bay 5 of 5 counting from the west end"). That moved
  `test_element_awareness`'s finding digest by one reworded row on each shipped plan, with counts
  and layers unmoved. Re-pinned with the rows attributed. The spec Colonial's pin had sat behind
  the failing Tidewater assertion. (The `3 of 54` build paragraph that stood here is WP-16.1's,
  moved back under its own entry.)

**WP-16.4 REFUSES WHAT THE RESOLVED KIT FORBIDS AND NAMES WHO WROTE THE BAN, AND ITS FINDING IS THAT
THE SIDELIGHT MEASUREMENT HAD THREE DISHONEST VALUES (30 Sep 2026).** Read
`docs/reports/wp-16.4-the-refusal-names-who-forbade-it.md` before touching `resolve_kit.ban`,
`doorcase.refusals`, `elevation.ENVELOPE_BANS`, the plain casing or the sidelight count.
- **One reader of a ban, at a date: `resolve_kit.ban(rec, words, date)`.** A forbidden row's own
  `applies_when.date_range` is read against the house's date through `in_period` (A3). An undated
  house keeps a dated ban, and every surface says the date is unstated. `ban_words` is the one
  sentence the sheet, the DXF, the scene and the stack pass print.
- **What is refused, with no figures:**
  - the sidelights. A row ban keeps the transom; a slot ban takes both;
  - the pilaster doorcase. The door keeps the doorcase's OWN casing, not the kit's `casing` slot:
    that resolves to an interior Federal 4.5 in, 0.098 of good-05's leaf against a 0.14 floor;
  - the water table, the belt course, the frieze, the cornice, and the order's modillions (A7);
  - an exterior stack, in `hearth_pass`.

  The placer and the elevation read one answer (`doorcase.refusals`), so the run reserved and
  the doorcase drawn cannot disagree about the sidelights.
- **The Tidewater record is dated 1765 and georgian-colonial-american forbids its sidelights for
  1700-1780**, so its front draws none, and the passage window moves 14.03 in, one sidelight.
  72 of 208 sheets moved:
  - 59 elevations by one new stylesheet rule alone, proved by stripping `<style>`;
  - bad-03's eight (the modillions);
  - five Tidewater sheets.
- **The sidelight measurement published three dishonest values, and the fault cleared on all of
  them:**
  - 0.0 where the width cap omitted the pair (good-05, good-07);
  - the rule's width where no face draws the entrance door (bad-01, bad-05, good-02);
  - the same where the rect marked the entrance is the garage door (bad-02, bad-03, bad-07).

  It also cleared on the Tidewater's pair, which the kit forbids. The count is three-state now
  (0, the drawn spans, or unmeasured) and every test of the fault is gated on it: 3 not
  applicable and 6 could-not-evaluate. **The garage case was found only after the count was
  built.** Its first version counted the garage rect's sidelights, read 0, and called the fault
  not applicable.
- **A census check lost its population to the fix it guards, again.** The style sweep draws on
  the Tidewater placement, which reserves no sidelight run at 1765, so 29 of V24's 43 rows went
  could-not-evaluate. The census diff compares disagreements and could not see it. The sweep
  places the house twice now, at 1765 and at 1790 restamped, and asserts the rooms are identical.
- **V2 went 17 -> 0 known disagreements, and so had no row that could disagree.** The
  undriven-checks guard named it, and it has four drivers now. Known disagreements 48 -> 31.
- **A new guard was blind on its first version.** It compared the drawn sidelight spans with the
  figure the spans are laid out from. A literal hidden where the critic-suspect reader cannot see
  it left it green. It reads the measurement the fault reads now.
- **A reassociated addition moved a drawing.** `eave + (frieze + cornice)` carried three of good-03's
  DXF lines across a rounding tie at the thousandth. The sum is left to right again, and a test
  holds it exactly.
- **`oq/an-inherited-ban-decides-what-the-elevation-may-draw` is CLOSED.** Its question 3 is
  `oq/an-extends-delta-is-applied-to-a-base-it-was-not-written-against`.
- **The test count is 3,551, against 3,512, reconciled by name**: 39 added and none removed.
  33 mutations in 34 runs, all red in the end (one was run twice, blind and then red, §IV.10).
- **Its whole build is `2 of 54 checks failed`**: 22 failed / 3,505 passed / 24 skipped.
  - 21 of the reds are on the known list by id.
  - The 22nd is `test_every_upper_bearing_line_stands_on_a_ground_bearing_line[careful-cp]`,
    against a known `test_no_window_is_pressed_against_a_stack[candidate-cp]` that passed.
  - Both are prover-band rows. Each passed four times of four, alone, alternating the control and
    this tree.

**WP-16.5 DREW ONE CORNICE AND THE GABLE END ITS KIT DESCRIBES, AND ITS FINDING IS THAT A SERIOUS
FAULT HAD CONVICTED EVERY DRAWN HOUSE ON AN INVENTED RAKE (30 Sep 2026).** Read
`docs/reports/wp-16.5-one-cornice-and-the-gable-end.md` before touching `eave_cornice`, a gable end,
`resolve_kit.return_at` or the return faults.
- **One cornice (R9, R9a).** `elevation.scale_into_envelope` keeps the member heights and maps the
  relief in two linear pieces: the bed mould onto [0, 2½ in], the members above onto [2½ in, the
  envelope]. The face, the inset and the DXF draw one cornice at the envelope's depth: 10.52 in on
  Tidewater, where the order's own is 24.56. The held 2½ in is a judgment, withheld from the faults
  (`NOT_MODELLED`).
- **The gable end draws what the kit says (R8, R8a).** `resolve_kit.return_at` reads
  `cornice_return` at the house's date in six states, and names who said it. `elevation.gable_faces`
  reads which faces are gable ends off the roof record.
  - A stated return runs out from each corner as far as the cornice is tall, a judgment.
  - A forbidden one, or `none`, leaves the cornice's end profile at each corner, and the wall runs
    up to the rake.
  - An unsettled or silent one keeps the band, and the sheet says the return is unstated.
- **`rake_overhang_in` published the EAVE cornice's projection from WP-3.2 onward.** The Cardboard
  Gable (serious) failed it against 4–8 in on all eleven drawn plans. It is withheld now, and the
  fault is could-not-evaluate: serious 725 -> 715.
  - The gable triangle was drawn as roof and shingled. It is wall now, with the rake as its edge.
  - `count_of_moulding_profiles_carried_around_onto_the_return` was the member count on every house
    with a cornice. It is published only where a return is drawn.
- **A band was credited to the wrong node.** `_param_writers` records who wrote each parameter of a
  merged record, because `_extends` keeps only the last merge step.
- **good-05 is convicted for a gable end its style says it does not have.** Its return is forbidden
  on a hipped roof (A4), and the roof is drawn side-gabled by a fallback that never reads the
  style's kit: `oq/the-roof-is-drawn-side-gabled-whatever-the-style-says`. The rake half of the
  gable-end question is `oq/the-rake-is-drawn-as-an-edge-and-carries-no-member`. *(Corrected 2 Oct
  2026, WP-16.8: true at `54f7e33` only. WP-16.9's B1 hips good-05 and B2 gates the fault on a drawn
  gable end, so it reads not applicable from `bb3c6de` on.)*
- **The sheet said colonial-revival's kit "PERMITS ONE" return on seven plans, and its own c04
  permits one only over a cornice of at least 10 in.** The drawn cornice is 8.6 or 9.6 in on six
  of them. `return_at` reports the condition with its writer, and the sheet says it beside the drawn
  figure. The drawing is unchanged, because a failed condition read as a ban is not ruled:
  `oq/a-return-permitted-only-over-a-deeper-cornice-is-drawn-over-a-shallower-one`. *(Corrected
  2 Oct 2026, WP-16.8: WP-16.9's B4 draws those six cornices 10.0 in deep, and the drawing moved.)*
- **OQ 79 and `oq/the-gable-end-draws-a-full-cornice-whatever-the-kit-says-of-the-return` are
  CLOSED.** The question behind R9a quoted the cyma's figures, and OQ 79 carries the dated
  correction.
- **What moved:**
  - 108 of 208 sheets, 20 of them by the stylesheet alone;
  - 16 fault verdicts;
  - the census not at all: identical to the control's, at 31 known disagreements.
- **The test count is 3,625, against 3,551, reconciled by name**: 76 added and 2 re-cut away. 52
  mutation runs, 51 landed, 49 red. The two green ones were equivalent, because `NOT_MODELLED`
  filters what they published; with that entry removed as well, both went red.
- **Its three questions were answered the same evening, and WP-16.9 executes the answers
  (B1-B4).**
  - B1: a record with no roof form takes its style's canonical form, once the inherited roof
    records are adjudicated.
  - B2: the return fault is gated on a drawn gable end.
  - B3: the rake is drawn to The Cardboard Gable's own figures, as a judgment.
  - B4: colonial-revival's 10 in minimum for a return governs its cornice's depth.
- **Its whole build is `2 of 54 checks failed`**: 22 failed / 3,579 passed / 24 skipped.
  - 21 of the reds are on the known list by id, and the known
    `test_no_window_is_pressed_against_a_stack[candidate-cp]` passed.
  - The 22nd is `test_axis`'s proved-passage test, which reads a placement the prover returns
    FEASIBLE at 40 s. It passed eight times of eight alone, alternating the control and this tree:
    the prover band, outside the gate.

**WP-16.9 DREW THE ROOF THE STYLE'S KIT NAMES AND THE RAKE ITS KIT STATES, AND ITS FINDING IS THAT
THE RAKE HAS NO SLOPE TO RUN ALONG ON EIGHT OF THE TEN DRAWN SHIPPED PLANS WITH A GABLE END (1 Oct
2026).** Read `docs/reports/wp-16.9-the-roof-the-rake-and-the-deeper-cornice.md` before touching
`threshold.kit_roof`, `roof_form_reading`, `build/roof_vocabulary.py`, `resolve_kit.rake_at`,
`elevation.rake_for`, `rake_marks` or the cornice's minimum.
- **What it executes.** Lucas's answers B1–B30, and T1–T11, taken as recommended under his
  standing instruction of 1 Oct 2026 (*"Proceed with all recommended answers for all future
  questions in this session"*).
  - T1–T4 were put to him and still unanswered when the instruction arrived. T5–T11 were never put.
  - Every record and section carrying a T-item says which, and never that he chose it.
- **The roof (B1, B7–B9).** `build/roof_vocabulary.py` is a closed table: 51 `roof_form` ids in use,
  26 mapped onto roof.py's seven forms, 25 undrawable with a reason, each quoting its record.
  `threshold.kit_roof` reads in five states (164 nodes: kit 73, silent 58, undrawable 25,
  several 8), after the declaration and before the massing's default.
  - Several canonical forms with none side-gable draw the fallback, said (B7).
  - A fallback the kit forbids draws no roof, said (B8).
  - A ridge is read relative to the entrance (B9): good-03's side gable stood a gable end on its
    entrance face.
  - **33 records over 32 kits**, each checked independently before it was applied.
  - good-01 is drawn as a gambrel and good-05 hipped, each by its own kit. **On the code alone,
    without the records, five shipped plans would have been gambrel-roofed** (shingle-style's
    gambrel, through the cascade).
- **The rake (B3, B5, B10, B25–B30).** `resolve_kit.rake_at` reads it in eight states, and
  `elevation.rake_marks` is the one spelling the sheet and the DXF draw. The fault's own rake is
  drawn at its figures' middles, a judgment; a kit's own plain trim is drawn too, labelled measured
  where it is one measured figure (B29). An overhang stated with no member is its own state (T11):
  read as silence, it would have drawn a member the kit never stated.
- **THE FINDING.** roof.py takes a pitch only from a MIGRATED constraint. 26 of the 41 drawn styles
  have none, so their roofs judge no ridge, and the gable end has no slope for the rake. The rake is
  drawn on tidewater-georgian and good-03; the other eight say why, naming their style.
  - The cause was first worded "NO PITCH IS STATED", which is false: their kits state one in
    `roof_pitch`, which roof.py does not read.
  - `oq/the-rake-the-kit-asks-for-is-drawn-only-where-a-pitch-is-migrated`.
- **The cornice (B4)** is drawn as deep as the kit's minimum for its return: six plans go from 8.61
  or 9.57 in to 10.0 in.
- **The gambrel pitch difference passed by construction.** No node states both slopes, so roof.py
  compared its two defaults, and `test_roof` asserted the pass. It is unjudged now.
- **The package's own pre-commit runs missed four red census tests.** `TestTheGableEndCanDisagree`
  drove its forbidden-return branch through good-05, which B1 hips; a fifth stayed green on a clause
  it no longer reached. They took the census tests by name, not the file whole.
  - The tests are re-cut onto good-05 declaring a side gable, and every one asserts that its face is
    a gable end.
  - **A test whose subject the package moves can go red for that reason, or green for nothing.**
- **The roof plan and the model say where the roof stops.** The roof plan says the roof is drawn
  to the gable wall, because the roof record states no rake past it. It claims no rake, because a
  kit may keep the edge flush. The model names the rake as not modelled only where the elevation
  draws one.
- **What moved, against `54f7e33`:**
  - 104 of 208 sheets;
  - 2 of 3,273 verdicts, both on good-05;
  - family-georgian's fourth candidate, five-part-palladian → centre-passage-single-pile, by R13's
    tie-break -- undoing the move WP-16.5 made on the same key, which no record had said (WP-16.8);
  - the census +60 rows, all agreeing, with no known disagreement moved;
  - the asset manifest +160 records, 80 pairs over 23 nodes;
  - FORBIDDEN_RATCHET 679 → 680 (B30).
- **The test count is 3,778 against 3,625, reconciled by name**: 155 added and 2 re-cut away.
  67 mutations, all landed and all red.
- **Its whole build, on the code commit `9d37872`, is `2 of 54 checks failed`**: 25 failed / 3,726
  passed / 27 skipped.
  - **Four reds were its own**, all in `tests/test_render_profile.py`. The manifest was regenerated
    without re-running the asset-fault join, and the file's counts had not moved.
  - `aecc988` writes the join (42 links on 40 of the new records) and re-pins the counts.
  - **Two more counts had passed for the wrong reason**: 322 recorded links and 189 linked assets,
    now 364 and 229. **A count of what is recorded cannot see a join nobody ran.**
  - 19 of the 22 known ids are red. Two more reds are prover-band rows of the composer's candidate,
    not on the list; alternating runs reproduced their state on the control.
  - **The candidate's two window-against-a-stack rows are could-not-evaluate now.** B1 hips the
    candidate, and the placement refuses its end stacks (B14). **The known list for the rest of
    Phase 16 is 20 ids.**

**WP-16.6 SEATS EVERY WINDOW AT LEAST THE WIDER WINDOW'S WIDTH FROM THE NEXT, AND ITS FINDING IS
THAT THE FLOOR HOLDS THE SHUTTERS: WINDOWS REFUSED THEIR LEAVES WENT FROM 193 TO 1 (1 Oct 2026).**
Read `docs/reports/wp-16.6-the-pier-and-the-axis-below.md` before touching `openings._place_windows`,
`_seat_line`, `_assign_axes`, `build/window_pier.py`, `elevation.window_piers` or census V26.
- **What it executes.** R5, R5a, R5b, R6 and R6a. U1–U4 were taken as recommended under Lucas's
  standing instruction of 1 Oct 2026 and never put to him; each is said where it is executed.
- **`build/window_pier.py` is the one reader** of the floor (the pier fault's own 1.0 x the wider
  window), the aim (sash-light's 1.4 x, where it is delivered: 53 of 164 nodes) and the five
  licensed styles. The placer, the composer's cap and census V26 read it. V26 reads the fault file
  itself, so that it does not agree with what it checks.
- **The placer seats each face line from its centre out,** whichever rooms are behind it. The
  centre is the entrance door's axis on the entrance front, and the face's centre elsewhere.
  - Aligned upper units go first, exactly on the axis below or refused (`rule: alignment`).
    *(Corrected 2 Oct 2026, WP-16.8: no ruling said so, and it ran R5a backwards. One queue by
    distance from the centre now, each aligned unit at its axis.)*
  - The rest take the floor, and the aim where it costs no later window.
  - A unit that cannot keep the floor is refused by name (`rule: pier`).
  - The licensed styles keep the old foot, verbatim. Plan schema 0.13.0.
- **The pier fault had never run.** Its primary read `adjacent_opening_width_in`, which nothing
  supplies. It reads the drawn pier now, glass edge to glass edge, and is gated on a pier being
  there.
- **What moved, against `bb3c6de`:**
  - piers under the floor 24 of 35 → 0 of 24;
  - window units placed 98 → 85: 11 refused for the floor and 2 for the axis below;
  - 12 of 3,273 verdicts (the pier fault on 11 plans; Tidewater's `even-bay-front` cleared);
  - 77 of 208 sheets;
  - the census: no pinned disagreement moved;
  - **the Georgian brief's second house is five-part-palladian now.** The movement is the
    placer's, measured by shimming the composer's cap back.
- **THE FINDING.** A 1.0 x pier holds both neighbours' half-width leaves exactly, so R5 removed
  almost every leaf refusal WP-16.7 was planned to order. Re-derive WP-16.7's figures on this
  placement before starting it. *(Done by WP-16.7, 1 Oct 2026: 206 leaved windows, 1 refused.)*
- **Raised, each taken as recommended and left open:**
  - `oq/the-centre-holds-and-refuses-a-window-the-floor-would-seat`: 7 of the 16 units refused
    for the floor would stand if the inner window moved;
  - `oq/the-even-bay-fault-judges-the-drawn-parity-of-an-incomplete-front`: the fatal flipped both
    ways on one record;
  - `oq/the-wall-at-the-corner-is-ruled-by-nothing`.
- **Two census specimens ran out and are driven now.** V22's shutter refusal and the scene's
  refused leaf had no shipped instance left. That is WP-14.3's *a check can lose its population to
  the fix it guards*, met again.
- **The mutation pass found a defect of the package's own.** The elevation's withheld dict began
  `if withheld:` and read the upper storey's key. A two-storey front with a glassless pier raised a
  KeyError, which no shipped plan reaches. 8 of 38 guards were blind on the first sweep; all 40
  runs are red now.
- **The test count is 3,827 against 3,778, reconciled by name**: 49 added, none removed.
- **Its whole build is `2 of 54 checks failed`**: 21 failed / 3,779 passed / 27 skipped, and three
  could not be evaluated (no `dist/`; the DXF and IFC selftests, both shipped plans refused).
  - 19 of the reds are on the known list by id.
  - The other two, and the one known id that went green, are all `candidate-cp` rows of the gate.
    Run alone, three rounds each alternating the control and this tree, both trees fail the same
    five `candidate-cp` rows and pass the sixth: the prover band.
  - **The candidate is a different house.** The cap reads the floor, so the Georgian brief's
    leader gains a window on two walls (breakfast E 2 to 3, landing N 1 to 2). The report's draft
    called the leader unchanged, true of its parti and false of its record.

**WP-16.7 HANGS THE LARGEST SET OF SHUTTERS THAT CAN ALL BE HUNG, AND ITS FINDING IS THAT THE PIER
FLOOR HAD LEFT IT NOTHING TO CHOOSE: 0 OF 208 SHEETS MOVE (1 Oct 2026).** Read
`docs/reports/wp-16.7-the-largest-set-that-can-all-be-hung.md` before touching `elevation._clearances`,
`_hang`, `composition_centre`, `axis.MIRROR_TOL_FT` or census V27.
- **What it executes.** R7. U5–U7 were taken as recommended under Lucas's standing instruction of
  1 Oct 2026 and never put to him:
  - U5: where no largest set is symmetric, the fewest mirror pairs broken;
  - U6: where the ruled keys tie, the order along the face, a key for determinism alone, said on
    the sheet;
  - U7: a bound of 16 windows per group, past which the pairs are refused as composed and say so.
- **A leaf over an opening or past the corner is refused first, as before. Leaf against leaf is a
  choice.** `_hang` takes, in order:
  - the most windows;
  - the fewest mirror pairs broken, within `axis.MIRROR_TOL_FT`, lifted out of `axis.mirror`;
  - the windows nearest the entrance or the face's centre (`composition_centre`; a garage door is
    no entrance);
  - then the order along the face.

  A refusal names only neighbours whose leaves are hung, and every contended window carries
  `shutters_decided_by`.
- **Nothing moved:**
  - 0 of 208 sheets and 0 of 3,273 verdicts;
  - no pinned census disagreement;
  - both briefs' composer records, byte for byte.

  The question's figures re-derive as 206 leaved windows and 1 refused: a corner on good-05 that
  every set refuses (`oq/the-wall-at-the-corner-is-ruled-by-nothing`).
- **What R7 does where pairs contend** was measured by laying it over the placement before WP-16.6.
  It refuses 111 of 255 there, against 193, and breaks ties on 43 sheets (outward 162 windows,
  symmetry 2). An independent exhaustive count agrees on both figures. All 39 mirrored groups of
  four were hung symmetrically; their windows record `outward`, the key that chose among the
  symmetric sets.
- **A string constant in `elevation.py` is a claim about the kit.** The fourth key was first named
  `order`. `check_research.generator_read_slots` reads the file's string constants as the slots it
  reads, and `order` is a slot, so `plate_review` reported three new N0 rows. It is `face-order`.
- **Census V27 (76 checks)** holds a leaf refused for a leaf to a leaf the sheet draws, and the
  order line to the record both ways. Its first population was empty on the corpus, so the refusal
  is driven.
- `oq/a-leaf-refused-for-a-neighbour-that-is-itself-refused` is CLOSED.
  `oq/the-shutter-fault-clears-on-the-rhythm-while-the-sheet-refuses-the-leaves` carries a dated
  re-derivation: 37 refused pairs over 60 windows is now 1 over 50, and the fault still clears on
  all ten plans.
- **The test count is 3,843 against 3,827, reconciled by name**: 18 added, and 2 re-cut under new
  names. 20 mutations, one blind on the first sweep; re-run on the final code, 20 of 20 are red.
- **Its whole build is `2 of 54 checks failed`**: 20 failed / 3,795 passed / 28 skipped, every red on
  the known list by id and none new, and three could not be evaluated (no `dist/`; the DXF and IFC
  selftests, both shipped plans refused). The server suite is 418 passed / 16 skipped, and the app
  suite 764 of 764.

**WP-16.8 AUDITED PHASE 16, AND ITS LARGEST FINDING IS THAT THE PLACER RAN R5a BACKWARDS IN AN ORDER
NO RULING STATES (2–3 Oct 2026).** Read `docs/reports/wp-16.8-the-audit-of-phase-16.md` before
trusting a figure Phase 16 published. Five auditors worked `e604955`: four read and one mutated, each
in its own tree, and every finding was reproduced before it was touched.
- **The one queue (A1).** WP-16.6 seated every aligned upper window before every other unit, which no
  ruling states and which ran R5a ("the centre holds") backwards: on the spec Colonial's upper front
  the unit nearer the centre was refused for the aligned outer one. One queue now, nearest the
  centre first, each aligned unit at its axis. That executes R5a with the ruled "read together"; the
  tie-break between equidistant units (U13) and the hyphen's own centre (U12) are readings, taken as
  recommended under Lucas's standing instruction of 1 Oct 2026 and never put.
- **What was fixed, among sixteen blocking rows:**
  - R4's fourth state, documented as unreachable, decided the pier fault on 7 of 16 plans (A2 = B3);
  - every rake reason said a rake is drawn, on the 8 of 10 gable-end plans that draw none (A3);
  - R3 did not reach the sash's light pattern (A4);
  - a dated row read on an undated house became a measured zero and decided verdicts on all 13
    composed Georgian candidates (B1, U15);
  - the pier fault was judged on the placer's own refusals (B2, U8);
  - B9 turned good-03's ridge and not its height, so three surfaces drew 2.42:12 under a 5.0:12
    label (C1);
  - a side gable entered on the west or east refused its stacks (C2);
  - the exterior-stack ban reached three surfaces and not the roof, the roof plan or the scene (C3);
  - the bench called every partly refused window "crowded" (C4);
  - seven roof records carried T5's choice under one of Lucas's answers (D1);
  - five guards that could not fail (E1–E5).
- **Found while attributing the audit's own movement (F1–F3), and by its whole build (F4).**
  - C6's own fix named a belt course on six one-storey houses, found only by diffing each moved
    scene against the control. `elevation.band_marks` is the one answer now.
  - **The CAD elevation has drawn no water table and no belt course since WP-5.1 wrote it**, a row
    WP-15.8's audit deferred. It draws both from `band_marks` now.
  - The water table's top stands above the floor its doors open from on every drawn plan:
    `oq/the-water-table-stands-above-the-floor-its-doors-open-from`, raised and not fixed.
  - **The audit's own pier drive patched a reader before its solve, with no private cache.**
    `test_determinism.py` reads every test file's source, so it convicted the drive in the whole
    build; no targeted run had included it. It is WP-14.33's trap again, and the fix is the same
    private cache.
- **U8–U15 were taken as recommended under Lucas's standing instruction of 1 Oct 2026, never put.**
  Report §III lists each with where it is executed.
- **Deferred:** B7, the shutter fault's constants, is
  `oq/the-shutter-fault-clears-on-the-rhythm-while-the-sheet-refuses-the-leaves`. B8, the census's
  reach, is `oq/the-census-sweeps-every-style-over-one-dated-side-gabled-house`.
- **What moved, against `e604955`:** 75 of 208 sheets (44 CAD elevations, 12 scenes, 9 sections,
  6 sheet elevations, 4 plan sheets); 13 of 3,273 verdicts; both briefs' returned sets unchanged;
  the census at 31 known disagreements, with one figure re-pinned (V19, good-03's ridge, C1).
- **37 mutations of this package's guards, all red in the end.** One was blind on its first run:
  B5's, because good-05, the corpus's only hipped house, has a kit that forbids its return.
- **The test count is 3,886 against 3,843, reconciled by name**: 48 added and 5 re-cut away. The app
  suite is 766.
- **Its whole build is `2 of 54 checks failed`**: 22 failed / 3,836 passed / 28 skipped, with three
  checks could-not-evaluate (no `dist/`; the DXF and IFC selftests, both shipped plans refused).
  - All 20 known ids are red.
  - The other two are this package's own, fixed (F4), and a prover-band row (`careful-cp`'s bearing
    line), which passed six times of six alone, alternating the control and this tree.
  - The server suite is 418 passed / 16 skipped, and the app suite 766 of 766.
  - The walk is 702 green, none failed, and the same six could-not-evaluate as at WP-15.8's close,
    word for word.
- **The plates were re-probed at 00:35 UTC on 3 Oct, and all eight hosts still answer 403.**
- **AND FIVE MORE AUDITORS TOOK THE AUDIT'S OWN DIFF (`e604955..6873f91`), AND THE ONE BLOCKING
  DEFECT THEY FOUND IS OLDER THAN THE PHASE (3 Oct 2026).** Read the report's §X before trusting a
  figure this entry gives. **Every IFC this system writes stood its two roof planes at 3.2808 times
  their coordinates**: `export_ifc._place_rotated_x` and `_place_rotated_y` read feet as metres, so
  good-03's roof stood 50 ft above the house. The audit of Phase 14 (`b76e24e`) fixed that scale error
  in `_placement` and missed the two rotated placements beside it, and its guard read spaces, storeys
  and openings and no roof slab. `_place_matrix` is the one call that states the unit now, and every
  roof plane is held between its own eave and ridge on every exported plan.
  - **31 of auditor E's 97 mutations of the audit's own fixes were blind**, two of them on blocking
    fixes: C1 on the section's DXF, and A3's rake reasons. Almost every one was the second surface or
    the second branch of a fix whose first was red. All 31 are red now. This pass's own guards took
    114 mutation runs: 112 red, and 2 proved equivalent.
  - **Two guards' references were the functions under test.** The DXF's bands were held to
    `band_marks` and the shutter leaves to `shutter_leaves`, which both surfaces draw from: WP-14.2's
    R4 trap, met twice in one package. Each reads the sheet's own ink now, through the plate's frame.
  - **A second occurrence of U15's class, in the lights (U16).** An undated house was drawn at
    sash-light's 1700-1760 band by default, and `muntin-wider-than-its-date` (serious) convicted
    good-03, bad-03 and all 13 composed Georgian candidates on it. The five light figures are
    withheld on an undated house now, taken as recommended under Lucas's standing instruction of
    1 Oct 2026 and never put. Its scope is measured: the head radius, the composition width and the
    sidelight width do not move with the date on any undated drawn plan.
  - **Worth fixing, among ten more:**
    - a hip deeper than it is wide ran its ridge along the shorter side (3 of the 110 composed
      Georgian roofs);
    - a gambrel's two profiles were swapped, the break drawn on its long face;
    - the DXF drew the water table through the sidelights the sheet's glass hides, and the roof
      plan's DXF printed none of its notes;
    - the section's T3 line and the sheet's rake note ran off the canvas;
    - the return's standing reasons said a return is drawn, on the 8 plans that draw none;
    - the belt's figures reached the critic on one-storey houses, its projection an invented 1.0;
    - the bench counted each plate's window refusals twice.
  - **Found by the fixing:**
    - a spared style's refusal was worded before the window that took its wall was known ("the wall
      is shorter than the window", of two 3 ft windows on a 9 ft wall), pre-existing since WP-16.6
      and reached by no shipped plan;
    - **three of this pass's own guards were judged nowhere CI runs.** CI has ezdxf and not
      ifcopenshell, and an ifcopenshell skip sat over X1's library-free source test and ahead of two
      DXF halves. Each is moved or split by the library each half needs; no older test has the shape.
  - **Deferred, each with its reason:** whether a house carries shutters reads no date
    (`oq/a-shutter-row-is-read-at-no-date`, raised); a declared `roof_form` is passed raw past the
    closed table (amended into `oq/a-bare-gable-row-names-no-orientation`); the gablet and a
    gambrel's rake (two questions amended); the frieze's shared `wtm` class.
  - **What moved, against `6873f91`:** 71 of 208 sheets, every one attributed (7 sections by one
    wrapped line, 18 E and W sheets re-wrapped, 44 elevation DXFs in their masks alone, good-01's
    section and scene by one word); 25 of 3,273 verdicts, all U16's; both briefs' returned sets
    unchanged; the census `--diff` NEW 0, FIXED 0, MOVED 0.
  - **The test count is 3,955 against 3,886, reconciled by name**: 71 added and 2 re-cut away, the
    two gambrel tests X11 corrected. The app suite is 767.
  - **Its whole build is `2 of 54 checks failed`**: 24 failed / 3,901 passed / 28 skipped, with three
    checks could-not-evaluate (no `dist/`; the DXF and IFC selftests, both shipped plans refused).
    - 19 of the 20 known ids are red.
    - Three reds were this pass's own, each fixed on the final tree: the two tests that read the open
      tally, and `test_plan_validator`'s spec-Colonial counts, a pin U16 moved that the package had
      not re-pinned (serious 57 -> 56, minor 80 -> 79, both U16's rows). It had re-pinned the same
      plan's finding digest and missed this neighbour.
    - Two are prover-band rows, and so is the known door row that passed: run alone, three rounds
      alternating the control and the final tree, the two agree row by row.
    - The server suite is 418 passed / 16 skipped, the app suite 767 of 767, and the walk 702 green,
      none failed, with the same six could-not-evaluate as at WP-16.8's close, word for word.
  - **The five reports were reconciled against §X the same evening (§X.11)**, and every finding has a
    recorded outcome. Three sub-items had none, and none is a defect in the code:
    - E's "one spelling" for the bands, refused: the guard's reference would become what both
      surfaces draw from;
    - two prover tests in `tests/test_element_awareness.py` stop on wall-clock time, at 25.2 s and
      15.8 s of their 30 s alone. They are older than the phase; a deterministic budget is named as
      follow-up work. **A red there under load is the budget, and it is not this branch's;** *(Corrected 4 Oct 2026, §X.12: the follow-up is done. All eight test-built solves are bounded by deterministic time through `conftest.deterministic_solver`; under load the old code failed 4 of 6 and the new passes all.)*
    - D8's class, swept: no second occurrence.

**A CLICK ON A CANDIDATE ONLY SELECTED IT, AND THE BENCH KEPT AN EXAMPLE THE JOURNEY CALLED "THE PLAN"
(15-16 Oct 2026).** Read `docs/reports/the-candidate-click-and-the-stale-bench-2026-10-15.md` (its §VII is
the adversarial audit of the first pass, and what it forced) before touching the Candidate Set's selection,
`journeyState`'s candidates step, `candidateStanding.js` or the refused tally. Lucas picked the candidate
they preferred, expected the drawings, and got `Plan refused · 0 fatal`, Drawings and Export
`blocked: refused`.
- **Two roads end on that screen.** The bench keeps its record across a whole compose, so a stale example
  was "a plan on the bench" and Next led to it; and a candidate opened on the bench can be refused there,
  with no fatal finding. The candidates step now proceeds only for a plan opened from THIS compose
  (`planFrom.kind === 'candidate'`, the session's job) **and, where a candidate is picked, only for the one
  picked** (`planFrom.n`; `journey.pickedCandidate` is the one reader of the pick, and `App.jsx` and
  `JourneyBar.jsx` both pass it).
- **"0 fatal" and "may be drawn" are two measures.** A fatal is a finding; a refusal is a hard fact of the
  type the placement did not hold (bearing, stacks, tiling). One run on `family-georgian` (revision loop on,
  `auto`): **all four composed candidates were refused at compose, two of them with no fatal finding**; a
  second compose by an auditor refused 4 of 4 again with a different set. The set is not reproducible. The
  "on the bench" column of the report's table is an evaluate WITH two corrective rounds, which is an example's
  or a paste's route; a candidate opened from the set is evaluated with none.
- **`refused: null` IS THREE THINGS, AND THE FIRST PASS READ THEM AS ONE.** A candidate the placed loop judged
  and did not refuse; one nobody asked (the declared first pass writes `None` on purpose, the set's revise
  budget may not reach it, a `revise: false` compose never places); and one whose verdict this app cannot
  read. `candidateStanding.standingOf` is `refused` | `placed` | `unjudged`, and unjudged is a link that says
  it may be refused, never "open". The same audit found the all-refused set a dead end (the instruction
  "open a candidate" could not be followed: the reasons say so now), the open act unguarded (no `catch`,
  and the server forgets a compose), and a refusal invisible on the counts line where "fatal 0" is read.
- **A GUARD THAT READS A COMPONENT'S SOURCE FOR A FEW TOKENS DOES NOT HOLD ITS CONDITIONS.** Five of 41
  mutations of the surface's conditionals (the tally, the error line, the failed-open branch, the column's
  refused mark) passed the first pass's tests. The decisions are in leaves now (`selectionView`,
  `setStanding`, `tallyView`) and unit-tested, the joins are pinned, and the walk drives the refused branch
  by rewriting the job on its way to the page (**the real compose cannot be made to refuse, and its loop-off
  candidates are all unjudged, so the walk's first check read `want open` against a set with nothing
  refused**). App suite 767 -> 786, reconciled by name.
- **RULED AND EXECUTED THE SAME DAY (16 Oct 2026), AND THE SECOND AUDIT FOUND WHAT THE EXECUTION LEFT
  (report §VIII and §IX).** Lucas answered four direct questions as recommended: a refused candidate
  **ranks last within equal judged fatals** (`compose.rank_key`: judged fatals, then the placement's
  standing, drawable < not yet placed < refused, then the unjudged fatals, then the score; the middle tier
  was put to them afterwards and **kept**); it **stays unopenable** (WP-13.4's refusal to draw stands, the
  route's docstring says what the surface says); **plan ids are not changed**, an evaluation is keyed to
  where its plan came from (`journey.js::originKeyOf`, `stampEval`, `evalIsOf`, `answerIsForHere`); and
  **the assistant is told** a house is refused (`rail.py`, one sentence, nothing passed through).
  - **One blocking finding, and it was the register's.** CLAUDE.md's open-question list and entry count
    were not updated for the questions the work closed and raised, so the test that derives them from the
    register was red. `check_ids` and `check_counts` came back green with that test red.
  - **The surface re-ranked what the composer had ranked.** `candidateOrder.js` has its own comparators and
    the default is "highest score first", so the refused top scorer led the columns the composer had put
    it last in. All three orderings read the standing now, and `tests/fixtures/candidate_rank.json` is the
    one table of rankings the composer and the app are held to, through the real card adapter.
  - **The Python reader of a refusal was laxer than the app's.** `compose.reads_as_refusal` is `readRefusal`'s
    test over `typefacts.REFUSAL_KINDS`, named once in the leaf that mints them; `rail.py` reads the same
    list and the type's four fact names (`typefacts.FACT_TITLES`) live, and holds no copy.
  - **A late answer was filed against the wrong house.** `seq` advances when the NEXT request starts, 400 ms
    after an edit and not on opening another house, so an answer for the old house landed on the new one
    and the bench drew it until its own run. `answerIsForHere` drops it, and every reader of the shell's
    evaluation is handed `lastEvalHere`. The browser walk does not drive the late answer; the decision is
    a pure function and the join is pinned in order.
  - **`clearPlanFrom` clears only an origin that names the plan being loaded.** An undo back to a house with
    a different id keeps its origin. The same-id case, undo across a load of the same parti from a later
    compose, restores the record and not its origin: ruled **leave it**,
    `oq/an-undo-across-a-document-change-restores-the-record-and-not-its-origin`.
  - **Mutation counts, honestly.** The first execution note said 15; it was 14 distinct. This round's
    guards took 44 mutations: 42 red on the first run and 2 blind, each given a test and re-run red. The
    blind ones were again the second reader and the join: an id comparison only two origin-less houses
    expose, and the assistant's server widening a list it was meant not to hold. (The census of
    `planDoc.load(` was a text match an alias walks round; its second guard is driven by three alias
    mutations.)
  - **THE CI RUN OF PR #42 WAS RED IN FIVE PLACES AND THREE OF THEM WERE FIXABLE (16 Oct 2026).**
    Run 159 on `20b7971` failed shards 1, 3, 4 and 5 and the workbench job. Shard 5 read 19 failed
    and shard 3 one, and shard 4's only red was `check_partis.py`. The 20 test ids are exactly the
    known 20 (the 18 `tests/test_sheet_coherence.py` gate rows, `tests/test_solver.py`'s half bound
    and `tests/test_parti_composability.py`), compared by id with the control and with a clean-worktree
    `check_all` of the same commit (20 failed / 3,847 passed). Nothing in them is this branch's, and
    none is made green here: the gate rows are the Phase 13 gate, red by design, and the other two
    are one finding through two readers (`check_partis.py` and its test) and the half bound this
    file records as not loosened. The finding is
    `oq/a-side-hall-front-is-convicted-by-a-band-written-for-centred-fronts`. Making them green means solving Phase 13 or
    weakening a test, and the first is not this package's and the second is forbidden.
    - **Shard 1: `check_frontend.py` read COULD NOT EVALUATE on every corpus run**, because
      `workbench/app/dist/` is gitignored and the shard has none, and the job's allowlist rightly
      refuses an unjudged checker. The shard that holds the unit now builds the app first (asked of
      `check_all.py --list-units`, never named by number, so a rebalance carries the build with it),
      and removes `node_modules` again before the checks run, because `node --test workbench/app`
      is run with no install on purpose. Judged locally on a fresh bundle: entry 673 KB against its
      ceiling, three.js and both tiers kept out of it, 252 glossary definitions in no chunk.
    - **THE WALK'S THREE ⑩ PLATE-LABEL CHECKS FAIL ONLY WHERE THE FACE LOADS, WHICH IS CI AND NOT A
      MACHINE WITH NO NETWORK.** They read `getBBox`, which is the face's line box: EB Garamond's is
      1.325 em (13.91 px for a 10.5 px line), and the plate set its rows 13 px apart. Every numeral
      stack, letter label and zone string overlapped its neighbour by 0.7 to 1.1 px, 41 pairs on the
      trim-classical plate, in the plate's own layout and not in the check. The page asks Google for
      the faces and a container with no route to Google falls back to a serif with a 12 px box, so
      the walk was green there and **the recorded "walk green" figures of earlier packages are
      statements about the fallback face**. Reproduced by answering those requests with the
      `@fontsource` files. `LINE_PX` is derived from `LINE_BOX_EM` (1.33, the measurement rounded
      up) and is 15; two guards in `assemblyPlan.test.mjs` hold every row to the face's box (five
      mutations, five red). The whole walk with the faces injected: 724 ok, 0 failed, the same six
      could-not-evaluate. **To read a walk the way CI does, give it the faces.**
    - **The atlas ring count was a band struck on one pane's shape.** `30 <= rings <= 120` read 29 in
      CI and 33 here. The viewBox takes the pane's own shape, so the count moves with the window
      (10, 16, 4, 12 and 7 at five sizes), and the walk now asserts the property the band stood for:
      the plate draws exactly the rings of the coarse tier whose recorded box meets the viewBox the
      page carries. Held at five shapes, and red under two cull defects. **Why CI's pane differs is
      not established**, and the webfonts were tried and do not move it:
      `oq/the-atlas-pane-is-a-different-shape-in-ci-than-in-a-local-walk`.
    - **THE WORKBENCH JOB IS STILL RED AND THE WALK'S EXIT 3 IS OLDER THAN THIS BRANCH (16 Oct 2026).**
      With the plate and atlas failures fixed the walk reads 0 failed and six could-not-evaluate, and
      `walk.sh` turns the walk's own "an unjudged walk is not a green one" into exit 3. Main's run 116
      (20 Sep) ended the same way with four unjudged; every later main run failed on the plate checks
      first, which is why it was not seen. **Ruled by Lucas, 16 Oct 2026: leave it red.** The six are
      real gaps (no drawable record places a stack or a stoop, good-03 returns no
      `date_of_representation`), and an allowlist would leave six guards permanently unjudged in CI.
    - **THE SIDE-HALL FRONT WAS TAKEN AS A WORK PACKAGE, BUILT, MEASURED ON TWO PIPELINES AND
      WITHDRAWN; THE CHECK'S INSTRUMENT WAS THEN CHANGED BY RULING (16 Oct 2026).** Read
      `docs/reports/the-side-hall-front-is-the-placers-2026-10-16.md` before touching
      `partis/side-hall-townhouse.json`, `check_partis.check_composability` or a window count.
      Stating the type's three upper bays in the parti (a quoted basis, a plan field that keeps a
      stated count through `derive_openings`) moved the check 1 -> 0/2 -> 0 and the product to its
      own new fatal: **the one variant that clears the check is convicted by the product.** Nothing
      in the parti, the schemas or the composer is changed. The check never named the parti to the
      placer, so it judged a house on the placer's 10 ft module where the product builds on the
      diagram's own 8 ft one, and on the product's house the fault is not failed but unevaluated
      (*the upper storey draws no opening on the entrance front*).
      - **Ruled by Lucas, 16 Oct 2026, and executed:** `check_composability` names the parti, and an
        unjudged FATAL fault of the parti's own (differential against the control, which has none of
        its own) is an error that is not counted composable. `plan["parti"] = pid` alone would have
        turned 20 of 21 into 21 of 21 by making the fault unjudged: **do not add it without the
        second half.**
      - **The catalogue reads 19 of 21 composable, with two parti unjudged**:
        `side-hall-townhouse` (`even-bay-front`) and `cape-central-chimney` (`chimney-omitted`,
        which `roof.py` cannot judge because it models gable-end stacks only, and which
        `test_an_unmodelled_chimney_is_unjudged_not_absent` pins as the correct state). The second
        was not in the question Lucas was asked, and is listed because the ruling said any. Neither
        clears by editing the diagram: the side-hall needs a placer that composes a front, the cape
        a roof that models a central stack.
        *(Corrected 30 Oct 2026, Phase 17: still 19 of 21 and two errors, but the side hall is
        JUDGED and convicted again, "1 against between 3 and 7". TWO changes each suffice: ruling 5
        re-filed its bath-over-powder claim as `wet_stack_with` (so `geometry.bias` stopped pulling
        the bath over the powder room), and the type pass resized the house; only both undone gives
        back the unjudged verdict. This parenthetical first named ruling 5 alone, which the audit of
        Phase 17 re-measured in four cells; the question carries the table.)*
      - The report's first draft, a PR comment and a commit message said the product builds "3 bays
        at 8 ft" against the check's "4 at 10"; the columns were on different lots. The module is
        the difference, and the report's section VII carries the correction.
      - 11 tests in `tests/test_parti_check_judges_the_product_house.py`, eight mutations, all red.
        The known list is still 20 ids; `check_partis.py` now has two errors, not one.
  - **App suite 816 (13 added, 1 re-cut), Python 3,995 in `tests/` (38 added) and 467 in the server suite (2 added), reconciled by name against `e048a89`.**
  - **Still open, and named:** the composer returns sets in which nothing may be drawn
    (`oq/the-composer-returns-sets-in-which-nothing-may-be-drawn`; *closed 29 Oct 2026 by the drawable
    candidates' Phase 17 pool-fill, ruling 3, and that tranche's first drawable composed houses*). The
    journey bar's Next wrapping onto a second row at narrow widths
    (`oq/the-journey-bars-next-jumps-rows-when-the-strip-wraps`) is CLOSED by the Workbench's Phase 17,
    which retired the bar into the sidebar's spine.
    The parti check judging a house the product does not build is
    `oq/the-parti-check-places-a-house-the-product-does-not-build`.

**PHASE 15 — THE PLATES DRAWN — IS OPEN, AND FOUR OF ITS EIGHT PACKAGES WAIT ON THE NETWORK
(27–28 Sep 2026).** Lucas reviewed the drawn Tidewater front and found four defects:
- no concept of how close a window may stand to a door;
- the exterior chimney stopping partway down the roof instead of running to the ground;
- the cornice drawn as a flat band;
- a Gibbs Ionic capital that "bears absolutely no resemblance to the actual Gibbs ionic".

He asked for the plates and the SVGs compared side by side, with an overlay. **The plates are
unreachable**: archive.org, both Wikimedia hosts, loc.gov, HathiTrust, Google Books, the NYPL and
the Met all answer `CONNECT tunnel failed, response 403`, re-probed on 28 Sep. So:
- WP-15.1 through 15.4 (fetch, overlay, Gibbs Ionic, the other capitals) are BLOCKED;
- WP-15.5 through 15.7 (the stack, the pier, the cornice) need no plate and went first;
- WP-15.8 audited all three (28 Sep), and the phase's plate-free half is complete.

`PLAN-OF-ACTION.md`'s Phase 15 section carries the refusal verbatim. **The capital's defect is in
the RECORD, not the drawing**: the schema reads an assembly bottom to top, and Gibbs's capital lists
the volute first, so the volute is drawn at the bottom. Do not reorder it without the plate. That
would be a figure laundered as measured.

**WP-15.5 DREW THE EXTERIOR STACK FROM GRADE TO CAP, AND THE SHEET'S OWN COMMENT HAD SAID IT DID FOR
A MONTH.** Read `docs/reports/wp-15.5-the-stack-stands-on-the-ground.md` before touching a stack.
- `elevation.stack_marks` is the one spelling, and both the sheet and the DXF read it. **The DXF
  elevation had drawn no stack on any face since the day it was written.**
- A stack the house hides still stops at its roof line: the far one on a gable face, and any
  interior one.
- The breast at an exterior stack's foot is stated by no record, so each stack goes to the ground
  at its own 22 in judged square, and the legend says so:
  `oq/an-exterior-stacks-breast-and-shoulders-are-stated-nowhere`.
- **The census could not see the change: 0 rows moved**, because V17 held a stack's square and top
  and never its foot. **V23 reads the foot and X3 holds the DXF to the sheet.** The census is 71
  checks now.
- Of the 128 sheets `render_digest.py` hashes (`tests/render_digest.py` since WP-15.8), the
  stack moved 4, the Tidewater elevations. The words below moved 23, and every one of those
  moved in its legend words alone. That is why a
  grounded stack's left margin is taken in whole pixels and the frame origin stays an integer.
- **And it made the sheet stop saying one reason for three.** The elevation used to name every
  opening it could not draw "THE PLACER OR A STACK REFUSED THEM". On the tagged Tidewater front, five
  of the eleven stand on the WING's face. Every refusal now carries a `cause` from
  `elevation.REFUSAL_CAUSES`, and the sheet says each cause for the openings it is true of.
- **`elevation.main_block_note` says the elevation is of the main block**, on the sheet and in the
  DXF, wherever the placement sets a massing element beside it. On that plan the hyphen stands in
  front of the west stack from the south, and the dependency does from the west.
- **The test count is 3,250, against the merge's 3,240, reconciled by name**: ten tests added, none
  removed.

**WP-15.6 RESERVED THE WALL BESIDE THE DOORCASE, AND PUT THE WALL BETWEEN TWO WINDOWS TO A RULING
(28 Sep 2026).** Read `docs/reports/wp-15.6-the-wall-beside-the-doorcase.md` before touching the
placer's windows, the entrance composition or a pier.
- **The placer reserved the entrance door's LEAF and a foot either side, and the elevation drew the
  doorcase round it**, so the Tidewater passage window stood 4.98 in from the casing. The corpus
  states the rule in facade-classical: the composition *"is not allowed to touch the flanking
  windows"*, and the residual wall each side *"should not fall below about half the ordinary pier"*.
  `openings._reserve_doorcase` reserves the doorcase's run and that floor before a window is seated.
- **`build/doorcase.py` is the one spelling** of the composition, the entrance door, the stated bay
  and the floor, for the placer and the elevation. It is a leaf because `elevation.py` loads
  `geometry`, which loads `openings`. **The placer reads the elevation's OWN rules** (its gate, its
  face-coordinate element test, the widest door, no doorcase round a garage door), and a test holds
  the two to one door on every plan.
- **The floor is judged only where a parti states the bay.** On the fifteen plans that name no parti
  the bay is the placer's own 10 ft, and the sheet and the DXF say the wall beside the doorcase is
  NOT JUDGED rather than measuring it against a default.
- **One window moved, on one plan, and 3 of 128 sheets.** Room geometry, fixtures, furniture and the
  stair are byte-identical on all sixteen, and the openings and sheet digests were re-pinned per plan
  on harnesses proved against the parent. **CORRECTED 28 SEP 2026 (WP-15.8's audit, report §V):
  4 sheets moved** -- the fourth, `spec-builder-colonial/elev-N`, gained its NOT JUDGED line and was
  never looked at, because the model-space diffs were taken on the Tidewater sheets. **And "one
  window on one plan" is true of the SHIPPED plans only**: `plan_check`'s elevation layer places every
  composed candidate, so the reservation newly refuses 5 windows over the 13 family-georgian
  candidates and the composer's returned set changes, the native diagram leaving it. On CP the
  passage window is refused outright, so the 33.01 in is the heuristic's.
- **Census V24 reads the ink and holds the legend both ways** (72 checks). It disagrees on 43 of 43
  rows on the parent's code.
- **DECISION 4 CAME BACK WITH THE SIDELIGHTS.** The six V2 rows WP-14.6 said had left *"for the wrong
  reason"* are back, because the wall beside the door is there now: V2 15 -> 21, known
  disagreements 46 -> 52. The Tidewater front draws sidelights its kit forbids, and that waits on
  Lucas.
- **The pier between two windows is NOT ruled**: packs 1.2 to 2.0 (1.4), the Georgian kit's editorial
  0.6 to 1.0, the fault's 1.0. The placer keeps its foot, and 24 of 35 drawn window-to-window piers
  stand below the fault's own floor, while the fault clears on a tautology:
  `oq/the-placer-seats-windows-a-foot-apart-and-the-corpus-states-the-pier-three-ways`.
- **`check_addresses.py` judges a collision by its LABEL.** sash-light and timber-bay wrote two
  quantities to one address under one `quantity` label, on 15 nodes (15 bind both; through the
  cascade the two met on 19 resolved kits -- corrected 28 Sep 2026), and passed. timber-bay's rule
  moved to `solid_from_post_face_to_window_jamb`, which staled `dist/orders.html`. **`--pin` then
  pinned the stale page as a known disagreement**, because it pins whatever is red: read the NEW
  list before pinning.
- **The test count is 3,264, against 3,250, reconciled by name**: fourteen added, none removed.
- **Its whole build (28 Sep 2026, a clean worktree of `5fefc1b`) is `2 of 54 checks failed`**, 24
  failed / 3,215 passed / 25 skipped. 22 are the merge control's by id; the other two are CP-band
  gate rows, green twice on this package's tree and red twice on WP-15.5's head. None is this
  package's.

**WP-15.7 DREW THE EAVE AS ITS RECORD STATES IT, AND THE FRIEZE HAD BEEN DRAWN PROUD OF A WALL ITS
RECORD SAYS IT IS FLUSH WITH (28 Sep 2026).** Read `docs/reports/wp-15.7-the-cornice-drawn-with-its-members.md`
before touching the eave, the inset or `profiles.repeat_positions`.
- **The face drew the frieze and the cornice as ONE rectangle**, 10.5 in proud of the wall at every
  height, and the DXF drew the same. The eight members were drawn on the inset and nowhere on the
  face, which is what Lucas read as *"the cornice not being represented"*.
- **`elevation.cornice_marks` is the one spelling** both surfaces draw:
  - the frieze at `frieze_projection_in`, read off facade-classical's frieze member (flush);
  - the cornice's box at the envelope's figure;
  - a line at every member division, carrying the member's id.
- **It draws the member HEIGHTS and not their projections**, because the projections are OQ 79. The
  inset's caption now says which surface draws which. Ten of the 159 kits bind the envelope's
  figure as their own, and that is evidence and not a ruling.
- **`repeat_positions` laid TWO INTERLEAVED ROWS between anchors that are not a whole number of
  pitches apart, and WP-14.3's modillion test certified it.** It refuses now, with the figure. It
  is measured unreachable: no face's bays are a whole number of modillion pitches apart (3.886 to
  6.989), and no pack states a tooth width (*corrected 28 Sep 2026: over the 25 order packs with a
  column, 26 of the 39 toothed members state one; gibbs-ionic's `corn_modillion`, which every
  drawn elevation reads, does not*). **Under the parent's code the whole-pitch test stays
  green**; only the refusal tests catch the old layout.
- **Census V25 holds the face to the record** (85 of 85 disagree on the parent), including the
  paint order that stands a stack in front of the face over the cornice. **X4 holds the DXF to the
  SVG** and reports could-not-evaluate where the SVG draws no division, because parity between two
  drawings that draw nothing is not agreement: it AGREED on 44 of 44 on the parent. 74 checks.
- **The gable end draws a full cornice whatever the kit says of the return**: 11 of the 41 drawn
  styles forbid `cornice_return`, 3 make `none` canonical, and 12 state a 12 to 24 in return.
  `oq/the-gable-end-draws-a-full-cornice-whatever-the-kit-says-of-the-return`.
- **CI HAS BEEN RED ON THE FIDELITY DOC SINCE AT LEAST THE MERGE AND NO ATTRIBUTION SAW IT.** The
  doc is generated where `ezdxf` is installed, and CI's corpus shards do not have it, so the X rows
  differ there. Every shard that carried the red was already red for another test, and PR #40's CI
  was attributed by shard colour. **Attribute CI by test id, never by shard.** Fixed in its own
  commit: a check the environment cannot run keeps the doc's own line, and a skip names it. **And
  run such a control in a `git worktree`**: the first control was a tar extract with no `.git`,
  where census O1 cannot read the committed page, so the test failed there for a reason unrelated
  to the fix, and the reproduction proved nothing.
- **64 of 128 sheets moved, all elevations**: 44 drawn faces in their eave and their words alone,
  and 20 refusal sheets by the stylesheet's new rule alone. The known disagreements stay at 52.
- **The test count is 3,278, against 3,264, reconciled by name**: fourteen added, none removed.

**WP-15.8 AUDITED PHASE 15, AND ITS LARGEST FINDING IS THAT A FAULT READS CLEAR ON WHATEVER TEST
RAN (28 Sep 2026).** Read `docs/reports/wp-15.8-the-audit-of-phase-15.md` before trusting a figure
Phase 15 published, or a fault verdict of clear. Five auditors worked `07178dc..3b083d9`, every
finding was reproduced before it was touched, and seven commits fixed what was worth fixing, each
measured against its parent. **The verdict is deployment-ready for what the session changed**
(report §I). The whole build on the final code, `0e077f6`, is `2 of 54 checks failed`: 22 failed /
3,325 passed / 25 skipped, and the 22 ids are exactly the `3a1bb85` build's 22, all on WP-15.6's
list. The same suite with CI's missing libraries hidden returns the same 22 ids. The walk is 702
green, 0 failed and the same 6 unjudged.
- **What was fixed, all of it latent on the shipped plans or older than the phase:**
  - the doorcase keep-out reached only the rooms its run touched (a flanking sash could be seated
    11.95 in from it against a 33 in floor);
  - a refusal named doors that were not there, on 7 of 9;
  - the plate's windows line counted a part-refused window whole (*"19 OF 35"* over 16 + 2 + 2);
  - the critic called a room windowless when one unit of its window was refused (four false
    serious findings);
  - which side of the house a stack stands on was read off the face's NAME, so a rear stack was
    drawn through the front;
  - the DXF said none of the sheet's refusals and never its judgment line, and had no paint order;
  - X3 compared keys and not values;
  - 28 of auditor M's 47 mutations got past the suite. 79 mutations over the audit's own commits
    are all red.
- **THE FIX THE AUDIT REFUSED IS THE FINDING.** `plan_check`'s drawn layer refuses to judge symmetry
  and alignment on an incomplete front, and the elevation measures both there and hands them to two
  fatal faults. The one-reader fix was measured against a gate written BEFORE it, and it
  **acquitted**. With the alignment figures withheld, `storeys-out-of-vertical-alignment` has one
  test left, `bay_count >= 3`, which passes, so it goes PRESENT to CLEAR. It also reached four plans
  the drawn layer never judges, and returned the native diagram to the composer's set by two fatals
  it stopped counting. Not applied; `oq/the-elevation-measures-a-front-the-drawn-layer-refuses-to-judge`.
- **AND UNDER IT: `core._judge` CALLS A FAULT CLEAR WHEN EVERY TEST THAT RAN PASSED.** On the sixteen
  plans, 142 of 550 clear verdicts never ran their governing test (48 on fatal faults, 19 faults),
  and 70 of those cleared on a generator constant. OQ 84 met one instance in August and closed it by
  supplying the measurement; the rule was never raised.
  `oq/a-fault-reads-clear-when-its-governing-test-could-not-run`; re-derive with
  `tests/fault_clears.py`, never quote. **Withholding a measurement does not unjudge a fault.**
- **A mutation proves a guard only against the tests it was run against.** M12 went green against
  the one test it was aimed at and red against the three files that hold the property. That is
  auditor M's 28 in miniature.
- **Decision 4 re-derived:** 21 of the 41 drawn styles draw something their kit forbids (2 own,
  14 inherited, 5 both), four of them an exterior stack V2 now reads.
- **The test count is 3,350, against 3,280, reconciled by name**: 74 added and 4 re-cut away
  (split into sheet and DXF halves, or parametrized over the four faces), none removed.
- **AND FOUR MORE AUDITORS TOOK THE AUDIT'S OWN DIFF (`3b083d9..9aefcf4`), AND THE ONE BLOCKING
  DEFECT THEY FOUND IS OLDER THAN PHASE 15** (report §X). **The Round laid the N and W elevation
  plates over the model reversed**: `frame.js::modelAt` took `u = 0` at the face's left as the
  camera sees it, the record has said since WP-13.3 that no face is mirrored, and `round.test.mjs`
  asserted the reversed reading. The server sends each plate's own `mirrored` now
  (`corpus.plate_direction`), `modelAt` reads it, and `plateRegistration` refuses a plate whose
  axes run against the screen's, saying which way it reads. **So the N and W plates are refused in
  the Round until `FACE_MIRRORED` is ruled**
  (`oq/an-elevation-does-not-state-which-end-of-the-face-it-starts-from`, amended). Sixteen worth
  fixing, among them:
  - a window refused whole kept stale `positions_ft`, so a re-solved record hid the windowless
    finding;
  - a stack reserved every wall of its LETTER, 31 ft away in the dependency (`openings.on_main_face`
    is the one spelling now);
  - an exterior door was seated before the masonry was reserved;
  - `axis.front_openings` counted a partly seated window undrawn whole, and counting its sashes
    made the HYPHEN a through-axis room the element-blind spine then convicted;
  - `typefacts` read HELD over unjudged claims;
  - the plan DXF wrote its own window line and none of the sheet's disclosures;
  - six census clauses could be switched off inside checks that counted as driven.
  **Driven per check is not driven per clause.** 52 mutations over the pass's own guards, all red,
  four blind on their first run. 128 of 128 sheets unmoved.
- **The test count is 3,372, against 3,350, reconciled by name**: 22 added, none removed. The app
  suite is 757 (three added) and the server suite gained two.

**THERE ARE TWO PHASE 14s, AND SIX WP NUMBERS NAME TWO PACKAGES EACH (merged 27 Sep 2026).**
*The ink held to its plates* (WP-14.1 through 14.6) and *the dossier and the journey* (WP-14.0
through 14.33) ran in parallel from `d565dea`, so WP-14.1 through 14.6 each name one package on
each line. Neither is renumbered, both boards' rows stand, and a report is cited by FILENAME, as
the two Phase 11s and the two Phase 9s already are. Read
`docs/reports/the-merge-of-the-two-phase-14s-2026-09-27.md` before trusting a figure either line
published: where both lines built the same thing, main's spelling survives and the ink line's
behaviour is ported into it, and several figures are a third value belonging to neither.
**The whole build on the merge commit is `2 of 54 checks failed`, and 22 of the suite's 23 reds are
red on both parents by id.** The 23rd was the merge's own. The ink line's audit scans the app for
the placement keys it reads, and it read main's local `placed` array and Set as keys the server
does not serve. That is fixed: a call is not a key read (that report's §VIII).

**PHASE 14 — THE INK HELD TO ITS PLATES — IS COMPLETE THROUGH WP-14.6, ITS AUDIT, BUT FOR DECISION 4,
WHICH WAITS ON LUCAS (27 Sep 2026); WP-14.1 IS THE INSTRUMENT.** Lucas asked whether every drawn trim, casing, column and entablature profile, and every
other drawn figure, reflects the plates and dimensions researched to source it, on every surface that
draws SVG. **Read `docs/fidelity.md` before touching any renderer**: it is the standard (five links,
three verdicts, four defect classes) and the live census. `tests/inkread.py` reads the SVG a reader is
served; `tests/svg_census.py` holds seventy-six checks (seventy-five until WP-16.7's V27 and seventy-four until WP-16.6's V26, both 1 Oct 2026; seventy-two until Phase 15's V25 and X4, seventy-one until its V24, sixty-nine until its V23 and X3, sixty-eight until the audit's V22, 27 Sep 2026) over the 73 profile plates, the order stack, the orders
page (its own scripts run in `node:vm`), the Proportions plate (its arithmetic lifted into
`workbench/app/src/proportions/plate.js`), the elevation and its inset, the section, the roof, the plan,
the DXF, the bench sheet (its marks lifted into `sheet/marks.js`), the tracing canvas, and the record
held to its own notes (`build/note_figures.json`). **This sentence said forty-nine from WP-14.3 until
WP-14.6**, while WP-14.4 and WP-14.5 added eleven checks on three surfaces it did not name -- a count in
prose that no checker derives, exactly as the counts paragraph below warns; `len(svg_census.CHECKS)`
is the number. **`tests/fixtures/ink_known_disagreements.json` pins every disagreement BY ID AND BY
FIGURE**, and `tests/test_svg_census.py` holds the live census equal to it: a fix must remove its entry,
a new defect fails, and a moved figure must be re-pinned by a commit that says why. Ids alone were
measured blind. **Every plate now states its `data-frame`**, the profile plates and the elevation's eave
inset in INCHES, so never re-derive a plate's scale from its renderer. `dist/orders.html` is rebuilt by
`build.py` now, from `render_orders.build_page()`. **Decision 4 (refuse what a style's resolved kit
forbids) is put back to Lucas**: of the 41 styles the elevation draws, 21 drew something their
resolved kit forbids and 15 of those only by an ancestor's ban, and colonial-revival's own note
contradicts the ban on its doorcase (`oq/an-inherited-ban-decides-what-the-elevation-may-draw`).
**Since WP-14.6 it is 15 -- 1 own, 10 inherited, 4 both -- and the six that left were refused by
the PLACEMENT and not by the ban**: their sidelights have no wall beside the Tidewater door.
**Those figures were published first as "51 of the 79", and every one was the instrument's** -- read
the next paragraph. Report: `docs/reports/wp-14.1-the-ink-read-back.md`.

**THE CENSUS'S STYLE SWEEP DREW ONE STYLE 159 TIMES, AND THE QUESTION PUT TO LUCAS RESTED ON IT
(corrected 27 Sep 2026, WP-14.1's report §VII).** `_style_sweep` swapped each style in by writing
`declared.style`, which nothing reads: `build_elevation`, `build_section` and `build_roof` read the
plan's own `style`, and every other style sweep in `tests/` writes that. So V2, V3, V7 and V9 held the
Tidewater elevation against 159 kits. Re-derived with nothing changed but the instrument, the census
goes 255 -> 203:
- the elevation REFUSES 118 of the 159 styles by its own gate (outside `opening-proportion`'s and
  `facade-classical`'s `applies_to`), so the population was never 159 drawings but 41;
- V2 79 -> 21 styles, own / inherited / both 11/51/17 -> 2/15/4;
- V3 26 -> 19;
- V7 0 -> 13: 13 styles set a head rising 4.2 to 5 in (12 keyed segmental arches and one
  keystoned flat arch at its kit's 4 to 6 in rise), and every one departed from its circle, so
  WP-14.1's finding that the quadratic heads were not defects was a finding about Tidewater's
  0.4 in camber;
- V6 counted a shutter's panels as the garage door's (10 -> 6).
**It was found by a drawing, not by reading**: WP-14.3's transom came back drawn for `adam-style`,
whose kit makes a radiating fanlight canonical. The sweep now ASSERTS, per style, that the elevation
it built is of the style it asked for, and the mutation that restores `declared.style` raises on the
first style. **An instrument whose every row agreed with the one house it drew could not tell a sweep
from a copy of one plate.**

**WP-14.2 TOOK THE ORDERS AND MOULDINGS TO ZERO: KNOWN DISAGREEMENTS 452 -> 255, AND EVERY P, E, O AND
R CHECK NOW AGREES ON ITS WHOLE POPULATION (27 Sep 2026).** The 255 left are the elevation, section,
roof, DXF and plan, WP-14.3's and WP-14.4's. Read
`docs/reports/wp-14.2-the-orders-held-to-what-they-state.md` before touching `proportion_engine`,
`profiles`, `render_profile`, `render_orders` or `plate.js`. **An unpublished projection is `None`
from the engine to the schema, drawn as a ghost at its naked and counted**. It used to be read as 0,
which drew 94 members flush on every surface and bit fourteen tori into the shaft they stand on.
**No JavaScript surface computes an order any more.** The orders page's engine port is deleted and
`plate.js` reads the datum, frame, die and unpublished list Python serves. The port agreed with Python
on 156 of 156 cases and went anyway, because a copy that agrees today is the one nobody re-checks when
the engine moves. **The stack is the one each pack states**:
- an overlay's own column sets its shaft;
- an entablature the pack states beats an inherited triplet that contradicts it, and a triplet that
  divides the pack's own total is kept;
- Benjamin's subplinth is `alternative_to` the pedestal;
- `stack_notes` says on every surface what was left out.

**THE TRAP WORTH CARRYING IS R4's: A GUARD'S REFERENCE MUST NOT BE WHAT THE SUBJECT SERVES.** R4 first
held the plate's words to the notes the server served. A server that stopped serving them would have
emptied both sides, and they would have agreed. Proved, not argued: that mutation was GREEN (0 rows)
against the first R4, and is red against the engine's own stack. Two more from the same package:
- **two runs sharing a CPU are not a control.** The composer read 70.6 against 67.4 concurrently and
  agreed exactly run serially;
- **a shell variable set inside one `&` job does not reach its sibling.** A second job ran a bare
  `pytest` in the main checkout, which is the six in-place mutators. It was stopped with SIGINT so
  their `finally` blocks ran, and the checkout was proved byte-identical to the worktree before
  anything else was done;
- **`getCTM()` ends in the root's VIEWPORT, in CSS pixels, not in its viewBox.** The walk's ⑩
  plate reader, extended to all 26 packs and committed unrun, read every stack about 600″ tall
  (the pane) against 108″ to 192″, red on 77 checks. The viewBox's own space is the element's
  screen matrix undone by the root's. And a capital whose record publishes no projection is
  COULD NOT EVALUATE in the walk, not narrow. The closing build is `3 of 53` with every red on the
  control's list by id, and the walk 347 green, 0 failed, 6 unjudged.

**WP-14.3 HELD THE OPENINGS, THE ENTRANCE, THE SECTION AND THE ROOF TO WHAT THEY STATE: KNOWN
DISAGREEMENTS 203 -> 36 (27 Sep 2026).** The 36 left are V2 (21), which waits on Lucas's ruling on
decision 4, and PL1 (15), WP-14.4's. Read
`docs/reports/wp-14.3-the-openings-held-to-what-they-state.md` before touching `elevation.py`'s
openings, `render_elevation`, `render_section`, `render_roof`, `export_dxf`'s elevation or the
scene's openings.
- **A window is one set of numbers**: `sash_at` is sash-light's arithmetic at one width,
  `opening_rects` calls it at each opening's own drawn width, and the SVG, the DXF and the scene
  read the rect.
- **A sash is its members**: `sash_layout` lays out the jambs, stiles, rails, meeting rails and
  7/8 in muntins at the widths sash-light states, once, for all three surfaces.
- **A head is its circle, at its own width's rise.**
- **A judged figure is drawn and never published**: the transom's height and the pilaster's
  projection are `NOT_MODELLED` (the transom's width and head rise go with its height, because a
  partial family convicts), and the transom is drawn and labelled a judgment.
- **Abutting rectangles are written from their rounded edges**
  (`render_elevation._rect_edges`). Rounding each origin and width separately opened a hairline of
  glass through the frame on 15 sheets, and the new check V14 saw it the first time it ran.
- **The roof reads the stack's plan size ONCE**, because it is one figure for the house; carrying
  it per flue put back the grouping of hearths by flue that WP-13.2 removed, and only the whole
  suite saw it.

**THE TRAP WORTH CARRYING IS THE GARAGE DOOR'S: A FEATURE CAN BE DRESSED AS THE ENTRANCE BECAUSE IT
IS THE WIDEST THING ON THE FRONT.** On bad-02, bad-03 and bad-07 the widest door on the entrance
front is the garage's, so the SVG, the DXF and the scene each composed a Gibbs doorcase, two
sidelights and a transom around a 192 in garage door. The rect did not carry the door's `type`,
so the renderer's garage branch, written for exactly this, could never fire. The measurement layer
still describes that doorcase, because it reads the composition and not the rect; that is named
and not done. **And a check can lose its population to the fix it guards**: V9 counted sheets that
drew the keystone's and the stack's fallbacks, this package draws neither, and V9 went empty
exactly where the new behaviour lives. It judges the record now. When a fix removes what a check
counts, re-cut the check to the record or it goes quiet at the moment it matters. The closing build
is `3 of 53`, with every red the parent's by id, and the walk is 347 green, 0 failed and 6 unjudged,
the same six as at WP-14.2's close.

**WP-14.4 HELD THE PLAN SHEET AND THE BENCH TO WHAT THEY STATE, AND EACH TO THE OTHER: KNOWN
DISAGREEMENTS 36 -> 21 (27 Sep 2026).** The 21 left are V2, which waits on Lucas's ruling on
decision 4. Read `docs/reports/wp-14.4-the-plan-sheet-and-the-bench.md` before touching
`render_plan.wall_bands`, `opening_gaps`, `Sheet.jsx`, `sheet/marks.js` or `derive.js`.
- **The join between two massing elements is drawn ONCE**, centred on the line both share, at the
  envelope's thickness -- the court wall's convention, a few lines below in the same function.
  Each element's envelope was drawn outward from its own rooms, so at a hyphen the main block's
  wall stood on the hyphen's floor, the hyphen's on the main block's, and `wall_lines` drew a
  third between them: 21 pairs of wall bodies over one another on the tagged Tidewater plan, and
  none on the fifteen one-rectangle plans, which the JOIN CHANGE leaves byte-identical (the package
  as a whole moves them: the bay-module line is new on all fifteen). `render_plan.element_joins`.
- **A hole is cut at the opening's own element face** (`edge_ft`), which WP-11.14 gave the frames
  and not the holes: 7 of 110 exterior openings had their break in the wrong wall, all on that
  plan.
- **The bay module says whose it is.** `geometry_report.bay_module` carries `stated_by`, and
  `disclosures.bay_module` says *"BAY GRID AT THE PLACER'S DEFAULT 10 FT"* on the fifteen plans that
  name no parti; a record with no module at all draws no grid on either sheet. **As committed the
  bench said it TWICE** -- the served line, and a second spelling in `Sheet.jsx`'s own note (found
  by WP-14.6's audit, and fixed there).
- **`render_plan.wall_bodies` is the one spelling of a sheet's walls** and the bench draws what
  `placement.walls` serves -- it drew one footprint ring before, so the tagged Tidewater's wing and
  hyphen had no walls on the bench at all. **B2, the row that held this, compared the bands' walls
  and dimensions and not their `kind`**, which is what chooses the bench's ink: a server dropping it
  drew all 88 bands as partitions and B2 agreed (found by WP-14.6's audit, and fixed there).
- **`sheet/marks.js` holds the bench's mark geometry**, lifted byte-identically (22 SSR plates),
  then corrected: windows on W and S stood on the footprint's face, every opening was 0.75 ft deep
  against a 15.5 in wall, an exterior door ignored its hinge, and the stair had no arrow.
- **The sheet contract holds POSITIONS**, where it held counts: two renderers agreeing on how many
  doors and between which rooms could hang them from different jambs, and did.

**THE TRAP WORTH CARRYING: A FIXTURE THAT NEVER REACHES A BRANCH CANNOT GUARD IT, AND THE FROZEN
FIXTURES REACH ONE JAMB.** `openings.place` writes `hinge: low` on every door it seats, so a
mutation hanging every leaf from the low jamb was GREEN against the Python half of the contract
until a copy of each fixture re-hung from the high jamb was added -- and the JS half stayed blind
the same way until WP-14.6 re-hung its fixtures too. **And the package's own build found three
guards pinned to literals it changed**: two read the text `_disclose(plan)` and one a 3,000-character
window of `placement_summary`, and giving `_disclose` a second argument broke all three with every
property they guard intact. Re-cut against the property -- the AST, the definition's name, the whole
function. A guard pinned to a spelling fails on a change that keeps the property and passes one
that keeps the words. And three of the new census checks lost their
first draft to the instrument rather than the sheet: PL2 convicted a correct terrace door and then
a correct join broken by its own doors, and B2 rounded twice and failed every plan.

**WP-14.5 HELD THE RECORD TO ITS OWN NOTES, BECAUSE THE PLATES ARE UNREACHABLE, AND LISTED THE
PLATES A PERSON MUST FETCH (27 Sep 2026).** Read
`docs/reports/wp-14.5-the-record-held-to-its-own-notes.md` before touching `build/plate_review.py`,
`build/note_figures.json`, `build/gen_plate_wants.py` or a plate's `review_note`.

- **`build/note_figures.json` holds what every numeric note states, and about which recorded
  figure:** 293 member notes, 107 kit notes (113 since WP-14.6: six state their figure in words,
  and the kit reader took digits only) and 18 module notes, each with its verbatim quote. Agents
  read them and the lead verified them.
- **`build/plate_review.py` evaluates both sides over the record, on every run.**
  - N0 holds every quote to its note, so an edited note is stale rather than silently wrong.
  - N1: 14 of 265 member notes disagree with their record.
  - N3: 6 of 65 kit notes disagree (6 of 68 since WP-14.6), all of them millimetres rounded.
  - N2: all 18 overlays convert as their module notes say, over 968 figures. The engine takes its
    factor from the module's numeric `diameters` (25 of 26 packs; `moorish-arch` alone from its
    name) and the check from the note's WORDS, so the two are independent. This line said the
    engine read the NAME until WP-14.6's audit read the function.
- **N1 SAYS "STATES", NOT "QUOTES FROM ITS AUTHORITY".** Many of these figures are the
  transcriber's arithmetic on the author's words. An `agrees` means only that the record and the
  sentence beside it agree. SOURCE is COULD NOT EVALUATE on every plate.
- **A NOTE THAT STATES NOTHING CANNOT DISAGREE.** Gibbs's two-thirds rule for pedestal caps is
  quoted in the Tuscan's note, whose cap follows it, and in the Composite's, whose cap is a part
  short. N1 sees that one short cap; the Ionic's and Corinthian's are short by 1.1 and 1 parts and
  their notes do not quote the rule.
- **A CLAIM COUNTS ON THE PLATE WHOSE RECORD IT JUDGES.** The first version counted a claim where
  its note sat. Palladio's Corinthian base plate read DISAGREES over a record nobody disputes, and
  the Doric plate AGREED over the 20 minutes in question. That was a false `agrees`, in the field a
  reader is told to trust, and it was found only by reading the notes `--write` produced.
- **`Plan Examples/Plates/WANTED.md` is generated** and held current by
  `build/gen_plate_wants.py --check`:
  - 15 figures a note disputes;
  - 21 assemblies and 23 members with no projection;
  - 110 apportioned heights;
  - 14 other low-confidence members.

  Each is listed under the pack that STATES it, and the books are ordered by their gaps.
- **One record was corrected, because its own note proved it.** `craftsman`'s casing was 4/6 and
  is now 3.5/5.5; the note cited the pack that states the dressed size. The other 20 disagreements
  are open questions, and every one is pinned by identity.

**THE TRAP WORTH CARRYING: A GUARD THAT GOES RED FOR THE WRONG REASON IS NOT EVIDENCE.** With
`-x`, four mutations of the wanted list's class 0 first went red on the list-is-current check.
That check reddens on ANY change to the generator. Re-run against the class-0 tests alone, all
four were red again. That second run is the only one that says the new assertions bite. **The
phase's audit then found the same shape twice more in this package**: "Palladio comes first" and
N2's 968 figures were held only by currency or by nothing, and three of the plate reviewer's
verdict branches were undriven -- one of them counting an invariant the engine could not evaluate
as held, in the note filed on every plate. And the figure this package moved, `measured_unsourced`
536 -> 534, stood at 536 in four places no `check_counts` claim read; all four read now.

**WP-14.6 AUDITED THE PHASE, AND ITS FINDING IS THE FIFTH LINK: ONE OBJECT, DRAWN ON SEVERAL
SURFACES, WAS SEVERAL OBJECTS (27 Sep 2026).** Read
`docs/reports/wp-14.6-the-adversarial-audit-of-phase-14.md` before touching a stack, the eave
inset, `elevation._clearances`, the section's floor structure or the bearing sheet. The census
went from 60 checks and 41 known disagreements to 68 and 46:

- V2 15, decision 4;
- N1 14 and N3 6, the record's notes disputing its figures;
- V19 11, the elevation's roof.

WP-14.1's census held each drawing to its record, and nothing held one drawing of an object to
another:

- **one chimney stood in four places on four surfaces**, and on the elevation it was two chimneys,
  8.0 ft of stack on the front against 16.2 ft on the gable end. `roof.py` now carries the
  placement's own square (`plan_rect_ft`) and every surface draws it; census V17.
- **one roof at two heights on one drawing set**: the elevation stacks its frieze and cornice
  above roof.py's eave, 30.1 to 40.2 in, and the section and the model do not. It is SAID on
  every sheet, pinned (V19), and not moved, because moving it is a ruling:
  `oq/the-elevation-stands-its-roof-on-a-cornice-band-no-other-surface-draws`.
- **the Tidewater sidelight 9 in over the passage window, and 14 of 44 sheets' shutter leaves over
  a neighbour.** `_clearances` refuses what has no wall and says so, and never narrows it; V20.

**THE TRAPS, EACH MET IN THIS PACKAGE:**

- **A census that hands a function the PLACED record cannot see a defect in the product's call
  path.** Every user-facing caller hands `build_roof` the DECLARED record beside a section built
  on the placement. So the Drawing Set stood the Tidewater stacks 12.3 ft from their fires, under
  a note that the plan "carries no placement", while the census, feeding the placed record, agreed.
  **CORRECTED 27 SEP 2026 (the audit of Phase 14, report §XI, A7): THE DRAWING SET NEVER DREW THAT
  RECORD.** The product refuses the Tidewater placement on both engines, so no Drawing Set sheet
  of it exists. The defect was real on the command-line paths that hand `build_roof` the declared
  record and in `plan_check`'s declared-record elevation layer, and the trap stands for those. The
  sentence named the one surface that could not show it.
- **A V2 row can leave for the wrong reason.** Six sidelight rows left because the Tidewater
  placement has no wall beside the door, not because the kit's ban was honoured. Do not read V2's
  fall from 21 to 15 as decision 4.
- **Every frozen fixture door is seated, so both unseated door paths were reached by nothing.**
  Driving them found the bench dropping the record's hinge on one: WP-14.4's defect, surviving
  one branch over.
- **A sentence describing a count goes stale where no checker reads it.** This file's
  "forty-nine checks", the reports' "65 plates" (16 carry a LOW member), "four Ionic packs"
  (three), "90 written zeros" (48 distinct) and "two orders" (one is asserted). Each is corrected
  in a dated section of its report.

70 mutations, all red in the end. 7 were blind on their first run, and each got a guard before it
was re-run.

**AND THE PACKAGE'S OWN WHOLE BUILD FOUND SIX OF ITS GUARDS RED, AND A GUARD THAT HAD BEEN FED ITS
ANSWER.** The six were moved by the package and not re-run before its commit. Fixing them found
that two unreadable-hearth tests solved the declared Tidewater record with `stack_axes` raising and
left the result in `geometry._SOLVE_CACHE`. `test_the_plate_draws_the_breast` had been green only
on that placement, counting a breast nobody judged; alone, on this tree and on `117e839` (this
package's parent), it read two. **A test that patches what a solve reads must give it a private cache**
(`monkeypatch.setattr(GEO, "_SOLVE_CACHE", {})`), and **a guard green in company and red alone is
not green**. The build that followed was running when this was committed, and its verdict replaces this
sentence. *(27 Sep 2026: that run stopped at 57% of the suite and left no verdict. By then it had
shown one red of the package's own, `test_opening_sash`, which the audit of Phase 14 found and
fixed. The audit then ran the whole build on its own head, recorded in the audit's entry below.)*

**THE AUDIT OF PHASE 14 (27 SEP 2026) FOUND TWO THINGS THAT BLOCKED DEPLOYMENT, AND NEITHER WAS THE
PHASE'S.** Lucas asked for it before the work was called done: an attempt to find what is wrong,
not a re-read. **Read the WP-14.6 report's §XI and §XII before trusting anything Phase 14 or its
audit published.** §XI gives every finding, its severity, its origin, and whether it was fixed or
deferred. §XII covers the guards.

- **How it was run.** Five read-only auditors worked `117e839..c003fd6` from five angles, and two
  mutating agents worked alone in their own trees. Every finding was reproduced before it was fixed.
- **A stored XSS** (older than the phase, from 4 and 15 Sep). A room or level id carrying `"` closed
  seven attribute values on the plan sheet. The Drawing Set and the Round inject that SVG with
  `dangerouslySetInnerHTML`. `sheet_style.attr` is the one spelling now, and a hostile-id probe runs
  through every renderer.
- **EVERY IFC THIS SYSTEM HAS WRITTEN STOOD AT 3.2808 TIMES ITS COORDINATES** (older than the phase).
  `edit_object_placement` read feet as metres. It was found only while writing the guard for a
  different defect: the IFC cut 178 window units against the 98 the sheet draws. **The IFC selftest
  round-trips ids and not geometry, so no check in the tree could have seen a scale.** The guard
  reads absolute placements now.
- **A BUILDER READ THE RECORD IT WAS HANDED, AND THAT RECORD WAS THE PLACEMENT ON A COLD SOLVE AND
  THE DECLARED ONE ON A WARM ONE.**
  - The section, the bearing plate, the IFC slabs and the roof's voids differed by CACHE STATE.
    On the tagged Tidewater, one call gave the dependency three over-capacity spans and the other
    invented one across the house.
  - Every builder reads the placement now, and `corpus._placed` solves a copy. The shape is worth
    carrying: **a result that depends on which test ran first is a result that depends on the cache.**
- **A test certified its own defect.** `window_surround` judged a variant's condition against an
  ASSUMED frame wall on ten of eleven plans, and its test asserted the assumed answer. An undeclared
  wall leaves the condition undecided now, and the sheet says so.
- **WP-14.6's headline named the one surface that could not show its defect.** See the dated
  correction in that package's traps above.
- **The bench agent stopped on the account's weekly limit** partway through verification.
  - Its uncommitted worktree was committed as work in progress on its own branch before anything
    else was done. It was then reviewed, mutation-checked and finished here.
  - **Commit an agent's worktree before verifying it.** An uncommitted worktree is one restart from
    gone.
- **Where it leaves things.**
  - The census holds at 69 checks and 46 known disagreements, both unmoved.
  - `oq/the-dxf-draws-its-own-windows` is CLOSED.
  - `oq/a-leaf-refused-for-a-neighbour-that-is-itself-refused` is raised. 232 of 255 leaved windows
    lose their shutters today, judged against pairs that are themselves refused. The fewest any
    order can refuse is 150, and one pass along the face reaches it. On 43 of 63 sheets several best
    sets exist, so the order decides WHICH windows keep their shutters.
- **The verdict: for what this session changed, deployment-ready, yes.** Nothing that blocks
  deployment or is worth fixing is left unfixed.
  - The whole build on the audit's code is `3 of 53 checks failed`. Each of its 24 failing tests is
    attributed by id: 23 are red on the parent's code too.
  - The 24th was the audit's own. A1's fix left a gate row handing the roof no section, so the roof
    built its own on the search engine's re-solve. It is fixed in the audit's last commit.
  - **The branch is not yet mergeable.** Main carries a parallel Phase 14, and joining the two is
    the next piece of work. (Joined the same day: see the paragraph on the two Phase 14s above.)

**The test figure in the counts paragraph below is 4,377, the app suite 945 and the server suite 614** (WP-19.0 and WP-19.1, 30 Nov 2026, reconciled BY NAME in this container, which collects 8 more than the published figure with `ezdxf` and `ifcopenshell` installed. WP-19.0 added 27, read off its diff: the six at-a-glance rows on four sheets, two driven tests and the frozen-house row, 4,331 to 4,358 here. WP-19.1 added 32 and re-cut 5 away, 4,358 to 4,385 here against a worktree of `32de6a2`: 22 in `tests/test_porch_outside.py`, 4 in `tests/test_adjoining_wall.py`, 1 in `tests/test_furniture_key.py`, and four `tests/test_line_grid.py` ids and one `tests/test_scene_entrance.py` id renamed. One app test added, in `derive.test.mjs`; the server suite was not run here, for want of fastapi. They were 4,323, 944 and 614 until then: CI's known reds pinned, 30 Nov 2026, reconciled BY NAME against a worktree of `39d4de0`: 13 tests added and none removed -- 5 in `tests/test_known_red.py`, 5 in `tests/test_rooms_digest.py`, 2 in `tests/test_compose_budget.py` and 1 in `tests/test_parti_composability.py` -- and 14 app tests added, 6 in `divergenceMark.test.mjs`, 4 in `knownUnjudged.test.mjs` and 4 in `critiqueOf.test.mjs`; the server suite is unmoved. This container collects 4,330 against the parent's 4,317, with `ezdxf` and `ifcopenshell` installed. They were 4,310, 930 and 614 until then: the palette's focus, 28 Nov 2026: 4 app tests added, all in `palette.test.mjs`, and none removed; `tests/` and the server suite are unmoved. They were 4,310, 926 and 614 until then: the review's open list, 27 Nov 2026, reconciled by collection against the merge `73f9d16`: 48 server tests added and none removed -- 18 in `test_access_log.py`, 6 each in `test_boot_check.py`, `test_dev_reload_gated.py`, `test_rail_prompt_cache.py` and `test_deploy_gate.py`, 5 in `test_abandoned_stream.py` and 1 in `test_security_headers.py` -- and 3 app tests added, all in `faces.test.mjs`; `tests/` is unmoved. They were 4,310, 923 and 566 until then: a THIRD VALUE at the merge of main's `cc887ea` into the deployment-readiness branch, 27 Nov 2026, belonging to neither parent. The two lines touched disjoint suites, read off the diff by path: main's commits since `5f5a2a7` change no file under `workbench/`, and this branch's change no file under `tests/` or `build/`. So `tests/` is main's 4,310 and the server suite is this branch's 566; the app suite is 923 on both. This branch's half: the deployment-readiness review, 27 Nov 2026, reconciled by collection against `5f5a2a7`: 40 server tests added in six new files and none removed. They were 4,310, 923 and 526 until then: a THIRD VALUE at the merge of main's `5f5a2a7` into the garage's branch, 27 Nov 2026, belonging to neither parent. The two lines touched disjoint suites, read off the diff by path: main's seven commits change no file under `tests/` or `build/`, and this branch's eight change no file under `workbench/`. So `tests/` is this branch's 4,310 and the app and server suites are main's 923 and 526. This branch's half: the garage is its own mass, 26 to 27 Nov 2026, reconciled BY NAME against a worktree of the parent commit `cc98832`: 20 tests added -- the 18 of `tests/test_garage_mass.py` and 2 in `tests/test_element_awareness.py` -- and 1 re-cut away, the garage test that pinned the kitchen's block; the app and server suites are unmoved. The container this was measured in collects 4,317 against the parent's 4,298, with `ezdxf` and `ifcopenshell` installed; the 7 between that 4,298 and the published 4,291 are on the parent too and were not attributed. Main's half: the rest of the rooms, 27 Nov 2026, reconciled BY NAME against a worktree of `57e6b79`: 9 app tests added, 8 of them in `rooms.test.mjs`, and 1 re-cut away, the eyebrow's default ink, which is held to the paper ink under a new name; `tests/` and the server suite are unmoved. They were 4,291, 915 and 526 until then: the two rooms, 26 Nov 2026, reconciled BY NAME against a worktree of `ea25d12`: 15 app tests added and 1 re-cut away, and one server test added, `test_the_dossier_serves_the_records_own_period`; `tests/` is unmoved. Before both they were 4,291, 901 and 525: the prover decides, 26 Nov 2026, reconciled BY NAME against a worktree of the parent commit `323ad8a`: 37 tests added and none removed -- 19 in `tests/test_line_grid.py`, 12 in `tests/test_joint_proof.py`, 4 in `tests/test_compose_passes.py` and 2 in `tests/test_cp_portfolio.py`; the server suite gained the three of `test_health_prover.py` and the app suite the joint record's test. Without `ezdxf`, as in this container, 4,277 collect against the parent's 4,240; the 14 between each pair are the DXF tests. It was 4,254, 900 and 522 until then, a THIRD VALUE at the merge of main's `f59137b` into this branch, 19 Nov 2026, reconciled BY NAME: this branch's 4,223, plus the 29 of `tests/test_refusal_repair.py` (the repair, ruled 19 Nov 2026), plus main's two in `tests/test_reinstate_outside_the_cores.py`, and none removed -- main's own 4,191 is the base's 4,189 plus those two; the app suite gained the repair adapter's test and the server suite is unmoved; 4,223, 899 and 522 until then, and 4,216, 898 and 521 until the placed tier was split, 19 Nov 2026, reconciled BY NAME against a worktree of `c67cefa`: 7 tests added -- 3 in `TestThePlacedStandingIsSplitByTheInstrument`, 3 new rows of the shared ranking table, and the solver-before-verdict spy in `tests/test_refusal_class.py` -- and none removed; the app suite gained `tierOf`'s test and the server suite the rail's class test, while `test_refusal_routes`' shape pin was re-cut, not added; 4,189 and 892 until the refusal that blamed the brief, 30 Oct 2026, reconciled BY NAME against a worktree of `d9231d7`: 29 tests added -- 14 in `tests/test_refusal_class.py`, 11 in `tests/test_refusal_retry.py`, 4 in `tests/test_refusal_ranks_last.py` -- and 2 re-cut away, the fatals-first key test and its table row; six app tests added, none removed. Before that it was a THIRD VALUE at the merge of the two Phase 17s, 30 Oct 2026, reconciled BY NAME against both parents and their base `6fcc665`: `tests/` is this line's 4,188 plus the Workbench line's one new test (`test_chronology_parity`), and the three base ids only main still carries are ones this line re-cut away; the app suite is the base's 816 plus 11 of this line's and 65 of the Workbench line's, and the eight base app tests absent from the merge are ones main removed with the journey bar; the server suite is the base's 467 plus 35 of this line's and 19 of main's. Before the merge: 4,188 and 827 here, 4,076, 820 and a server suite of 478 at `739ff29`, the audit of Phase 17's three blocking fixes; the audit's remaining findings and its second audit, 30 Oct 2026, reconciled BY NAME against a worktree of `739ff29`: 115 tests added and 3 re-cut away -- the portfolio-report test and two wet-stack census tests R9's revert re-cut -- and the server suite 478 -> 502; 4,058 and 820 at Phase 17's first tranche, and before it 4,006 and 816 until Phase 17's first tranche, 29-30 Oct 2026, reconciled BY NAME against a worktree of `6fcc665`: 65 tests added and 3 re-cut away -- the allowance test ruling 4 retired, and the Tidewater W cases moved to the spec Colonial's W face -- and 10 added to the server suite, 467 -> 477; with `ezdxf` installed 14 more collect, as in CI; 3,995 until the parti check's instrument of 16 Oct 2026, which added 11 tests, all in `tests/test_parti_check_judges_the_product_house.py`, and removed none, reconciled by name; the app suite was 814 until the CI fixes of 16 Oct 2026, which added the two row-pitch guards; 3,957 and 804 until the follow-up of 16 Oct 2026, reconciled by name against `e048a89`: 38 Python tests added in `tests/test_refusal_ranks_last.py`, 2 in the rail's server suite, 11 app tests added and 1 re-cut under a new name, none removed. The app suite was 767 until the candidate-click fix of 15-16 Oct 2026, which added nineteen app tests: seven in the first pass and twelve in the pass its audit forced; 786 was the figure written then, and the follow-up's own first commit made it 804 without this line moving). §X.12 (4 Oct 2026) added two guards to `tests/test_determinism.py`, reconciled by name against `630a924`; it was 3,955 before. The audit of
WP-16.8's own diff (3 Oct 2026) added 71 tests and re-cut 2 away: 53 in the new
`tests/test_audit_of_wp_16_8.py`, 8 in `tests/test_window_pier.py`, 3 each in `tests/test_roof.py`
and `tests/test_roof_form.py`, and 1 each in `tests/test_ifc_openings_are_the_sheets.py`,
`tests/test_depth_floor.py`, `tests/test_fault_governing.py` and `tests/test_kit_refusal.py`. The two
re-cut away are `tests/test_roof.py`'s gambrel tests, which asserted the swapped profiles (X11)
and a reconciliation against the section's single-pitch ridge (B9). It is reconciled BY NAME against a worktree of `6873f91`,
and the app suite gained X4's two-plate test. It was 3,886 at WP-16.8's close. WP-16.8 (2-3 Oct
2026) added 48 tests and re-cut 5 away: 17 in the new `tests/test_audit_of_phase_16.py`, 10 in
`tests/test_faces_as_seen.py`, 9 in `tests/test_fault_governing.py` (four of them the gate
parametrizations E3 renamed), 5 in `tests/test_window_pier.py`, 2 each in `tests/test_kit_refusal.py`
and `tests/test_stack_refusals_are_said.py`, and 1 each in `tests/test_revise.py`,
`tests/test_roof_form.py` and `tests/test_svg_census.py`. The five re-cut away are the four renamed
parametrizations and the ridge-front-to-back stack test C2 re-cut. It is reconciled BY NAME against
a worktree of `e604955`, and the app suite gained C4's and E7's two. It was 3,843 at WP-16.7's
close. WP-16.7 (1 Oct
2026) added 18 tests and re-cut 2 away: 13 in `tests/test_clearances.py` (11 new, and the two
its ruling re-cut, under new names) and the 5 V27 drivers in `tests/test_svg_census.py`. It is
reconciled BY NAME against a worktree of `a6cf700`. It was 3,827 at WP-16.6's close. WP-16.6 (1 Oct
2026) added 49 tests and removed none: 37 in the new `tests/test_window_pier.py`, 9 in
`tests/test_svg_census.py` (the eight V26 drivers and the census's own read of the fault file),
and one each in `tests/test_opening_sash.py`, `tests/test_refused_openings_are_said.py` and
`tests/test_scene_dressed.py`. It is reconciled BY NAME against a worktree of `bb3c6de`, and the
server suite is unmoved at 433. It was 3,778 at WP-16.9's close. WP-16.9 (1 Oct
2026) added 155 tests and re-cut 2 away:
- 71 in the new `tests/test_roof_form.py`;
- 60 in the new `tests/test_rake.py`;
- 16 census drivers in `tests/test_svg_census.py`;
- 6 in `tests/test_roof.py`, two of them replacing the two re-cut away;
- 2 in `tests/test_gable_return.py`.

It is reconciled BY NAME against a worktree of `54f7e33`, and the server suite is unmoved at 433.
It was 3,625 at WP-16.5's close. WP-16.5 (30 Sep
2026) added 76 tests and re-cut 2 away: 61 in the new `tests/test_gable_return.py`, 13 census
drivers in `tests/test_svg_census.py`, and in `tests/test_elevation.py` the two OQ 79 tests the
ruling retired, re-cut under new names. It is reconciled BY NAME against a worktree of `9dd0fbf`.
It was 3,551 at WP-16.4's close. WP-16.4 (30 Sep
2026) added 39 tests and removed none: 34 in the new `tests/test_kit_refusal.py`, census V2's four
drivers in `tests/test_svg_census.py`, and one in `tests/test_entrance_transom.py`, reconciled BY
NAME against a worktree of `3071f71`. It was 3,512 at WP-16.2's close. WP-16.2's second
stage (30 Sep 2026) added 49 tests, all in `tests/test_ban_writers.py` (48 ruled outcomes and the
census of the 37 self-bound slots), and removed none. The server suite went 432 -> 433: one driven
test in `workbench/server/tests/test_slot_ladder_writers.py`. Both are reconciled BY NAME against a
worktree of `2ab9651`, whose test ids are `e594866`'s: the one test file between them moved two
digests and no name. It was 3,463 at WP-16.3's close. WP-16.3 (29 Sep
2026) added 34 tests, all in `tests/test_faces_as_seen.py`, and removed none, reconciled BY NAME
against its parent `2ff37e0`. That parent collected 3,429, not the 3,414 below: WP-16.2's first
stage (`a2aacc7`) added fifteen, and its own report reconciles them. It was 3,414 and 764 at
WP-16.1's close. It was 3,372
and 757 before WP-16.1 (29 Sep 2026), reconciled BY NAME against `a4abb85`: 42 tests added, all
in `tests/test_fault_governing.py`, and none removed; seven app tests added, two in
`candidateOrder.test.mjs` and five in the new `unjudged.test.mjs`. It was 3,350
and 754 before the audit of WP-15.8's own diff (28 Sep 2026), reconciled BY NAME against `3a1bb85`:
22 tests added (12 in `tests/test_second_occurrences.py`, 6 census drivers in
`tests/test_svg_census.py`, and one each in four other files) and none removed; three app tests
added for the Round's plate direction. It was 3,280
before WP-15.8, the audit of Phase 15 (28 Sep 2026), reconciled BY NAME against `3b083d9`: 74
tests added and 4 re-cut away, all four in `tests/test_cornice_face.py`, each split into its sheet
and DXF halves or parametrized over the four faces; none removed outright. It was 3,278
before the census doc's currency fix (28 Sep 2026, the commit after WP-15.7), which added two tests
and removed none: the skip that names a check the environment cannot run, and its driven twin in
`tests/test_svg_census.py`. It was 3,264
before Phase 15's WP-15.7 (28 Sep 2026), which added fourteen tests and removed none: the thirteen
ids of `tests/test_cornice_face.py` and the refusal twin of the re-cut modillion test in
`tests/test_elevation_small_fixes.py`, reconciled BY NAME against `5fefc1b`. It was 3,250
before Phase 15's WP-15.6 (28 Sep 2026), which added fourteen tests and removed none: the thirteen
of `tests/test_doorcase.py` and the placed-front control in
`tests/test_refused_sidelights_are_said.py`, reconciled BY NAME against `e8668e6`. It was 3,240
before Phase 15's WP-15.5 (28 Sep 2026), which added ten tests and removed none: two stack tests,
the grounded-stack refusal test, and the seven of `tests/test_refused_openings_are_said.py`,
reconciled BY NAME against `07178dc`. It was 3,239 at
the merge of the two Phase 14s (27 Sep 2026), a third value reconciled BY NAME against both
parents in that paragraph, and the merge's whole build added one test, the scan's driven test. Before the merge it was 3,090 and 316 (27 Sep 2026, the audit of Phase 14), each
reconciled BY NAME against `c003fd6`: 116 tests added and 3 renamed away (two hinge-parameter ids
the bench work re-cut and one surround test A6 re-cut), 37 app tests added and none removed.
Before the audit it was 2,977: re-collected at WP-14.6's close at 2,976,
and the app suite 279, each reconciled BY NAME against a `git archive` of the parent -- 45 tests and
4 app tests added, none removed -- and one more when the package's own whole build found six of its
guards moved (a solve-cache hygiene guard, reconciled by name against `9503e61`).** At WP-14.5's close it read 2,931 and 275, at WP-14.4's 2,892 and 275, at WP-14.3's 2,863 and 255, at WP-14.2's
2,806 and 255, and before Phase 14 2,643 and 210. **That last pair was not right when it was written**: on `d565dea`, the
phase's parent, `pytest --collect-only` returns 2,675 and the app suite runs 221. (This sentence
said NEITHER of the older pairs was right until WP-14.6's audit re-collected the WP-14.2 one and
found it right.)

**PHASE 14 — THE DOSSIER AND THE JOURNEY — TRANCHE 1 IS BUILT, WP-14.0 THROUGH 14.15 (24–25 Sep
2026). READ THIS BEFORE TOUCHING THE WORKBENCH'S NAVIGATION, A LABEL, OR A DRAWING IN THE LOUPE.**
Lucas read the Proportions surface on `trim-classical` and found *"all just a bunch of text"*. The
analysis is `docs/reports/ux-first-principles-2026-09-24.md`, the contracts are
`docs/prd/phase-14-the-dossier-and-the-journey.md`, and `docs/workbench.md` has a section on the
new shell. The workbench is organised the way a practitioner works now, one style or one house at
a time, and no longer the way the corpus is stored.
- **One site map.** `nav/navModel.js` holds ids and glossary record ids and no words.
- **One style in one place.** The Style Dossier is `#/style/<id>[/<section>]`, and `#/kit` is an
  alias for its kit section.
- **One house, step by step.** A `JourneyBar` runs Brief · Candidates · Plan · Drawings · Export.
- **A plaque on every page.** Every page has crumbs, a title and a `PageHead`.
**TRANCHE 2 IS BUILT, WP-14.16 THROUGH 14.32 (25–26 Sep 2026), ON SEVEN RULINGS, AND ITS CONTRACTS ARE `docs/prd/phase-14-tranche-2.md`.** The integration report is `docs/reports/wp-14.32-tranche-two-built.md`. What changed:
- Every slot, room, massing, grouping and parti has a page (`#/elements/<slot>`, `#/room/<id>`, …), and the "searched" banner is gone.
- Two styles compare at `#/compare/<a>/<b>`.
- A plan type starts a brief, and the composer guarantees it a place.
- The assistant is told the page's citation.
- Casings are drawn turned, and the Georgian wall prints 4 + 12 + 3.
- Twelve `--mark-*` tokens each carry one meaning, with a key.
- Every pick writes the URL, and no surface shows a default record.
- The reading surfaces reflow at 1280 px.
- The copy ratchet is a ban.

**THE FIRST RULING LIFTED TRANCHE 1'S FREEZES PER ITEM AND NAMED.** MCP payloads, `rail.py`, `/api/health` and `core.overview()` moved only where a package's own item needed it, and each report names what moved. `tdl_get_proportions`, `tdl_resolve_kit`, `tdl_get_slot`, `tdl_brief_schema`, `tdl_compose`, `tdl_list_partis` and `/api/health` changed, with byte-stability pins on everything else.
**THE KIT HAS ONE AUTHORITY NOW (WP-14.26).** `core.resolve_kit` hand-merged the cascade, disagreed with the build's `resolve_slots` on 38 of 15,908 (style, slot) pairs, and served the MCP tools. `tdl_get_slot` listed 228 styles that FORBID a slot as specifying it. Both read `resolve_slots` now.
**THE WORKED HOUSE CANNOT BE DRAWN AND THE REASON IS THE HOUSE'S (WP-14.21).** The massing puts the dining room's fire on the west gable, and the dining room's own record puts it on an interior wall. Followed as the massing says, the butler's pantry is forced past its own 14 ft ceiling. The refusal stays the guided example, and WP-14.28, the tour, is NOT BUILT. **Ruled 26 Sep (WP-14.33): the style's massing and kit govern the fire's wall**, so the refusal is the house's own on a ruled reading.
**EIGHT RULINGS OF 26 SEP 2026 ROUNDED THE TRANCHE OUT, AND WP-14.33 EXECUTED THEM** (`docs/reports/wp-14.33-the-eight-rulings.md`, PRD §I):
- A refusal is brick everywhere, and a link is ink with a gilt underline. A button that is a link takes `.tdl-link`, which carries the hover state an inline underline cannot.
- A corpus fact in app prose is derived or a glossary record. `copy_ratchet`'s PROSE scanner reads each JSX paragraph off the element tree, and STRINGS reads every string of twelve or more words. Both baseline by identity, with no `corpus` class.
- A description carries no build history: a parti's goes in its `note`, and `validate.py` sweeps the `description` of every record kind a page shows. Other fields those pages print are not swept: `oq/build-history-is-shown-in-page-fields-the-description-sweep-does-not-read`.
- A variant id repeats in a kit slot only as a condition, in the kit files (`check_kits.py::check_duplicate_variants`) and in the RESOLVED record, which is what consumers read.
- Nothing applies a `regions` or `construction` condition, so 249 resolved rows read as canonical or forbidden everywhere. That is filed as `oq/a-variant-status-conditioned-on-a-region-or-a-construction-is-never-applied`.
- **And a pre-commit run piped through `tail` let red tests in**: `b33b210` went in with 2 failed, not 1. The second was `test_determinism.py::test_corpus_globs_are_sorted`, which stayed red until `36c52f9`. `51e5151` records the first. Read the exit code of pytest, not of the pipe.
- **A TEST THAT PATCHES AND THEN SOLVES POISONS THE SOLVE CACHE for every later call at the same key.** `geometry._SOLVE_CACHE` is keyed on nothing a test can patch. Two hearth tests solved the SHIPPED Tidewater record at the heuristic engine's key under a raising `stack_axes`, and the result outlived the patch. That put `test_openings.py`'s fixture pin red in one shard order, and it had kept `test_the_plate_draws_the_breast` green inside its own file for longer than this package. That test fails ALONE on WP-14.32's tree, 2 breasts against 3, and the plate is right, because the dining fire is refused and named. Pre-existing, and surfaced when two new test files repacked the shards. Use `monkeypatch.setattr(GEO, "_SOLVE_CACHE", {})` BEFORE the solve, or a clear in the `finally` of the `try` that solves. `tests/test_determinism.py` reads that off the AST now; its first version read text and passed an isolation made after the solve. **A test that passes only in its own file's order is a test of the order; run it alone before trusting it.**
- **THE ADVERSARIAL AUDIT OF WP-14.33 FOUND NOTHING BLOCKING AND A GREAT DEAL WORTH FIXING, ALL FIXED** (report §VI). The headline: **R8 was true of the kit files and false of the resolved kits.** `resolve_kit.apply_variant_ops` indexed an id to its LAST row, so a child's `replace` over a parent's plain-plus-conditional pair left the plain row standing, and `tidewater-georgian`'s gambrel resolved `permitted` AND `forbidden`. It acts on every inherited row of an id now: 6 triples over 3 styles went, and nothing else in the 164 moved. **And three copy scanners shared a regex comment-stripper that read the `accept=` file-type pattern in `Transcription.jsx` as a comment, so 79 of that file's lines were unread by every scanner in three test files.** `workbench/app/src/sourceReader.mjs` is the one lexer they share now, held against `@babel/parser` on every comment, JSX element, paragraph and string. **The rule it adds: a guard that holds TOKENS says nothing about the components that choose them.** Four refusals were drawn in `--sev-serious` or gilt while every token was right, and three navigating controls were still gilt.
**SHARD `check_all` IN `git worktree`s, NOT `git archive` EXTRACTS.** Seven tests and `check_ids.py` ask git for the tracked population and go red in an extract with no `.git`. That looks exactly like a regression and is not one (WP-14.32 §III.3).
**EVERY DEFINITION IS A GLOSSARY RECORD AND THE APP WRITES NONE**: `glossary/*.json`,
`schema/glossary-term.schema.json` and `build/check_glossary.py` (the 54th check) verify every
quotation a record's basis makes. A label, a heading or a tooltip the app needs is a record, and
`src/copy_ratchet.test.mjs` refuses a new long title or a typed count BY IDENTITY.
`GET /api/glossary/about-tdl` is the one ungated corpus path, ruled so the Gate can say what this
is. The shell asks for nothing gated until it knows the lock.
**AND THE LOUPE PAINTED ITS TEXT FROM A LAYOUT IT HAD ALREADY LEFT, AND NO CHECK COULD SEE IT
(WP-14.15).** `PlateViewer` gave the stage its measured width and its fitted scale in one commit,
and Chromium painted every SVG text from the first layout while `getBBox`, `getBoundingClientRect`
and `getScreenCTM` all reported the second. The effect:
- the labels of Lucas's own `trim-classical` plate were painted 1.2× out, clear of their leaders
  and off the frame;
- the bench sheet's bay-grid figures were painted up to 52 px off.
The walk's *"every label inside its frame"* check reads `getBBox`, and was green throughout. The
stage's content is keyed on the measured width now, and the guard compares PIXELS: the first fit
against a fresh one, byte for byte. **A check that reads geometry cannot see paint; when a
drawing must be seen to be right, look at it, and guard it by what was painted.**
WP-14.0's report is the analysis named above, and WP-14.1 through 14.15 each have their own. The
last is `docs/reports/wp-14.15-the-picture-the-geometry-did-not-see.md`, and PLAN-OF-ACTION's
Phase 14 board names every package's report by filename.

**AND READ `docs/reports/tidewater-layout-diagnosis-2026-09-04.md` BEFORE TOUCHING THE PLACER, THE
SHEET OR THE PARTI (4 Sep 2026).** Lucas put the bench's own Tidewater sheet in front of a session
and asked for the diagnosis before his own list. Fifty-one findings, eight root causes, four strata
(Part IX says which fixes are everybody's, the instrument's, the parti's, or the style's), and the
finding that decides the order: the plate's *"PLACEMENT PROVED (CP-SAT) AGAINST THE RECORD'S
DECLARED FACTS"* sits over a placement that set aside SIXTEEN declared exterior walls, both ends of
the passage among them, with `objective: null` -- the compositional objective never ran, so every
soft term the corpus has was inert on the engine the bench draws, and the search it refuses to draw
scores 712.6 against the proof's 835.0. **Relaxed is not proved.** The declared record is
infeasible in one rectangle because its `exterior_walls` are the exposures of a five-part house.
**BOTH OF THE DIAGNOSIS'S TWO MISSING LAYERS WERE BUILT AND THIS PARAGRAPH WENT ON DENYING
THEM.** It read *"There is no hearth anywhere in the plan layer and no axis vocabulary anywhere
in the code. The work is `PLAN-OF-ACTION.md` Phase 11, WP-11.1 through 11.11, nothing started"*
until 10 Sep: `build/axis.py` landed at WP-11.3, `build/hearths.py` and the plan record's own
`hearth` array at WP-11.4, the container's four rulings were taken at WP-11.6 and WP-11.9, and
**WP-11.1 through 11.15 are COMPLETE**, WP-11.16 -- the record edit -- being what is left. The
diagnosis is unchanged and is still the thing to read before touching the placer, the sheet or
the parti; what was stale was this paragraph's account of what had been done about it, in a
READ-THIS-FIRST heading, telling the next reader the corpus lacks two layers it has.

**PHASE 12 — THE SHEET IN THE ROUND — IS PLANNED AND ITS BRIEF IS A PRD (8 Sep 2026).**
`docs/prd/phase-12-the-sheet-in-the-round.md`, cited by filename, the first document in a new `docs/prd/`.
Lucas asked for the interaction in Dilum Sanjaya's post on 2D schematics transitioning into 3D — named
views, a camera tween, annotations anchored to the model, view-specific furniture — and asked whether SVG
was still the medium or a BIM or Blender layer was now required. **The answer is WP-5.11's own finding one
dimension up: the format was never the constraint.** A format serialises what is modelled and cannot
invent what is not; what is missing is the layer between, and this time it is a constructed-3D scene
(`build/scene.py`, pure Python, a leaf) with three.js drawing what Python models, the SVG plates staying
authoritative and overlaid on the model at every named view to keep the two honest, and Blender and IFC
staying what they are — export targets. **All nine of the PRD's rulings were taken on 8 Sep, the day they
were put, and an APPROACH perspective view at 5′-6″ was added to v1** with its dimensions withheld,
because a perspective dimension is never true.

**AND THE REVIEW THAT ADOPTED IT FOUND THAT THE DRAWING SET IS NOT ONE BUILDING, WHICH IS WP-12.0.**
`corpus.drawing` routes the plan, section and bearing plates through `_placed` — WP-6.4's one placement per
set — and then calls `build_elevation(plan, pt)` and `build_roof(plan, pt)` **with no section**, so both
fall into `structure.build_section`'s heuristic default, whose own comment says that default is *"for
INTERNAL callers ONLY"*; the DXF export path repeats it. The elevation READS placement, so wherever CP-SAT
reaches a proof the elevation plate is of a different house from the plan plate beside it — under the
banner WP-6.4 wrote saying *"one drawing set is one building or it is nothing"*. Pre-existing, invisible to
every test, and it would have surfaced as a failure of the scene's own agreement assertion and been blamed
on the scene. **In the same package: `render_elevation` has taken a `face` argument since WP-3.2 and
`corpus.drawing` has passed `body.face` since WP-5.1, and NO CLIENT HAS EVER SENT ONE** — three of the four
elevations this system can already draw have never been looked at.
**And two citations in the PRD would have failed the build the moment it was committed** — report paths for
reports that do not exist yet, which `check_ids.py::check_reports` refuses BY CONSTRUCTION, and an
open-question slug wrapped across a newline, which `check_citations.py` reads line by line and sees as its
truncated left half. Both are the shapes this file already records for the two parallel Phase 11s and for a
code span straddling a newline, met in a new place; both were corrected before the commit and **both guards
were then driven to prove they fire**, which is the only thing that has ever caught one of these.

**WP-12.0 THROUGH WP-12.9 ARE BUILT (8-9 Sep 2026) — the whole of the phase, 12.8 being the
adversarial audit and 12.9 the five items it deferred, each with its own entry below.**
WP-12.0 is the drawing set made one building
again (`docs/reports/wp-12.0-the-drawing-set-was-not-one-building.md`) and WP-12.1 is the scene
record (`docs/reports/wp-12.1-the-scene-record.md`, layer doc `docs/scene.md`): `build/scene.py`,
pure arithmetic and a leaf, which imports `export_ifc.slab_boxes`, `structure.wall_thickness`,
`hearths.breast` and `compass` rather than restating one of them, refuses to carry a numeric
literal that is a dimension (a source-reading test), and says three things rather than two --
drawn, `not_modelled` with a reason, and `judgment`. **ITS FINDING IS THAT THE ROOF WAS NEVER
OVER THE HOUSE**: `roof.py` lays the roof out over the OUTSIDE footprint from (0,0) and
`structure.py` lays the walls out over the CLEAR one from (0,0), so read literally the roof sits
**1.29 ft east and north** of what it covers -- invisible for as long as no surface drew a roof
and a room in one picture, which is until now.
`oq/the-roof-record-and-the-plan-record-do-not-share-an-origin`. **And two of the package's own
defects were invisible in every part and obvious only in the whole** -- every exterior wall grew
INWARD (each the right thickness in the right place, the envelope 2.58 ft too small) and the east
gable stood at a y coordinate -- both caught by summing the extent rather than by reading the
expression. **The scene's selftest runs INSIDE `validate.py`** so `TOTAL_CHECKS` does not move,
which is WP-11.6's precedent.

**WP-12.2 IS THE OPENING RECTANGLE, AND THE BRANCH IT EXISTS TO GUARD IS UNREACHABLE FROM THE
CORPUS (`docs/reports/wp-12.2-one-opening-rectangle.md`).** `(x0, x1, sill, head)` was written out
THREE times -- `render_elevation._window` for a sash, `render_elevation._entrance` for the door
(the one the PRD did not know about) and `export_dxf._win` -- and **so was the LOOP**, which is
the half that bit: when the blind bay arrived (OQ 85) the SVG learned to skip the bay a stack
stands on and the DXF did not, so the CAD file drew a window through a chimney and the export
selftest could not see it, because it round-trips FINDINGS and not geometry.
`elevation.opening_rects(elev, face)` is the one spelling now, with `build/scene.py` as the third
caller (40 and 32 `opening-frame` solids; `not_modelled` 2 -> 1 and 3 -> 2).
**AND ITS LARGEST FINDING WAS INVISIBLE ON THE TWO SHIPPED PLANS.** Both renderers resolved the
upper storey as `next((s for s in storeys if s["index"] == 1), ground)` -- falling back to the
GROUND storey -- and then drew a second row of windows at that datum unconditionally. **Six of the
eleven plans that build an elevation state only storey 0**, so each was drawing a whole row of
openings its record does not hold, above the real row in the cornice zone: `good-02`'s south
elevation drew ELEVEN `op` rectangles where the record holds six. Corpus-wide, **244 window
rectangles become 124 over 24 plates**. Both shipped plans are two-storey, so the first
measurement of this package -- taken over those two -- reported that the lift changed nothing but
four pixels. **`verifying a corpus-wide change on the plans that happen to ship is verifying it on
2 of 164 styles` is in this file, and it was still the thing that nearly shipped.** The refusal
carries the right reason of TWO: a storey the section does not state is a fact about the BUILDING,
a storey with no `grade_to_floor_ft` is a fact about the RECORD.
**ALL SIXTEEN PLAN RECORDS PRODUCE ZERO BLIND BAYS**, because WP-11.4 moved the stacks onto stated
flues, so a parity test over the shipped plans would pass with the skip DELETED -- the guard is
driven and asserts its own premise.
**THE UNIT WAS CHOSEN BY MEASUREMENT AND THE RESIDUE IS PUBLISHED**: over the 144 opening edges
the two shipped plans actually draw,
an inches-first rectangle moves **0** DXF coordinates and **2** printed SVG ones, a feet-first one
0 and **64**. (The first published figures were 216 and 100, swept over every combination of bay
centre and stated width -- a superset of what is drawn, and a denominator nobody draws.)
The two that move are one decimal tie -- the true value is exactly 203.35 px and
`:.1f` resolves it by which side of the ulp the double lands on -- so 6 of 8 SVG plates and 8 of 8
DXF plates are byte-identical on the two shipped plans and the other two move 0.05 in of
building; corpus-wide it is 16 of 44 SVG and 20 of 44 DXF, and every other movement is the
one-storey row above. **The DXF has no ties at all** -- it never leaves inches.
**AND IT FOUND THREE THINGS WP-12.1 HAD SHIPPED.** An opening extruded OUT of its wall on the
north and east faces (`at` was the outside face with an always-positive thickness; it is the LOW
face now, stated in the schema); **the same error in the GABLE ENDS, with WP-12.1's own test
ratifying it** -- that test compared the gable's `at` against the OUTER face of the wall extent,
which is exactly where the wrong contract put it, so both gables stood 1.29 ft clear of the house
above the eave under a green assertion saying each *"stands on the face it names"*; and a `bounds`
block that was the right SIZE in the wrong PLACE, offset by one wall thickness, **which no
agreement figure could see because none of the three reads `bounds`**. All three were found by
drawing the scene and looking at it -- three geometry defects in two packages that every number
in the record accepted. **A test written against the wrong contract is worse than no test**,
because it converts the defect into a claim.
**AND `docs/export.md` DESCRIBED TWO DIFFERENCES BETWEEN THE DXF AND THE SVG AND NEITHER EXISTS**
-- a 0.9x window shrink and a fixed 3 ft door, both false since WP-6.2 gave every opening a placed
width. Measured: the plan SVG draws 2.0/2.5/3.0/3.5/4.0 ft against a record stating exactly those
five, and eight distinct door widths from 2.2 to 6 ft are each placed at their own size. **The
test the paragraph cited could never have caught it**: it asserts the DXF's widths are a SUBSET
of the recorded ones, which is true whether or not the SVG shrinks -- one half of a claim about
two surfaces.

**WP-12.3 IS THE SCENE ROUTE, AND THE MEASUREMENT THAT DECIDED ITS SHAPE IS ABOUT THE METER RATHER
THAN THE CLOCK (`docs/reports/wp-12.3-the-scene-route.md`).** `corpus.scene()` returns the scene,
the PLACED record and every named view's plate together, behind `POST /api/scene` with `_heavy` and
`_plan`; `api.scene` is the client wrapper. Measured on `tidewater-georgian-careful` at `auto`: a
cold solve **37.48 s**, an already-placed record **0.00 s**, `build_scene` **0.00 s**, all six
plates **0.38 s**, the whole call **38.46 s** -- everything but the placement is **2.6% of it**, and
the response was 376,574 bytes raw and about 71 KB gzipped **at gzip level 6, which is not the level the server deploys** -- re-measured at WP-12.8 on this tree it is **621,870 raw and 97,442 at the level 4 `GZipExceptSSE` actually uses**, because WP-12.6 and WP-12.7 took the scene from 101 solids to 500. **The 2.6% is a TIME claim and is intact; read as a size claim it is inverted** -- the placed record is 9.4% of the raw bytes, so ninety per cent of the response is everything but the placement. **A reader who profiled this route would
have concluded the plates were free and reached the opposite design**: six plates fetched one at a
time beside the scene is SEVEN calls against `limits.heavy_calls_per_hour()` of 60, which is eight
record changes an hour where one call buys sixty. `SCENE_PLATES` holds the six views that carry a
plate and **APPROACH is deliberately absent, because a perspective dimension is never true**. The
placed record comes back for a second reason and it is not a cache -- it is WP-6.4's rule, and a
client that keeps it pays 0.00 s on every later export or evaluate.
**AND THE PACKAGE'S TWO DEFECTS SPLIT EXACTLY THE OTHER WAY FROM WHAT A READER WOULD GUESS.** `B`
and `_os` are per-function LOCALS in the three neighbouring functions that use them -- two
`NameError`s on the tests' first two runs, and **neither was reachable by reading**, because the
surrounding code reads as though both were module-level. The one found BY reading was the serious
one: the first draft forwarded the RESOLVED parti record to `drawing()`, which calls
`core.load_parti` itself and takes a caller's STRING -- handed a dict it does
`os.path.basename(str(dict))`, finds no file and returns `None`, so **every plate would have been
drawn with NO PARTI while the scene beside it used one**, WP-12.0's own defect reintroduced by the
package that depends on WP-12.0. **This package's own digest guard cannot see that**, because
`_placed` stamps the digest on the record it was HANDED and that record is the same either way; a
guard proving two drawings share an input says nothing about what each did with it.
**AND THE FIRST PLATE FIGURE PUBLISHED WAS 0.70 s AGAINST A REPRODUCIBLE 0.38** -- measured in a
process that had not yet loaded the drawing pipeline, so it carried the module loads. Corrected in
five files by sweeping for the retired number, which is this file's own rule after a correction.

**WP-12.7 IS THE ENTRANCE AND THE PORCH, AND ITS CENTRAL DELIVERABLE ALREADY EXISTED
(`docs/reports/wp-12.7-the-entrance-and-the-porch.md`).** The doorcase and the stoop stand up and
the model can be walked up to at 5'-6": **Tidewater 492 -> 500 solids, the spec Colonial
368 -> 374**, `not_modelled` 1 -> 8 and 3 -> 8, the app suite 147 -> 156.
**THE PRD ASKS THIS PACKAGE TO REFUSE THE PORCH COLUMNS "AND NAME THE MISSING RULE", AND
`build/threshold.py` HAS DONE EXACTLY THAT SINCE WP-11.4** -- on both shipped plans, in the
record's own words: *"'tidewater-georgian' states no canonical portico (canonical porch type:
stoop-only), and its `portico_bays` of 1 is conditioned by its own slot rule"*. I derived the
refusal independently from three unmet preconditions before finding it. `_porch` READS
`plan.threshold.unplaced` and republishes each reason, and a source guard refuses `portico_bays`,
`intercolumniation`, `porch_support` and `porch_type` anywhere in that function. **Following the
brief literally would have written a second reader of one rule** -- this repository's
most-repeated defect, met twice in the package before. Re-derived rather than quoted: **23 nodes
make a portico canonical, 8 resolve a bay count, 1 states a diameter, 0 have all three.**
**A PILASTER IS NOT A MEMBER OF THIS DOORCASE AND THAT IS MEASURED.** door + 2 casings +
2 sidelights = **84.199** = `entrance_composition_width_in` to the thousandth of an inch (the
spec Colonial within 0.001); the same sum with the stated `pilaster_width_in` gives **88.875**.
The composition's own arithmetic excludes the member, and the test asserts the discriminator as
well as the reconciliation, because "no pilaster is drawn" passes with the function deleted.
**AND THREE MORE OF THE BRIEF'S SENTENCES ARE OVERTAKEN BY THE TREE.** `order_at_the_eave` NAMES
NO ORDER -- it is a three-state verdict on whether an order engages the WALL, and both plans read
0. The shaft diameters are equal by a stated, disclosed parallel-shaft fact (`elevation.py` 431),
so a lathe would invent a taper. And *"the porch: deck and roof already in 12.1"* is wrong twice:
the scene drew neither, and **both shipped plans place their `entry-porch` INSIDE the
footprint**, so its floor is the ground slab and its roof is the main roof. `deck` carries the
stoop's risers and nothing else; `porch-roof` is unused, and that is the record rather than a gap.
**THE STOOP'S TREADS RECONCILE AND ITS RISERS DO NOT**: `(rc - 1) x tread` is 2.1667 ft against a
flight depth of 2.167 -- the top riser lands on the platform, which is the porch room -- while
`rc x riser_height` is **1.719 ft against a `grade_to_floor_ft` of 2.0**, three and a half inches
short of the floor it serves. That is `oq/a-child-band-replaces-an-ancestor-derivation` reaching
its SECOND consumer, WP-12.6's sill being the first. Reported, and no fourth riser is invented.
**THE TRANSOM IS STATED BY THE RECORD AND DRAWN BY NOTHING.** `elevation.py` dimensions the whole
family together -- height, width the door leaf's, head rise 0 -- and feeds it to two faults;
`render_elevation._entrance` draws none. Drawing one here would make the model and the plate two
different doorcases, so it is REFUSED and the disagreement is the finding
(`oq/the-record-dimensions-a-transom-and-no-drawing-draws-one`); the guard reads
`render_elevation.py`'s own source so the refusal cannot outlive the omission.
**THE FRAME IS THE UNION OF WHAT IS DRAWN NOW, AND CONTAINMENT ALONE WAS HALF A GUARD.**
`bounds` was stated off the footprint (WP-12.1), found the right SIZE in the wrong PLACE
(WP-12.2) and grown over the chimneys by hand (WP-12.6); this package needed two more cases -- a
cornice projecting out of its wall and a stoop 3.5 ft clear of the house. **A frame maintained as
a list of exceptions is wrong the moment somebody draws a thing not on the list**, and invisibly.
`_extent` RAISES on a primitive it does not understand. **And swapping the axes in its `xz`
branch left the whole suite GREEN**, because a wrong mapping makes the frame a SUPERSET -- a
frame too large is a real defect in the other direction that nothing could see, so the frame is
asserted TIGHT as well as containing, by a test that keeps its own independent extent reader.
**THE APPROACH IS IN, AND A PROJECTION IS A KIND RATHER THAN A SETTING.** Two cameras, not one
with a flag; a move between them is a **CUT**, because a camera cannot be half a projection. The
eye stands off the front the record names at the ruled 5'-6" and the DISTANCE IS DERIVED from the
framing -- measured on the Tidewater scene, 73 ft in front, looking **up 8.5 degrees**, because
the house's middle is nineteen feet up and the eye is not. **Eye height is the ruling's; the
field of view is EDITORIAL and says so**, which is admissible only because nothing is measured
off this view. Four refusals: a point behind the eye returns `null` rather than a finite,
plausible, MIRRORED coordinate (WP-5.11's class); no flat plate is laid over a perspective (no
uniform scale, so no affine -- and the case that matters is a PERSPECTIVE POSE AT A FACE VIEW,
which the app reaches the moment a reader at the approach drags the camera); `plateKeyFor`
returns null; and the furniture table gives it a compass and no measurement.
**AND THEN THE APPROACH SCREENSHOT SHOWED TWO PALE BOXES AT THE BOTTOM OF THE FRONT, WELL AWAY
FROM THE DOOR -- AND THEY ARE THE STOOP.** Measured rather than concluded: **the elevation draws
the front door at 32.79 ft and the placement seats it at 38.21** on the Tidewater plan, **25.67
against 47.00** on the spec Colonial -- 5.42 ft and **21.33 ft** apart, and on the spec Colonial
**the drawn front door stands over the GARAGE**. `elevation._face_bays` writes
`kinds[mid] = "door"` -- the entrance goes in the MIDDLE BAY of the front, always -- while
`openings.place` seats the real door where the porch room's own wall allows. Each record is right
on its own and **no surface had ever drawn both**: the scene takes the doorcase from
`opening_rects` and the stoop from `plan.threshold`, so the model is the first picture in this
project with the two in it at once. That is WP-12.1's own finding repeated -- *invisible for as
long as no surface drew a roof and a room in one picture*.
**AND THE CHECKER CONVICTS THE HALF THAT IS NOT DRAWN**: `plan_check` emits
`drawn-door-off-the-centre-bay`, serious, off `axis.door_bay` -- *"The front door stands in bay 5
of 7, not the middle bay"* -- so the corpus criticises the PLACEMENT for a displacement the
DRAWING silently corrects, and the plate a reader turns to is evidence against the finding beside
it. **Nothing is moved**: correcting the elevation moves sixteen shipped plates and has a ruling
in front of it (WP-11.7 says the facade is a RESULT, which argues for the placement; WP-11.3
swept and deleted a centre-bay score, which argues against moving the placement).
`_entrance_agreement` draws both where their own records put them and states the disagreement
naming BOTH positions -- either alone reads as a defect in the other record rather than as a
disagreement between two -- taking the placed figure from `axis.door_bay`, the one reader
`plan_check` convicts on, so the disclosure cannot disagree with the finding it is about.
`oq/the-elevation-draws-the-front-door-where-the-composition-wants-it`.
**LOOKING FOUND IT AND MEASURING ADJUDICATED IT, WHICH IS WP-12.5'S RULE WORKING IN BOTH
DIRECTIONS** -- the picture was evidence that something was worth measuring and nothing more.
**AND THE SURFACE NEEDED NO CHANGE AT ALL** -- `namedViews` offers the chip only where the record
names an entrance front, and the two null-returning readers do the rest. That is the leaf design
paying for itself.
**FIFTEEN MUTATIONS, TWO OF WHICH DID NOT LAND AND NEITHER WAS READ AS EVIDENCE**: one matched
nothing and one landed as a SYNTAX ERROR, so it interrogated a broken file rather than the
defect. Two more were BLIND on their first run -- the plate refusal sat behind an existing null
return, and the containment guard above -- and both were re-cut against the case they exist for.
**And a walk check read `0 px of canvas` on a working model**, because it selected
`[data-round-canvas] canvas` and that attribute is ON the canvas: a check that reads zero because
its selector is wrong is indistinguishable from one that reads zero because nothing was drawn,
which is WP-12.5's own finding wearing the other face. The renderer publishes
`data-round-solids` now rather than the walk sniffing the DOM for it.

**WP-12.8 IS THE ADVERSARIAL AUDIT OF 12.6 AND 12.7, AND ALL FOUR OF ITS BLOCKING FINDINGS ARE
ONE MISTAKE MADE THREE WAYS — A COORDINATE READ IN THE WRONG FRAME
(`docs/reports/wp-12.8-the-adversarial-audit-of-phase-12.md`).** Four read-only auditors on
different angles, sixty mutations in an isolated worktree, and every figure an auditor reported
re-derived here before it was acted on -- which is how one headline was found overstated.
**NOT ONE OF THE FOUR WAS VISIBLE TO ANY ASSERTION IN THE TREE, AND THE REASON IS EXACTLY
REPRODUCIBLE: every test written for those two packages read a member's IN-PLANE extent and not
one read the third coordinate.** When a package adds a dimension, assert on that dimension.
**EVERY DRESSED MEMBER ON THE NORTH AND EAST FACES WAS DRAWN INSIDE ITS OWN WALL.**
`_face_extrude` returns the LOW face, which is right for the opening FRAME (its thickness is the
whole wall) and wrong for anything thinner: on S and W the low face IS the outside face, on N and
E it is the inside one. `spec-builder-colonial`'s north wall runs y 30.750 to 31.417 and its
muntins, meeting rails, shutters, door surround, both sidelights and flush frieze all sat at
**30.747** -- and **that plan's entrance front IS the N face**, so its whole doorcase was inside
the house with two projecting mouldings outdoors above a blank wall. **1,769 dressing solids on
the wrong side against 1,713 on the right, of 3,482** -- re-derived here rather than taken on
report, counting out the projecting entablature members, which were already face-aware.** It is WP-12.2's own defect with the sign reversed.
`_on_the_outside_face` is the one spelling.
**`_chimneys` READ `grade_to_cap_ft`, A KEY NOTHING IN THIS REPOSITORY WRITES**, so the `or` fell
through to an editorial 2.0 ft above the ridge on EVERY stack on EVERY plan: 41.03 ft drawn
against a stated 47.03, **below the 6 ft minimum the same roof record judges `ok: true`** -- the
model breaking a rule the record passes -- and six feet from where `render_elevation` puts the
same stack. `roof.py` writes `total_height_grade_ft`. **The literal guard could not have caught
it, because `2.0` is in its STRUCTURAL exemption**: a guard that exempts by VALUE cannot tell an
index from a dimension, and that limitation is in the test now.
**AND `_chimneys` WAS NESTED INSIDE `_roof`'s SUCCESS PATH**, which returns early on a roof with
no judged ridge -- so on the spec Colonial, a four-over-four whose hearth is `gable-end-paired`,
the stacks were not undrawn but UNCONSIDERED and the layer said nothing, while the roof record
carried the reason in full. A stack is read beside the other layers now, not behind another
layer's guard.
**`_entrance_agreement` COMPARED THE ELEVATION'S `u` AGAINST A CLEAR-FRAME PLAN COORDINATE**, one
exterior wall apart -- so WP-12.7's published 5.42 and 21.33 are **6.71 and 22.00**, and, far
worse, **a house whose two records AGREE would have been convicted by `t_ext`**. Corpus-wide the
true count is 4 disagreements and 7 could-not-evaluate. **The test recomputed `drawn` the same
wrong way and therefore ratified the defect**; it reads the surround solid the scene drew now.
**A CALLER-SUPPLIED RECORD COULD BUILD HALF A MILLION SOLIDS.** `_porch` draws one per riser and
`riser_count` is an unbounded `integer`; the loop's break is defeated by a tread small enough,
because the difference GROWS. **The first report said one integer was the amplifier and it is
not** -- re-derived, `riser_count` alone is bounded by the flight's own depth (2 solids at
200,000); it takes a second poisoned field, `tread_depth_in: -1.0` giving 99,999. Three bounds
now, two the record's own and one a named guard that refuses the excess BY NAME.
**AND `bounds` STOPPED BEING THE ENVELOPE WITHOUT TELLING `frame.js::modelAt`**, which registers
a flat plate against the outside wall face: the Tidewater E plate slid **2.166 ft** and the spec
Colonial W plate 0.459, on both shipped plans, with nothing red -- `plateTransform` fits off two
points, so the error is a rigid slide of the whole drawing. `bounds.envelope` is published beside
it and `modelAt` REFUSES a record stating none rather than falling back.
**THE VIEWER HAD NO PEN FOR THE `construction` INK**: `PEN`/`INK` carried `hidden` and `grid`,
which no solid may declare, and not `construction`, which is the ink of the two chimney axes --
the only `judgment` solids in the corpus -- so a judgment drew at a measured edge's weight and
colour. Three vocabularies and no assertion relating any pair; there is one now, in both
directions.
**AND DRAGGING THE APPROACH MOVED THE SUN AND NOT THE HOUSE**: the orbit rewrites `azimuthDeg`
and `elevationDeg` and a perspective camera reads neither, so the picture froze while `reshade`
swung the light across it and the caption dropped to FREE VIEW on a view `poseFor('free')` cannot
restore. Refused rather than orbited -- a standpoint at 5'-6" whose caption prints that height is
not a camera you fly.
**AND THE PICTURE FOUND ONE THE FOUR AUDITORS DID NOT: EVERY HEARTH WAS TWO FEET
UNDERGROUND.** `hearths.breast` is a PLAN rectangle carrying no z and `_hearths` wrote 0.0, so on
a house whose ground floor is 2.0 ft above grade all three fires lay under it, on the lawn --
invisible in every orthographic view and plain in the APPROACH, which is the view WP-12.7 added.
Pre-existing since WP-12.1. **The looking only raised it**: three marks at the wall foot could have
been the stoop or the water table, and projecting the breast corners through `frame.js`'s own
approach camera is what named them (484-546 and 1053 against a stoop at 824-878). Eight packages
running for the technique, and WP-12.5's rule holding both halves.
**494 OF 500 SOLIDS SAY WHICH STOREY THEY STAND ON, AGAINST 57 BEFORE** -- `explode: levels`
lifted the structure and left every window, bar, shutter and doorcase behind. The six without one
are the chimneys, the gables and the roof planes, which are not on a storey.
**THREE PUBLISHED FIGURES WERE RE-DERIVED AND ARE NOW THIRD VALUES**: the `three` chunk 544.7 ->
**564 KB**; `POST /api/scene` 376,574 raw / ~71 KB -> **621,870 / 97,442**, of which one half is
the scene growing 101 -> 500 solids and the other is that **the published gzip figure was level 6
where `GZipExceptSSE` deploys level 4**; and `docs/workbench.md`'s search index 665 -> **666**,
which is `check_counts.py`'s own *"a number stated twice needs claiming twice"* broken by the
number that rule was written about. **And WP-12.3's "2.6% of the call" needs its question named**:
it is a TIME claim and intact, and read as a SIZE claim it is inverted -- the placed record is
9.4% of the raw bytes, so ninety per cent of that response is everything but the placement.
**TWENTY-FOUR MUTATIONS, ALL RED FROM A GREEN BASELINE, AND TWO OF MY OWN GUARDS WERE BLIND ON
THEIR FIRST RUN.** One ran over the two shipped plans and both are in the same state, so a
mutation collapsing two states left it green (WP-11.15's *a fixture where both branches return
the same number guards neither*, met in a boolean); the other searched a whole function head for
a string that also appears in the line it was not about. **And the auditor found four guards from
12.6 and 12.7 that could not fail**, the worst being a purely negative body under a docstring
claiming *"the refusal must say that rather than a stack silently not appearing"* -- deleting the
refusal AND deleting `_chimneys` entirely both left it green.

**WP-12.9 CLOSES WP-12.8'S FIVE DEFERRED ITEMS, AND THE FIRST OF THEM WAS NOT THE QUESTION THE
AUDIT ASKED (`docs/reports/wp-12.9-the-deferred-items.md`).** WP-12.8 deferred the chimney's plan
size as *"a data question about which record owns the figure"* -- the two readers agree at 22 in
by construction. Measured: they agree on the NUMBER on all 14 styles that resolve one, 0
disagreements, and they do not agree on whether it is a JUDGMENT.
**THE BAKE HAS NEVER CARRIED A JUDGMENT FLAG.** `brick-course` states the stack's plan size
`judgment: true` -- *"twenty-two inches on the default coursing is between sizes; the mason will
build 18 or 27"* -- and its baked snapshot in `kits/georgian-colonial-american.kit.json` carried
`kind: derived` and nothing else. Over the **93** snapshots matchable to a source rule,
**13 drop a `judgment: true` and ZERO carry one**: a systematic loss, not a slip.
`check_baked_snapshots` was green over all thirteen because it re-derives the VALUE and compares
nothing else -- **a snapshot can be perfectly faithful to its expression and unfaithful to
everything else its rule says.**
**AND THE CORPUS COULD NOT HAVE SAID IT ANYWAY**: `schema/kit.schema.json` admitted `judgment` on
a SLOT and not on a PARAMETER, so it could say *"this slot is a decision"* and had no way to say
*"this number is"*. The data edit failed schema validation on its first run, which is how that
was found.
**THE PLAN SHEET WAS A THIRD SURFACE AND THE AUDIT HAD COUNTED TWO.** The elevation legend
disclosed the judgment, the scene refused a solid over it and filed one -- and `render_plan.py`
and `Sheet.jsx` drew a poche square whose tooltip read *"chimney stack, 22.0 in square"*. The
scene's own note says *"the two layers disclose one judgment two ways"*; there are three, and the
third is the one where a reader is choosing a brick. `check_baked_flags` is the guard (93 matched
and agreeing, 50 could not be compared, ratcheted), the flag and **its BASIS** travel onto the
stack, and `disclosures.stack_plan_judgment` is the one spelling both plan surfaces read.
**AND WIRING THAT REVEALED THAT `render_plan.py` IMPORTS `disclosures.py` AND CALLED NOTHING FROM
IT.** That module opens *"ONE SPELLING, TWO SURFACES"* and this file adds *"do not add a third"*.
Measured: `mcp_server/core.py` calls `banner()`, so the BENCH strip is the module's output;
`render_plan.py` builds its own schedule and spells two of the lines itself at 611 and 656, and
`export_dxf.py:217` spells one a THIRD time. It was found because the new line reached the bench
and not the printed plate. The plate reads `DISC.stack_plan_judgment` for this one line;
reconciling the rest moves sixteen sheets and is
`oq/the-plate-does-not-read-the-disclosure-module-it-imports`.
**`sweep` AND `lathe` ARE OUT OF THE SCENE SCHEMA (ruled).** Both were declared by field NAME
alone -- no shape, no units, no frame -- and nothing emitted either, so an extent rule for them
would have had to invent the semantics first. 28 deletions; `_extent` is TOTAL over everything a
valid record can hold, and its raise stays because records reach it unchecked. `scene_version` is
deliberately NOT bumped: no record's shape changes, because no record could hold one.
**THE CLI PRINTED NOTHING IN THE CASE IT EXISTS FOR.** `geometry.py`'s conflict printer read
`out["conflict"]["requirements"]` and NEITHER key exists in this tree; the writer states
`infeasible.conflicts`. It is `geometry.conflict_lines` now -- a function so the branch can be
DRIVEN, since no shipped record reaches it -- and its test holds the reader against the prover's
own K5 output rather than a shape written by hand.
**AND TWO SCHEMA-IMPOSSIBLE KEYS LEFT `moves.py`**: `rooms[].type` and `required_rooms` are not
merely absent from all 17 grouping records, they fail validation (`additionalProperties: false`
at both levels, `room` required). **That distinction decided the fix** -- this corpus KEEPS a
fallback that cannot fire and REMOVES a check that cannot fire, and the schema being the guard is
what makes this a removal.
**ONE SHIPPED SHEET OF SIXTEEN MOVED, AND THE ACCOUNTING WAS PROVED RATHER THAN REASONED**: +296
bytes on the Tidewater plan, four tooltips and one schedule row (canvas 962 -> 976, every row
below shifting by exactly 14), nothing in the drawing field. Removing the ONE field this package
added and re-rendering gives all sixteen byte-identical to the previous commit.
`CORPUS_SHEET_SHA` `535077ae0bca1ea2` -> **`c4210345a77b9904`**, stripped `373d0116be7cecb8` ->
**`b620afc41d04b412`**.
**AND THE HARNESS THAT MEASURED IT WAS WRONG ONCE.** The first sweep hashed the sixteen files in
FILENAME order where the test hashes `plans/` then `plans/reference/`, and produced a confident
pair of hashes of nothing anybody computes -- one edit from being pinned. The control caught it:
re-running the same harness on a `git archive HEAD` checkout and requiring it to reproduce
`535077ae0bca1ea2`. **A re-pin whose instrument has not been shown to reproduce the OLD value is
not a measurement, it is a new number.**
**AND THE BUILD FOUND THE THIRD CONSUMER OF A SIGNATURE I CHANGED.** `check_baked_snapshots` grew
an argument; `tests/test_baked_snapshots.py` went red at once and `check_counts.py:203` an hour
later on its own run. Verify every consumer means every one -- I verified two.
Eight mutations, each asserted LANDED before the colour was believed and each restored
byte-for-byte; every new guard asserts its own premise.
**THE BUILD IS 52 OF 53, AND THE ONE FAILURE WAS ATTRIBUTED RATHER THAN CALLED A FLAKE**:
`pytest tests/` returns 1 failed / 2248 passed / 4 skipped, the failure being
`test_shape_pins.py::test_no_room_is_drawn_outside_its_own_band_when_the_pins_hold`. Four runs
alternating trees against a `git archive` of `4b05806` came back **4 of 4 FAIL on each**, so the
two trees agree -- which is what this file records as that intermittent's one stable property.
The `+ 0.02` tolerance was not touched. **And the pass count reconciles exactly**: 2230 -> 2248
is +18, this package's own new tests to the test, so nothing was silently lost or skipped.

**WP-12.6 IS THE ENVELOPE DRESSED, AND ITS TWO FINDINGS ARE ONE DEFECT MET TWICE — A FIELD READ
OFF THE WRONG RECORD (`docs/reports/wp-12.6-the-envelope-dressed.md`).** Sash bars, meeting rails,
shutters and chimneys: **Tidewater 101 -> 492 solids, the spec Colonial 75 -> 368**, with
`opening-frame` UNCHANGED at 40 and 32 -- the package changed how an opening is dressed and not
which openings exist. The bars are `across - 1` verticals and `2 x high - 1` horizontals; the two
sashes of a double-hung align, so a bar is ONE member, and the middle horizontal is a `sash` and
not a `muntin`, because a meeting rail is a member and not glazing. **The two shipped plans
exercise opposite halves, which is what makes the pair an assertion rather than a sample**: the
Tidewater house carries no shutters (its own kit makes `none` canonical) and draws two chimney
axes; the spec Colonial carries 62 shutters and draws no chimney, because its roof judges no
ridge. **The SILL IS REFUSED** -- `kit.window_sill.projection_in` resolves to a BAND and a drawing
cannot draw one, which is `oq/a-child-band-replaces-an-ancestor-derivation` reaching its first
consumer. **A STACK WHOSE PLAN SIZE CARRIES `judgment: true` IS A TWO-VERTEX AXIS AND NEVER A
SOLID** (`judgment` 0 -> 2): drawing a box at 22 in would publish a dimension the corpus declines
to settle -- the mason still owes 18 or 27 -- in the one place a reader cannot tell a decision
from a measurement.
**`shutters_carried` IS SET PER STOREY WINDOW AND THE FIRST DRAFT READ IT OFF THE ELEVATION**, so
it returned `None` on every house and NOT ONE SHUTTER WAS DRAWN. The picture looked dressed, the
schema validated, every id was unique, nothing failed. **Only a CENSUS OF SOLID CLASSES before
against after could see it**, which is why that test file counts classes rather than asserting
that some solid exists.
**AND `dormers` IS PLURAL WHILE `scene._dormers` READ THE SINGULAR** (`elevation.py` 2012 writes
it; `render_elevation.py` has read the plural in both its readers all along), so the function took
`{}` on every record in the corpus and drew, refused and disclosed nothing. **ITS OWN THREE TESTS
CORROBORATED THE DEFECT**: all three DRIVE the function with a hand-built dict, and that dict
carried the same wrong key as the code, so fixture and defect agreed with each other and all three
passed. **A driven test proves the branch runs and says nothing about whether anything reaches
it.** It was found by reading the WRITER to check a claim this file's own plan block made about
something else -- and that claim was itself false, which is the third finding: `PLAN-OF-ACTION.md`
said to avoid `placeable` and `not_drawn_reason` "because they do not exist", and both are written
at `elevation.py` 1971-1980. Following it would have re-derived one judgment from another.
**AND THE FIX'S FIRST VERSION FILED A REFUSAL ABOUT NOTHING.** With the key corrected the shipped
corpus moved, `not_modelled` 1 -> 2 and 3 -> 4: both plans state `dormers.stated: True` with
**`count: 0`** -- a MEASURED ZERO -- and the function, gated on `stated`, refused to model dormers
that are not there. **A refusal about something that does not exist is the fake-unjudged collapse
wearing its other face**, and is exactly as dishonest as a fake pass. `elevation.py` 1954 settles
it: `placeable` and `not_drawn_reason` are written only where the count is truthy. Gated on the
count, the census returns to 1 and 3 -- the same numbers as before, now for the right reason
rather than by accident.
**AND ONE OPENING HAD TWO NAMES, WHICH IS WHY THE GUARD WRITTEN TO CATCH THAT COULD NOT.**
WP-12.2's blind-bay guard counted EVERY SOLID where its own docstring named the FRAMES, so it went
red on a package that had not touched the blinding (blinding a bay now costs 22 solids: two
frames, two rails, eighteen bars) -- the LOUD half of the selector fault, where the quiet half goes
blind. Re-cut against the frames, its new half asserted that a bay's dressing leaves with the bay
-- and **injecting exactly that defect left it green**, because `_openings` rebuilt the frame's id
as `{face}-{bay}-{storey}-{kind}` while `_dress_openings` keyed off `opening_rects`' own `r["id"]`.
`S-0-ground-window` against `S-0-ground-bar-v0`: no assertion relating a frame to its dressing
could hold. The frame takes the record's own name now, and **restoring the second spelling left
every suite in this repository green**, which is why there is a test and not a comment. It also
retired the neighbouring `"-ground-" in id` selector, which read a SEPARATOR and not a field and
silently matched nothing the moment the name changed. **Seven mutations, and one of them did not
land on its first run beside a green suite** -- `landed: 0` is not evidence of anything.

**WP-12.4 IS THE ROUND, AND ITS TWO FINDINGS BOTH CAME FROM A MUTATION BEING BLIND
(`docs/reports/wp-12.4-the-round.md`).** Surface 8's first plate is the model now; the five flat
plates are chips beneath it. `round/frame.js` (the camera), `round/solids.js` (the four primitives
as triangles and edges) and `round/annotate.js` (what a drawing is called) are Three-free LEAVES
under `node --test`, for the reason `build/scene.py` is one: the arithmetic that decides where a
triangle goes must be testable without a bundle, a browser or a GPU. `round/three-scene.js` is the
ONLY importer of `three` and is reached only by `await import()` -- which puts it in a **564 KB
chunk of its own** (entry 460 -> 477 KB against a 700 KB ceiling, so a reader who never opens the
Round never downloads a 3D engine) and keeps it out of `no_bare_imports.test.mjs`'s walk, because
that walker deliberately does not follow a dynamic import. The pen is `LineSegments2` at
screen-space width, so **OQ 66 is answered in the Round by construction** -- the ink does not
magnify with the zoom.
**THE `xz` FRAME IS LEFT-HANDED AND IT WOUND HALF THE HOUSE INSIDE OUT.** `PLANES.xz` maps
`(u, v, n)` to `(x, z, y)`, and **x cross z is MINUS y**, so that frame is left-handed while `yz`
and `xy` are right-handed: an outline wound one way faces outward in a gable and INWARD in a wall,
and every opening reveal and gable came out with its normals reversed. On the plate that is a flat
sun lighting half the house from inside -- WP-5.11's mirrored-arc class exactly, a model that is
self-consistent and ink that is wrong. **The box normal test passed over it**, because a box's
faces are hand-wound and never go through `sweptFaces`; the tell was a mutation of the cap winding
staying green. Orientation is COMPUTED from the solid's own centroid now, which is right whatever
the frame's handedness and whatever order the record wrote the outline in.
**AND A PLATE SERVED WITHOUT ITS METADATA IS A PLATE THAT HAS STOPPED DISCLOSING.** Serving the
flat plates out of `scene.plates` -- WP-12.3's whole argument -- was written as `got["svg"]`. The
picture was right and everything around it vanished: WP-3.2's photograph-measurable disclosure,
which face the record calls the entrance front, the relaxation count, WP-11.8's
engine-and-input-digest line. **THE BROWSER WALK WAS THE ONLY THING THAT CAUGHT IT**, on two
checks that read the caption; no Python test saw it, because `test_scene_endpoint.py` was
asserting that the picture was a picture and the defect was in everything the picture does not say
for itself. A plate is its drawing AND its disclosures, and that file asserts both now.
**AND THE REPAIR'S OWN TWO GUARDS WERE SHIELDED BY THE ASSERTION ABOVE THEM.** The block asserted
the picture first, so driving the defect back in went red on a `TypeError: string indices must be
integers` and the two disclosure assertions were NEVER REACHED -- red for a reason that says
nothing about what a plate owes. The SHAPE is asserted before the picture now, and BOTH defect
shapes are driven: a bare string, and `{"svg": ...}`, the plausible half-fix that sails past the
picture line and is caught only by the metadata guard. *A guard that runs only where the bug
cannot occur* met inside one `for` body, in the repair for the defect it was written for.
**NO PLAN IN THIS CORPUS STATES A LOT -- 0 of 16, swept** -- so `render_plan`'s whole site block
and its four `extra_*` terms are unreachable from the shipped records, `oy` equals `top` on every
plate drawn, and a mutation replacing `data-frame`'s origin with the sheet margin stayed GREEN.
Driven by hand, with the premise asserted.
**`data-frame` CARRIES A LIST BECAUSE A PLAN CARRIES SEVERAL PLATES**: measured, the Tidewater
levels' origins are 44.0 and 1177.2 px, so one frame at the root would have mis-registered the
upper plate by a whole plate's width. It states the renderer's own affine and NOTHING about the
model frame -- which model axis runs along a face is the camera's business and is under test in
`frame.js`, and a renderer claiming it too would be a second authority over exactly the fact a
mirrored drawing gets wrong.
**AND THE CORPUS SHEET HASH MOVED, WHICH THE PACKAGE VERIFIED BY HAND AND DID NOT RUN THE GUARD
FOR.** WP-12.4 diffed all 44 plates with the attribute stripped, found them identical, and
published *"16 of 16 plates byte-identical"* -- true of the stripped comparison and NOT what
`test_exterior_faces.py::test_no_shipped_sheet_moves` measures, which is the raw bytes of all
sixteen sheets. It went red at `373d0116be7cecb8 -> 535077ae0bca1ea2` and **three commits had
already shipped on it**, on an assertion whose own message names the property they were checking
by hand. Re-derived: stripped of ` data-frame='...'` the corpus is `373d0116be7cecb8` TO THE
CHARACTER -- WP-11.14's own value, so the guarantee is intact and the movement is 2,918 bytes of
attribute over 16 of 16 sheets. **A bare re-pin would have converted a defect into a claim**, so
the STRIPPED hash is asserted first and the raw one second, with a premise assertion that all
sixteen sheets really carry a frame; three mutations drive them (a byte outside the attribute, a
wrong affine inside it, the attribute absent) and each bites a different one.
**APPROACH IS NOT IN THIS PACKAGE AND WP-12.7 LANDS IT.** The 8 Sep ruling putting a 5'-6"
perspective view in v1 stands; only its package moved, because at WP-12.4 the model is an
undressed massing and eye height is where a missing cornice, dormer and door surround are least
forgivable. `frame.js` carries one projection kind. `PLAN-OF-ACTION.md`'s status block says so;
its original package text still names the chip, as this project leaves original text.

**WP-12.5 IS THE OVERLAYS AND THE MODIFIERS, AND ITS FINDING IS THAT LOOKING AT THE SHEET
PRODUCED A FALSE POSITIVE (`docs/reports/wp-12.5-overlays-and-modifiers.md`).** The six analytic
overlays and the three modifiers, each computed in a pure leaf, each stated in the caption when
active and addressable in the URL. `sheet/overlayRules.js` is the one spelling of the daylight
reach, the privacy ramp, the wet predicate and the two wash strengths -- all of which lived
INLINE IN `Sheet.jsx`'s JSX until a second surface needed them; `derive.js::elementBounds` and
`corpus.rooms_meta` are two more copies removed before they could be made.
**THIS FILE RECORDS *RENDER THE SHEET AND OPEN IT* AS THE TECHNIQUE THAT FOUND WHAT NOTHING ELSE
DID, SEVEN PACKAGES RUNNING. THIS IS THE FIRST TIME IT WAS WRONG.** I turned the privacy overlay
on, looked at the screenshot, saw one tone, concluded the overlay drew nothing, and **pushed that
conclusion as `46f612f`, whose subject reads "AND THEY DRAW NOTHING".** It is false and the commit
cannot be rewritten, so it is corrected here. Two measurements settled it: the canvas now states
what it built and the walk read **`privacy:24, wet:4`** -- which reconciles exactly with the
record, 25 rooms carrying a rank less the terrace, which takes no rectangle -- and a pixel band
across the model gives **ONE floor tone with the overlay off and THREE with it on**, sitting on
the sepia ramp over that base to within two values of eight bits. The wash is 4% to 24% of
`--sepia` over cream, and at plan scale I read *I cannot see it* as *it is not there*.
**LOOKING AT THE SHEET FINDS DEFECTS; IT DOES NOT ADJUDICATE THEM** -- WP-11.8's *a number read
off the deliverable is not a measurement of the change* wearing the other face. On a translucent
mark the absent overlay and the faint one are the SAME PICTURE, so measure against a control
before naming a cause and never before publishing one. **The half that stands is that my six walk
checks asserted the URL and the caption and never that anything was drawn**, so they would have
passed over an overlay that really was absent; that is why the count attribute exists, and it is
the same fact from the other side.
**AND THE LIFT FOUND TWO DEFECTS IN THE SHIPPED OVERLAY CODE, BOTH UNREACHABLE FROM THE CORPUS.**
`daylight_multiplier || 2.25` turned a STATED ZERO into the default -- three records say
`depth_multiplier: 0`, placed 12 times over 6 plans, and **0 of the 12 draw a wash** because none
declares a window, so it is latent and publishing 12 would have been three times its true size in
the flattering direction. And the privacy ramp has **no bound in either direction**: rank -1 washes
at -0.06 and rank 6 at 0.29, darker than the deepest legitimate room, while `if (!rank)` catches
rank 0 -- which `check_rooms.PRIVACY_BANDS` AUTHORISES -- by accident and renders an evaluated rank
as unjudged. **My first version of that finding was also wrong**: I claimed rank 0 drew at -0.01
and a mutation left the suite 24 of 24 GREEN under a full revert, because a test on the VALUE
cannot separate `null` from `null`. `oq/the-privacy-ramp-is-unbounded-and-does-not-cover-the-rank-its-own-band-admits`.
**Three more of the PRD's sentences are overtaken by the tree**: `scene.grid` is a count and a
module and not lines; `geometry_report.vertical` is a list of English sentences, so the transfer
count is READ from the disclosure and never recomputed
(`oq/the-transfer-count-lives-only-inside-an-english-sentence`); and a scene element carries no
`attached_to`, so an explode direction is derived from the rects and refused by name where an
element is concentric with the main block. App suite 117 -> 147, walk 162 -> 177 check sites.

**AND THREE STATES OF THE TREE THAT ARE NOT PHASE 12'S, MEASURED 8-9 SEP BY WALKING A WORKTREE OF `origin/main` ALONE.** The browser walk is RED on `main`: a label spill on the Pantry, twice, and the Plan Workbench's engine-caption parity check. Byte-identical on `main` and on `main` + Phase 12. **The spill moved rooms between trees** -- the Centre Passage on `f54c5af`, the Pantry on `main` -- because the merge moved the placement, so attributing it by the room name would have been wrong. At `5869012` every corpus shard, the aggregate gate, the server tests and the docker build are green and the walk is the only red job. **AND THE MERGE WAS DONE AND THE RE-DERIVATION PAID, 9 SEP -- THE DEFECT WAS WORSE THAN PUBLISHED.** `main` was six commits ahead of the PRD's `f54c5af`, carrying the other Phase 11's merge, which touches `structure.py`, `roof.py`, `openings.py`, `plan_check.py` and `export_ifc.py` -- the modules `build/scene.py` is specified to import -- and moved both shipped plans' footprints. Merged with no conflicts, and every WP-12.0 figure re-derived across it rather than quoted: the spec Colonial's `porch_clear_depth_ft` is **6.00 against a drawn 4.00**, fifty per cent over rather than the three quarters of a foot measured on `f54c5af`, and **the Tidewater plan now reaches a proof inside its budget**, so **ten** of its measurements move -- the ridge height, the eave-to-ridge height, the roof plane area -- and **all four of its faces differ** where none did before. **Two published sentences are now false of the tree**: *nothing moves on the Tidewater plan*, and *the front is drawn on the width and the width does not move*. The second was never a rule -- it was a property of one plan on one tree, and it read as an explanation. Corrected in the report's addendum rather than overwritten; the code is unchanged and all 15 tests pass. **A figure is a statement about the tree it was measured on**, which is this file's own rule about what happens to a number at exactly a merge, met the day after it was written down.

**READ `docs/reports/project-review-2026-09-03.md` FIRST if you are about to plan work rather than
do a named package.** It is the second review of the whole project against `VISION.md` and the
UI/UX documents (the first is `project-review-2026-08-26.md`, and both are kept: the earlier one is
the record of what the project looked like before Phases 6 through 9). Its verdict in one line:
**the checker has arrived and the generator has not**, and the three rulings that unblock the
generator — the dependency, the register, and the proportion floor — are recorded and unbuilt. Its
§IV is the current list of things the system says that are not true, and it supersedes any older
ranking of those. **This heading said 27 Aug for a week, above entries dated 2 Sep**, which is the
same class of staleness as the "until X lands" trap below.

Phases 0, 1, 2, 3 complete. Phase 4 complete through WP-4.3, WP-4.5 and WP-4.6; WP-4.4 is
environment-blocked. **Phase 5 is part-built** — WP-5.1 (DXF/IFC export), WP-5.2 (the workbench
in `workbench/`), WP-5.5 (drawing-to-record ingestion), **WP-5.6 (the navigation overhaul)** and
**WP-5.11 (the geometry layer)** have shipped; WP-5.3 and WP-5.4 remain. **Phase 6 — plan semantics — is COMPLETE** (WP-6.1,
6.2, 6.3 and **WP-6.4, the audit of the other three**, 26–27 Aug).

**Phase 6 exists because Lucas read two rendered sheets and found them meaningless** — the
project's own founding failure mode, every part well-formed and the whole saying nothing. A
kitchen whose only drawn door was to the outside; a stair hall with no stair; a centre passage
whose rear door read as a window; triangular marks pointing at anything and everything. Every
symptom was reproduced by execution, and they split three ways. **WP-6.1** — the sheet was
lying about the record: interior doors were silently dropped below a flat 3.2 ft of shared
wall, `door.type` was read by nothing, exterior doors went on the first wall a room declared.
**WP-6.2** — the record had nothing to say: a door was `{to, width?}` with no wall, position,
hinge or rank, so each renderer invented one and invented it differently. Plan schema **0.3.0**
admits placed geometry and placed openings; `openings/grammar.json` (30 editorial rules over
all 1,890 room pairs) says what kind of opening belongs between two rooms; `build/openings.py`
places them, the stair and the wet-room fixtures; `plan_check` gained a **`drawn`** layer — the
only layer permitted to read placement — which walks the house from the front door. **WP-6.3**
— the placement itself was the deepest cause, and the workbench was drawing on the weaker of
the two engines. **WP-6.4 audited the other three and found the program's own disease inside
it**: eleven claims in source, schema and docs that 6.1–6.3 falsified and nobody updated, plus
one real defect (a downloaded DXF was a different placement from the sheet on screen) and one
check that was claimed in a comment and never written. Reports:
`docs/reports/wp-6.{1,2,3}-*.md` and `wp-6.4-the-audit.md`; read WP-6.3's refusals before
proposing a score term here, and WP-6.4's closing note before writing "until X lands" in a
comment.

**Phase 7 is COMPLETE** (WP-7.1 through 7.5, 27 Aug) — the three half-open questions and then
their remaining halves. Reports: `docs/reports/wp-7.{1,2,3,4}-*.md` and
**`wp-7.5-the-adversarial-audit.md`**, which is the audit of WP-7.4 and the one to read first
if you are about to trust a number this phase published: it found two blocking defects WP-7.4
had introduced, one of them a false claim in WP-7.4's own commit message, the same span bug a
second time in `render_section.py`, and six tests that passed with the fix reverted.

**Phase 8** (WP-8.1 through 8.4 and 8.6, 28 Aug; **WP-8.7 2 Sep**) — the register as a directory and
the frozen id (8.1), OQ 51's refusal half (8.2), the forbidden slot (8.3), the construction scope
and the 331 unevaluated exception preconditions (8.4), and
**WP-8.6, the adversarial audit of the other four** —
`docs/reports/wp-8.6-the-guards-that-could-not-fire.md`, and the one to read first if you are
about to trust anything this phase built.

**THERE IS NO WP-8.5, AND THE GAP IS DELIBERATE RATHER THAN A MISSING REPORT.** The plan named
one — OQ 89's withheld measurements and the `total_shutter_leaves` constant — and that work
SHIPPED, as `6f9e7c7`, under its OQ ids and before the WP-8 numbering existed on this branch.
Its subject is `OQ 88 and 89: a fault cleared on shutters that were not there`.
(Quoted as a CODE SPAN, and on ONE LINE, for a reason worth knowing: the subject carries a bare
continuation number, which `check_citations.py` refuses in prose and exempts in a quotation --
but that checker reads line by line, so a code span straddling a newline has no closing backtick
on either line and is not a code span to it. A pushed commit subject cannot be rewritten to suit
a checker written after it, so the quotation has to be shaped to the reader.) So the package has a commit and
a closed question and never had a number. The series is 8.1, 8.2, 8.3, 8.4, 8.6, and then
8.7 (the adjudication passes), 8.8 (the baked snapshots) and 8.9 (OQ 51's delivery half).
Renumbering 8.6
down is not available: `2601c0e`'s subject names it, and a pushed commit subject cannot be
rewritten — the same constraint OQ 90 records for `f768c02` and `426ed35`.
**This entry exists because the audit's own report claimed to cover "WP-8.1 through WP-8.5" and
CLAUDE.md listed a package with no commit, no report and no plan section.** Nothing checks a
range stated in prose, which is the finding WP-8.6 is about, appearing in WP-8.6's own title.
`2601c0e`'s message carries the wrong range and cannot be corrected; it is recorded here
instead. **It found eight blocking defects, and every one was
something CLAIMING to have been checked**: three shipped guards that could not fire (the CI
id-collision gate walked the ids the branch ADDED and then required them to be IN the base
branch — complements, so the loop body was unreachable), two readers pointed at the node's own
kit file where the corpus's answer lives in the cascade (`plan_check`'s style layer was blind to
879 forbidden bindings and 3,661 forbidden variants, on all 132 nodes; `mcp_server/core.py`
carried a second truncated cascade dropping 1,308 ancestors and contradicting 206 forbidden
records, served to users through `tdl_resolve_kit`), and a verdict that said "no precondition"
about 104 records that carry one. **Nine tests could not fail**, each proved by an auditor
mutating the code and watching the suite stay green.

**Three of the four worst findings were invisible to both shipped reference plans** — byte-
identical output before and after. That is not a caution any more; it is the highest-yield
technique in this repository, and it found all three in seconds.

**WP-5.6 changed how the workbench is addressed, and it is worth knowing before touching it.**
A place is now a URL, and that URL is the citation grammar written down — `#/kit/craftsman/cornice`,
`#/faults?sev=serious`, `#/cite/fault:porch-too-shallow-to-inhabit`. `app/src/router.js` and
`state/nav.js` hold it; `citeFor()` in `citations.js` is the inverse of `routeCite` and lives
beside it so the two cannot drift. **The grammar is spelled in three places — `REF_RE` and
`CITE_RE` in `workbench/server/`, `parseCite` in the app — and an audit found two of the three
disagreeing about the dot in a constraint id, which is why `test_grammar_agreement.py` now
reads the JavaScript and holds all three against each other. Do not add a fourth copy.** Search is `⌘K` over `/api/search/index` (935 named things,
dispatching by citation); `/` filters the list in front of you; `?` explains both. Filters live
in the query string via `filters/useFilters.js` — do not reintroduce per-surface filter state.
`Chip` is now only ever a filter; acts are `ActionChip`. Report:
`docs/reports/wp-5.6-navigation-overhaul.md`.

164 nodes · 97 slots (ontology 0.7.0) · 40 massings · 60 rooms · 17 groupings ·
**30 opening-grammar rules covering all 1,890 room pairs** (WP-6.2, editorial; every rule quotes the corpus prose it reads and `build/check_openings.py` verifies the quote against the record it names) ·
**21 partis naming 129 of 132 styles, 0 uncovered, and 21 of 21 composable for their own
style** · **57 packs, 132 of 132 nodes bound** (OQ 49; but read OQ 51 before trusting that number -- it counts a node's OWN bindings and the lineage cascade delivers packs nobody bound) — but 49 nodes still have no opening-role pack
and 46 no facade-role pack, down from 68 and 67 (WP-4.6's measured movement) · 660 constraints
migrated, 61.5% of hard ones tested · 210 faults · **159 of 159 kits populated** · 1,556 kit
parameters (74.6% measured, 12.8% editorial of which 0 are now silent — OQ 18's note half) ·
2044 image records, **73 sourced** (the first ever — drawn by the corpus from its own
proportion packs; 1971 still wanted, and 955 of those can never be harvested) · 14 reference plans · 27 MCP tools · **54 checks, 4,377 tests**
(plus the workbench app suite, **945** under `node --test` (944 until WP-19.1, 30 Nov 2026; 930 until CI's known reds were pinned, 30 Nov 2026; 926 until the palette's focus, 28 Nov 2026; 923 until the review's open list, 27 Nov 2026; 915 until the rest of the rooms, 27 Nov 2026; 901 until the two rooms, 26 Nov 2026; 900 until the prover decides, 26 Nov 2026; 899 until the repair, 19 Nov 2026; 898 until the placed tier was split, 19 Nov 2026; 892 until the refusal that blamed the brief, 30 Oct 2026; 827 until the merge of the two Phase 17s, 30 Oct 2026; 820 until the audit of Phase 17, 30 Oct 2026; 816 until Phase 17's first tranche; 767 until 15 Oct 2026, 804 until 16 Oct 2026's follow-up, 814 until its CI fixes); both a THIRD VALUE at the merge of the two Phase 14s, 27 Sep 2026, reconciled BY NAME against both parents: the ink line's 3,090 and 316 and main's 2,824 and 659, of which 149 tests and 95 app tests are the ink line's own and 416 and 439 main's. The only tests a parent has and the merge lacks are one base test each line re-cut: main's copy of the transom test, which the ink line re-cut, and the ink line's copy of a compose-events app test, which main re-cut. Main's pair was measured 26 Sep 2026 on WP-14.33's audited tree, the first as the sum of four `--shard i/4` runs in `git worktree`s, 22 failed + 2,777 passed + 25 skipped -- all 22 failures the WP-14.32 baseline's; it read 2,795 and 636 at WP-14.32, where 32 failed + 2,739 passed + 24 skipped, 7 of those failures the shards' `git archive` extracts carrying no `.git`, and 2,746 and 515 at WP-14.15. The app suite had read 210 here since before Phase 12, while the suite grew past five hundred: nothing polices this line). Those figures were 970/36 before the
infrastructure audit collected them and 762 before that, and the CHECK figure said 32 against a
suite of 33 until WP-5.11 read the total. **It said 32 again for an hour on 27 Aug, in this
sentence, for the same reason** — the 27 Aug merge resolved the conflict here by measuring
`len(check_all.CHECKS)`, which is the 32 checks the LOOP runs and excludes the three the runner
appends after it (`pytest tests/`, `pytest workbench/server/tests`, `node --test
workbench/app`). The number to read is the runner's own `len(results)`, printed as "All N checks
passed"; the app-suite figure is the `# tests` line from `node --test`. **And there is a trap in
the line a WHOLE run prints, and it is an IDENTITY rather than a coincidence**: with the CAD
libraries and fastapi absent, exactly three checks are unjudged (`export_dxf` and
`export_ifc` selftests, `pytest workbench/server/tests`), and `TOTAL_CHECKS` is `len(CHECKS)`
plus the three appended suites -- so the PASS count is
`TOTAL - 3 = len(CHECKS)`, ARITHMETICALLY, every time.
**THAT SENTENCE SAID "the line CI actually prints" UNTIL WP-11.12 AND WOULD HAVE BEEN FALSE THE
MOMENT THE CORPUS JOB BECAME SIX JOBS.** CI prints six lines now -- `All 12 checks passed in
shard 1/6`, and the three unjudged land in whichever shards `build/check_costs.json` sends them
to, so no shard's line satisfies the identity and their pass counts do not sum to it either
(each shard reports its own two `build.py` framings). The identity is still exactly true of
`make check` and of `--shard 1/1`, which is where it is now stated. Corrected in the same commit
that falsified it, which is the whole of WP-6.4's rule and is the reason to look for this
paragraph before changing how anything runs. It read "32 of 35 checks passed" on
27 Aug against a `len(CHECKS)` of 32, read "34 of 37 checks passed" earlier on 28 Aug against a
`len(CHECKS)` of 34, read "39 of 42 checks passed" after WP-4.4's asset checker against a
`len(CHECKS)` of 39, read "40 of 43 checks passed" after WP-9.1's critic-suspect meter against a
`len(CHECKS)` of 40, read "41 of 44 checks passed" after WP-9.2's move-registry check against
a `len(CHECKS)` of 41, read "43 of 46 checks passed" after WP-9.7's
grouping-rule checker met PR #19's move-registry check at the merge, against a `len(CHECKS)` of
43, read "44 of 47 checks passed" after WP-8.9's stranding sweep, against a `len(CHECKS)`
of 44, read "45 of 48 checks passed" after the plan-against-parti check, against a `len(CHECKS)`
of 45, read "47 of 50 checks passed" after that check met the precedent bench's two
(`check_precedents.py`, `check_research.py`) at the 7 Sep merge, against a `len(CHECKS)` of 47,
and reads "50 of 53 checks passed" after the sheet line's three -- `check_stacking.py`,
`check_openings.py`'s furniture sibling and `check_threshold.py` -- met that tree at the 8 Sep
merge, against a `len(CHECKS)` of 50
-- **that last one from `make check`, because as of WP-11.12 CI no longer emits the line at
all**, and the illustration is now of the unsharded run rather than of the corpus job.
From 24 Sep 2026 it is "51 of 54 checks passed", after WP-14.1's `check_glossary.py`, against a
`len(CHECKS)` of 51 -- and that one is the IDENTITY above and not a run: WP-14.1 did not run a
whole `check_all`, and a whole run on its tree also carries the reds its base already had.
**AND A SEVENTH AT THE 8 SEP MERGE, WHICH IS THE SAME SHAPE AS THE SIXTH ONE PARAGRAPH DOWN**:
one line published 50 and the other 53, and the merged tree runs 50 in the loop and 53 in total
-- so 50 appears in BOTH published figures meaning two different things, which is the one way
this number can go wrong and still look plausible to a reader. `TOTAL_CHECKS` caught it.
**AND AT THE 16 SEP MERGE THE CHECK TOTAL HELD AND THE TEST COUNT DID NOT, WHICH IS THE PAIR BEHAVING AS DESIGNED.** Neither line added a checker since 8 Sep, so `TOTAL_CHECKS` is 53 on both parents and on the merge -- the one case where this number CANNOT go wrong -- while the test count is **2,313** against main's published 2,151 and this branch's 2,160, a THIRD VALUE belonging to neither parent. `check_counts.py` polices neither, so the test figure was re-collected with `pytest --collect-only` at the merge rather than taken from either side. **It is 2,314 above**, because the merge's own three failures needed a census added to `tests/test_scene.py`; 2,313 is left standing here as what the merge itself measured, which is what this paragraph is the record of.
**Two sessions each added a check and each published 44**, which is the fifth time
this number has gone wrong at exactly a merge; the guard caught it here too.
**AND A SIXTH AT THE 7 SEP MERGE, WHICH IS THE WIDEST YET AND WENT WRONG ON BOTH SIDES AT ONCE.**
One line added `check_plans.py` and published a total of 48; the other added two checkers and
published 49; and the moment they met, the merged tree ran 47 in the loop and 50 in total --
**neither published number appears anywhere in it**, and the conflict git raised was on the
SENTENCE rather than on the code, because `TOTAL_CHECKS` is `len(CHECKS) + len(EXTRA_SUITES)`
and merged itself correctly without anybody noticing. The prose is the part that cannot compute
itself, which is the whole reason this paragraph and its guard exist.
An earlier version of this sentence called that a coincidence, which told the next reader it
probably would not happen to them; it happens at every check ever added. **Read the SECOND
number.** `check_all.TOTAL_CHECKS` and
`tests/test_counts_guard.py` now enforce this -- the latter pins both the published total AND
the largest `N of M checks passed` quoted in this file, so neither the figure nor its
illustration can rot again. Both were re-measured
27 Aug after `check_all.py` itself printed "1 of 35" against this file's 32. **And the guard
then earned itself at the very next merge**: PR #14 brought a 33rd check and 162 more tests, so
35/909 became 36/1,071 on 28 Aug — caught by `TOTAL_CHECKS` at the merge, which is the exact
point this number has gone wrong every single time. **And again at the very next commit**: WP-8.1
added `check_citations.py` and nineteen tests, so 36/1,071 became 37/1,090 — the guard failed
the build before the number could go stale, which is the whole of what it is for. **It has now
earned itself five more times in one day**: the register-as-a-directory added `check_ids.py` and
`gen_open_questions.py --check`, the refusal half a forbidden-slot meter, the forbidden slot its
own tests, and WP-8.4 the construction vocabulary -- each caught at the first run rather than by
the next reader. The rest of the
numbers here are the 27 Aug merge's own measurement (`pytest --collect-only` for the test
total), taken because main and this branch had
drifted to 33/1,009 and 35/1,006 respectively and NEITHER was right. `check_counts.py` polices
counts DERIVED FROM THE CORPUS, and neither a test count nor a check count is one of them, so
**every number in this paragraph goes stale silently** -- and on 3 Sep the HAND CORRECTION
ITSELF FAILED TO LAND: the merge that made the test count stale measured 1,569, edited this
line, and committed the INDEX, which still held 1,546. `git commit` without `-a` takes what was
staged, and the staging had happened before the measurement. `65901a2`'s message says the number
"was measured with pytest --collect-only and corrected here" and its diff contains no such
correction -- a false claim in a pushed commit message, the shape WP-7.5 records for WP-7.4,
committed by the very commit congratulating itself on catching the sixth staleness. **Re-read
the file after correcting a number in it**; the only thing that has ever caught one of these is
looking at what actually landed -- nor are numbers written into JSX, which
is how the Kit's header claimed 95 slots against an ontology holding 97.
**Every open question Lucas has ruled on is executed** as of 25 Aug 2026 — OQ 12, OQ 13, OQ 14, OQ 15,
OQ 19, OQ 26, OQ 27, OQ 29, OQ 31, OQ 32, OQ 33, OQ 34, OQ 35, OQ 36, OQ 37, OQ 38, OQ 39, and 40 through 46 besides. **OQ 18** is HALF CLOSED: all 162 silent editorial
parameters now say they are editorial and quote the basis their slot states, so the count of
unexplained numbers is 0; the SOURCE half is environment-blocked and none of the 162 may be given
a source from a secondary work.
WP-4.6 raised **OQ 47, OQ 48 and OQ 49**. **OQ 47 and OQ 49 are CLOSED** — `expressed_frame` at ontology
0.7.0 with a `member_status` field (structural / structural-and-expressed / applied / none), bound
on 14 kits of which five FORBID the member; and a `slots` scope on bindings, which took the corpus
to 132 of 132 by binding `egyptian-revival` to the two `facade-peristyle` rules that fit and
excluding the six that do not. **Closing 49 opened OQ 51, which is larger than either**: the lineage
cascade delivers proportion packs nobody bound, and `ranch-style` had 69 of its 78 dimensioned slots
governed by packs it never bound -- `opening-pointed`, a Gothic arch pack, governing 15 of them.
**OQ 48 is CLOSED AT OWN-BINDING SCOPE, AND THAT QUALIFIER IS THE POINT**: rules carry a
`quantity` naming what they measure, and the 139 corruptions found were renamed minimally -- at
each conflicted address the dominant quantity keeps the dimension and only the 74 minority rules
move. But `check_addresses.py` was measuring each node's OWN bindings while `resolve_packs` walks
the whole cascade, so the published "0 collisions" described a corpus nobody resolves. It now
measures both: **own 442 pairs, 0 collisions, 14 unjudged; cascade 1,264 pairs, 9 collisions, 111
unjudged**, both ratcheted. The 9 are OQ 51's surface, not a regression. **OQ 50 is CLOSED**
at the principle: ornament is rationed and not distributed, stated once in `docs/model.md`; a fault
would need the elevation layer to model ornament zones first, and it does not.

**WP-4.6 is COMPLETE** — twenty-one packs, and **every item of WP-4.1's list that this corpus can
support is built** (`moorish-arch`, `greek-doric`, `adobe-module`, `opening-pointed`,
`opening-craftsman`, `trim-prairie`, `dutch-gambrel`, `balcony-gallery`, `stone-course`,
`facade-arcade`, `timber-panel`, `opening-mullioned`, `facade-gable`, `trim-sawn`,
`octagon-geometry`, `facade-pavilion`, `jetty-overhang`, `facade-portada`, `facade-peristyle`,
`corbel-course`, `facade-medieval-english`). The items it cannot support are named in
`docs/reports/wp-4.6-missing-proportion-packs.md` with a reason apiece rather than left silent — the
Baroque curved wall first among them, where not one of 22 matching nodes gives a figure for an
undulating elevation. **Read that report's closing section before touching this layer**: it carries
the four things the package leaves open, chief among them a finding nobody has raised as a question
yet — five unrelated traditions all say ornament works by being BOUNDED, and it should be tested
against the whole style graph rather than noticed one pack at a time.

**WP-5.7 changed the shell's proportions and the atlas's resolution, and both are worth
knowing before touching the workbench.** Raised by Lucas against a screenshot of the map:
*"the map is VERY crude and doesn't take well to zooming in since the resolution does not
scale up as you zoom in"*, plus full screen, collapsible rails and draggable margins.
**The crudeness was two defects wearing one symptom, and the first is the one to remember:
`vector-effect` is not an inherited property**, so `vectorEffect="non-scaling-stroke"` set on
a `<g>` reached none of the paths inside it, and the coastline's `strokeWidth={0.7}` was 0.7
DEGREES of ink -- seventy pixels at the zoom the reader was complaining about. Third instance
in this codebase of a per-element SVG property set on a parent and ignored; the e2e walk now
asserts the general form (no stroked mark in the atlas may carry a `stroke-width` without a
`vector-effect` of its own). The second defect was real too: one outline at every scale. There
are three now -- `workbench/scripts/make_coastlines.py` generates coarse/medium/fine from
Natural Earth 110m/50m/10m, `surfaces/phylo/coastTiers.js` fetches the one the scale has
earned, and **while a finer tier is in flight or has failed the legend says what is actually on
the plate** rather than letting a facet pass for a shore. `MIN_W` is 3 degrees because that is
what the finest data can honestly draw, not because of taste. Rings are culled by generated
bounding boxes; the graticule steps with the scale (`graticule.js`); the wheel handler is
native and non-passive, because React's passive `onWheel` meant the page scrolled while the
map zoomed. **A per-element SVG property set on a parent is this codebase's most-repeated bug and the
guard against it must read COMPUTED STYLE**: the first version of that guard filtered on
`getAttribute('stroke-width')`, but `stroke-width` IS inherited, so the very marks the bug
lives on were dropped from the population before the test ran and reverting the fix left it
green. **The atlas's viewBox now takes the pane's own shape and its height is DERIVED, not
stored** -- a fixed 134:43 box in a 4:3 pane letterboxed 27.8 degrees of latitude, and the
ring cull, the graticule and the pointer maths all read the viewBox as though it were the
plate: South America vanished from the home view and a wheel zoom drifted 3.12 degrees every
two notches. One mismatch, three defects; do not reintroduce a stored height.
**`state/layout.js` is a fifth external store** -- pane widths and folds, in
localStorage, deliberately NOT in the URL, because a citation that carried the sender's rail
width would be handing the reader the sender's monitor. **It holds TWO numbers per pane** --
what the reader chose, persisted, and what fits this window, derived -- because the first
version had one and let a moment of a narrow window overwrite all eight panes' widths
permanently. **Eight panes pull** — the two rails, the
Phylogeny's record, and the five surface index panels that were fixed numbers in their own JSX
(`components/PullPane.jsx`) — and widths clamp on READ as well as on write. Only the first
three FOLD (`[` and `]`, or the spine): `PANES.foldable` is the difference between chrome and
subject, and a Fault Corpus with its fault list folded away is not a decluttered Fault Corpus. The atlas can take the whole
window; `layout.full` is the one piece of layout state that is not persisted, which is what
"temporarily" means. `--rail-left` and `--rail-ai` are gone from `tokens.css` on purpose -- do
not reinstate them. **The workbench app's `node --test` suite may not import anything from node_modules.**
`check_all.py` runs it with no npm install, so a package import there is a green local run
and a red CI one -- which is exactly what happened to WP-5.7's first audit pass, via
`coastTiers.js` importing React for one hook. The hook lives in `useCoastline.js` now and
`src/no_bare_imports.test.mjs` walks the suite's import graph to keep it that way.
**Four adversarial audits then found eleven of the package's forty-three new assertions
passing on the code they were written to guard** -- among them the fine coastline tier being
replaceable wholesale by the coarse one with the suite green, and a documented keyboard
control that was never wired to its element. Read the report's audit section before adding a
test here; the suites are now mutation-checked and the harness is worth reusing. Report:
`docs/reports/wp-5.7-the-atlas-and-the-shell.md` · new open question: OQ 72.

**THE INFRASTRUCTURE AUDIT (27 Aug 2026) measured the deployment for the first time, and the
headline is that the ceiling is about ONE person, not a handful.** Reading the corpus is
comfortable for dozens (100-560 rps); **editing a plan is the bound**, because
`PlanWorkbench.jsx` re-evaluates on a 400 ms debounce and one evaluate costs 338 ms of CPU, so
one person dragging a wall consumes ~85% of the server's entire evaluate capacity. Two editors
see 899 ms, four see 2.0 s, eight see 4.2 s. Throughput is FLAT across the whole ladder --
~2 evaluates and ~4.5 drawings a second whatever the concurrency -- because it is one core,
fully serialised. `workbench/scripts/load.py` is the harness; run it against a server you
started, with `HEAVY_CALLS_PER_HOUR` raised, or you measure the rate limiter instead.
**Four uvicorn workers buy ~4x and break compose five times in six** (measured: 6 jobs
submitted, 5 answered 404 by a worker that never saw them) -- that is OQ 36, and the audit
supplies the numbers its ruling was missing. **Storage: ~733 MB image, no volume, no database,
and 497 MB of it -- 85.5% of the dependency layer -- is `ezdxf`/`ifcopenshell`/`ortools` and
their transitive `pandas`/`numpy`/`fontTools`.** Report:
`docs/reports/infrastructure-audit.md` · new open questions: OQ 73-77.

**Phase 11 — the drawn sheet — is COMPLETE through WP-11.15 (8 Sep 2026).** The A line (the
drawing) is finished: WP-11.1 and WP-11.2 put the sheet in Graphic Standard No. 1 with the wall
as a body, WP-11.3 the furniture, WP-11.4 the threshold and the stacks, WP-11.5 the embedded
face. **The B line — the placement — is WP-11.6 through WP-11.9.** WP-11.6 is a record edit that
moved the placement (`plans/tidewater-georgian-careful.json` now declares the two `stacks_over`
claims its own parti had always made); **WP-11.7** made the room's own proportion band a hard,
downgradable CP pin outranking the record's `exterior_walls`; **WP-11.8** made the band the first
key of the SEARCH's candidate acceptance, in both directions; **WP-11.9** taught the six layers
below the placer about massing elements, on four rulings, with the whole shipped corpus
byte-identical; **WP-11.10** placed the terrace at grade; **WP-11.11** taught the PROVER about
massing elements and closed
`oq/the-proving-engine-cannot-place-a-second-massing-element`; **WP-11.12** gave the critic a span
finding, which is OQ 98's reporting half; **WP-11.13** fixed the element box that could not hold
its own rooms, closing `oq/the-coverage-floor-is-an-exact-cover-per-element` — and the tagged
Tidewater is PROVED; **WP-11.14** taught the DRAWING about massing elements, which is the seventh
layer; **WP-11.15** removed the phantom storey the span disclosure invented, which is the last
false measurement standing between the corpus and the record edit; **WP-11.16 IS THE RECORD EDIT
AND THE PHASE IS FINISHED** -- `plans/tidewater-georgian-careful.json` carries its service
programme as a west dependency, and it is **the first and only shipped plan with a `block` tag**.
**AND THE PHASE WAS NOT FINISHED: WP-11.17 CLOSES THE QUESTION WP-11.16 RAISED ON ITS WAY OUT.**
The record edit cost the SEARCH its entrance, was ruled *name it, do not fix it* on the day, and
`oq/the-search-loses-the-entrance-front-on-a-multi-element-plan` was answered the next -- the
entrance front is STATED now, as the corpus already states a flank and a ring, and six of sixteen
plans are re-placed by it.
Reports: `docs/reports/wp-11.{6,7,8,9,10,11,12,13,14,15}-*.md`,
`docs/reports/wp-11.16-the-record-edit.md` and
`docs/reports/wp-11.17-the-entrance-front-stated.md`. **This heading said WP-11.10 "is gated on
`oq/the-proving-engine-cannot-place-a-second-massing-element`" and it was not** — that gate
applied only to reading a terrace as a third massing ROLE, and the CP refusal keys on the room's
`block` TAG, which an appendage does not write.
**AND THE SENTENCE THAT FOLLOWED THAT CORRECTION WAS ITSELF STALE FOR A DAY**: it read *"the
question is still open and still gates the shipped-record dependency tags"*, three lines below
this same paragraph saying **WP-11.11 CLOSED it**. It is closed; the prover places a second
massing element. What gates the tags now is nothing technical at all — it is that tagging is a
record edit moving a shipped placement, which WP-11.13 ruled is **its own package**, and that is
**WP-11.16**. This is WP-6.4's own rule (*"until X lands" is a lie the moment X lands*) caught in
the paragraph that exists to record corrections.

**Phase 8: WP-8.1 THROUGH 8.4 AND 8.6 COMPLETE (28 Aug 2026); WP-8.7 IS THE BACKLOG ITSELF AND IS
IN PROGRESS (2 Sep)** — the register, the refusal half of OQ 51, the forbidden
slot, and **WP-8.4, which read the fault corpus's exception preconditions for the first time**.
331 of 846 exceptions carry a condition on the wall, the roof or the date and all three of
`core.py`'s selection sites matched on the style id alone, so `architrave-that-is-not-there`'s
Pueblo Revival licence — written for adobe — was excusing a house whose style resolves
canonically to stucco-over-wood-frame. The field is `granted_when` now (it was a SECOND
`applies_when` in the same schema, meaning something else, which is why nothing read it);
`build/construction_vocabulary.py` is a CLOSED table mapping 61 of the 78 tokens in use onto
variant ids that already exist and recording 17 as unmappable with a reason; and where a
precondition cannot be resolved AND the exception carries a `bounds_test`, **both rules are run
and compared** — unjudged only where they disagree, which over 164 styles is 11 verdicts moving
instead of 26. A fake unjudged is as dishonest in its own direction as a fake pass. **The
package collided head-on with main**, which had shipped its own OQ 88 scope, its own OQ 99 and
its own WP-8.1: main's `scope` field survives and this vocabulary is ported into it, after
measuring that main's substring classifier over the CLADDING disagreed with each node's own
`construction_type` on 13 of 164 styles — `cape-dutch` is sun-dried brick with timber frame
FORBIDDEN and a lime-plaster face carrying no masonry word, so the frame-wall sill rule went to
a mass masonry wall, which is OQ 88's own bug surviving inside OQ 88's fix. Report:
`docs/reports/wp-8.4-the-exception-precondition.md`.

**Phase 11 — the house the sheet should have drawn — is COMPLETE through WP-11.15 (4–8 Sep 2026);
WP-11.16, the record edit, is NEXT.** (**This line said "11.1, 11.2 and 11.3
are complete, 11.4 through 11.11 are planned" for two days after 11.4, 11.5 and 11.6 had shipped**,
above entries describing all three — the same staleness the "READ THIS FIRST" heading records about
itself, two headings up. **AND IT HAPPENED AGAIN, IN EIGHT PLACES ACROSS TWO FILES, AND THIS FILE
HELD TWO ANSWERS ABOUT ONE LINE AT ONCE.** This line went on calling 11.10 PART-BUILT after
WP-11.10's own Status line had read COMPLETE since 7 Sep, and went on stopping at 11.12 after 11.13,
11.14 and 11.15 shipped — while the entry fifty lines above said COMPLETE THROUGH 11.14, which was
stale inside its own paragraph, a few sentences from the one describing WP-11.15 and above a report
list ending `,15}`. **AND THE WORST OF THE EIGHT WAS THE READ-THIS-FIRST HEADING**, which told the
next reader there is *"no hearth anywhere in the plan layer and no axis vocabulary anywhere in the
code"* — `build/axis.py` and `build/hearths.py` have both existed since WP-11.3 and WP-11.4 — and
called the whole phase *"nothing started"*. Corrected 10 Sep: four sites in `PLAN-OF-ACTION.md`
(two Phase 11 rows, the Phase 12 row, and a sentence inside the second row's own body) and four in
this file (three headings and that paragraph). **AND THE FIRST PASS CORRECTED THE SUMMARY CELLS AND
LEFT THE SENTENCE UNDER ONE OF THEM SAYING THE OLD THING** — found by reading the diff rather than
the file, which is this file's own rule about re-reading what actually landed, earning itself inside
the correction it is about. **NOTHING CHECKS A RANGE STATED IN PROSE** — WP-8.6's finding, in
WP-8.6's own title — and `check_counts.py` polices figures DERIVED FROM THE CORPUS, which a package
count is not, so this class is found only by a reader holding a summary against the Status lines
under it. Eight were found by reading Phase 11 and Phase 12 alone; **nobody has swept the older
rows, and saying the boards are clean now would be the same mistake one layer up.**)
Raised by Lucas against the workbench's own
sheet, with the instruction to diagnose before building; the diagnosis is
`docs/reports/tidewater-layout-diagnosis-2026-09-04.md` and all five of the phase's questions were
ruled the same day. Reports: `docs/reports/wp-11.{1,2,3,4,5,6,7,8,9}-*.md`. **Read WP-11.3's refusal
before proposing a score term for the axis**, WP-11.2's cost table before quoting any fatal count on
the Tidewater plan, and **WP-11.6's item-4 section before quoting a downgrade count on either
engine** — the number is a property of the number of massing elements the record states.
**WP-11.9's §IV sets out all twenty of the diagnosis's prose rules ROW BY ROW -- 6 already
executable, 5 executed there, 9 not done, each of the nine with the fact that would have to exist
first.** Do not propose one of the nine without reading it. **Its first draft said "seven, six and
seven" and left three rows in no bucket at all**, which is the arithmetic looking right (7+6+7=20)
while the enumeration was never done -- caught by counting the table's rows instead of re-reading
the sentence, which is WP-9.5's technique and is still the only thing that catches these.

**Phase 9 — the critique and the corrective revisions — is COMPLETE (2 Sep 2026): WP-9.1,
WP-9.2, WP-9.3 (the surfaces) and WP-9.4 (the adversarial audit of the other three).**
Lucas asked for recursive self-improvement — a critic that reads the drawn house, and a
generator that fixes what it finds, in plan and elevation, through many corrective revisions
rather than one procedural pass — and ruled it the same day: a DETERMINISTIC loop (a named move
registry executing corpus rules, `plan_check` re-judging every round, no language model
editing the record); authority over dimensions, declared choices, openings AND optional rooms,
never a room the parti has no place for, a judgment slot, geometry, a critic-suspect, a
`must_have`, or a measurement the plan did not declare; on by default everywhere a product is
made, `--no-revise` to opt out. **WP-9.1 found the critic was judging two buildings at once**:
`plan_check.check` derived the elevation from a FRESH heuristic placement while its drawn layer
read the placement the record carried, under `except: pass`; on the shipped plans the two
happened to agree on all 187 measurement names, and on the proving engine the Tidewater
portico is placed 23 x 3 ft against a declared 6 x 12 and the porch faults now read 3.0 — the
identity defect becoming a number. The bench's evaluate never ran the drawn layer at all. Every
finding now carries structured evidence beside its prose (`kind`, `need_ft`, `have_ft`,
`expression`, `canonical` from the cascade, `engine` on every drawn finding), and
`build/critique.py` sorts each one into what it means to a generator — `actionable`
(a registry move answers it), `placement` (the declared record would have satisfied the need
and the engine did not; lever: prove-it, search-harder, the conflict set), `critic_suspect`
(the failing test reads one of the **35 numeric literals** `elevation._derive_measurements`
states as its own constants, or one of 4 literal ratios — `build/critic_suspects.py`,
ratcheted by `check_critic_suspects.py`), `architect`, `advisory`. **WP-9.2 is the loop**:
`moves/registry.json` (21 moves, 9 stated refusals, every `basis` a sentence really in the
record it names, held to the code by `build/check_moves.py`) and `build/revise.py`, which
accepts a round only on a strict lexicographic improvement of `[fatal, serious, minor,
faults present]`, rolls a refused round back byte-identically, marks the pair tabu and
CONTINUES, asks for the proof before any declared move where CP-SAT is importable, and writes
`revision_report` (plan schema 0.4.0) naming every move, its basis and every refusal.
`compose.repair` — which parsed prose, skipped any room needing more than 1.8x its width,
double-moved a pantry from a stale list and **accepted the worse result on a non-improving
round** — is a wrapper over the declared loop now; the placed loop runs on the returned
candidates. Measured on the search engine over 21 partis and both shipped plans, 6 rounds:
worst-key movement of the order of `[14, 101, 70, 20] -> [13, 78, 81, 20]`, and
`widen-for-furniture` refused 84 of its 182 applications by re-placement noise — the
refused-round rate is the search engine's, not the loop's; under CP-SAT on Tidewater it is 1
in 12. Reports: `docs/reports/wp-9.1-the-critique.md` and
`docs/reports/wp-9.2-the-corrective-revisions.md`; `docs/revise.md` is the layer doc.
**WP-9.3 put both on the bench** — `POST /api/plan/critique`, `POST /api/plan/revise` as a job
with a `round` event per round, the Plan Workbench's critique and two revise chips (the search
and the proof, honest about cost), a Revision panel that says the sheet is a FRESH solve of the
revised record and names the engine the loop's key was measured on, and class and engine tags on
every finding row — **and found three things the first two packages had shipped**: the loop
reported only two of its four round-logging paths (a plan whose only round was a refused proof
emitted no round at all), the `revised` compose event had been dropped on the floor by the app
since the day it was added, and `test_mcp_http.py`'s metered-tool pin was red wherever the MCP
SDK exists and green here only because the file skips without it. Report:
`docs/reports/wp-9.3-the-revision-surfaces.md`.
**WP-9.4 audited the three and is the one to read first before trusting anything this phase
built** — `docs/reports/wp-9.4-the-things-the-reports-said-were-checked.md`. Three read-only explorers built the
claim-to-guard matrix for every sentence in the three reports; three auditors in isolated
worktrees reverted each fix and watched the suites; every finding was reproduced before it was
fixed. **The worst were things the reports SAID were checked**: the WP-9.2 report said a test
held each move's written paths against its `touches` — none existed, and `add-the-grammar-door`
re-derived openings plan-wide, rewriting **nine authored window counts** on the Tidewater plan
to add one door, the silent overwrite WP-6.2 removed; both new bench routes handed a
caller-supplied parti RECORD straight to geometry (114 bays of half a foot); a revise job could
be submitted with no budget at all against its own docstring; the loop's lever carried its
verdict on the ROUND while every reader read the MOVE, so an accepted proof counted as zero
moves applied and the published refusal rate was wrong; and the literal detector was blind to
five shapes already in `elevation.py` — **35 became 44 and 4 became 7**, re-baselined upward once,
in public. **And the audit's own CP-SAT measurement found a sixth**: a round whose proof timed out
reported the DECLARED key — no drawn findings, so lower — and the loop accepted a state with no
placement at all; unjudged is not an improvement now, and a placed loop whose first placement
cannot be judged stops before its first round and says so. Nine tests could not fail, each
proved by mutation. The sweep re-measured: fatal
135 -> 93, serious 961 -> 750, 131 of 273 refused (48.0%), still 0 worse. **A second pass then audited the audit** (report §VIII): three auditors over the whole session's diff found WP-9.4's own diff guard blind four ways (a list whose length changed, a rewrite inside an appended list, two rooms sharing an id, a dict added whole), `split-per-grouping` still re-deriving plan-wide under it, a revised plan whose DXF round trip failed the plan schema, the MCP tools passing every knob raw onto a threadpool token, and one compose submission able to hold the one-worker pool for four hours. All fixed with tests that bite; the deferred items and the reasons are listed in §VIII.

**Phase 11 -- the precedent bench -- is COMPLETE; EVERY BUILDABLE NODE AND EVERY FAMILY CARRIES A
PRECEDENT AND EVERY NODE AT EVERY RANK CITES A SOURCE (WP-11.1 4 Sep; WP-11.2 through WP-11.6
5 Sep; WP-11.7 and its adversarial audit 7 Sep 2026).** Lucas asked where the
research is thin, for the exemplars of each style researched into the most beautiful and iconic
precedents with links, and for a reading of where deepening the bench would change what the machine
does. **The corpus WAS templated on the surface** when WP-11.1 surveyed it: every buildable node carried
2-4 exemplars, 4-5 sources, 5 constraints and 3 distinctions, so field counts separated nothing. **Three
tranches have moved the exemplar half and not one of the other three** -- 800 exemplars now, 4 to 9 a
node, 131 of 132 buildable nodes carrying five or more, against 4-5 sources, exactly 5 constraints on all
132 and 3 distinctions on 128, all unmoved. **Tranche 4 then moved the sources clause at HIGHER RANK
ONLY** -- 156 written over the 32 families and traditions, which cited nothing at all; the buildable
nodes' 4-5 is untouched, and constraints and distinctions are unmoved everywhere. What does separate
thorough from skeletal was tracked nowhere and `build/check_research.py` now measures it on every
run:
**534 `measured` kit parameters cite no source** on the parameter or its slot, 306 of them on one of the 43 generator-read slots
(an UPPER BOUND, from the generators' own string constants -- `height_proportion`, `chimney`,
`ceiling_height_rule`, `window_proportion` lead), while the census in `check_kits.py` had counted
editorial-bare (0) for a year and never this;
24 buildable nodes cite only works ANOTHER NODE also cites (the word said "a sibling" in TEN
places across eight files until WP-11.7 -- five found by reading and five more only by sweeping,
including a `check_counts.py` CLAIM regex that carried the retired phrase and would have gone
"pattern not found" the moment the sentence it guards was reworded and the counter is corpus-wide; the true sibling reading is **9**); **0 nodes cite nothing, down from 32** -- every
family and every tradition, sourced by WP-11.7's Tranche 4 and the ceiling pinned tight at zero;
three nodes carry no executable constraint. **An exemplar had no locator**:
482 across 164 nodes, 410 buildings, zero URLs in `styles/`. `precedents/` is the building's own
record now (`schema/precedent.schema.json`, one file per building, shared by every node that names
it), with archival refs that each record `retrieved` and `via`, the HABS written data quoted
verbatim with every figure `as_printed`, and never a `license`; an exemplar names it through
`precedent` and states a `standing` with a `why`. `build/check_precedents.py` holds the two
directions to each other. **695 precedent records** after Tranche 3 (WP-11.2 did the 28 nodes the platform exercises, WP-11.3 the
remaining 58 North American nodes, and WP-11.5's Tranche 3 the 46 European ones);
**915 of 921 exemplars carry a `precedent`**, across 159 nodes -- every buildable node in the corpus
and, since WP-11.6 executed Ruling B, all 27 families. The 5 without one are the TRADITIONS, and
the ruling says they stay empty: this figure may never reach 164 and that is the answer, not a gap. (The claim above is on ONE LINE deliberately: `check_counts.py` reads line by line, and
wrapping it across a newline unguarded both figures -- which its own "a pattern that no longer
matches is a failure too" caught within the minute.)
`tdl_precedents` is the 27th MCP tool.
**ALL FOUR PHASE 11 QUESTIONS WERE RULED ON 5 SEP 2026 AND THREE ARE EXECUTED (WP-11.4).**
**A kit figure may cite a building**, and the ruling's own trap -- *"a source pointer that resolves
is not a source that agrees"* -- is closed MECHANICALLY rather than left to a reader: a
`kind: measured` parameter must cite `precedents/<id>#measurements[<n>]`, never a `#survey.<field>`,
because a measurement carries a typed `value` and a `unit` from a closed enum matching the kit's own
and `check_precedents.py::kit_source_agrees` compares the two numbers -- **agrees / contradicts /
could-not-compare, never a bool**. A NUMBER CITES A NUMBER. **Six figures cite a building today** and
`source_agrees` is a FLOOR, because it is the only counter of the four that reads WORSE when a
citation is deleted. **But the guard compares NUMBERS and cannot compare MEANINGS** -- there was no
semantically matching pair on `tidewater-georgian` to write the test with, so it cites
`fireplaces_per_stack` [2,4] to a chimney-stack count of 4 and says so in its own docstring. That is
OQ 48's `quantity` problem one layer up:
`oq/a-source-that-agrees-numerically-may-be-the-wrong-quantity`.
**AND THE RULING'S PUBLISHED YIELD WAS WRONG BY AN ORDER OF MAGNITUDE.** Its entry said the
yes-reading "makes 272 read-slot figures sourceable"; classified by hand over 155 surveys and 240
readings it is **of the order of a dozen**, and six survived contact -- two candidates dissolved on
inspection (`georgian-colonial-american.water_table.projection_in` is `derived`, not `measured`;
`italianate-villa` has no ceiling parameter, its PARENT authors it). Re-derive, do not re-read.
**A NEW `measured` PARAMETER MUST CARRY A SOURCE, AND THE GATE HAD TO BE PER-PARAMETER BECAUSE THE
RATCHET NETS.** `check_research.RATCHET["measured_unsourced"]` is a ceiling on a TOTAL, so it
reddens for a naive 543 -- but source one grandfathered figure and add an unsourced one in the same
commit and it stays at 542 and stays green. MEASURED: `check_research --strict` returned 0 with an
unsourced `measured` parameter sitting in the tree while `check_kits.py` returned 1. A counter that
nets out, guarding the very rule the ruling is about. `build/measured_unsourced_grandfathered.json`
holds 534 `(node, slot, parameter)` triples (536 until WP-14.5 sourced craftsman's casing) and
refusal is BY IDENTITY, which cannot net; removing one is a one-way door. **Part 1 is NOT ruled: nothing is re-kinded.**
**A PRECEDENT MAY BE A DISTRICT OR A TYPE MODEL, AND THE CORPUS HAD ANSWERED THAT THIRTEEN TIMES
BEFORE ANYONE ASKED.** `record_kind` (building | district | type-model | group) and `no_precedent`
(archive | body-of-work | phase | not-yet-researched). The duplicate-id rule's `DISTRICT_RE`
exemption WAS this ruling encoded before it existed; the field is authoritative now and the regex is
the fallback, **and the order runs both ways** -- a record declaring `building` is NOT let off by the
word "District" in a ref title, or a real house of that name would lose its identity to a word.
A stated refusal and an unresearched row are counted apart and PRINTED every run: **3 against 185**,
where one number carried both before. **Ruling B is deferred to after Tranche 3**, measured: 18 of
27 families have zero `standing: icon` exemplars and all 18 are European, so executing it now would
serve 9 and leave 18 empty.
**TRANCHE 3 FINISHED EUROPE AND WITH IT EVERY BUILDABLE NODE (WP-11.5, 5 Sep 2026).** 25 agents,
0 errors, 4h27m: **415 -> 695 records, 155 -> 423 surveys, 723 -> 1,701 quotes, 794 of 800 exemplars
resolved across 132 of 132 buildable nodes.** The 32 without a precedent are the families and
traditions -- Ruling B's and Tranche 4's, not a gap. Six exemplars are unresolved and the split is
legible now: 3 STATED REFUSALS against 3 not-yet-researched.
**AND THE DEFECT WAS MINE, DIAGNOSED BY A RESEARCH AGENT BEFORE IT COULD FIRE.** WP-11.5 widened the
`survey` block's DESCRIPTION to admit a national heritage list entry and did NOT widen the code that
reads it: `check_precedents.py` shape-checked every `survey.item` against the Library's `xx0000`
form and `identity_keys` attributed every one to `loc-item`. First global run: `malformed_ids
0 -> 268`, and **five Medici villas sharing UNESCO inscription 175 read as one building written five
times**, because a UNESCO inscription names a SERIAL property. The first research agent simulated the
checker's own regexes over its 24 records, predicted "this will fire for EVERY European record ...
from all twelve clusters", named the fix, and did NOT touch `build/` because eleven agents were
writing. **`survey.register` is the fix** -- the block says which register issued its `item`, so it is
shape-checked against THAT register's rule and attributed to THAT namespace; `unesco`, `institution`,
`wikipedia` and `other` are declared SERIAL and may never be an identity. 271 errors -> 2.
**THE TWO SURVIVORS WERE REAL, AND THEY ARE THE HOLE THE PARTITION CANNOT CLOSE.** The cluster
partition is over the exemplars that already EXIST; agents also ADD buildings, and two clusters each
added Kedleston Hall (HE 1311507) and Charlotte Square (HES LB28502). Merged as the corpus
prescribes -- evidence folded in, the superseded id DEPRECATED and never deleted or reused -- which
surfaced that **`superseded` was computed in the duplicate pass and read in only ONE of the two loops
that needed it**, so a merge done exactly right still convicted itself.
**RULING A YIELDED NOTHING FROM EUROPE, AND THE REASON IS STRUCTURAL RATHER THAN A RESEARCH
FAILURE.** 18 `citable` candidates, 0 applied. **A parameter has ONE `source` field**, and **489
`measured` parameters already cite an INTERNAL source** (a constraint id, the node's own
`typical_ratios`) against 6 citing a precedent -- so Ruling A can only ever reach the ones that cite
nothing (536 then, 534 since WP-14.5), and the corpus's most-reasoned figures are exactly the ones a building may not corroborate
(`oq/a-parameter-has-one-source-field-so-a-building-cannot-corroborate-a-reasoned-figure`). Five more
candidates point at a `set`-shaped parameter `kit_source_agrees` cannot compare at all -- and two of
them, Royal Crescent at FOUR bays and Kedleston at ELEVEN, say the set is INCOMPLETE. Five more point
at a band two of the node's own exemplars break at six lights apiece. **Contradictions 17 -> 20**, and
a fourth kind appeared: not a wrong band, not an unmet presupposition, not a missing datum, but an
incomplete ENUMERATION.
**Records reconcile exactly at 280; surveys, quotes and measurements came in 1, 8 and 4 lower than
claimed, no auditor deleted any, so the residue is the agents' own tallies. Git is the number.**
The audits: 252 of 261 refs confirmed, 671 of 685 quotes verbatim, **0 `as_printed` failures**, 36
unsupported `why` against Tranche 2's 82 on more records, **10 manufactured quotations** found by
hunting the class by name, 24 fixed. One cluster's records **decline to quote anything read
`via: tavily-search`** and say so in the ref note -- the discipline that class needs, and it came from
an agent rather than the protocol.
**`ids_with_no_shape_rule` 58 -> 216 and 163 of 423 survey blocks sit on a register with no shape
rule.** Raising a ceiling is deliberate and this one is honest: a statement of format has been READ
for exactly one European register, Historic England's own *"unique 7-figure reference number"*. The
alternative was to invent shapes, which is how `NRHP_RE` went wrong. Report:
`docs/reports/wp-11.1-the-bench-without-a-literature.md` §XII.
**RULING B IS EXECUTED AND THE DEFERRAL WAS RIGHT (WP-11.6, 5 Sep 2026).** 121 type specimens over
all 27 families, ONE PER MEMBER NODE, derived from the members' own `standing: icon` rows and
deduplicated by building; 121 family names added to 119 precedent records; **915 of 921 exemplars
carry a `precedent` across 159 nodes**. 18 of 27 families had zero icons under them when the ruling
was given and all 18 were European, so executing it before Tranche 3 would have served nine.
**The derivation is a module and a CHECK, not a one-shot script**: `build/family_specimens.py`
derives and `check_precedents.py` fails the build on `family_specimens_drifted`, because a derived
record nothing can re-derive is a snapshot of a judgment that has since moved. The check went INSIDE
an existing checker so `TOTAL_CHECKS` does not move. The `why` REPORTS -- it names the member and
points at that node for the reason rather than copying its sentence.
**THE SUITE CAME BACK WITH THREE FAILURES AND ALL THREE WERE A LITERAL IN A TEST DUPLICATING A
NUMBER THE RATCHET ALREADY HELD** (`== 693` exemplars, an exact `record_kind` census, `== 58`
unshaped ids); Tranche 3 moved all three with nothing being wrong. **The mutation harness then
caught ITSELF**: its first run reported four mutations red against a baseline that was ALREADY red,
because an earlier crash wrote a mutation and died before restoring it -- *a mutation that silently
does not REVERT makes every later result meaningless, and it reads as success*, the twin of WP-9.6's
one that does not apply. And the obvious repair was a tautology: `== total` counted in the same loop
cannot fail, because every row increments exactly one bucket.
**AND UNDERNEATH THE DISTRICT TEST, 51 ARCHIVAL IDENTITIES THE DUPLICATE GUARD IS DROPPING.**
`identity_keys` skips an nrhp/nhl id on an undeclared record whose ref title or note matches
`DISTRICT_RE`. Six drops are right (four Great Smoky Mountains cabins share NRHP 77000111, two
Cleveland Heights houses share 09000210 -- the number names the listing); **27 are wrong** -- Marble
House, The Elms, Rosecliff, the Boston Athenaeum, Cliveden, Taos Pueblo and twenty-one more, each
losing its own listing number because its title names a district it contributes to. **A false
SILENCE and never a false error, which is why nothing caught it.** Counted, ratcheted at 51 and
printed every run; deleting the fallback is MEASURED and refused, because it convicts the six
legitimate sharers.
`oq/a-district-number-on-a-contributing-property-is-not-that-buildings-identity`. Report:
`docs/reports/wp-11.1-the-bench-without-a-literature.md` §XIII.
**AND THE SUITE THEN FOUND FOUR MORE OF THE SAME DEFECT, CAUSED BY THIS PACKAGE'S OWN CHANGE.**
Naming the 72 asset records moved `image_building_named` 786 -> 858, `image_queries` 305 -> 312,
`image_queries_us` 180 -> 183 and the residual 72 -> 0, and **seven literals in three test files
described the corpus of a fortnight ago**. Three such tests were repaired on Friday and Friday's own
change produced four more: nobody knows how many remain, because nothing counts them.
**THE OBVIOUS REPAIR WAS THE TAUTOLOGY THAT HAD JUST BEEN REMOVED** -- binding them to
`check_counts.computed()` looks like §XIII.1's fix and is not, because `computed()` derives
`image_queries` by calling `query_for`, the very function under test (the same reader twice), and
`image_building_named` counts ALL assets where the harvest test counts WANTED ones (two populations
that coincide today, which is OQ 48's error in a new place). The copies are DELETED instead: each
test asserts the property it was written to prove, and the four figures keep their one owner.
**One test's subject was DISCHARGED, not moved** -- it asked for `<= 72` and, because the reason line
prints only when non-zero, also asserted that line EXISTED, so it failed on its own scaffolding the
moment the count reached zero. It reads the absence as the zero now, pinned tight at 0.
Five mutations, all red from a green baseline, each restored in a `finally` and each proved to have
LANDED first. **And the sweep afterwards found two more stale figures in prose no assertion reads.**
**THE BENCH ACQUIRED A LITERATURE AND IT IMMEDIATELY CONVICTED SEVENTEEN `measured` KIT FIGURES, AND
NOTHING WAS APPLIED (WP-11.3).** 240 survey-against-kit readings over Tranche 2: **196 silent, 27 agree,
17 CONTRADICT**, three of them by the node's OWN exemplar -- `southern-federal`'s `max_depth_ft 20`
against Woodlawn's *"central block - 56' x 45'"* (HABS VA-337), its `chimney.standoff_min_in 4` against
Belle Grove's *"four inside chimneys"* (an interior stack has no standoff, so the parameter cannot be
SATISFIED rather than merely being exceeded), and the Gamble House's *"Chimneys: Three"* against a
singular rule whose own slot note cites that very building. **The dominant answer is SILENCE and it
answers the operational question**: the HABS written data states materials, dates and condition and
almost never a pitch, a ceiling height or a porch depth -- three surveyed Californian bungalows give
three adjectives and zero figures, and not one California mission data sheet states an overall
dimension. More of the same series will not, by itself, dimension the generator. And the commonest
REASON for a silence is not the survey's: the four most frequent silent parameters are recorded
*"binding open, empty"* -- the node bound the slot `open` and carries no parameters, so a figure has
nothing to be held against, which is OQ 87 meeting the evidence layer. **Nothing was edited on any of
the 17**, because `oq/a-surveyors-prose-may-source-an-envelope-figure` is a ruling nobody has given and
a kit changed on a survey quote before it would be the laundering this project forbids.
**`as_printed`-MUST-BE-A-SUBSTRING PROVES INTERNAL CONSISTENCY AND NOT FIDELITY (WP-11.3).** The
`emlen-physick-estate` quote printed `60' x 52 1` where the data form prints `60' x 521`, and both
`as_printed` values had been written from the SAME wrong reading, so the guard passed. A quote edited
to fit its own figure is invisible to it; only re-extraction catches that. Restored, and the trailing
`1` is read in the note as OCR of the foot mark.
**A SEARCH-RESULT SUMMARY IS NOT A QUOTATION, AND THREE RECORDS PRINTED ONE AS RUNNING PROSE.** The
tier concatenates discontinuous spans of a page into one snippet; `royal-barry-wills-house` and
`mcintire-garrison-house` each manufactured a sentence their page does not contain (the tell is a
capital letter after a comma, and a second search returning a DIFFERENT continuation is the proof), and
`rundlet-may-house` carried a sentence that is on no page at all. **All three sit in a ref `note`, which
no checker reads** -- the quotation discipline reaches `survey.quotes[]` and stops there. A fourth
record stored a percent-encoded URL that is dead: **a locator that does not resolve is not a locator,
and nothing in this tree checks that one does.**
**The route is measured**: `WebFetch` is egress-blocked for
loc.gov, Wikipedia, Wikidata, SAH Archipedia and Historic England; the Tavily tier searches
everything and EXTRACTS `tile.loc.gov` data PDFs, Wikipedia and `npgallery.nps.gov`, and a HABS
data page states overall dimensions, bays, storeys, walls, chimneys, roof and openings as text --
the envelope, not the rooms.
**AND THE TIER REACHES `historicengland.org.uk`, MEASURED 5 SEP 2026 BEFORE TRANCHE 3 RATHER THAN
DURING IT.** A National Heritage List entry extracts, and **its `Details` section is shaped like a
HABS Part II** -- `MATERIALS: constructed of red sandstone, faced with squared and coursed
Grinshill stone, and under a clay tile-covered gabled roof.` / `PLAN: an elongated cruciform plan
with short projecting wings` / `EXTERIOR: the two-storey, seven-bay building ... a moulded stone
plinth and a moulded string course at ground- and first-floor level ... three, four-light mullion
and transom windows` (list entry 1254925, the Old Market Hall, Shrewsbury). Storeys, bays,
materials, roof covering, string-course positions and window lights, in the corpus's own
`survey.quotes[].field` vocabulary and often RICHER than a HABS data page. **So a list entry is a
survey-shaped quote block and Ruling A reaches Europe** -- which is the question Tranche 3 had to
settle before it could produce evidence a kit figure may cite rather than links a reader may
follow. **One extract returns one span here too**: the first call on another entry returned only
the legal boilerplate and the `Details` came back on a second call with a materials query, exactly
as `tile.loc.gov` behaves. The entry carries a stable numeric **List Entry Number**, a
`Date first listed` and a `Date of most recent amendment`, so it is dated and citable; the
`refs[].kind` enum ALREADY carries `historic-england`, `cadw` and `historic-scotland` and no record
uses them yet, and none of the three has an `ID_SHAPES` rule. Report: `docs/reports/wp-11.1-the-bench-without-a-literature.md`.

**THE ADVERSARIAL AUDIT OF WP-11.7 FOUND THE DATA SOUND AND THE GUARD NOT (7 Sep 2026).** Three
read-only auditors over the whole diff -- call chain and regressions, whether the new tests can
fail, and data plus second-order risk -- with every figure the package published re-derived from the
corpus rather than quoted. **The research survived**: all 156 strings pass an offline integrity
sweep (no impossible year, no title-against-parenthesis contradiction, no intra-node duplicate),
every published figure re-derives exactly, and the central claim -- one phantom unique minted and
one fixed -- held under direct attack. **Every defect was in the guard built to make that research
safe, or in a claim about the guard.** `build/family_source_hazard.py` opens by explaining that its
first version read `shared_only` over the buildable half where `check_research` reads all 164;
`shared_only()` was corrected and **`hazards()` was not**, and neither was the sweep built on it.
**The sweep could not fail at any corpus state**: `hazards()` admits a string only when its sole
citer is buildable, so a higher-rank node citing one pushes the count to 2 and the string leaves the
set BEFORE the loop reads it -- `assert s not in haz` was `x not in (a set defined to exclude x)`.
Injected, a real node falls into `shared_only`, `--strict` goes red on its ratchet, and the sweep
says nothing. **The advisory list was also blind to the nodes the package had just authored** -- 38
printed against a true 40, the two missing being exactly the two nodes that hold one work of their
own, so the tool written to stop somebody reddening a ceiling would have called those two strings
safe. **And a victim with TWO unique works was invisible to any per-string test at all**: cite both
and it flips anyway, 44 buildable nodes of them. All four are one mistake, and one fix answers them
-- `judge_list` no longer looks a string up in a table, it builds the corpus as it would be AFTER
the write and re-runs `shared_only`, the function `check_research` agrees with, refusing if anyone
is `shared_only` who was not before. The module's own first sentence, *"THE RULE IS A PROPERTY OF
THE LIST, NOT OF A STRING"*, is finally what the code does. **AND `build.py`'s DOCSTRING NAMED AN
OUTPUT IT NEVER WROTE**: `dist/taxonomy.html` is rendered by `render_html.py`, which is in no check,
so a reader running the script `check_all` runs reasonably believed the plate was current -- it had
drifted across the whole of Phase 11, still carrying the one string this package normalised away.
`build.py` renders it now, at 0.2 s, so the third generated artifact gets its freshness the way
`dist/taxonomy.json` does rather than by a 47th check. **Nine behaviours in that module had no test
at all, and the one carrying the most confident comment was the one that could not fire** -- a green
suite is evidence that nothing you tested is broken and says nothing whatever about what you did not
test. Report: `docs/reports/wp-11.1-the-bench-without-a-literature.md` §XIV.7.

**THERE ARE TWO PHASE 11s, AND SEVEN WP NUMBERS NAME TWO PACKAGES EACH (measured 7 Sep 2026).**
This entry is the PRECEDENT BENCH -- WP-11.1 through WP-11.7,
`docs/reports/wp-11.1-the-bench-without-a-literature.md`. A parallel session opened its own Phase 11
from the same base commit and it is the SHEET -- the massing element, the axis vocabulary, the
facade as a result -- WP-11.1 through WP-11.11, merged to main on 7 Sep as
[PR #28](https://github.com/codex-lux/Traditional-Design-Language/pull/28). So 11.1 through 11.7
each name two different packages, exactly as the two Phase 9s do. **CITE THE REPORT BY FILENAME --
AND THAT BRANCH'S FILENAMES ARE DELIBERATELY NOT WRITTEN HERE, BECAUSE THEY CANNOT BE.** The first
draft of this paragraph named its WP-11.1 report as a `docs/reports/...` path and
`check_ids.py::check_reports` failed the build -- *"is cited somewhere and does not exist"*. **A
report on another branch is a dangling citation here BY CONSTRUCTION**, and the guard is right:
dropping the `docs/reports/` prefix to get past it would be evading a checker that is doing its
job. Note which checker caught it -- `check_citations.py` came back clean, because it polices OQ
ids and not report paths, and the reader that fired is reached only through `pytest`. **This is the
entry's own point arriving as a build failure**: the two lines are invisible to each other's guards,
and the only surface that can hold both is the PR. The report SLUGS differ, so the
two-reports-one-slug rule will not fire at the merge either -- the NUMBER is what collides, and only
somebody reading both branches sees it.
**THE MERGE THEN HAPPENED, AND IT SETTLED THE NUMBERING AGAINST WHAT THIS PARAGRAPH FIRST
PREDICTED.** The first draft said OQ 90 ruled it -- *whoever merges first keeps the numbers and it
is never the side still on a branch* -- and concluded that the sheet line having merged first put
this line's chain in the wrong and made renumbering owed. **That is OQ 90's ruling for WP-5.7, one
package against one package, and it is not what this project does with two whole PHASES.** The
record was already there and I had not read it: `PLAN-OF-ACTION.md` carries **two `## Phase 9 --`
sections side by side**, arrangement and the critique, neither renumbered, each keeping its own
`WP-9.1`; and the progress board has carried **two rows for phase 8** since August. So both Phase
11s COEXIST, both boards' rows stand, the numbers are not moved, and the disambiguator is the one
the Phase 9 entry already names -- **cite the report by FILENAME**. Renumbering was refused for the
reason Phase 9 refused it: pushed commit subjects on both sides carry the numbers and cannot be
rewritten, so a renumber buys a tidier board and leaves the history saying the old thing.
**And both branches edited `CLAUDE.md`, `PLAN-OF-ACTION.md` and `build/check_all.py`**, so the merge
moved the check total and the test count exactly as this file said it would -- 47 in the loop, 50 in
total, 1,931 tests, and neither side's published figure among them. Read the SECOND number, as the
counts paragraph above says.

**AND THE TWO LINES MET IN THE CODE ON 8 SEP 2026 -- THE PRECEDENT BENCH INTO THE SHEET.**
`docs/reports/the-merge-of-the-two-phase-11s-2026-09-08.md`, and read it before trusting any
figure either line published, because **almost every one is now a THIRD value belonging to
neither parent.** The rule the resolution followed: where both branches built the same thing,
main's spelling survives and this branch's behaviour is ported into it (`flank_sizes` keeps
main's name and takes WP-11.13's grid allowance; `geometry_cp._boxes` is main's corner view
DERIVED from this branch's `_element_boxes` rather than computed twice; the candidate acceptance
carries BOTH keys, this branch's band-first ranking and main's strict-stacking incumbent, because
taking either alone dropped a key the other reads).
**THE PLACEMENT DIGEST IS A THIRD VALUE AND THAT IS THE EVIDENCE NEITHER SIDE WAS DROPPED** --
this branch `151126d0269bbc61`, main `f9581168be01a1b5`, merged **`68b102ff6a724e47`**: the
FOOTPRINTS are main's (WP-11.2's massing bay count takes the Tidewater 60.0 x 40.08 -> 63 x 38.17
and the spec Colonial 40.0 x 38.44 -> 50.0 x 30.75) and the room rectangles inside them are this
branch's. A merged digest equal to either parent's would have meant one side had been dropped.
**THE CP MODEL DID NOT MOVE, AND THAT WAS PROVED BEFORE A NUMBER WAS TOUCHED**: all four proto
hashes changed and the assertion beside them says any movement there is a defect, so the merged
`_build` was handed THIS BRANCH's own `derive_footprint` output and reproduced all four exactly.
**And the first control was not a control** -- overriding `W` and `H` in main's fpd dict left
`bay` at main's 9 ft and the span term lays its grid lines on the bay module, so three of four
reproduced and the fourth did not. A derived dict's keys are derived together: substitute the
whole dict or none of it.
**THE ONE REAL COST IS WORSE THAN EITHER PARENT AND IS AN INTERACTION**: drawn furniture
shortfalls 65/65 -> **68/82** against main's 86/74, with **fourteen of sixteen plans
byte-identical to this branch's figures** -- the whole movement is the two shipped plans, the
only two WP-11.2 resizes. `derive_footprint` is area-neutral in the bay count, so a house that
gains a bay loses DEPTH, and WP-11.8 then draws rooms squarer inside a shallower pile, which is a
SHORTER room. Neither package is undone; both ceilings are re-baselined in public with the
parents' numbers beside them.
`oq/the-bay-parity-and-the-band-ranking-compose-worse-than-either`.
**TWO FEATURES WERE LOST IN THE FIRST RESOLUTION AND MAIN'S OWN TESTS FOUND BOTH**: the WP-11.1
record table (`WHAT THE RECORD ASKED FOR`) vanished when `render_plan.py` took this branch's
sheet, and the hearth tooltip's `Morris 1734, judgment` became a bare `judgment` -- a judgment
with no basis named is what this corpus forbids one line further than a figure with no source.
Both restored. **A merge must not drop a feature, and the only thing that noticed was the other
side's test suite.**
**THREE DEFECTS NEITHER PARENT HAD.** A BEARING WALL DRAWN THINNER THAN A PARTITION, from a guard
reading `min(width, height)` off the rectangle -- `wall_bands` states in its own body why that is
a proxy (*a pier between two windows is a run SHORTER than the wall is thick*), the merged
placement produced a 0.365 ft masonry stub, and the band has carried `t_ft` all along while the
plate had nowhere to put it; it publishes `data-t` now. A STATED BOX IS ITS OWN ROOMS' AREA,
ROUNDED -- `capacity_report` convicted the MAIN BLOCK of not holding its own rooms at 1,675.8 sf
against 1,676.0, 0.012%, no mass moved, because `derive_footprint` ends `H = round(need / W, 2)`
and the verdict was decided by which way the second decimal went; it read `true` for three
packages on one plan's luck, and the tolerance is DERIVED from that rounding and REPORTED on the
row. And **`roof_form` had no generator reading it, which was the INSTRUMENT**: WP-11.4 moved
`roof_form_for` into `build/threshold.py`, which was not in `check_research.GENERATOR_FILES`, so
`measured_unsourced_read` was about to fall by four slots FOR FREE -- the exact failure that
ratchet's own docstring exists to prevent, arriving through the file list instead of the data.
267 -> 299 and 68 -> 78, re-baselined upward in the same commit as the widening.
**FOUR GUARDS PINNED A LITERAL AND BROKE ON A REWORDING, WHICH IS FIVE PACKAGES RUNNING** -- the
candidate-acceptance key, the CP dispatcher's own comment sentence, the hearth schema version and
the stack-centring precision. All re-cut against the property; two more (`test_facade`'s control,
`test_stacking`'s kept count) were re-cut against the placement rather than a room id.
**AND A MUTATION HARNESS INTERRUPTED MID-RUN LEFT `if False:` IN THE RENDERER, AND A DIGEST WAS
RE-DERIVED ON THAT TREE.** It looked exactly like a legitimate re-derivation -- the height
reserved for a table that was not drawn. This file already records that a mutation which does not
REVERT makes every later result meaningless and reads as success; what this adds is that **the
damage outlives the harness**. After an interrupted mutation run, restore the file and re-derive
every figure taken since.

**THE MERGE OF PHASE 13 INTO THE SECOND PHASE 11 LINE (17 Sep 2026), AND THE CLEAN AUTO-MERGE WAS
THE TRAP.** Three lines met: this one (Phase 13, WP-13.1 through 13.8), main's PR #34 line, which
shipped its OWN WP-13.1 (`build/detection.py`) and WP-13.2 (`build/check_frontend.py`), and main's
PR #35 line (WP-11.16 through 11.18). **So there are two Phase 13s as well as two Phase 11s and
two Phase 9s — neither is renumbered and every report is cited by FILENAME** (OQ 90). 33 conflicts;
the rule followed is the Phase 11 merge's own (`docs/reports/the-merge-of-the-two-phase-11s-2026-09-08.md`
§I): where both branches built the same thing, main's spelling survives and this branch's
behaviour is ported into it.
**AND OUR WP-13.5 IS MAIN'S WP-11.16: two sessions that could not see each other made the same
container edit on the same shipped record, tagged the same six rooms, dropped the same door and
collapsed the same duplicate `stacks_over` keys.** `plans/tidewater-georgian-careful.json`
AUTO-MERGED CLEANLY INTO A RECORD WITH SEVEN DUPLICATE JSON KEYS — six `block` and one `hyphen` —
because one session wrote the tag after `type` and the other after `doors`, and `json.load` keeps
the last and says nothing. That is `tests/test_duplicate_json_keys.py`'s own subject arriving
through the mechanism that creates it. Rebuilt by hand from main's text plus two asserted deltas,
then semantically diffed: IDENTICAL to ours, and the 13 line differences are pure key ordering.
**THE 41 PIN FAILURES WERE ATTRIBUTED BEFORE ANY WAS TOUCHED** — 36 of 37 pass on our parent (the
one failure is `test_solver.py`'s deliberately-red half bound) and 36 of 36 on main — so every one
was new at the merge, which is what the rule predicts for a PIN and not for a GUARD.
**TWO WERE GUARDS AND BOTH WERE MINE, AND THEY ARE ONE MISTAKE WITH OPPOSITE SIGNS: each side
solved one problem two ways and the merge took both halves.** `test_element_awareness.py`'s two
sweeps called `as_one_element(p)`, which STRIPS the container, and then branched on
`if _is_tagged(p)`, which reads it — ours neutralised the tagged plan so a by-construction claim
could still be asserted, main made the sweep a CENSUS asserting both branches, and taking both
meant the tagged branch could never run. Main's own comment states the rule: *"A sweep that merely
skipped it would leave `_wide`'s live branch untested on the corpus."* And `test_stacking.py` took
main's `assert len(kept) >= 3` WITHOUT main's `kept = ...`, so the name was unbound.
**AND THE FATAL COUNT IS WORSE THAN BOTH PARENTS — 13 against ours 10 and main's 7 — SO IT WAS
DIFFED RATHER THAN COUNTED.** The merged fatal set is a strict SUPERSET of both parents': nothing
either reported was lost. The five added are 3 `fault-present` (ours) and 3 `unreachable` —
`landing`, `library` and the STAIR — and those three are attributable to ONE LINE by measurement:
on main's tree, untouched, with nothing changed but `hallbath.stacks_over` deleted from its own
copy of the record, the count goes 7 → 10 and the three added are exactly those three.
`geometry.bias` reads `stacks_over` while the level is being SLICED, so **a claim WITHDRAWN
BECAUSE IT CANNOT BE JUDGED still steers the placer**; the withdrawal is right (WP-13.5: the
powder room is in a single-storey dependency where the claim can only read BROKEN) and restoring
it to buy a better slicing is the move this corpus refuses.
`oq/a-withdrawn-claim-still-steers-the-placer`.
**AND MAIN'S GUARD CAUGHT A REAL ONE ON OUR PROVER, WHICH IS WHAT A MERGE IS FOR.**
`test_axis.py`'s proved-spine test is MAIN-ONLY — this branch had none pointed at the proof — and
it reports that the centre passage of a centre-passage house does not go through: drawn 17.00 ×
22.00 in a 45 × 37 block against main's 10.00 × 37.00 spanning it. **The merged placement is
byte-identical to this branch's parent**, so the merge did not cause it; it made it visible. NOT
the budget: at 40 s the solve is FEASIBLE and at 60 s and 90 s it closes OPTIMAL in 21.2 s and
18.0 s, with the same verdict in all five runs. Which of the seven ranks prefers the wider,
shorter passage is NOT established and the entry says so:
`oq/the-prover-draws-a-centre-passage-that-does-not-go-through`.
**AND THE MERGE CLOSED ONE OF THE TWO DUPLICATE QUESTIONS, BY THE OTHER LINE'S FIX.** Main's
WP-11.17 states the entrance front as an anchor, and re-derived here BOTH readings now put the
entry porch at y = 0.0 against WP-13.5's measured 31.51 on the rear wall — so
`oq/the-entrance-porch-can-be-drawn-on-the-back-and-no-layer-says-so` is CLOSED and its guard
INVERTED rather than deleted. **The half that is not closed is stated**: `plan_check` still emits
no finding about which face a porch stands on; what changed is that no placement commits the
defect, not that a layer learned to see it.
**EVERY DIGEST IS A THIRD VALUE AND EVERY HARNESS WAS PROVED AGAINST BOTH PARENTS BEFORE ITS NEW
VALUE WAS BELIEVED**, which is `314a2ec`'s own lesson. Placement `0e454336df58c1fa` differs from
main on 1 of 16 plans and from ours on 6; openings `f63f6493a4bc83dd` and both sheets differ from
main on 16 and from ours on the same 6. **The split IS the evidence**: no Phase 13 package moves a
placement, and WP-13.6's furniture grammar reaches every plan identically.
**AND THE CP CONTROL FOUND A PIN I HAD WRITTEN WRONG.** Both HARD models (`objective=False`) are
byte-identical across the merge on both plans and both objectives moved — which is exactly the
resolution taking main's scale-neutral overshoot restatement, and the strongest evidence nothing
else came with it. The merge had written MAIN's spec-Colonial pair under THIS branch's split, so
its `objective=False` half claimed a hard model neither tree builds; **it was never reached,
because the Tidewater row is asserted first and failed before the loop got there. A pin behind a
failing pin is a pin nobody has checked.**
**AND TWO OF MAIN'S TAUTOLOGIES BECAME REAL VERDICTS**, which is WP-13.3 doing what WP-13.1's
finding asked for: `one-bay-symmetry-break` and `storeys-out-of-vertical-alignment` leave
`fault_clear_on_a_generator_constant` (27 → 25, 26 → 24) because the elevation reads the plan's
PLACED openings now instead of composing a rhythm — and both FIRE, with figures, on both plans.
**A row leaving that list has two opposite readings** and a discriminator asserts the honest one
from the findings rather than letting the count speak for it.
**AND THE SECOND WAVE OF FAILURES FOUND TWO READERS OF ONE RULE DISAGREEING, AND NEITHER WAS
NEWLY BROKEN.** 22 more guards went red once the first wave's pins were right, every one
downstream of the moved placement, and the two that matter are latent defects the merge made
REACHABLE rather than caused.
**THE WIDEST DOOR ON THE FRONT IS THE FRONT DOOR, AND `axis.door_bay` AND
`elevation.placed_openings` RANK ON TWO DIFFERENT NUMBERS.** `axis.front_openings` copies
`d.get("width_ft")` off the room's own door record; `plans/tidewater-georgian-careful.json`
writes the porch's front door as `{"to": "exterior"}` with **no width at all**, so
`max(doors, key=width or 0)` scores it **ZERO**, while `openings.place` supplies 3.5 ft
(`openings.py:494`'s `or 3.5`) and the elevation ranks on that. On the one-element reading the
front carries the porch door (3.5 supplied, the **CENTRE** bay of seven) and the kitchen's (3.0
stated, bay 0): the plate dresses the porch and `door_bay` returns `off-the-centre-bay` naming
the **KITCHEN**. `plan_check` convicts on `door_bay`, so the corpus criticises a placement whose
widest front door stands dead on the centre line -- the OQ 52 family.
**IT IS STILL RIGHT ON EVERY SHIPPED RECORD AND THAT IS LUCK RATHER THAN THE RULE**: swept over
the sixteen plans, exactly ONE places more than one exterior door on the main block's front --
the tagged Tidewater record -- and there the door that DOES state a width is the real entrance.
Fourteen place nought or one, and `max` over one element cannot be wrong; before the merge the
one-element front carried one door too. **Not fixed**, because what an omitted door width means
to a rule that ranks widths has a checker's verdict behind it:
`oq/the-front-door-is-chosen-by-a-width-the-record-need-not-state`.
**AND THE TWO BEARING-LINE READERS PART ON A RESERVED VOID'S WALL.** `typefacts.bearing_lines`
leaves voids out (its own first line says so) and `structure.build_section` does not, because a
piazza's party wall is a real wall; for as long as no void's wall fell ON the bay module the two
lists were identical. Attributed against `git archive` checkouts of both parents: main places
`good-03-parlor-drawing-room-house`'s piazza at x **30.0**, exactly a 10 ft bay line, this branch
had it at 41.74 off the grid, and the merge takes main's placement. **Corpus-wide the divergence
is ONE line on ONE plan, swept** -- section-only 1, leaf-only 0. **A FILTER WAS WRITTEN FIRST AND
WAS THE WRONG RULE**: it dropped every section line standing on a void's edge, and
`good-01-veranda-gallery-estate` has TWO the leaf KEEPS (x 50.0, y 30.0), because the veranda's
east edge is also where two heated rooms meet. The comparison stays STRICT with the one case
named, so a second one fails.
**THREE GUARDS' PREMISES RAN OUT AND ALL THREE WOULD HAVE GONE GREEN OVER HALF A DEFECT.** The
two shipped plans stopped dressing the **E** face (N/S/W only, measured), so
`test_scene_audit.py`'s N/E outside-face guard could have run with the defect restored on one of
the two faces it lived on -- swept all sixteen, four plans dress E and `good-07-diamond-plan-house`
(32 members) is the largest, so the fixture takes it, and its cornice is not modelled, which is
why the flush/proud premises became corpus-wide rather than per plan. `test_export.py`'s
blind-bay face drew nothing, so its count assertion passed at 0 == 0 and its axis loop ran zero
times. `test_export_doors.py` found no non-entrance face with a door **on either reading its own
docstring quoted**, that docstring's *"S 1 / N 0 / E 1 / W 0"* being a figure about a tree that no
longer exists.
**AND A GUARD WHOSE PREMISE IS THAT A HOUSE IS DEFECTIVE GOES QUIET WHEN THE HOUSE IS REPAIRED,
WHICH IS THE WRONG WAY ROUND.** `test_the_checker_and_the_plate_now_agree_about_the_off_centre_door`
asserted `len(off) == 1` -- one `drawn-door-off-the-centre-bay` finding -- and main's WP-11.17
entrance front puts the shipped record's placed front door IN the centre bay, so the checker
correctly convicts nothing and the pin read a fix as a regression. The subject is the AGREEMENT
now, which holds in both states. **`a == b != c` is two assertions wearing one `assert`**, and
the second is the one that moved.
**THE FURNITURE CENSUS IS A THIRD VALUE AND THE PHRASE 'the merged tree' NAMED TWO OF THEM**:
scope A is **650 placed / 157 refused** after this merge, 645/155 on `ed5ef72` and 648/152 on
`c5d9bbd`, so each is dated in the rule's own note now. Measured per plan, **TEN of sixteen are
identical on both counts and the six that move are exactly WP-11.17's six** -- `good-01` 61/16 ->
58/19, `good-03` 44/13 -> 46/11, `good-04` 36/8 -> 41/10, `good-07` 40/8 -> 41/7,
`spec-builder-colonial` 55/6 -> 51/10, `tidewater-georgian-careful` 60/13 -> 64/9. **Two get
WORSE and four better**, and the net of +5/+2 hides both halves. `build/furniture.py` is
byte-identical across the merge.
**AND `conftest.as_one_element` IS NOT A CONTROL FOR A MERGE, WHICH A FIXTURE DOCSTRING HAD
CLAIMED IN SO MANY WORDS.** `tests/test_hearths_on_flue.py`'s module fixture promised *"the
drawing room and the dining room stood on the west gable, the library on the east"* -- the
pre-WP-13.5 house restored by stripping the container tags. **The CODE moved as well as the
record**, so that reading is a THIRD placement belonging to neither parent: the drawing room is
drawn at x 37.5 and its fire refused, the dining room holds the west gable and the library the
east. Two of three fires drawn. The strip still reaches all three branches, which is what it is
for; what was corrected is the account of why. Three of that file's seven guards had lost their
subject entirely -- the released-wall drive had become a mutation that changes no state
(WP-11.15's rule), no sash is refused for a breast any more, and **no stack serves two fires, so
the gather has no subject at all** -- and each is DRIVEN now with its premise asserted.
**AND THE MERGE HAS A REPORT: `docs/reports/the-merge-of-three-lines-2026-09-17.md`**, on the
precedent of `docs/reports/the-merge-of-the-two-phase-11s-2026-09-08.md`, whose §I this
resolution followed. Read it before trusting any figure either parent published.
**THE BUILD ON THE SETTLED TREE IS `2 of 53 checks failed` AND NOT ONE RED IS THE MERGE'S** --
`pytest tests/` is 23 failed / 2,595 passed / 29 skipped in 1:00:42, of which **17 are the
WP-13.1 gate, red by design**, and the other six are exactly the six the WP-13.8 entry above
already records as pre-existing -- **attributed against a control rather than by name: those six
ids on a checkout of this branch's own parent `ed5ef72` come back 6 failed in 2:41**. The two
failing CHECKS are `check_partis.py` and the suite, which are one finding through two readers
and not two.
**AND THE THREE UNJUDGED CHECKS ARE NOT THE THREE THIS FILE NAMES.** `fastapi` and `ezdxf` are
both present in this container, so `pytest workbench/server/tests` is judged and green and
`export_dxf` gets far enough to REFUSE both shipped plans BY NAME -- *"the placement is refused
for bearing, stacks, tiling"* -- which is WP-13.4's refuse-to-draw working rather than a missing
library; the third is `check_frontend`'s lazy tier on a `dist/` older than 13 of its sources,
which is main's own WP-13.2 third state doing what it was built for. **A reader holding "three
unjudged" against the canonical trio would conclude the wrong three**, and the arithmetic
identity two paragraphs down is about a run with no FAILURES, which this is not.
**And the collection count reconciles exactly**: **2,647** against this branch's 2,582 and
main's 2,314, a third value belonging to neither parent, accounted as 49 from main's three new
test files and 16 net inside seven shared ones (19 names added -- 12 main's, 7 this wave's --
less 3 renamed away in `tests/test_hearths_on_flue.py`). The instrument was proved on the parent
first: it returns the 2,582 the WP-13.8 entry publishes.

**PHASE 13 — THE COHERENT SHEET — IS IN PROGRESS (15 Sep 2026), AND `check_all.py` IS RED ON THIS
BRANCH BY DESIGN UNTIL IT LANDS.** Lucas read two plates of a Tidewater sheet off the Drawing Set and
listed nine things a fluent reader sees at once — the stairs do not stack, the door swings are
mirrored, the furniture is nonsense and unlabelled, the chimneys stand on windows and relate to no
fireplace, the powder room is not enclosed, the bays are not coordinated between floors, plans or
elevations, the scale does not scale — his SECOND such list, eleven days after the 4 Sep diagnosis
whose structural items Phase 11 built on the SEARCH engine, measured inert there and stood down.
**Measured on `840c7f1`: all nine reproduce, and the cause is one thing with nine faces — the bench
draws the prover, and the prover has been told nothing about the type.** `geometry_cp.py`'s hard set is
no-overlap, containment, a 97% coverage floor (so 26.5 sf of the ground floor is NO ROOM and the powder
room's south side is a 6 ft hole with no wall drawn across it), declared walls (released FIRST), doors,
sizes, the entrance and the shape band; stacking, bearing continuity, the bay grid and the hearth are
soft at 40 or 20 points, absent, or post-hoc — and at the Plan Workbench's 25 s budget phase B never
runs, so the bench draws a placement to which NOT ONE soft term applied, under a green *PLACEMENT
PROVED* line printed on the engine's NAME. Lucas ruled the same day: the type's facts become HARD on the
prover in a stated precedence; a placement that breaks one is REFUSED, not drawn; **gate first, and no
new surface until it is green**; the service program moves into the dependency. **`tests/test_sheet_coherence.py`
is the gate** — seventeen rows over the reference plan and the composer's own candidate on both
engines, 43 red at `840c7f1`, every row carrying its figure — and it was written RED before any fix, with
no `xfail` and no ratchet on the prover's figures. Read `docs/reports/wp-13.1-the-gate.md` before touching
a renderer or either engine; the traps it recorded on the way in: **the door arcs are mirrored on
HORIZONTAL walls** (`render_plan.py:1142`'s `horiz` arm, since WP-6.1, `Sheet.jsx` correct); **the
chimney breast, a lone window and the flue axis all default to the same mid-wall point**, so the dining
and library sashes sit 100% inside their breasts; **the scale bar's zero is the plate's margin**
(model x = −4.42 ft), not the clear face, so a straightedge reads 13.4 ft against "9"; **`STACK_HARD`
reaches the prover through its hint and makes the sheet WORSE** — do not flip it; and the composer's own
Tidewater candidate **cannot be proved in the 40 s batch budget**. The phase's section in
`PLAN-OF-ACTION.md` carries the packages and the number-to-filename table.
**WP-13.2 IS COMPLETE (15 Sep) — `docs/reports/wp-13.2-the-plate-tells-the-truth.md` — and the rule it
was built to is the one to keep: a plate may draw only what the record states, must state what it could
not draw, and may certify nothing it did not prove.** Six worktree slices, one per file region, each
measured by the gate rows it owns; then two passes by the lead over what the six found in each other's
regions, and THOSE are the traps: **the proof verdict is spelled three times** — `disclosures.engine_line`
(the printed plate), `sheet/engineClaim.js` (the bench) and the gate's title-block row — and the bench's
said "proved" on the status alone while the plate beside it said NOT PROVED AT THE OPTIMUM over the same
`OPTIMAL (hard-only)` with `objective: null`, which is the status the bench draws at its 25 s budget;
`engineClaim.test.mjs` reads the Python and the gate and holds all three to one sentence, since nothing
imports across the language boundary. **`Sheet.jsx`'s own plate note was wired to none of them** and
printed the retired green line on `engine === 'cp-sat'` — a source guard refuses that expression in the
sheet's live code now. **The furniture key ate the room click** (a `<text>` across the middle of the room,
a sibling of the room's `<g>`, so nothing bubbled to `onPickRoom`): WP-6.3's relaxation-mark rule, met
with the second annotation this sheet ever drew over a room, and every annotation goes `pointerEvents:
none`. **A refused fire reached no surface but the working register's field**: the hearth slice refuses a
breast whose wall the solver released, and on the bench's own placement the west stack was simply one
short with nothing naming it; `disclosures.fires_not_drawn` is the line, in both registers and the strip,
and it prints ONLY for fires the record stated (15 of 16 shipped plans refuse "the stacks" wholesale for
want of a hearth, and a FIRES NOT DRAWN line over a house with no fires is the fake-unjudged shape). The
browser walk is green on the merged tree (189 checks) for the first time since PR #32; its stacks check
pinned a count of two and reads the record now, and its 30 s wait for the sheet was one CPU hiccup from a
TimeoutError, because the sheet arrives 28 s after the click behind the 25 s interactive solve.
**And the full `check_all.py` on the committed tree found two reds that were not the gate's, both
attributed before they were touched**: a test that walked the directory with `os.walk` met the first
WP-13.3 agent worktree under `.claude/worktrees/` (git-ignored, 2,031 files the checker never opens)
and went red on a copy of the repository inside itself — enumerate with `git ls-files -co
--exclude-standard`, never by walking, or a workflow beside a check suite reddens the build; and the
openings hash had moved at the hearth slice, which now reserves each breast's and each stack's run
before a window or a piece of furniture is seated — 68 paths on 7 plans, named one by one on a
`git archive` control before the re-pin. **The
placement rows of the gate stay red on purpose** — the stacks, the tiling, the bearing lines, the shared
flue, the one bay system are WP-13.3's — and
`oq/a-shared-flue-cannot-stand-behind-two-centred-breasts` needs Lucas: the reference plan puts two
centred fires on one flue and no placement can stand one shaft behind both.
**WP-13.3 IS THE PROVER TOLD THE TYPE, AND THE FIRST THING IT SAYS ABOUT THE REFERENCE PLAN IS
NO (16 Sep) — `docs/reports/wp-13.3-the-prover-learns-the-type.md`.** Two worktree slices.
`geometry_cp._RANK` is the ruled ladder, lowest authority first — wall, axis, tiling, stack,
bearing, hearth, shape — every kind an assumption literal with a typed key, a conflict core
releasing a whole rank, `_reinstate` offering released pins back in two sliced phases inside
`BUDGET_SHARE_REINSTATE`; TILING at `TILING = 1.0` above the never-released `COVERAGE` (1.0
proves on the reference plan where 0.995 is UNKNOWN and 0.99 proves — WP-7.4's "worse in the
middle" met in a floor); DECLARED STACKS as `stacking.lands`' own relation transcribed
(`_lands_literal`, one product per claim, domains frame-derived after the widened-domain guard
refused `[-_EXT, _EXT]` on every shipped plan); BEARING as continuity plus capacity; the HEARTH
pinned to the face `hearths.flue_walls` names. `typefacts.report` verifies all four on the placed
record for either engine (`geometry_report.type_facts`, held / downgraded / unjudged, never held
by absence) and `solver.facts` is what the model was ASKED. **The budget was the allocation and not
the number**: phase A spent the polish's time on an UNKNOWN scout and "best of N" ranked an
objective-free placement by the search's score, so `BUDGET_SHARE_FEASIBILITY / _REINSTATE /
_POLISH` divide `time_limit_s`, a phase A still UNKNOWN at its share is UNSOLVED, the polish is
guaranteed its share and hinted by phase A's own placement, and the CP OBJECTIVE ranks.
**`BUDGET_BATCH_S` stays at 40** because the ladder to 90 s reached neither a proof nor a
plateau. **The shape pin was stated to a TENTH** — `int(round(1.35 * 10))` is 14, which is how
`chamber3` was drawn at exactly 1.40 with its pin HELD, main's intermittent red since WP-11.15;
`RATIO_SCALE = 100`. **AND THE ELEVATION DRAWS THE PLAN'S PLACED OPENINGS** where it placed them,
through `render_plan.openings_of_level`, converted to the face's outside datum by the wall
thickness; a refused window reaches `refused` in the placer's words; the rhythm is kept for the
blind bay and the modillions and drawn as nothing; the three storey-alignment measurements
that were constants derived from the rhythm are measured (48.396 in on the Tidewater plan,
0 of 4 upper windows within the fault's 2.0 in of a lower one). **`build_elevation` with no
section RE-SOLVED a CP-placed record on the heuristic** — WP-12.0's defect at that function's
own door, invisible while the elevation drew a rhythm, found by the gate's first run with the
placed openings in. **The N and W faces read UNMIRRORED** (`FACE_MIRRORED` is the one switch;
a mirrored draft put the spec Colonial's door 44 ft off in the Round), and unmirrored the W face
shows the one placed window the shipped corpus refuses for a stack. **The gate on the merged
tree: 52 green / 17 red / 11 n/a against 39 / 16 / 25** — the composer's Tidewater candidate is
DRAWN on the prover for the first time (the allocation), the one-bay-system row is green on all
four sheets, and every red is a placement row or the shared flue. **THAT MIDDLE CLAUSE WAS TRUE
WHEN IT WAS WRITTEN AND WP-13.5's CONTAINER FALSIFIED IT THE SAME DAY**: re-derived on `e0f259f`,
the row is green on both `candidate` sheets and RED on both `careful` ones, and **every opening
the elevation misses is at NEGATIVE x** -- -26.61, -17.11, -13.11, -9.11 and -3.38 ft on the
search, -3.38 on the prover, which are the west dependency's own south windows. `elevation.py`'s
face is the MAIN BLOCK's width, so **it is a FURTHER SITE of the layer that reads the main block
as the whole building** -- and it is deliberately NOT given a number, because the container
package used "eighth" for `facade.py`/`axis.py` and "a ninth and a seventh" for `entrance_score`
and `principal_and_service_score` in the same paragraph. **The COUNT stopped being a useful label
the moment one package found three sites; name the module.** The sites on record are WP-11.9's
six (`openings`, `structure`, `vertical_score`, the lot cap, `plan_check.drawn`, `export_ifc`),
WP-11.14's plan drawing, WP-13.5's `facade.py`, `axis.py`, `entrance_score` and
`principal_and_service_score`, and now `elevation.py`. Every one was invisible for the same
reason: no record in this corpus carried a second massing element until the container landed.
`oq/the-elevation-draws-the-main-blocks-face-and-not-the-buildings`. **NOT FIXED**: what an
elevation of a five-part house IS -- one composed face, a plate per element, or the block with
its wings in a lighter register -- is a drawing convention needing a ruling, not a defect with an
obviously right repair, and the gate row states the disagreement with both counts. **WHAT THE PROVER SAYS ABOUT
THE REFERENCE PLAN**: each fact alone holds (shapes only OPTIMAL 9 s, plus one hearth OPTIMAL);
the two W-face fires cannot co-hold with sizes, shapes and doors — INFEASIBLE in 1.8 s, a core
naming both, which is `oq/a-shared-flue-cannot-stand-behind-two-centred-breasts` measured on
the prover; and the full type is UNDECIDED at every budget to 90 s, so the ladder releases whole
ranks on undecided scouts, CARRIES 21 of 22 wall pins and every fact, and the record SAYS so
where it used to print a proof. **`tests/test_solver.py`'s half bound is therefore RED and is not
loosened**: WP-13.5's container edit is what changes the record, and the bound is re-measured
there. **Twenty prover mutations, nineteen red on the first run and one BLIND** — the guard on
the undecided-scout's round note asserted the SHAPE of each line present and a dropped line is
not present; it asserts the RELATION now (every downgraded kind on the record named by a round
line whose counts cover it) and it skips rather than `return`ing where the prover did not run.
**And the harness had not been run before the slice's commit**; the merge verification ran it.
**AND THE FULL SUITE ON `be63848` FOUND `check_partis.py` RED, WHICH IS THE HONEST MEASUREMENT
ARRIVING**: `side-hall-townhouse` composed against `adam-style` trips `even-bay-front`'s 3-to-7
band at ONE placed upper opening — the measurement used to be the rhythm's `max(3, …)` and could
not fall below three, and the composed townhouse's upper front really is a windowless corridor
and one sash over a ground front of five. Not edited, because every available fix is a laundering
(a licence keyed on the style for a property of the parti, a precondition on a measurement
withheld on that very house, or a parti authored blind);
`oq/a-side-hall-front-is-convicted-by-a-band-written-for-centred-fronts`.

**RULED 16 SEP 2026: CAPACITY DOES NOT REFUSE A DRAWING, CONTINUITY DOES.** Lucas's words:
*"capacity shouldn't refuse a drawing -- continuity only"*. `typefacts.bearing` measured two
halves and returned ONE verdict, DOWNGRADED if either was, so a single over-capacity clear span
refused a whole sheet -- and WP-13.4's sweep measured that half alone refusing **33 of the 37**
shipped records and partis it swept. The 15 Sep precedence list names *bearing CONTINUITY on the
bay grid* and never capacity; `plan_check` grades an over-capacity span SERIOUS and not fatal on
`structure.span_check`'s own words, *an intermediate support or an engineered member* -- a floor
framed differently, not a plan that cannot be walked. **The status is continuity's alone;
capacity is still measured and still reported** (`halves`, `detail`, `spans_over_capacity`, plus
`capacity_status` and `capacity_refuses` so no reader infers it), because a fact that stops
DECIDING must not stop being SAID. Measured on `engine="heuristic"`, both columns from one run:
**records with no type fact downgraded 2 of 16 -> 12 of 16**, eleven moving, **EIGHT of them with
continuity UNJUDGED** -- a one-level house or a record stating no bay module, refused a drawing by
capacity alone. **AND THE SHIPPED TIDEWATER RECORD WAS THEN REFUSED FOR ONE FACT ONLY, `stacks`**:
5 of 5 declared stacks broken, the landing at **0%** over the stair, which is Lucas's own
complaint 1 of 15 Sep -- the refusal that remains is the house's and not the instrument's.
**THAT SENTENCE WAS MEASURED BEFORE WP-13.5 AND IS PAST TENSE FOR A REASON.** Re-derived on
`e0f259f` with the container in, the record is refused for THREE facts on each engine and they
are not the same three: **search `bearing, hearth, stacks`** with tiling HELD, **prover
`bearing, hearth, tiling`** with **stacks HELD** -- the container bought the stacks on the engine
that proves and cost the tiling, and `bearing` went held -> downgraded on the search, an
INVERSION visible only because the capacity ruling and the container met. Quote the engine with
the facts or the sentence means nothing.
**NOT DONE AND NAMED RATHER THAN EXTENDED**: `geometry_cp`'s BEARING rank still carries
continuity AND capacity as one hard rank, so the prover still tries to satisfy capacity and
releases both halves together when it cannot. The ruling was given about refusing a DRAWING and
is executed there; whether capacity should leave the prover's hard set is a separate question
with a placement behind it.

**THE FINAL `check_all` ON THE PHASE 13 TREE IS `2 of 53 checks failed`, AND ATTRIBUTING ITS
REDS FOUND THAT SEVEN OF TEN WERE NEVER NAMED (16 Sep 2026).** `pytest tests/` is 29 failed /
2,512 passed / 30 skipped in 50 min; the two failing checks are `check_partis.py` and the suite.
**Eighteen of the 29 are the gate and are red by design.** The other eleven were attributed
against `git archive` controls rather than assumed: **all ten of the non-hash ones PASS at
`840c7f1` (before Phase 13) AND at `49e2389` (WP-13.2 complete), and all ten FAIL at `ad7f631`
(WP-13.3 complete). Every one is the prover package's, and its own follow-up `b408df2` named
three** -- `test_solver.py`'s half bound, `check_partis.py`, and `test_score.py`'s product
property left red on purpose. The seven it did not name are below, each measured before it was
touched. **`b408df2` found the finding, fixed the two tests in `test_score.py` it knew about,
and did not sweep for the other files measuring the same property** -- which is this file's own
*after correcting a figure, SWEEP EVERY FILE* applied to a FINDING rather than to a number.
**TWO RATCHETS FELL AND NEITHER CEILING MOVED, AND ONLY ONE HALF WAS EVER ASSERTED.** Literals
**44 -> 41** and ratios **7 -> 6**. `check_critic_suspects` NOTES a fall in either and noting is
not failing, so `tests/test_critique.py` was the only thing that could say it -- and it asserted
the literals half alone, so the ratio gap was invisible and would have stayed so. **WP-8.14's
`unreached` exactly, met inside a guard instead of inside prose, in the same package as the half
that was covered.** Accounted by name with the checker's own readers on both trees: three
literals gone and none added (`max_abs_offset_between_upper_and_lower_opening_centrelines_in`,
`count_of_openings_without_a_mirror_twin_about_the_facade_centreline`,
`width_of_the_largest_asymmetric_element_in`) and one ratio gone
(`openings_on_the_front_elevation`) -- **four invented measurements becoming real, nothing
renamed away.** Both lowered; the test asserts both now and the mutation raising one back bites.
**AND A `must_have` FAILURE BLAMED THE ONE LAYER THAT HAD NOT TOUCHED IT.**
`test_every_revised_plan_validates_and_keeps_the_briefs_must_have_rooms` said *"the loop dropped
a must_have room (library)"*. Measured with `revise=False`, so no round runs: **both of that
brief's must_have rooms are absent AS COMPOSED**, and the composer SAYS so twice per candidate --
*"the brief requires a library and this diagram has no place for one. Not added -- the position
matters more than the presence."* The corpus was honest and the assertion demanded the invention
this file forbids. **What moved is which partis come back**: WP-13.2 returned
`centre-passage-double-pile` and `five-part-palladian`, both holding both rooms; this tree returns
`side-hall-townhouse` and `courtyard-and-portal`, holding neither. `compose._sort_key` gives a
diagram no credit for housing the programme, so three correct decisions compose into a set that
answers the brief with two unusable houses:
`oq/the-composer-returns-a-set-that-satisfies-neither-must-have-room`. The test is re-cut onto its
class's own subject and mutation-checked -- stripping the composer's stated refusal turns it red.
**AND THE SILENT-DROP VERSION OF THAT FINDING WAS A FALSE POSITIVE I NEARLY PUBLISHED**: the first
sweep matched the type id `breakfast-room` and found a refusal for the library and none for the
breakfast room. The log writes *"a breakfast room"*, with a space. Both are stated. Re-deriving
with the room's WORDS is the only reason that is not in a report, and the re-cut assertion matches
on the words for that reason.
**AND THE MERGE `314a2ec` CLAIMED A RE-DERIVATION IT DID NOT DO.** Both parents had moved
`CORPUS_SHEET_SHA`; its comment says the pair is *"a THIRD VALUE BELONGING TO NEITHER PARENT"* and
then writes the upstream parent's two numbers verbatim, so the conflict was resolved by taking a
side. **The merge did the accounting and did not write the result**: its own *"fifteen of sixteen
identical and the sixteenth is `tidewater-georgian-careful`"* is exactly what re-measuring finds,
raw and stripped. Re-pinned `58e2f369f11dcac2` -> **`7ae444c7e5387110`** and `4ce58cb8b6599b89` ->
**`8defa83027786782`**, the harness first PROVED to reproduce `ac9704e`'s pair to the character
and proved NOT to reproduce `1392439`'s, which is right because that merge records WP-13.5 as
having left the test red rather than re-measuring. **An instrument matching both parents would
have been the one to distrust.**
**AND A 3.27 s GREEN ON A TEST THAT SOLVES SIXTEEN PLANS WAS CHECKED AND WAS REAL** -- 2.61 s of
it is that test, because the heuristic is the fast engine and is why it is the one pinned. The
suspicion was right to act on and wrong in substance; a fast tick is what a guard that skipped its
work looks like, and the only way to tell is `--durations`.
**AND THE LAST OF THE TEN READ LIST POSITION WHERE IT MEANT RANK.**
`test_the_sets_budget_is_shared_and_not_taken_whole_by_the_leader` failed on
`res["candidates"][0]["revision"] is not None`. **I published *"the red is the clock, not the
code"* and that was wrong** -- it fails 3 of 3 on a quiet box (72.73, 78.02, 76.01 s), and my
probe passed only because it ran the second of the test's two composes. **The set's budget is
spent in RANK order and the returned list is in the composer's order AFTER revision**, so the
candidate that gets the budget is the one that re-ranks and list position follows the revision
rather than the funding: two trials agreeing exactly, `list[0]` is `courtyard-and-portal` at
`rank_before` 2, skipped for budget, and `list[1]` is `side-hall-townhouse` at `rank_before` 1,
run to `round-cap`. A leak probe ruled out carry-over first -- the 90 s three-candidate set hands
out [30.0, 44.6, 87.8], its documented equal share of what is left. **`build/compose.py` is
unchanged.**
**AND THE HALF THAT MATTERED WAS SHIELDED BY THE HALF ABOVE IT, WHICH IS WP-12.4 MET IN A TEST
FILE.** Both assertions lived in one body with the 90 s sweep first, so the first two mutations --
reverse the spend order, hand the leader the whole remaining budget -- BOTH died on
`seen[0] <= 30` at `seen[0] == 90.0` and never reached the re-cut. Two tests now; split, the
reverse-order mutation reaches the new body and bites the `by_rank[1]` line.
**AND THE RETIRED ASSERTION IS RED IN BOTH STATES, WHICH IS NOT THE FAILURE MODE PREDICTED.** I
expected it to pass over the mutation; measured, it reads False on the pristine tree (`list[0]`
is the rank-2 candidate, skipped) and False under the mutation (`list[0]` is the rank-1
candidate, skipped). **A guard that cannot be GREEN carries exactly as much information as one
that cannot be RED** -- it convicts the code whatever the code does -- which is why this is a
re-cut and not a re-pin.
**STILL RED AND NAMED, NOT FIXED**: three `test_composer.py` rows and one `test_score.py` row
measuring the Georgian set's movement, `test_site.py`'s premise assertion firing exactly as built
because its parti is no longer returned, `test_solver.py` and `check_partis.py`. None may be made
green by weakening what it asserts.
**AND CALLING THOSE FOUR "WP-13.3's HONEST MEASUREMENT REACHING A SURFACE" WAS WRONG, WHICH ONLY
MEASURING THEM SHOWED (17 Sep 2026).** Re-derived over six trees on
`briefs/family-georgian.json` at `revise=False`: `centre-passage-double-pile` is fit **7.0** and
**fatal 0** at `840c7f1` and `49e2389`, leading the returned set; **fatal 2** at `ad7f631`
(WP-13.3), second; and **fatal 4** at `1392439` -- WP-13.5, the container, the edit Lucas ruled --
**out of the returned four entirely**. So WP-13.3 cost it first place and THE CONTAINER cost it the
set, which no line here said. **The composer still computes the right answer and no longer returns
it**: 69.7 against the returned leader's 56.5, all three fit-7.0 diagrams absent, and the returned
four are exactly the four lowest fatal counts (1, 2, 2, 2). `_sort_key` is doing what its own
comment says -- *a plan carrying a fatal never displaces a clean one, however native its diagram* --
and that comment was written when a fatal was rare. **The product for a Tidewater Georgian brief is
a TOWN HOUSE, which `tests/test_composer.py`'s own docstring names as the answer WP-4.5 raised
`NATIVITY_W` 6 -> 20 to stop.**
**AND TWO OF THE FOUR FATALS ARE INSTRUMENTS THIS CORPUS HAS ALREADY CONVICTED**, named rather than
counted: *The Bay That Broke the Symmetry* 2 -> 4 is
`oq/the-facade-layer-counts-a-dependencys-windows-as-bays-of-the-front` -- **raised BY WP-13.5**, as
a reporting defect on the shipped plan, by the package whose edit moved this count -- and *The Truss
Default* at **0.4066 against 0.45** is the figure this file already carries under
`oq/the-depth-a-roof-needs-is-known-and-cannot-be-enforced`. **The OQ 52 family deciding which house
a person is offered**: the sort is right and its input is wrong, which is a different question from
the one already open about `must_have`, and both are in that entry's amendment.
**AND WP-13.5's CONTROLS COULD NOT SEE IT, WHICH IS THE REUSABLE HALF.** It controlled on the
sixteen shipped plans (15 of 16 byte-identical) and on `check_partis.py` (byte-identical output);
neither reads a composed candidate's fatal count, and the three `test_composer.py` rows that would
have said so were ALREADY RED from WP-13.3 -- so their redness absorbed a second, different
regression in silence. This file's *a red build nobody can act on is worse than no build*, one
layer in: **a test already red for cause A cannot report cause B**, and a package that attributes
its reds to the previous package BY NAME is exactly the reader who will not notice.
**AND `test_site.py`'s PREMISE ASSERTION WAS RE-CUT ON ITS OWN INSTRUCTION, WHICH THEN FOUND A
SECOND SPELLING OF THE LOT CAP (17 Sep 2026).** Its message says *"re-pick the parti or the lot
rather than leaving it green"*; neither was needed -- the subject is the LOT CAP and the guard was
failing on the RANKING, so it takes `candidates=8` exactly as **both** of its neighbours in the same
class already do, and five-part-palladian comes back capped to 3 bays and 27 ft with the assertion
unchanged. **Mutation-checking it is what found the finding**: removing `geometry.derive_footprint`'s
`maxbay = min(maxbay, max(1, lot_maxbay))` left it GREEN, and so did `lot_maxbay = 999`, which
defeats all three of that function's enforcement sites at once -- **a partial mutation is not
evidence, and neither is a whole one on the wrong reader**. `compose.footprint()` has its OWN lot
cap and that is the one the test guards; mutating `mx = min(mx, lot_mx)` bites at once.
**THE TWO READERS DISAGREE ON THE COMPOSER'S OWN DEFAULT GEORGIAN PARTI, IN BOTH DIRECTIONS.**
Measured, `centre-passage-double-pile`, card against the placement it is solved into: at `c39f3f8`
**6 bays / 54 ft against 7 / 63** on both an 80 and a 100 ft lot, and at `1392439` **6 / 54 against
5 / 45** with `flanking_ft` 41.0 and `lot_capped` true. **The card says 54 ft in every row and the
house is 63, then 45** -- the container did not create the disagreement, it reversed its sign.
`five-part-palladian` agrees only because the composer writes it no `block` tag, so its flank is 0
and the two sums are identical by construction. And it is not merely a card: `compose.py:1729-1730`
hands that footprint to `score_candidate`, so **the composer RANKS on a width the placer will not
use**. `oq/the-composers-footprint-is-not-the-placed-one`.

**WP-13.9 IS THE FIRST PASS THAT WAS THE PRODUCT, AND THE PANEL THAT SAID SO WAS A LEFTOVER
(`docs/reports/wp-13.9-the-first-pass-was-the-product.md`).** Lucas read the bench's Tidewater
sheet -- sixty drawn findings, most of them the `unreachable` fatal, beside
`REVISED · 0 ROUNDS · 0 MOVES APPLIED · CONVERGED` -- and ruled that **an explicit solve runs one
or two corrective rounds before the plan is surfaced**. Four defects, and NOT ONE was the loop
failing at what it had been asked to do. **Solve never ran the loop**: `re-solve`, an example chip
and an undo each ran one `POST /api/plan/evaluate` and nothing else, and the panel on that screen
was the `revision_report` of an EARLIER chip-driven job riding on a record that had since been
re-solved -- so the key it published and the findings beside it were measured on two different
placements, which the panel's own sentence admits and no reader can act on.
**AND ON THE SEARCH THE DOOR MOVE WAS NEVER OFFERED, WHICH FOUR FILES DENIED IN PROSE FOR ELEVEN
DAYS.** `classify` tests `_is_placement` BEFORE `_intended_move`, and that function returned
`engine != "cp-sat"` for `unreachable`, so on the one engine that produces these fatals in bulk
every stranded room was classed `placement` and `add-the-grammar-door` -- granted for exactly
this finding on 1 Sep -- reached none of them. Measured: **10 of 10 carry `adjacent_placed`, all
10 classed `placement`; relabelled `cp-sat`, 9 `actionable` and 1 `architect`** (`primary`, which
already doors all three of its neighbours). WP-11.8's sentence *"`critique._intended_move` answers
every one with `add-the-grammar-door` and the revision loop runs by default"* is true of the
EVIDENCE and was false of the CLASS, in `CLAUDE.md`, `PLAN-OF-ACTION.md`, `docs/geometry.md` and
its own report. **Nothing pinned the class** -- `tests/test_critique.py` asserted
`adjacent_placed` is a LIST -- which is how a claim about behaviour lived through an adversarial
audit: **a field whose presence is tested and whose CONSEQUENCE is not is exactly where one
hides.** Ruled: a stranded room with a placed neighbour is answerable on EITHER engine, the lever
recorded beside the move so the engine's reading is not lost; the old reading survives exactly
where it was right, because no move can add a door to a wall that is not there. The other four
engine-name kinds are UNTOUCHED and must not be extended by analogy.
**THE LOOP HAD NO READING OF `geometry_report.refused` ANYWHERE.** `_improves` guarded
`could_not_evaluate` and the key, so a round could move a room, re-place, watch the key fall,
accept, and hand back a record WP-13.4 forbids any surface to draw -- with a lower key on it. A
refusal is the drawing's `fatal` and is guarded the way a fatal is. **The DIRECTION is the
ruling**: a placement already refused may still be improved (both shipped plans are refused
before the loop starts), because refusing to work on a refused house leaves the reader with the
first pass, which is the complaint; what is refused is MAKING one.
**MEASURED OVER THE SIXTEEN SHIPPED PLANS AGAINST A `git archive` CONTROL, `engine="heuristic"`,
two rounds: fatal 158 -> 109 where the control reaches 138, `unreachable` 93 -> 48 where the
control reaches 77, 45 doors added where the control adds NONE, and no plan opens a fatal on
either tree.** On the Tidewater plan alone, `[13, 65, 102, 23] -> [6, 67, 108, 22]` and
`unreachable` 10 -> 4 in 2.9 s. **The cost is published rather than netted off: serious is 35
worse and minor 61 worse than the control's outcome**, because `_choose` sorts by severity first
under a six-move cap so fatal moves crowd out the serious ones the control spent its rounds on,
and every door re-places. The key is lexicographic and prefers this trade; a reader comparing
serious counts alone would read it backwards.
**IT IS INLINE RATHER THAN THE JOB ROUTE, AND THAT IS WP-6.4's RULE.** The job strips its record
and the bench re-solves it, which is what put sixty findings of one placement beside a key
measured on another; inline, the loop's final PLACED record is what `check_plan` judges and what
`placement_summary` is projected from. The wall drag sends no rounds -- a gesture cannot wait for
a loop any more than it can wait for a proof -- and the route's default is 0, so every other
caller is unchanged. The chips still strip and re-solve:
`oq/the-chip-driven-revision-is-judged-on-a-placement-the-sheet-does-not-draw`.
**AND THE BUDGET WAS WRONG ONCE, WHICH IS THE NUMBER WORTH KNOWING.** `BUDGET_REVISE_INLINE_S`
was 50.0 on the reasoning that fifty seconds is two interactive proofs plus their checks --
**and `revise()` tests its budget at the TOP of each round**, so round one ended at about 35 s,
35 is less than 50, round two started, and the loop ran **69.6 s** on a route a person waits on.
A ceiling that is not a ceiling is worse than none, because it reads as one. **30.0 is DERIVED**:
a CP round costs about 35 s, so a second starts only where the first was cheaper -- two rounds on
the search at 2.9 s, one on the proof at 36.4 s saying `stop_reason: budget`.
**THE `unreachable` SENTENCE WAS FALSE ON FIVE OF TEN ROOMS.** It read *"the placement realised
none of them"* for every stranded room; `primary` declares three doors, its `unplaced_pairs` is
empty, and all three were placed. Four rooms realised none, three realised ALL, two realised
some. **The number to say it with was already in hand** -- `unplaced_pairs` is computed by the
same loop and was attached to the finding as evidence while the prose contradicted it.
**TWENTY-FOUR MUTATIONS, TWENTY-THREE RED ON THE FIRST RUN AND ONE BLIND, AND THE BLIND ONE IS
THE REUSABLE FINDING**: a route-bounds test posted `revise_rounds: 999` and asserted the report
came back inside `core.REVISE_MAX_ROUNDS` -- which passes with the route's bound DELETED, because
`core.revise_plan` bounds `rounds` itself. It was asserting the inner bound through the outer one
and could not fail; re-cut onto the reader as a pure function, where what the route decides and
nothing else does -- 0 is expressible, an unreadable value means none -- can go red.
**And one of this package's own new assertions was vacuous when written**: `all(...) for i in []`
is True, so half of `test_no_round_opened_a_fatal` could not fail at any state of the code;
removed rather than repaired.
**THE BUILD ON THE SETTLED TREE IS `2 of 53 checks failed` AND NOT ONE RED IS THIS PACKAGE'S
BUT THE DIGEST IT WAS OBLIGED TO MOVE.** `pytest tests/` is 25 failed / 2,595 passed / 47
skipped in 55:20, of which **17 are the WP-13.1 gate, red by design**; the other eight were each
re-run against a `git archive` checkout of this branch's parent and **six come back IDENTICAL**
(three `test_composer.py` rows, `test_parti_composability`, `test_refusal`'s DXF skip clause,
`test_score`, `test_solver`'s deliberately-red half bound). The eighth is
`test_element_awareness.py`'s finding digest, which hashes every finding's STATEMENT and
therefore had to move; its own assertion demands a row-by-row attribution before a re-pin, on a
harness proved to reproduce both old digests first. **Tidewater 1 row out and 1 in, the spec
Colonial 5 and 5 -- the same rooms, the same kinds, the sentence alone, row counts UNMOVED at
203 and 239** -- and **five of five of that plan's stranded rooms had been told none of their
doors were placed when some or all were**, which is a wider instance of the defect than the plan
it was found on. `24b6a6a640f637b8 -> cf857d78072bf00c`, `afa4d7a9c173615d -> 37018ccbc24734ff`.
**And the collection count reconciles exactly**: 2,667 against the 2,647 last recorded, +20 being
this package's own new tests to the test.
**AND THE FIRST FULL RUN STRADDLED THIS PACKAGE'S OWN DOC EDITS AND WAS KILLED RATHER THAN
QUOTED** -- it started before them, so its three prose-reading checkers judged a tree that no
longer existed, which is the trap this file records against WP-13.8 met by the session
re-reading it. The figures above are one run of the final state.
**AND THE PACKAGE WEAKENED AN EXISTING WALK CHECK BEFORE IT STRENGTHENED IT.** The revision panel
is on the page BEFORE the `revise (search)` chip is clicked now, so that block's wait for
`/stopped:|converged/` would have matched the SOLVE's panel on the first tick and asserted
nothing about the chip at all. The discriminator is the sentence each path makes -- the chip's
record is stripped and re-solved, so only its panel says *"fresh solve"* -- and that is required
before the loop exits. The click-to-sheet wait went 90 s -> 150 s, measured: the path is a 25.9 s
solve plus a 36.4 s round before the sheet is drawn.
**AND THE ADVERSARIAL AUDIT OF IT FOUND MORE THAN THE PACKAGE DID, INCLUDING NINE OF ITS OWN
GUARDS THAT COULD NOT FAIL (19 Sep 2026; report §X).** Forty-eight mutations in an isolated
`git archive` checkout: 37 red, 2 equivalent mutants, **9 genuinely blind**, against this
package's published "24 mutations, 23 red, 1 blind" -- which is not reproducible as a
completeness claim. **The blind set includes the package's own headline defect and its own
budget ruling.** Restoring `_is_placement`'s pre-package `return engine != "cp-sat"` left ALL
TEN tests in `test_inline_revision.py` green while `add-the-grammar-door` went from six
applications to ZERO through the real route -- the fatal assertion surviving on a margin of one
incidental `light-the-far-end`. **A route test that asserts a loop RAN is not a test that it
does the thing the route exists for.** Dropping the inline budget default left 54 tests green
and `core.revise_plan`'s own 120 s then applies, quadrupling the ceiling on the one route a
person waits on: `BUDGET_REVISE_INLINE_S` appeared in NO assertion anywhere in the tree.
Reverting `remaining`'s lever publication left 93 tests green, because the package's lever test
reads `classify`'s in-memory assessment and the PANEL reads `report["remaining"]`. And the three
fields the panel renders about the drawing -- `rolled_back_by_refusal`, `refused_the_drawing`,
`refused_after` -- were **write-only**: every set-site could be deleted with the Python suite
green, because all three were asserted only on the JS adapter fed hand-built dicts carrying
those names. **Producer and consumer pinned to each other's FIELD NAMES and to nothing else**,
which is this package's own finding one layer down.
**AND ONE OF ITS NEW TESTS WAS VACUOUS, IN THE CLASS WHOSE NEIGHBOUR RECORDS REMOVING THAT EXACT
SHAPE.** `test_the_loop_did_not_make_the_drawing_refused` read `not (pr["after"] and not
pr["before"])` on a fixture where `pr["before"]` is truthy, so the conjunction is False for every
value of `after` and the assertion is `not False` BY SHAPE; it stayed green under seven
mutations including the deletion of the `_newly_refused` clause it names. Forty lines above it
sits the paragraph explaining why the `all(... for i in [])` half of its sibling was removed.
**Writing that paragraph did not stop the same mistake being made below it.**
**AND THE `realised_doors` ARITHMETIC THIS PACKAGE SHIPPED WAS WRONG, IN THE FLATTERING
DIRECTION FOR ITSELF.** `declared - len(unplaced_pairs_for_this_room)` subtracts a deduplicated
PAIR count from a RECORD count, and a pair is minted by whichever room declared the door:
`spec-builder-colonial`'s Family Room declares two, the kitchen one WAS placed, the stair's own
unplaced `family` door put `('family','stair')` in the set, and the room was handed **the very
sentence the package exists to remove**. The `max(0, ...)` clamp was the tell. **Its test
restated the production expression verbatim** and a sibling selected rows BY the miscomputed
value, so one certified the falsehood and the other could not fail. Finding digest
`37018ccbc24734ff -> 554b84e823b1c057`, one row, diffed against a control reproducing the old
value to the character.
**THE RESPONSE CARRIED THE REPORT TWICE AND THE BENCH RE-UPLOADED IT ON EVERY DRAG FRAME.**
Measured on the shipped Tidewater record: **606,771 bytes of which the report is 147,583, sent
as `out["revision"]` AND inside `revised_plan.revision_report`** -- 24.3%, to a bench that reads
only the second; and the revised record is **162,651 bytes of which 147,583 are the report,
91%**, re-POSTed whole on every debounced wall drag to a route that does not read it.
`api.exportCad` deliberately still sends it, because `export_dxf` turns it into the plate's
`revision_summary` XDATA.
**AND TWO PRE-EXISTING DEFECTS THE AUDIT REACHED, ONE FIXED AND ONE RAISED.** `plan_check`'s
`cut-off` layer was SILENT on every plan with no placed exterior door -- its dedup guard tests
`rid not in seen` and `seen` is seeded from `outside`, so with no outside it skipped every room,
on exactly the houses where a room joined to nothing most needs saying. **Rows 2 -> 26 over the
sixteen plans**, the 24 new ones on five (`bad-01` 7, `bad-05` 10, `good-03` 3, `good-05` 3,
`bad-04` 1). And `compose._sort_key` re-sorts the returned set AFTER the loop writes `refused`
onto every candidate four lines above, and does not read it: measured on `family-georgian` at one
round on the search, **the candidate ranked FIRST is refused for `bearing, stacks` and the
second-ranked one is drawable**. Not fixed -- three readings, one ruling:
`oq/the-composer-ranks-first-a-house-that-may-not-be-drawn`.
**AND THE PROCESS FINDING IS MINE: THREE "BLOCKING" FINDINGS WERE CONTAMINATION.** An auditor
reported an uncommitted `loop_engine = "auto"` under a comment reading *"THE ENGINE THAT PLACED,
NEVER `auto`"*, proved red through the route -- and it was a MUTATION another auditor had written
into the shared checkout and not yet restored. I had dispatched a mutating auditor alongside four
reading ones, in one tree. The mutating auditor caught it itself, reconstructing the timeline to
the second and proving by content scan that none of the dirt was its own; what failed was the
dispatch. **This file already records that an interrupted mutation run makes every figure taken
afterwards meaningless. It makes every figure taken CONCURRENTLY meaningless too, and the reader
has no way to tell.**
**AND THE BROWSER WALK RAN TO THE END FOR THE FIRST TIME SINCE WP-13.4.** Its
`waitForSelector('svg[role="img"]')` sits at top level with no `try`, both example records are
refused, and a TimeoutError there terminates the process -- so the walk was reporting **eight
checks of about a hundred and ninety**, and the refusal contract's own assertions at the foot of
that file (the ones `refusal.test.mjs` calls the walk's) were among the ones never reached.
Three things had to be true: the refusal is asserted where the reader meets it; **`page.goto` to
the hash the page is already on is a SAME-DOCUMENT navigation**, so `planDoc` never re-boots and
the walk sat on the refused record dying on a plate the contract forbids (`reload()` is the
honest spelling); and **a negative assertion over a locator that missed passes vacuously** --
`!/fresh solve/.test('')` is true, so one of the five new checks was a silent fake pass. Then the
checks below convicted the surface of not being a house it was never looking at: literal floors
of thirteen rooms and ten door marks, a title asserted to contain *"tidewater"*, and **an API
probe that fetched `tidewater-georgian-careful` by name while the bench showed another record**
-- WP-6.4's one-building rule broken inside the instrument that checks it. Every expectation is
derived from the record on screen now. **Measured while fixing it: only THREE of the sixteen
plans are drawable on `auto`** (`bad-02`, `bad-06`, `good-03`), all one level, **and not one of
them places a stack or a stoop** -- so those two checks report COULD NOT EVALUATE by name rather
than failing, and will until a drawable record has one.
**AND MAKING THAT CHECK READ THE PAGE SURFACED A DISCLOSURE THE ROUNDS COST.** An explicit solve
runs the loop, and the loop re-places on the engine that placed **asked for BY NAME** -- so the
record the sheet is drawn from carries no fallback reason and the caption's *"The proof was
attempted and did not answer"* is gone, while a bare `auto` evaluate of the same document still
falls back and still says so. Nothing on the sheet is false; what a reader loses is the answer to
a different question -- *was a proof attempted for this house* -- which the first pass used to
give. **Not fixed**: carrying the FIRST solve's `reason` forward changes what
`geometry._disclose` means by the field, from a fact about the placement in hand to a fact about
the act that produced the house, and that is a ruling. The walk reports it COULD NOT EVALUATE
with both readings in the message.
**THE WALK'S FINAL TALLY IS 215 GREEN, NONE FAILED AND FOUR COULD NOT EVALUATE -- EXIT 3,
THE WALK'S OWN "an unjudged walk is not a green one" -- AGAINST EIGHT CHECKS REPORTED BEFORE
THE FIX.** Everything below the sheet wait -- the stair, the fixtures, the
furniture, the door types, the relaxation marks, the wall handle and its drag, the
working-sketch banner, the Round's cameras and overlays, the Drawing Set, and the refusal
contract's own assertions at the foot of that file -- had not run since WP-13.4. The one
unjudged is a coupling the new subject exposed on a surface this package did not touch:
`DrawingSet.jsx` gates the line naming WHICH FACE is drawn on `result.date_of_representation`,
and `good-03` returns null for it (asked of the API, not inferred), so a reader of its east
elevation is told neither the face nor where the front is. The face and the front are facts
about the DRAWING and the date is not; splitting that paragraph is somebody else's package.
**AND THE DISCRIMINATOR FOR THAT THIRD STATE TOOK THREE GOES, EACH MISS MATCHING SOMETHING ELSE
ON THE SAME PAGE.** *"the entrance front"* is also the text of the face CHIP that names the
front, so the first guard matched a radio label; *"glass module"* is also drawn INTO THE PLATE
in the sheet's own margin schedule -- the walk printed `tidewater-georgian · 3 BAYS ·
side-gable 8.0:12 · GLASS MODULE 9.0 IN (undated)`, the SVG and not the caption, whose
`(undated)` is the very null the branch exists for. **A three-state check whose third state
never fires is a two-state check with a longer comment**, and the only thing that found either
miss was making the check PRINT what it had matched. The walk's FOOTER also stopped asserting a
cause it cannot know (*"because this server does not yet answer WP-13.4's refusal contract"*,
now one of several); each line says its own reason.
**AND THE BUILD ON THE AUDITED TREE IS `2 of 53 checks failed`, WITH NOT ONE RED THIS PASS'S.**
`pytest tests/` is 23 failed / 2,605 passed / 47 skipped in 55:14, of which **16 are the
WP-13.1 gate**; the other seven are the set this entry already names as pre-existing (three
`test_composer.py` rows, `test_parti_composability`, `test_refusal`'s DXF skip clause,
`test_score`, `test_solver`'s half bound). The server suite is **263 passed / 15 skipped** and
the app suite **221 of 221**, both green. The two failing CHECKS are `check_partis.py` and the
suite, which are ONE finding through two readers. **The collection count reconciles by NAME
rather than by arithmetic**: 2,667 -> **2,675**, ten ids added and two renamed away, diffed id
by id against a `git archive` checkout of the parent.
**EIGHTEEN MUTATIONS OVER EVERY GUARD ADDED OR RE-CUT, ALL RED, AND THE TWO THAT WERE BLIND ON
THEIR FIRST RUN ARE THE REUSABLE HALF.** The BATCH's own `rolled_back_by_refusal` site is
shadowed by the retry's `setdefault` whenever the batch holds ONE move -- one state, two causes,
and only the second guarded; the fixture offers two issues now and drives a batch refused for
the DRAWING whose moves, retried alone, are refused on the KEY. And `_record`'s
`refused_the_drawing` annotation was **DEAD**: that function is called only with
`accepted=True`, at both call sites, so a third spelling of a verdict two live sites already
write could never fire. Deleted, because an annotation that cannot apply reads as coverage.

**WP-13.8 IS THE ENTRANCE FRONT'S POPULATION MADE THE MAIN BLOCK'S, AND ITS HEADLINE IS THE ONE IT
COULD NOT CLAIM (`docs/reports/wp-13.8-the-front-was-not-the-main-blocks.md`).**
`axis.front_openings` swept every room on the level with no element filter, so from WP-13.5's
container the Tidewater wing's four south openings were part of the main block's front -- at x
**-27.9, -18.4, -14.4 and -10.4 on a block that starts at 0** -- and two layers convicted them:
`axis.mirror` reflected each about `footprint_centre` (22.5), found the twin would have to stand
at 55 to 73 ft on a 45 ft block, and fed `unmatched` to
`count_of_openings_without_a_mirror_twin_about_the_facade_centreline`, which
`faults/one-bay-symmetry-break.json` tests `at-most 0` at severity FATAL; and `facade.compare`
emitted four `front-opening-in-no-bay` minors. **`footprint_centre` IS NOT TOUCHED** -- its own
docstring says it reads the main block *"ON PURPOSE and is not in that list"*, so the centre line
was always right and only the POPULATION measured against it was wrong. Reading that docstring is
what kept the package to one function. Three buckets now: `openings` (the main block's, what every
caller judges), `off_the_main_block` (each with the element it stands in, REPORTED not judged) and
`element_unresolved` (never defaulted into the main block, WP-11.9's rule).
**AND THE FATAL DOES NOT CLEAR, WHICH WAS PREDICTED BY SIMULATION BEFORE A LINE CHANGED AND
REPRODUCED EXACTLY.** Mirror `unmatched`: shipped Tidewater **7 -> 3**, composed
`centre-passage-double-pile` **3 -> 2**, composed `side-hall-townhouse` 4 -> 4 (one element). All
three still fire, because the main block's own front really is asymmetric on the search placement
(10.95, 16.95, 27.21, 35.98, 40.49 about 22.5, and only 16.95 <-> 27.21 pairs). **The approved plan
said this would remove half of what pushed the native diagram out of the composer's set; that was
WRONG and the diagram does NOT return -- its fatal count is unchanged at 4.** Removing a false
conviction is not clearing a true one, and the report says so in its own headline.
**15 OF 16 SHIPPED PLANS BYTE-IDENTICAL**, hashed on a `git archive HEAD` control through the same
harness; the mover is the only tagged plan, 209 -> 205 findings, **minor 107 -> 103**, fatal /
serious / info unmoved. **The richer half was invisible in the counts**: two findings' FIGURES are
corrected -- the fatal's measurement 7 -> 3, and `drawn-facade-symmetry-unjudged` **3 -> 1**
undrawn units, because two of the three the reader was being shown were the wing's.
`front-bay-with-no-opening` is UNMOVED at 2 and 3, which answers the question's own third
question: the wing's openings were never within half a bay of a centre, so they filled nothing.
**`build/diagnose_sheet.py` CARRIED A SECOND SPELLING** -- same field, same default, same
`positions_ft` rule, same blindness -- and takes the one answer now while keeping its own
per-storey rows and alignment, which `axis` does not compute. It REPORTS what it set aside; a
diagnostic whose count falls in silence is the fake-unjudged shape in the surface a reader opens
to find out what the sheet shows. And `door_bay` has two messages where it had one, because a
house with no front door and a house whose door is in a wing are different situations.
**AND THE OPEN QUESTION SAID IN AS MANY WORDS NOT TO DO THIS BEFORE A RULING.** Lucas was asked
and chose *reported, not judged* over a rhythm per element, so the ruling exists -- **but he was
asked without `groupings/dependency-and-hyphen.json`'s own sentence in front of him**: *"The
dependency repeats the main block's window proportion and cornice at reduced scale. It is
subordinate, not different."* That is this package's own defect, and the counter-evidence is
written into the question's amendment rather than left where nobody re-reads it, with the reading
acted on stated so it can be attacked: that sentence is about a window's PROPORTION and the
CORNICE and says nothing about bay rhythm or mirroring, and nothing here touches either.
Reversing is cheap -- one function, two additive keys -- and `off_the_main_block` is exactly the
population the other reading needs. **Six mutations, all red from a green baseline, none blind**;
the guard worth knowing is `test_a_record_with_no_footprint_is_not_filtered_rather_than_filtered_to_nothing`,
because refusing to filter is not the same as filtering to nothing and the difference is a whole
front -- without it, `elements()` returning `[]` empties the front of every record stating no
width, which is the package's own defect introduced by its own fix.
**AND THE BUILD ON THAT TREE IS `2 of 53 checks failed`, WITH EVERY RED ATTRIBUTED AGAINST A
CONTROL RATHER THAN BY NAME.** `pytest tests/` is 23 failed / 2,529 passed / 30 skipped in
1:01:15. **Seventeen are the WP-13.1 gate and are red by design**; the other six are three
`test_composer.py` rows, one `test_score.py` row, `test_solver.py`'s half bound and
`test_parti_composability.py` -- and **all SIX reproduce on a `git archive` checkout of
`39f53b7`, the commit before this package**, run through the same six test ids: 6 failed in
207 s. Not one red is WP-13.8's.
**AND THE TWO FAILING CHECKS ARE ONE DEFECT SEEN THROUGH TWO READERS.**
`test_parti_composability.py` asserts *"composable against their own first native style: 21 of
21"* and reads 20, which is `check_partis.py`'s own conviction of the composed
`side-hall-townhouse` by `even-bay-front` -- the same sentence, verbatim, on both trees.
Counting them as two would double-count one finding.
**THE COLLECTION COUNT RECONCILES EXACTLY**: 2,582 against the last recorded 2,571, which is
+1 for the test split in `8fce40b` and +10 for `tests/test_front_population.py`, so nothing was
silently lost or skipped.
**AND THE THREE PROSE-READING CHECKERS WERE RE-DERIVED RATHER THAN READ OFF THAT LOG**, because
their OK in it straddles a `CLAUDE.md` edit made at 13:09:58 against a harness that started at
13:07:19 -- **this file's own rule, broken by the session that keeps restating it**. The bound
is measurable and is why the run was still usable: `pytest` began at 13:11:50, after the last
edit, so the suite is of the final tree and only the checkers were ambiguous. Re-derived:
`check_ids` exit 0, `check_citations` 2,965 citations over 668 files with 0 dangling,
`check_counts` 119 claims over 13 files with 0 stale.
**AND I CALLED THEM "THE FIVE NON-GATE FAILURES" TWICE AND THERE ARE SIX** -- 3 + 1 + 1 + 1
across four files, with 17 + 6 = 23. The table beside the sentence was right and the sentence
was not, which is why the enumeration is the thing to publish and a count of it is not.


**WP-13.6 IS THE FURNITURE ARRANGED TO ITS OWN GRAMMAR, AND ITS SHARPEST FINDING IS THAT THE
PACKAGE'S OWN FIRST COMMIT HAD ALREADY SHIPPED TWO RED ASSERTIONS
(`docs/reports/wp-13.6-furniture-to-its-own-grammar.md`).** Catalogue items state their POSITION
in their own name or note -- *at the foot*, *between the windows*, *flanking the chimney
breast*, *opposite the bed*, *facing down the hall*, *sofas, pair, facing* -- and the packer
read none of them, seating each against the first wall with a run. **TEN items are reached by
the nine positioned rules and EIGHT of them are drawable**, re-derived by running `rule_for`
over all 278 rather than taken from the opening survey's larger count of every note that
mentions a place. Nine POSITIONED rules
now do, each stated by another thing already on the floor and each REFUSING BY NAME where its
relation has nothing to stand on, plus three modifiers (`fg-count`, `fg-clear-in-front`,
`fg-bed-aisle`). Measured on the deterministic engine over the sixteen plans: **rules reaching
the corpus 5 -> 12, furniture entries 665 -> 800 (placed 563 -> 648, refused by name 102 ->
152)**, and **every placed record byte-identical but for `furniture_layout` and its two
counters** -- room rectangles, footprint, openings, fixtures, stair, hearths, threshold and
`geometry_report` unmoved, so the placement was not touched. Plan schema **0.12.0** (`piece`,
`of`, `by`, `back`); room schema `footprint_of` (piece | group) and `count`, authored by reading
each name -- 17 piece, 9 group, 10 items carrying a count.
**THE PACKAGE'S OWN GATE SOLVES ALL SIXTEEN PLANS AND VALIDATES THE PLACED RECORD, 16 OF 16**,
because `31a7373` wrote `corner: true` and admitted nothing and left thirteen of sixteen placed
plans invalid; every checker reads the AUTHORED record and three tests in this repository
validate a placed one.
**AND THE SAME COMMIT HAD MOVED ALL SIXTEEN SHEETS AND NOT RE-PINNED**, so
`test_no_shipped_sheet_moves` was red for SIX commits, none of which touched a renderer.
BISECTED rather than assumed: `1c2ac80` reproduces the pin to the character, `31a7373` moves it,
`bc48e5d` through `57e7b72` do not. Re-pinned here with the movement accounted -- stripped of
`furniture_layout` and re-rendered, **3 of 16 sheets are byte-identical and the other 13 differ
in the furniture disclosure line ALONE**, one of them wrapping it onto a second schedule row.
**`executed_but_unreached_in_the_corpus` NAMED A RULE THE CORPUS REACHES EIGHTEEN TIMES.**
`fg-flanking-the-chimney-breast` is carried by nine living rooms over nine plans, the item is a
pair, and all eighteen pieces are REFUSED because not one of those rooms draws a breast -- so
the rule is reached and its PLACING branch is not, which is a different claim. Eighteen refusals
are eighteen entries on the record; calling a rule that produces them unreached is the
fake-unjudged shape one layer out. The two that really are unreached are `fg-opposite-the-bed`
and `fg-on-the-end-wall`, and **the positions the record states most plainly are on things the
plan never draws** -- a 4 in television and a 3 in mirror, refused by `fg-too-thin-to-draw`
first (`oq/a-stated-position-on-an-item-too-thin-to-draw`). The list is held to the corpus IN
BOTH DIRECTIONS by `tests/test_furniture_grammar.py`.
**`fg-clear-in-front`'s RULE TEXT CLAIMED SOMETHING THE CODE DOES NOT DO**, and the wider
reading was BUILT, MEASURED AND REFUSED: a strip refusing later WALL items too (on a `front_ft`
spec field gated exactly as `aisle_ft`, so the fixtures stay byte-identical by construction)
costs **88 drawn items over 44 rooms** (648 placed -> 560), and extending them to the
freestanding items and the table's chairs alone costs **79 over 39** (-> 569). The figure is a
reading and the SCOPE is not; a chest's 36 in and a sofa's 30 overlap across any room under
about 7 ft and no record forbids that. Published rather than netted off:
`oq/a-clearance-is-sometimes-a-companions-place-and-sometimes-a-prohibition`.
**AND THE FIRST TWO FIGURES PUBLISHED FOR THIS HAD NO SCOPE ON THEM** -- a 41 inherited from the
pass before, and an 87/43 measured with the `front_ft` field alone, which leaks the strips into
`placed` and silently blocks the freestanding items too, so it was neither of the two scopes it
was quoted as. Superseded by the ladder above, and `ce80895`'s own message carries the retired
pair. **A figure without its scope is a figure the next reader applies to the wrong one**, which
is this file's *a figure is a statement about the tree it was measured on* one axis over.
**THE DRAWN-SHORTFALL RATCHET DID NOT MOVE AND THAT IS A MEASUREMENT** -- `_sweep` reads the
CATALOGUE's footprints against the DRAWN rectangle, and this package touched neither, so the
pair stays 68/82. CLAUDE.md records three causes for that one pair; the fourth possible cause,
the packer, is not one it reads.
**THIRTY PYTHON MUTATIONS AND THREE JS ONES, ALL RED FROM A GREEN BASELINE, AND THREE WERE
BLIND ON THEIR FIRST RUN.** A fixture giving the chair item `count: 8` beside a table that seats
8 guarded neither branch (WP-11.15's rule; it is 4 against 8 now); a JS guard that GREPPED
`furnitureKey.js` survived a rewording, so the behavioural guard moved into the JS suite and the
two files are held to one FIXTURE; and `side_first` turned out to be INERT wherever both sides
of a bed are free, because the second piece falls through to the other side anyway.
**`tests/test_elements.py` HOLDS BOTH HALVES SEPARATELY AND ONLY ONE MOVED**:
`CORPUS_PLACEMENT_SHA` is UNMOVED at `68b102ff6a724e47` and `CORPUS_OPENINGS_SHA`, which carries
`furniture_layout`, goes `c8ae9117039cfeb8` -> `01f8e13fe3ce037b`. Diffed field by field over
the sixteen placed records: `doors` 0 rooms, `windows` 0, `fixture_layout` 0, `stair` 0 plans,
`geometry_report` 0 plans, against `furniture_layout` on 111 rooms. `fg-bed-aisle` rides on a
spec field NO fixture carries, so the fixture layouts are byte-identical BY CONSTRUCTION.
**AND EVERY RED IN `check_all` WAS ATTRIBUTED AGAINST A CONTROL RATHER THAN ASSUMED** -- 3 of 53
checks failed, 14 of the 15 non-gate failures are pre-existing on `57e7b72` by name, the
`test_sheet_coherence` rows are the WP-13.1 gate (its `cp` rows differ run to run on ONE tree
and are read as a band), and exactly one was this package's: the furniture half of the pin
above. **Two orphaned `pytest tests/` processes were found alive in one worktree at once while
this was being measured** -- the hazard `check_all`'s own sharding note describes -- and were
killed and the tree verified clean before the figures were taken.
**AND THE PACKER DROPPED `piece`/`of` ON A LINE NO SHIPPED PLAN REACHES** -- every counted
catalogue item resolves to `fg-freestanding` or to a positioned rule, so the lift is
byte-identical on all sixteen and is DRIVEN.

**WP-13.5 IS THE CONTAINER, AND THE ROOM THE RULING'S LIST NAMES IS THE ONE THE CORPUS KEEPS IN
THE BLOCK (16 Sep) — `docs/reports/wp-13.5-the-service-wing-and-the-room-that-stays.md`.** Both
records carry it: kitchen, pantry, breakfast room, powder room and cellar stair take
`block: service`, the back hall takes `hyphen: true`, and the house places as a **45.00 x 37.24 ft
main block, a 7.00 x 18.00 ft hyphen and a 27.00 x 26.68 ft west dependency** against one
63.00 x 38.17 ft rectangle before it. **THE BUTLER'S PANTRY DOES NOT MOVE AND THE CORPUS SETTLED
THAT BEFORE THE RULING WAS GIVEN**: `rooms/butlers-pantry.json` states `must_adjoin dining-room`
hard with NO `via` and `must_adjoin kitchen` hard WITH `via: [back-hall, gallery-corridor]` (OQ 59,
24 Aug, naming a Tidewater plantation house in its own words), so a pantry in the wing must cross a
boundary it has no route across; the redundant DIRECT pantry-to-kitchen door is dropped from both
sides instead, which is what `five-part-palladian` — the ruling's own named precedent — has always
done. **The breakfast room is ADDED to the list** by its own hard `must_adjoin kitchen` with no
`via`. The ruling's sentence has an unnamed sixth main-block room and the corpus says which; the
deviation is stated rather than followed or ignored.
**MEASURED ON BOTH ENGINES, EVERY FIGURE RE-DERIVED ON THIS TREE.** Heuristic (deterministic):
fatal **11 -> 10**, serious **72 -> 64**, minor 107 and info 28 unmoved, stack claims 5 -> 4.
CP at the 40 s batch budget, ONE RUN EACH and not deterministic: objective **1076.4 -> 304.5**,
serious **65 -> 49**, **stacks 0 of 5 kept -> 4 of 4**, `type_facts` stacks and bearing
**DOWNGRADED -> HELD**, over-capacity spans **2 -> 0**.
**AND THE HEADLINE IS NOT A COUNT: THE PROVER CAN DECIDE NOW.** WP-13.3 measured the full type
UNDECIDED at every budget to 90 s, so the ladder released whole ranks on undecided scouts and
carried 21 of 22 wall pins without proving one. With the container every ladder round is decided
and names a core, and **fifteen of sixteen restore attempts come back OPTIMAL or INFEASIBLE** where
nine of eleven were UNKNOWN. At `time_limit_s=60` the plan reaches **OPTIMAL with 7 of 35 wall pins,
all seven individually re-proved**, against FEASIBLE with 21 carried.
**THE COSTS ARE PUBLISHED AND NOT NETTED OFF**: shape pins **0 -> 20** downgraded (the ladder
reaches its seventh rank; the pantry and the principal bath are drawn 2.0 : 1 against a 1.8
ceiling), the hearth fact **HELD -> DOWNGRADED** on the heuristic (the drawing and dining fires
drawn 4.95 ft inboard of the narrower block's W face), and heuristic spans 3 -> 4 with the worst
35.5 -> 45.0 ft — while CP goes the other way, 2 -> 0 and 63.0 -> 37.0.
**AND THE TERRACE STOPS BEING DRAWN ON THE HEURISTIC, REFUSED BY NAME.** It declares E/N/S;
WP-11.10's rule admits a face only where its opposite is undeclared, so N and S cancel and E is
the one candidate -- and with the breakfast room in a west wing, **E is the face that looks back
at the house across the gap**, while the element puts it outside on S and W. `placed` ->
`no-face-both-readings-admit`, in the pass's own closed vocabulary. NOT patched (WP-11.10's own
*"refused by name and neither patched"*), because re-declaring an appendage's exposures is a
massing statement about a house nobody has drawn. **On CP it was already unplaced BEFORE the
edit, same code, same `outside ["S","W"]`** -- so what moved is one engine's placement.
**`hallbath stacks_over powder` IS WITHDRAWN AND NOT RE-POINTED**: the powder room is in a
single-storey dependency, `stacking.judge` reads no massing element and tests strict rectangle
intersection, so the claim would have read BROKEN rather than unjudged — a placement convicted of
a failure no placement can avoid. `primarybath stacks_over butlers` SURVIVES, which is the second
reason the pantry staying in the block matters.
**AND THE SHIPPED RECORD CARRIED A DUPLICATE JSON KEY.** `stacks_over` was stated TWICE on
`landing` and twice on `upperpassage`; `json.load` keeps the last and says nothing, `jsonschema`
validates the parsed object so the first is gone before any schema sees it, and both copies
carried the same value — so nothing has ever behaved differently, which is exactly why it
survived. Found by round-tripping the file and reading the diff, which collapsed the pair and
showed as the deletion of a line nobody deleted. **2 corpus-wide, both in that file**, the
instrument proved on a `git archive HEAD` checkout before it was believed; the sweep is inside
`build/validate.py` so `TOTAL_CHECKS` does not move, and it enumerates with `git ls-files` and
never `os.walk`.
**THE CONTROL IS THAT 15 OF 16 PLANS PLACE BYTE-IDENTICALLY** on the heuristic across the edit;
only the edited plan moves. `check_partis.py` is byte-identical to the pristine tree's output and
`check_plans.py` is unmoved at 0 topology findings and 2 exposure findings.
**AND A FIXTURE'S OWN PREMISE ASSERTION EARNED ITSELF.**
`test_growth_steps_by_two_where_a_centre_bay_is_wanted` scaled EVERY room by 1.9 to force the
growth loop; with the service programme in the wing that inflated the DEPENDENCY, took the flank
to 61 ft, `lot_maxbay` 11 -> 8 and `growth_ceiling` to 8, so `7 + 2 > 8` broke the loop on its
first pass — the fixture had stopped reaching the code under test for a reason with nothing to do
with bay parity. It scales only untagged rooms now and reproduces `grown == [9]` exactly.
**`tests/test_solver.py`'s HALF BOUND IS GREEN ON THE TIDEWATER PLAN AND STILL RED ON
`spec-builder-colonial`, AND THAT HALF IS NOT THIS PACKAGE'S.** Measured at 60 s on three
`git archive` checkouts: before WP-13.3's prover slice 12 of 35 and 2 of 19, both green; at the
branch head 21 of 35 and 12 of 19, both red with 20 and 11 refinement notes matching neither
vocabulary; here 7 of 35 green and **12 of 19 red, the head's figures unmoved** (that plan's
heuristic placement hashes identically across the edit). WP-13.3's status
line named only the Tidewater half. The bound is NOT loosened and the note carries the three-tree
table: `oq/the-type-facts-doubled-the-downgrades-on-a-plan-with-no-container`.
**AND AN EIGHTH LAYER READS THE MAIN BLOCK AS THE WHOLE HOUSE.** `axis.front_openings` sweeps
every room on the level with no element filter and `facade.rhythm` derives its bay centres across
the main block's own width, so on the heuristic **all four** `front-opening-in-no-bay` findings
(0 -> 4) are the wing's — windows and a door at x **-27.9, -18.4, -14.4 and -10.4** on a block
that starts at 0. `not_element_aware` reached zero at WP-11.6 and the list was CLOSED; the drawing
was a seventh (WP-11.14) and `facade.py`/`axis.py` were written at WP-11.7, after the counter
stopped being able to grow. `oq/the-facade-layer-counts-a-dependencys-windows-as-bays-of-the-front`.
**THE PLAN DOES NOT NAME `dependency-and-hyphen`, AND THAT WAS MEASURED RATHER THAN OVERLOOKED.**
`roof.wing_step_down` publishes `hyphen_length_ft` as the band's MIDPOINT, **16.0 ft**, while
`geometry.flank_sizes` reads the hyphen room's own `width_ft`, **7.0 ft** — naming the grouping
puts two numbers for one dimension on one sheet. And the band cannot be met by this room at all:
the grouping floors it at 12 and `rooms/back-hall.json` ceilings `width_ft` at 7, with a stated
reason on each side. `oq/a-back-hall-cannot-be-a-hyphen-and-stay-inside-its-own-width-band`.
`roof.py`'s docstring claimed this corpus *"has never placed a real second volume"*, false since
WP-11.6 and now false of a SHIPPED plan; corrected in the commit that falsified it.
**AND A NINTH LAYER AND A SEVENTH, FOUND IN THE TEST-REPAIR PASS AND NOT BY READING.**
**THE ENTRY PORCH IS DRAWN ON THE BACK OF THE HOUSE ON THE SEARCH, AND NO LAYER SAYS SO.** On
`engine="heuristic"` the porch lands at y **31.51** on a 45.00 x 37.24 ft main block — the N wall
— where the one-rectangle reading of the same record puts it at y **0.00** on the S front; the
winning candidate therefore pays `entrance_score`'s **100 points**, the tier whose own docstring
says *"no candidate with the porch off the entrance wall can win against one that has it right"*.
Total demerit **768.7 -> 936.1**. **On `engine="cp"` at the 40 s batch budget the porch is on the
S front**, and the one-rectangle reading does not reach a placement at all in that budget, so the
regression is the SEARCH's and nothing is reverted. **And `plan_check` reports NONE of it** — both
readings emit four findings about the porch's DEPTH (`The Porch Nobody Can Sit On`, `The Four-Foot
Porch`, two furniture fits) and one about its door graph, and not one about which face it stands
on. WP-11.12's own sentence at the entrance front: a quantity a SCORE knows about and a CHECKER
does not is invisible in exactly the surfaces a person reads.
`oq/the-entrance-porch-can-be-drawn-on-the-back-and-no-layer-says-so`.
**AND `principal_and_service_score` CHARGES A KITCHEN FOR STANDING IN THE WING IT WAS PUT IN.**
It decides "reaches the rear" with `_touches_wall(rect, w, W, H)` on the MAIN BLOCK's `W, H`, so a
kitchen at x -21.81 in a west dependency can never answer yes: service charge **2.0 -> 5.0**, of
which the kitchen's **0.0 -> 2.0** is the instrument and the butler's pantry's 2.0 -> 3.0 is a real
move (drawn as a 4.95 x 37.24 ft strip now, touching the front as well as the rear). That is the
OQ 52 family — a defect reported where none is possible — inside the placer's OWN objective rather
than below it, and WP-11.6's layer 3 fixed the identical shape in `vertical_score` by returning
COULD NOT EVALUATE. A score has no spelling for unjudged, which is what makes it a ruling.
`oq/the-service-charge-convicts-a-room-for-standing-in-the-wing-it-was-put-in`.
**BOTH WERE FOUND BY REPAIRING A TEST RATHER THAN BY READING THE DIFF**, and each arrived wearing
the other's clothes: the porch one looked like a stale fixture and is a real regression, the
kitchen one looked like a real regression and is a blind instrument. Two assertions failed, for
two different reasons, and calling either of them by the other's name would have published one
number meaning two things — so `test_composition.py` states each on the one-rectangle reading and
a third guard measures the shipped record's two costs together and names them apart.
**AND THE MERGE INTO THE PHASE 13 LINE INVERTED ONE OF ITS OWN PUBLISHED VERDICTS (16 Sep).**
Merged in two steps because the branch moved under the first -- `c39f3f8` (WP-13.6's furniture
grammar, the capacity ruling, the record table's own measurement) and then `f6163f2` (WP-13.4,
refuse to draw, and its surface slice) -- both checked line by line for dropped content, and the
only upstream lines absent from the merged tree are the two derived register counts.
**A `bearing` READING TAKEN BEFORE THE 16 SEP CAPACITY RULING IS NOT THE SAME QUANTITY AS ONE
TAKEN AFTER IT.** `typefacts.bearing` returned ONE verdict for two halves and was DOWNGRADED if
either was; it returns CONTINUITY's alone now. Re-derived on the merged tree, WP-13.5's own
`bearing` row goes from **DOWNGRADED -> DOWNGRADED** to **HELD -> DOWNGRADED** on the heuristic --
**an inversion, and a COST the package did not know it had**: capacity was downgraded on both
records and swamped the verdict, and with capacity out of it the continuity half is visible and
the container BREAKS it, because the main block narrowed 63.00 -> 45.00 ft, the upper floor
narrowed with it (only level 0 goes into elements) and the storeys' walls stopped lining up. On CP
the row is DOWNGRADED -> HELD either way. **Every other heuristic figure is unmoved across the
merge** -- fatal 11 -> 10, serious 72 -> 64, minor 107 and info 28, claims 5 -> 4, tiling held,
stacks downgraded, hearth held -> downgraded, spans 3 -> 4 worst 35.5 -> 45.0, relaxations 7 -> 5
-- and on CP the two figures that carry the argument are unmoved too: the objective falls by a
factor of 3.6 (**1076.4 -> 296.2**) and **stacks 0 of 5 kept -> 4 of 4**. The CP rows that moved
by one are one run each on a shared box.
**AND AT `time_limit_s=60` THE DOWNGRADE COUNTS ARE ZERO ON ALL THREE READINGS NOW** -- the
Tidewater plan FEASIBLE in 60.6 s before the edit and **OPTIMAL in 14.1 s** after it, the spec
Colonial FEASIBLE in 60.2 s, every one with 0 pins downgraded -- so `tests/test_solver.py`'s
three-tree table (21 of 35, 12 of 19, 7 of 35) is a dated reading of trees that no longer exist,
and the half bound is NOT what that file is red on any more. It fails on its pinned CARRIED
vocabulary: WP-13.3 reworded the carried message to *"carried -- off a conflict core or an
undecided round"* and the constant did not move. **Measured on a `git archive` checkout of the
upstream tip, that assertion is RED THERE TOO, at 20 unvouched downgrades against 5 here** -- so
the failure is upstream's and this package reduces it fourfold. Not loosened and not re-pinned,
because rewording somebody else's constant inside a merge is the quiet fix this file exists to
refuse.
**AND `conftest.as_one_element` WAS THE WRONG INSTRUMENT FOR THE BEFORE COLUMN, FOR THE SAME
REASON IT WAS WRONG FOR THE CP MODEL HASH.** It strips the container and leaves the dropped door
and the withdrawn stack claim in place, so it reports 4 stack claims in BOTH columns and hides the
movement the table is about. The before column is `git show 57e7b72:plans/...` run through the
merged code.
**THE GATE, RE-MEASURED AGAINST THE UPSTREAM TIP: 21/48/11 there against 21/47/11 here, THREE
ROWS CLEARED AND THREE NEWLY RED, and the pairing is the same fact twice.** Cleared:
`declared_stacks_land_by_containment` on BOTH cp sheets and `every_upper_bearing_line...
[careful-cp]`. Newly red: `every_upper_bearing_line...[careful-heuristic]` and
`the_elevations_openings_are_the_plans_placed_openings` on both careful sheets. **The
bearing-continuity row MOVES FROM THE CP SHEET TO THE HEURISTIC ONE** -- the container fixes
continuity where the prover places and breaks it where the search does, which is the `bearing`
inversion above arriving at the gate. **AND THE GATE COUNT IS NOT REPRODUCIBLE**: an earlier roll
of the same gate on the same tree read 22/47/11, because fourteen rows are parameterised on `cp`
and CP is wall-clock bounded on a shared box. Not re-baselined in either direction.
**THE MERGED SUITE IS 38 failed / 2502 passed / 26 skipped, AND EXACTLY ONE FAILURE WAS THIS
PACKAGE'S TO MOVE** -- `CORPUS_OPENINGS_SHA`, where both parents moved from `c8ae9117039cfeb8`
(WP-13.6 to `01f8e13fe3ce037b`, WP-13.5 to `318c7dcee303a600`) and the merged tree reads
**`21e7b43085f8f6ad`**, a third value. **The control is per plan: fifteen of sixteen byte-identical
against the upstream tip and the sixteenth is the edited record** (`3f43b6c9b320ebac` ->
`5c15b1d627facdbe`), so the whole movement across the merge is the container and WP-13.6's grammar
reaches every plan identically on both sides; `CORPUS_PLACEMENT_SHA` did NOT move across the
merge. Twelve more are red on the upstream tip too, and `test_depth_floor.py` and
`test_determinism.py` were red before the merge and are GREEN after it.
**AND WP-13.4 REFUSES THE TIDEWATER RECORD BOTH BEFORE AND AFTER THIS EDIT**, on both engines, so
`test_ingest`'s red is not this package's either. What the container changes is the REASONS: on
`cp` the refusal's lines fall 4 -> 2 (the stacks and the bearing lines go) and on `heuristic` they
rise 1 -> 3 (bearing continuity and the hearth join the stacks). **12 of 16 shipped plans are
drawable on the merged tree** and this edit does not change which four are not.
**AND THE FULL SUITE FOUND TWO MORE READER DEFECTS, BOTH IN CONTROLS RATHER THAN IN CODE.**
39 failed / 2459 passed / 21 skipped before the repairs and **32 / 2467 / 21 after**: twelve the
base's (reproduced on a pristine `git archive HEAD` checkout), eighteen the Phase 13 gate, one the
already-red shipped-sheet hash, one the deliberately-red solver bound, and seven this package's,
all seven now worked.
**`test_typefacts`'s AGREEMENT CONTROL WAS A FOURTH SPELLING OF THE BEARING RULE.** It re-derived
with `ST.bearing_lines(ST.wall_lines(rooms, W, H), bay)` -- every room of the level in ONE call
against the MAIN BLOCK's `W, H` -- which is exactly the reading WP-11.6 layer 2 removed from
`structure.build_section`. It agreed with the leaf for as long as every shipped plan was one
rectangle; the container parted them at once, the CONTROL reporting an extra interior bearing line
at `('x', 0)` -- the main block's own west wall, interior only to a caller that thinks the hyphen
and the dependency are inside the block. **The leaf was right and the control was wrong**, which
is the direction that convicts working code. It reads `build_section`'s own per-element walls now;
they agree exactly on both levels, the mutation reverting `typefacts` to the level-wide reading
fails with the mirror image of the original message, and the premise -- some shipped plan states a
container -- is asserted.
**AND `conftest.as_one_element` IS NOT A CONTROL FOR THE CP MODEL HASH.** Stripping the six tags
gives a THIRD value, `b9ef896282bf7bbd`, not the old `f499ab415b2add2e`, because WP-13.5 made
three edits and the tags are one of them: tags stripped `b9ef8962`, + the butlers-to-kitchen door
restored `93332067`, + `hallbath stacks_over powder` restored **`f499ab415b2add2e`, the old pin
exactly**. Each step is a fact `_build` states as an assumption literal -- a door is a hard
abutment and WP-13.3 made every declared stack one -- so the movement is accounted for edit by
edit and none of it is the model builder, which `spec-builder-colonial`'s two unchanged hashes
confirm independently. **A control that reverts SOME of a package's edits and is quoted as though
it reverted all of them is a new number wearing a measurement's clothes.** The pin is split: the
one-rectangle guarantee runs on the spec Colonial with its premise asserted, and the container's
model gets a pin of its own.
**THE FIVE REAL RATCHETS EACH CARRY A CONTROL AND ALL FIVE MOVE ONLY THE EDITED PLAN.** Drawn
furniture shortfalls **68/82 -> 66/80**, rooms outside their own band **30 -> 28 of 219**, the
pruned roof digest `82cfe22d -> 4a06aa83` (165 of 180 entries, of which the only non-sweep one is
the edited plan), the prover's four fact keys **tiling 2 -> 4, stack 5 -> 4, bearing 2 -> 6,
hearth 3 unmoved**, and the front **7 -> 5 bays**. In every case the stripped corpus reproduces
the OLD number exactly before the new one is written down. **The `bearing` key is `(element,
axis)` and NOT `(level, axis)`** -- the retired pair `[(0, 'x'), (0, 'y')]` reads exactly like a
per-level key on a two-storey house, so re-pinning it by pattern rather than by reading `_label`
would have written the wrong four entries. And the front's bay count is RE-CUT rather than
re-pinned: it is a consequence of the footprint, so it is asserted equal to `footprint.bays`
(WP-11.7's join) and inside `styles/tidewater-georgian.json`'s own *"Five or seven bays"*, which
is a rule instead of a house.

**Next, in order:**
1. **WP-4.4** is **environment-blocked**, not deferred — the proxy answers 403 to CONNECT for
   www.loc.gov. `build/harvest_habs.py` is written, dry-run exercised and queued against the day
   the network opens; its own status block in `PLAN-OF-ACTION.md` carries the verbatim denial. The
   network-free next step it named — giving the asset records their `provenance.building` names,
   without which every harvest query degrades to a style-name search — **is done**:
   `build/name_asset_buildings.py` deals each node's records round its own `exemplars` and 955 of
   2044 name a building, across 348 queries of which 212 are inside HABS's charter. A dry run now
   assigns zero. **The 72 records on 18 exemplar-less higher-rank nodes are named too**, as of
   WP-11.6: Ruling B gave the families type specimens, so those nodes have exemplars to deal from,
   and nothing is left for this step offline. **The 322 in this sentence was stale for two
   days** and so were 845, 330 and 188 in four other files; `check_counts.py` computes all four
   now. Then Phase 5.

WP-2.3 closed Phase 2 on 25 Aug 2026: `build/geometry_cp.py` states placement to CP-SAT, enforces
room minimums instead of scoring them, and returns a named conflict set when a brief cannot be
housed. Read `docs/reports/wp-2.3-the-real-solver.md` before touching geometry — the exact-tiling
formulation the plan of action named does not work (CP-SAT could not decide it in 240 s while
holding a valid solution), and the solver reads the slicing tree off a heuristic layout instead.
`build/geometry.py` remains the default engine everywhere.

## Traps worth knowing before you hit them

- **CI IS RED ON `main` ITSELF AND THE SHARD NUMBER MOVES WHILE THE DEFECT DOES NOT (measured
  16 Sep 2026).** Two jobs fail on `c65b638`, and the same two fail identically on any branch
  taken from it. **`check_frontend.py` reports COULD NOT EVALUATE on every corpus run and the
  job's gate refuses it**: WP-13.2 gave that checker a third state for an absent or stale
  `workbench/app/dist/`, `dist/` is gitignored, the corpus shard does not build the app, and
  `ci.yml` allows exactly three unjudged checks (`export_dxf`, `export_ifc`, the server
  suite). This file's own *"judged in CI, which builds first"* is true of the WORKBENCH job
  and not of the corpus shard that runs the check. **And the shard it lands in is not
  diagnostic**: it is 1/6 on main and 5/6 on a branch that adds test files, because `units()`
  globs `tests/test_*.py` and `assign()` repacks — a reader chasing "shard 5 broke" is chasing
  the packing. The second failure is the browser walk, and **it is ONE check now and this file
  said three**: `FAILED: [ 'the caption names the engine that drew the sheet (cp-sat)' ]`,
  byte-identical on main and on the branch, where the 8-9 Sep entry below records a Pantry
  label spill twice beside it. That entry is dated and was true when measured; the walk's
  failure list is not a standing figure, so re-derive it rather than quoting either number.
  **Neither is ported and the reason is that the fix is a RULING**: widening the allow-list
  leaves a guard permanently unjudged in CI, and building the app in all six corpus shards
  makes six jobs pay an npm install for one 0.11 s check. Named on
  [PR #35](https://github.com/codex-lux/Traditional-Design-Language/pull/35) and left, because
  spending a ruling inside a merge resolution is how a merge stops being reasonable about as
  one thing.
- **THE SCENE IS THE EIGHTH LAYER TO READ THE MAIN BLOCK AS THE WHOLE BUILDING, AND THE MERGE
  IS WHAT MADE IT VISIBLE (16 Sep 2026).** `build/scene.py` is element-aware in two of its
  three limbs and not in the third: `_walls` takes each wall's own `element` and `_slabs`
  takes `export_ifc.slab_boxes`, which is per element per storey, while `_roof` derives ONE
  roof from `section.footprint` -- the main block's rectangle. On `tidewater-georgian-careful`,
  tagged since WP-11.16, that draws the west dependency and the hyphen **with their walls and
  their floors and nothing above them**, and until this it said nothing at all about it.
  Measured: walls x[-35.292, 46.292] over three masses against roof planes covering
  x[-1.292, 46.288]. **Neither line could have found this alone** -- main has the scene and no
  tagged plan, this branch has the tagged plan and no scene -- which is the merge doing what a
  merge is for. After WP-11.9's six layers and WP-11.14's drawing, the count is eight.
- **AND THE TWO GUARDS THAT CAUGHT IT WERE RIGHT ABOUT THE PROPERTY AND WRONG ABOUT THE
  POPULATION (16 Sep 2026).** `test_the_roof_sits_over_the_house_and_not_beside_it` swept every
  wall in the record against every roof plane, and `test_a_gable_occupies_its_own_wall` swept
  every wall carrying a face -- one question on a one-rectangle house and a different one the
  moment a plan carries a dependency. The gable convicted was sitting correctly in
  [44.997, 46.292] and was read against [-7.0, 46.292], because the HYPHEN also has an east
  wall. Both are scoped to the solid's own element now, and **scoping is not loosening only
  because the 34 ft is asserted somewhere else**: the unroofed masses are named in
  `not_modelled` and a new census reads both directions -- every element the record states and
  the roof does not reach must be named, and one it DOES reach must not be. `not_modelled`
  9 -> 11 on that plan, the spec Colonial untouched at 10, and **the solids digest is
  byte-identical on both** (`2f40a56c1d0025ad`, `2c7dd031f1aae0b5`): a disclosure was added and
  nothing drawn moved. Six mutations, every one red, including the original roof-origin defect
  re-injected to prove the scoped guard still catches what it was written for.
  **It is a DISCLOSURE and not a fix** -- a per-element roof needs a stated ridge relation
  between two masses that no record here carries, which is the half of
  `oq/a-massing-element-is-placed-and-nothing-below-the-placer-knows-it` WP-11.6 left open.
- **AND THE THIRD MERGE FAILURE WAS A COUNT OVER TWO HOUSES THAT COULD NOT SAY WHICH ONE MOVED
  (16 Sep 2026).** `test_the_rectangle_is_the_records_own_numbers` ended `assert seen == 72`
  and read 64. Re-derived per plan against a `git worktree` of each parent: **the whole 8 is
  the Tidewater plan, 40 -> 32, and the spec Colonial is unmoved at 32.** Tagging that plan's
  service programme into a west dependency takes the main block from 63 ft and 7 bays to 45 ft
  and 5 bays, and 2 bays x 2 storeys x 2 long faces is exactly 8 (S and N each 14 -> 10, the
  gable ends unmoved at 6). Nothing about the rectangle arithmetic those assertions test
  changed; the house did. **The pin is per plan now**, because a total is the shape that lets a
  second plan move while a first moves back, and this file's own rule about a corpus digest
  being one number over sixteen houses is the same rule one order of magnitude down.
- **A CHECKER ACCUSED AN INNOCENT LINE, AND IT WAS JUDGING AN ARTEFACT TWO DAYS OLDER THAN THE
  CODE (WP-13.2).** WP-13.1's own verification run came back **1 of 53 checks failed** with
  `check_frontend.py` printing *"three.js is not a separate chunk -- `round/three-scene.js` has
  been imported statically somewhere"*. **No file in the tree imports it statically**, verified
  in both directions: `three` is imported by exactly one module and that module is reached only
  by `import('./three-scene.js')` at `Round.jsx:71`. `workbench/app/dist/` is GITIGNORED, was
  built **7 Sep 17:11**, and predates `round/three-scene.js` (committed 9 Sep by WP-12.4) --
  **22 sources newer than the bundle**, so the chunk could not appear in it. **Two states where
  three are needed** (COULD NOT EVALUATE for an ABSENT dist, FAIL for a present one, nothing for
  *present but built before the code it judges*). This file's *a red build nobody can act on is
  worse than no build* is the shape, and this is the sharper version: the message is specific and
  confident and sends a reader to a real file that has done nothing. **A checker that reads a
  gitignored build artefact is reading whoever last ran `npm run build`, not the corpus.**
  `bundle_unjudged_reason` is the third state and it NAMES the file; the mtime heuristic errs
  toward UNJUDGED in both directions that occur and **never toward a pass**, because a fresh
  build is newer than every source by construction.
- **AND TWO LINES UNDER IT, THE SUMMARY NAMED THE WRONG POPULATION (WP-13.2).** `bad` counted the
  lazy-tier check and the node suites in ONE variable, so `FAIL: 1 of 2 frontend suite(s) failed`
  printed directly beneath `router-unit: 63 checks passed` and `search-unit: 13 checks passed` --
  a reader chasing it reads two green files. WP-11.4's *a refusal with one message for three
  causes* one layer up. `verdict()` is a pure function now with the two counted apart, tested by
  DRIVING each state rather than by grepping the file for a format string, which survives no
  rewording and tells a fix from a regression not at all.
- **FOUR BLIND MUTATIONS IN ONE PACKAGE AND EVERY ONE WAS THE WIRING (WP-13.2).** Thirteen
  mutations, thirteen red in the end -- but deleting the staleness test, inverting it, loosening
  `>` to `>=`, and `main()` not calling the reader AT ALL all left the suite green on the first
  sweep. Each half was driven and the JOIN was asserted by nothing, which is WP-11.14's finding in
  a new place. Lifting the inline logic into `bundle_unjudged_reason()` and giving `main()` the
  same `root=` seam is what made the join drivable. **The `>`/`>=` mutation needed an EQUALITY
  fixture**: at the one-second gap every other fixture used, the two operators return the same
  answer -- WP-11.15's *a fixture where both branches return the same number guards neither*, met
  in a comparison operator. Under `>=` a source written in the same instant as the bundle reads
  stale, so on a fast machine EVERY build goes unjudged, which is the fake-unjudged direction.
- **A `root=` SEAM WIRED IN ONE PLACE AND NOT ITS NEIGHBOUR IS INVISIBLE IN PRODUCTION
  (WP-13.2).** `sources_newer_than` walked the passed `root` and computed
  `os.path.relpath(path, ROOT)` against the MODULE GLOBAL, so a driven tree came back as
  `../../../tmp/tmpwr0q60kv/...`. Correct wherever `root is None`, which is every real call --
  **caught by the function's own first test run**, not by reading it. Two more of the package's
  own: the reader was walked TWICE under one name (one quantity, two derivations, inside four
  lines of its own fix) and `newer[0]` was labelled *"oldest offender"* when the list is sorted by
  PATH -- the exact defect being removed, committed in the sentence removing it.
- **A SOURCE-READING GUARD READS AT RUN TIME, SO A MID-RUN EDIT IS JUDGED BY IT (WP-13.2).**
  `test_determinism.py::test_corpus_globs_are_sorted` greps `build/`, `mcp_server/`,
  `workbench/` and `tests/` for an unsorted directory read, it sits at the END of a
  forty-five-minute suite, and it opens the files FROM DISK. WP-13.2's new `os.walk` was
  written while `check_all.py --shard 1/1` was running and the guard flagged both new files --
  correctly, and from inside the build the edit was not supposed to affect. **Reasoning that
  "pytest already collected, and nothing collected imports my file" is not enough**: a
  source-reading guard does not need to import anything. The edit was deliberate and the catch
  is the system working, but a mid-run edit is never free.
  **AND `sorted(files)` ON THE NEXT LINE IS DETERMINISTIC AND STILL WRONG.** The guard is
  line-based and cannot see it; more to the point `sorted(os.walk(...))` is the STRONGER claim,
  because it fixes the TRAVERSAL order too and not only the order within each directory. Do not
  reach for an exemption when the guard is asking for something better than what you wrote.

- **DO NOT `npm install` WHILE A BUILD IS IN FLIGHT, AND THE REASON IS NOT CONTENTION
  (WP-13.2).** `check_all.py` runs `node --test workbench/app` with NO npm install, deliberately,
  so a package import there is a green local run and a red CI one. Rebuilding `dist/` mid-run to
  make the frontend check judgeable would have put `node_modules` on the tree before that suite
  ran and masked exactly the thing it exists to catch. **The bundle half is left unjudged here
  and judged in CI, which builds first** -- that is what the third state is for, and it is the
  honest resting position rather than a gap. (The corollary: on a checkout with a stale `dist/`
  there is now a FOURTH unjudged check, so the `TOTAL_CHECKS - 3 == len(CHECKS)` identity above
  is stated for a tree whose bundle is current or absent.)

- **`detection` IS 139,070 CHARACTERS ON 210 RECORDS AND NOTHING READ ONE, AND THE READER IT WAS
  WRITTEN FOR IS THE UNJUDGED VERDICT (WP-13.1).** `core.check_measurements` returns **120 of 210
  faults COULD NOT EVALUATE** on `tidewater-georgian-careful`, naming **299 distinct missing
  measurements** -- and for **23** of those names a refusal was taken deliberately and written
  down (`arrangement.NOT_DERIVABLE`, `elevation.NOT_MODELLED`), so a reader is handed
  *"needs `dedicated_plant_room_area_sqft`"* as a work item for a question WP-9.1 built, swept,
  found convicted BOTH reference plans, and withdrew. `build/detection.py` is the ONE reader; it
  supplies no measurement and COPIES NO REFUSAL (`refusals()` reads the tables live, proved by a
  test that moves one at runtime). `plan_check`'s unjudged rows carry `refused` -- **13 annotated
  on the Tidewater plan, 8 of them wholly accounted for**. **The prose is NOT attached**: 120 rows
  at a median 639 characters is 77 KB on a 110 KB result, on the route the infrastructure audit
  measured as the whole server's bound; the record is served whole by `tdl_fault`.
  **TWO DISCRIMINATORS WERE BUILT AND FALSIFIED BY MEASUREMENT AND BOTH READ PERFECTLY WELL.**
  *"`measurable_from: photograph` means this compiler can never reach it"* -- **FALSE, by a factor
  of eighteen**: **54 photograph-only faults are JUDGED**, because `elevation.py` supplies 184
  quantities a photograph test reads. The census it produced said the work list was 15 names; it is
  **276**. And *"the detection prose names its own surface"* is unusable, because **the word
  `elevation` in this prose means the FACE** (*"doors on the rear elevation"*). The naive match
  reports 22 records whose prose and tests share no surface; excluding `elevation` and `section`
  leaves **10**, so 12 of the 22 were that word sense -- **and the 10 are not a defect either**, a
  fault may honestly reach one defect by two routes (`stair-at-the-front-door` writes a photograph
  procedure for a test stated on a `plan`). `surface_words()` is REPORTED, ratcheted nowhere, and
  convicts nothing. **"All 21 are the same false positive" survived three readings of the report
  and died the first time the shipped function was run over the corpus -- and the CORRECTION said
  21 again, because a naive count is a property of the VOCABULARY and the one written by hand
  earlier in the session had a wider `site-visit` arm than the one that shipped.** Both figures are
  pinned in `tests/test_detection.py` with the naive vocabulary written out in full beside them. `oq/two-hundred-and-seventy-six-measurements-nobody-refuses-and-nobody-supplies`.
- **`clear` COUNTS A PASS AND A TAUTOLOGY AS ONE THING, AND IT IS 26 OF 65 (WP-13.1).**
  **26 of the 65 faults clear on the Tidewater plan and 27 of 56 on the spec Colonial are cleared
  on a test reading a name `critic_suspects` already lists as `elevation.py`'s own constant.**
  `one-bay-symmetry-break` clears on
  `count_of_openings_without_a_mirror_twin_about_the_facade_centreline = 0` on a generator that
  draws a symmetric facade BY CONSTRUCTION -- the fault cannot fire and never could;
  `condenser-on-the-entrance-elevation` clears on `equipment_units_visible... = 0.0` on a generator
  that models no equipment. **They are NOT false passes** -- every number is true of the house it
  drew -- they are VACUOUS AS VERDICTS, and calling them false would be the flattering error in the
  other direction. **Nothing saw them because `critique.classify` iterates `findings` and a fault
  that PASSES emits none**: the critic-suspect machinery sees the failing half of the class and is
  structurally blind to the passing half. OQ 52's *"a fault can be CLEARED by an invented constant"*
  was closed at OQ 89 as ONE fault; it is fifty-three rows over two plans.
  `plan_check.fault_clear_on_a_generator_constant` is a LIST, not a count, and decides NOTHING --
  reclassifying these is the fake-unjudged direction. `oq/clear-counts-a-pass-and-a-tautology-as-one-thing`.
- **A REFUSAL'S REASON ROTS EXACTLY LIKE A COMMENT, AND TWO OF THIRTY-SIX HAD (WP-13.1).**
  `build/detection.py --contradictions` asks whether a name a table REFUSES is one a layer
  SUPPLIES, and both hits are WP-6.4's *"until X lands is a lie the moment X lands"* wearing a
  refusal. `wall_thickness_in` was refused as *"the plan record states no wall thickness"* --
  falsified by `structure.wall_thickness` and again by `footprint.wall` (WP-11.2), and supplied by
  the elevation layer all along at 15.5 in, where SIX tests across five faults read it.
  `net_clear_opening_height_in` was refused as an egress-sash question and is supplied as
  `opening_height_in * 0.5`, clearing `egress-window-flips-the-proportion` by **1.4 in** on the spec
  Colonial. **BOTH ENTRIES ARE KEPT AND BOTH REASONS CORRECTED**: deleting one licenses a SECOND
  derivation in the arrangement layer, two numbers under one name, the OQ 48 error. Ratcheted BY
  NAME, never by count, so a fixed one cannot be cancelled by a new one. The `0.5` is not invented
  -- it is the lower sash's travel and the fault's own note says so -- what is wrong is that it is
  applied to a CASEMENT, whose leaf opens whole, when OQ 91's sash kind answers on 119 of 159
  styles: `oq/the-net-clear-opening-is-half-of-every-sash`. **Nobody has re-read the other
  thirty-four reasons.**
- **THREE FIGURES IN WP-13.1'S OWN REPORT WERE WRONG AND EVERY ONE DIED ON EXECUTION, NOT ON
  READING.** *"All 21 apparent disagreements are the same false positive"* (it is 12 of 22, and the
  other 10 are not errors); *"four fault tests read `wall_thickness_in`"* (six, across five
  faults); and *"`detection` is the largest single body of prose in this corpus"* -- it is not,
  `correct_practice` is **191,878** characters over the same 210 records, and it HAS a reader
  (`tests/test_facade.py`), so it is not this defect at all. **And the first correction of the
  first one was wrong again**, because a naive count is a property of the VOCABULARY: the by-hand
  regex earlier in the session had a wider `site-visit` arm than the one that shipped, so 21 and 22
  are two regexes rather than two readings of a corpus. Each was caught by running the shipped
  function over the corpus and comparing, which is WP-9.5's technique and is still the only thing
  that has ever caught one of these. **Re-derive the number; do not re-read the sentence -- and
  when you correct one, re-derive the REPLACEMENT too.** A FOURTH followed, and its source is the
  sharpest part: the report said `check_all.py`'s published total "stays at 45", read out of a
  CLAUDE.md sentence that records an earlier merge -- `len(CHECKS)` is 50 and `TOTAL_CHECKS` 53.
  **This file's own warning that every number in that paragraph goes stale silently is not a
  warning about the paragraph; it is a warning about quoting FROM it.**
- **A MUTATION HARNESS THAT READS `returncode` THROUGH A PIPE READS `tail`'s (WP-13.1).** Two data
  mutations of `check_faults.py` -- a whitespace `detection`, two records sharing prose -- both
  printed GREEN while the error text sat in the captured output. The checks were right and the
  INSTRUMENT was wrong, which is this file's own *before believing a meter's zero, make it report
  non-zero once* met in the tester's clothes for the third time. Re-run without the pipe: exit 1
  both ways.

- **A TEST WRITTEN AGAINST THE WRONG CONTRACT IS WORSE THAN NO TEST, AND WP-12.1 SHIPPED ONE
  (WP-12.2, 9 Sep 2026).** The scene schema now says `at` is the LOW face of a wall and the
  extrusion always runs along the plane's POSITIVE axis. The first version put `at` on the
  OUTSIDE face with an always-positive thickness, so south and west openings went INTO their
  walls and north and east ones stood PROUD of them -- and **the gable ends had the same error**,
  standing 1.29 ft clear of the east and north walls, above the eave, where a reader looks.
  `test_a_gable_stands_on_the_face_it_names` was GREEN over it, because it compared the gable's
  `at` against the OUTER face of the wall extent, which is exactly where the wrong contract put
  it. The assertion was true of the defect, so it converted the defect into a claim. **When a
  package introduces a contract, assert the contract's own statement and not a consequence that
  happens to hold under the version being written** -- the gable's interval is read against its
  own wall's interval now, so a shift in either direction fails.
- **`bounds` WAS THE RIGHT SIZE IN THE WRONG PLACE AND NO AGREEMENT FIGURE COULD SEE IT
  (WP-12.2).** The scene's origin is the CLEAR SW corner, so an exterior wall grows outward to
  `-t` and the outside envelope starts NEGATIVE; WP-12.1 wrote `min: [0, 0, 0]` with a `max` off
  the section's outside footprint -- declared `[0, 65.58]` against a drawn `[-1.292, 64.292]`.
  **All three agreement figures accepted it, because every one compares the walls, the slabs and
  the datums to each other and not one of them reads `bounds`.** Nothing in the record disagreed
  with itself; a viewer framing the model from it would have drawn the house off centre and
  nobody could have said why. The guard is a CONTAINMENT to 0.01 ft, not an equality --
  `section.footprint` is rounded to two places, so the frame and the solids differ by up to 0.004
  ft and rounding one to the other would be OQ 48's error in a new place -- and its extent helper
  **raises** on a primitive it does not understand rather than skipping it, because a containment
  test blind to `plane` and `extrude` would say nothing about the two things this phase added and
  the two that went wrong.
- **BYTE-IDENTITY IS THE RIGHT TARGET FOR A LIFT, AND WHERE IT CANNOT BE HAD THE RESIDUE IS
  MEASURED RATHER THAN ASSERTED AWAY (WP-12.2).** Lifting the elevation's opening rectangle left
  8 of 8 DXF plates and 6 of 8 SVG plates byte-identical. The two that moved are ONE decimal tie:
  the exact value is **203.35 px** and `f"{x:.1f}"` resolves a tie by whichever side of it the
  double lands on, so `cx + w/24` in feet prints 203.4 and `(cx*12 + w/2)/12` in inches prints
  203.3. **The unit was then chosen by measurement over the 144 opening edges the two shipped
  plans actually draw** -- inches-first moves 0 DXF coordinates and 2 printed SVG ones, feet-first
  moves 0 and **64**. Reproducing the
  float artefact to keep a byte count would have made the function's unit choice a lie.
- **THE BLIND BAY IS UNREACHABLE FROM THE CORPUS, SO EVERY GUARD ON IT MUST BE DRIVEN
  (WP-12.2).** OQ 85 blinds the bay a chimney stack stands on, and that skip landing in the SVG
  loop and not the DXF loop is why the CAD file drew a window through a chimney. **All sixteen
  plan records now produce ZERO blind bays**, because WP-11.4 moved the stacks off the gable
  centre line and onto the flues the plan states. So a parity test over the shipped plans passes
  with the skip DELETED -- WP-8.11's fixture rule arriving on the one branch that has already
  failed in production. `tests/test_opening_rects.py` blinds a bay by hand and reads the delta
  from the function, the SVG, the DXF and the scene at once, asserts a POSITIVE count first
  (a selector matching nothing makes a delta of zero look like a delta of zero), and **asserts
  the premise** so the day a plan grows a blind bay the suite says so rather than the fixture
  quietly becoming redundant.
  **AND IT IS THE SECOND UNREACHABLE BRANCH IN THAT ONE FUNCTION.** A bay the record calls a door
  draws a WINDOW on any face but the entrance front -- both renderers did it and the lift carried
  it across -- and the false side of that condition cannot be reached either: `_face_bays` writes
  `kinds[mid] = "door"` only under `has_entrance`, which is `f == entrance_face`. Swept: 44 faces
  built over the sixteen plans, 11 door bays, **0** off the entrance front. **KEPT, because it is
  a FALLBACK and not a CHECK** -- a check that cannot fire is a hazard, since its greenness reads
  as a verdict, while a fallback that cannot fire is a decision about a malformed record, and
  deleting this one would draw a door on a wall with no entrance composition to dress it. Named in
  its own comment with the sweep, and driven by a test. Both branches were found by asking what
  the corpus actually produces, not by reading the condition.
- **A DEAD LOCAL THAT READS THE FIELD A LIFT CENTRALISED IS HOW THE SECOND SPELLING GROWS BACK
  (WP-12.2).** The lift left `door_w_in, door_h_in = ent[...]` and a `cx`/`floor_ft` pair unused
  at the top of `_entrance`, three lines above a rectangle carrying all four numbers. Nothing
  used them and nothing would have failed. The source guard is written against READS, not
  arithmetic -- **and it had to state a rule rather than name a file**: its first version fired
  on the elevation sheet's own legend, which PRINTS the stated opening width, and exempting that
  file would have been fitting the corpus that exists. The rule is that outside `elevation.py`
  one of these fields may be printed and never computed with, so the guard walks up from each
  read to see whether it is inside an f-string -- and asserts the legend really does print two of
  them, so the exemption is exercised rather than merely available.
  **AND A SOURCE GUARD ON FIELD NAMES IS A GUARD ON ONE ROUTE IN.** A sweep after it was green
  found three more dead locals AND a live transcription it cannot see: the DXF's door branch drew
  its leaf from a `ground["grade_to_floor_ft"] * IN` computed at the top of the function while the
  rectangle beside it carried `sill_in` -- the same number by derivation, read twice, which is how
  two readings stop being the same number. Read the diff for the routes the names do not name.
- **A LANDED-ASSERTION OF THE FORM `new in back and old not in back` IS FALSE FOR AN INSERTION
  (WP-12.2).** The mutation harness reported MUTATION DID NOT LAND on a mutation that had landed
  perfectly, because its replacement CONTAINED the original. `back != src and new in back` holds
  for both shapes. The landed-assertion is this repository's answer to *a mutation that silently
  does not apply looks exactly like a guard that works*; an assertion that cries wolf on a good
  mutation is on its way to being deleted.
- **A GUARD SKIPPED FOR WANT OF AN OPTIONAL LIBRARY IS A GUARD NOBODY IS READING, AND WP-13.4
  MOVED ITS SUBJECT OUT FROM UNDER IT (20 Sep 2026).** WP-13.4 replaced
  `workbench/server/tests/test_export_cad.py`'s `_plan()` with `drawable.drawable_plan()` -- a
  record FOUND by reading the refusal verdict rather than named, because the refuse-to-draw
  ruling left most shipped records undrawable (15 of 16 on `auto` as WP-13.4 measured it; 12 of
  16 drawable by the 16 Sep merge -- a figure about the tree it was taken on) -- and left
  `test_ifc_model_carries_tdl_ids` asserting the literal `"tidewater-georgian-careful"`. From
  that commit the helper returned `bad-06-open-concept-render` and the line was false. **It is
  the FIFTH instance of the class `drawable.py`'s own docstring tallies** (*"a literal filename
  would be one plan's luck ... this repository has re-cut four guards for exactly that"*),
  committed in the same package that wrote the tally.
  **NOTHING LOCAL COULD SEE IT**: `pytest.importorskip("ifcopenshell")` skips that test wherever
  the library is absent, which is every container this corpus is usually verified in, so the
  server suite read 263 passed / 15 skipped and GREEN while the assertion was false. CI installs
  the library and returned 296 passed / 1 failed / 5 skipped. This file's own *judged in CI,
  unjudged here* was written about `check_frontend`'s bundle; it is a property of **every**
  `importorskip` in the tree, and the two CAD-export selftests this file names as the canonical
  unjudged pair are the same shape one layer down.
  **The fix is a RE-CUT and not a re-pin** -- the expectation is read off the record that was
  POSTED (`plan["id"]`), so which plan the placer leaves drawable cannot reach it -- and
  `tdl_id` went from TRUTHY to membership in that record's own room ids, because a writer
  stamping a constant satisfies truthiness. Both halves mutation-checked, the second by
  injecting the constant into `export_ifc.py` rather than by disabling the guard.
  **AND IT IS THE ONLY SIBLING, SWEPT RATHER THAN ASSUMED**: seven files take a record from
  `drawable.drawable_plan()` (`test_export_cad`, `test_evaluate_matches_cli`,
  `test_ingest_endpoint`, `test_refusal_routes`, `test_drawing_set_one_building`,
  `test_scene_endpoint`, `test_m3_drawings`) and **exactly one asserted a literal id against
  it**. The literals in the other six are deliberate namings of records those tests load
  themselves -- a two-record candidate list, a `_plan(name=...)` default -- and not expectations
  laid on a found record. **That distinction is why a whole-file ban on shipped-plan-id literals
  was MEASURED AND REFUSED**: `test_export_cad.py` holds two and the second is
  `_refused_plan()`'s candidate list, so a source guard could not tell a naming from a pin and
  would be a false-positive generator. **To verify this file at all, `pip install ifcopenshell`
  first** -- it is reachable, and a skip is not a pass. Installed here, `export_ifc.py selftest`
  comes back OK on both shipped plans, so the library revealed no second defect.

**THE BULLETS BELOW ARE THE OTHER PHASE 11's, AND BOTH SETS STAND (merged 16 Sep 2026).**
Above: Phase 12 and 13, the sheet in the round. Below: WP-11.16 through WP-11.18, the record
edit and the two packages it raised. Neither line renumbers the other and neither set is
abridged, which is what `PLAN-OF-ACTION.md`'s two Phase 11 boards already do -- cite the
report by FILENAME, because the NUMBER names two packages.

- **THE PROVER STATED THE PROPORTION BAND AT ONE DECIMAL PLACE, AND PROVED A ROOM INSIDE A BAND
  IT IS OUTSIDE OF (WP-11.16).** `geometry_cp._build` wrote a room's ceiling as
  `10 * mxs <= int(round(_ceil * 10)) * mns`, and `int(round(1.35 * 10))` is **14** -- so CP
  asserted **1.4** wherever the record states 1.35, and `tidewater-georgian-careful` drew
  `chamber2` at 18 x 13 (**1.3846**) with its shape pin HELD and `downgraded_shape_pins` naming
  only `L0 pantry`. Swept over all 54 banded room types, one decimal is wrong BOTH WAYS: **4
  LOOSE** (`bedroom`, `keeping-room`, `morning-room`, `nursery`) and **1 TIGHT** (`parlor`,
  1.45 -> 1.4). **The tight one is the sharper direction and had no instance to catch it** -- the
  prover can downgrade an AUTHORED wall pin, or call a house infeasible, to escape a band the
  room's own record does not state, which is the OQ 52 family. `ASPECT_FALLBACK` is 2.6 and
  survives the rounding exactly; `GEO.shape_band()` is unrounded, so the hill-climb never had it.
  `_BAND_Q = 100` is the one spelling, **and it is a constant because there are TWO sites** -- the
  hard pin and the soft overshoot term -- and the reason a tenth survived four packages is that
  both copies were wrong TOGETHER and so agreed with each other.
  **THIS CLOSES `oq/a-held-shape-pin-is-not-held-on-the-hard-only-path` BY ANSWERING ITS OWN
  QUESTION 1** (*does phase A assert the pin at all?* -- it does, at the wrong number), and that
  entry's own recorded evidence is the confirmation: its two rooms are at 1.38 and **1.40**, and
  1.40 is exactly the loosened ceiling. **Its slug names the wrong cause and is kept**: the
  failure reproduces three runs of three on `OPTIMAL -- kept polish from the heuristic hint`, so
  the hard-only path was a coincidence of which candidate won. `_absorb` is exonerated for the
  fifth time, by a probe rather than by reading.
- **THE TAGGING COSTS THE SEARCH ITS ENTRANCE AND COSTS THE PROVER NOTHING (WP-11.16).** On the
  tagged Tidewater the hill-climb puts the entry porch at **(32.07, 31.51) -- the REAR wall** and
  CP puts it at (31.0, 0.0) on the S front; the flight goes to `passage` against `porch`, the axis
  spine reads off-centre against on-centre, the kitchen's centroid sits in the FRONT half, the
  primary bath is 99 sf against 135, and the search refuses a fixture CP places. `entrance_faces`
  is `"S"` and unchanged: **the search draws this house back to front.**
  **IT IS ONE DEFECT WEARING FOUR NAMES, and every layer reporting it is behaving** --
  `build/threshold.py` hands the flight to whichever room the entrance door is really in, so
  `platform_is_the_room` is False and a platform is correctly drawn. Reading four failures as four
  faults produces four wrong repairs. **Ruled 15 Sep 2026: name it, do not fix it**, because
  repairing the search is a placement change with a corpus-wide blast radius.
  `oq/the-search-loses-the-entrance-front-on-a-multi-element-plan`. **Nothing shipped is drawn
  wrong** -- `corpus._placed()` solves on `auto`, which takes the proof -- and the seven guards
  that assert a correct entrance sequence ran on `engine="cp"` BY NAME, reporting COULD NOT
  EVALUATE rather than passing when there is no proof. **Not `auto`, which is OQ 71's error**; what
  makes it usable is that the tagged record's proof CLOSES, identical on three runs.
  **Do not re-point those guards at the broken sequence** -- a green suite would then be evidence
  FOR the defect. **CLOSED THE NEXT DAY BY WP-11.17 AND FIVE OF THE SEVEN GUARDS ARE
  UNCONDITIONAL AGAIN** -- see the entry below. The paragraph above is kept as the record of what
  WP-11.16 measured, in the past tense where it is no longer true.

- **THE ANCHOR KEPT THE FACE AND THREW AWAY THE EXTENT, AND THAT IS WHAT COST THE PANTRY ITS
  DOOR (WP-11.18).** `hyphen_anchors` computed `face_toward(a, b)` with the neighbouring
  element's whole rectangle in hand and returned only the FACE, so the anchor knew the butler's
  pantry belonged on the main block's west wall and not that it belonged OPPOSITE THE HYPHEN.
  Over the three positions `_partial_flank` drew on that 37.24 ft face for a 12 ft run the
  overlaps with the hyphen's 9.62-27.62 band are **2.38, 12.00 and 2.38 ft** against the
  **3.50 ft** `openings.required_wall_ft` asks -- **one position in three could ever place that
  door**. `anchor_span` carries the band now (module-level beside `face_toward`, because the
  perpendicular overlap that decides the face IS the extent), `_band_off` derives the position
  from it and takes no draw, and the entrance anchor is CHAINED into a rest-rectangle instead of
  pre-empting the hyphen one. **The pantry is drawn 7.00 x 12.00 = 84 sf at (0.00, 12.62) -- its
  declared rectangle -- over 12.00 ft of the band, and BOTH its doors place.**
  `unreachable: butlers` is cleared.
- **AND THE PRE-WP-11.17 STATE WAS NOT THE BAR: IT BOUGHT THOSE DOORS BY DRAWING THE ROOM AT
  MORE THAN TWICE ITS SIZE (WP-11.18).** The full-face strip drew the pantry **4.95 x 37.24 =
  184 sf against a declared 84, 119% over**; spanning the whole depth it could not miss either
  neighbour. That is the veranda defect `_partial_flank` exists to remove, and a fix that
  restored it would have been a regression wearing a door's clothes. Three states, and the middle
  one is why: 184 sf meeting both, 169 sf at the east end meeting neither, 84 sf meeting both.
- **A SECOND ANCHOR NEEDS `B`, AND WP-11.17'S THIRD REVERTED RECOVERY WAS MEASURED ON A RUN THAT
  NEVER APPLIED IT (WP-11.18).** That report and this file said forcing the pantry into the slab
  "works and is not worth it" at 672.3 -> 753.5. **Confounded twice**: the nested lay used the
  FULL-FACE `flank_slice` rather than `_partial_flank`, so the pantry became a 184 sf strip
  inside a 16.5 ft slab; and the winning candidate had `off = 0`, **where no `P` slab exists at
  all**, so the forcing never touched the placement the number was read off. It considered only
  `P` and `R` as hosts and never `B`, which is the rectangle standing on the low face exactly
  when `off` is 0. The figures stand as what that code did; the CONCLUSION -- that the two
  statements cannot both be kept -- does not. Corrected in WP-11.17's report §VII rather than
  silently overwritten. **The corpus cannot reach the `off = 0` branch**, so its guard is a
  hand-built element with the rng seeded to that draw; measured, `B` offered puts the pantry at
  x = 0.00 and `B` withheld puts it at x = 36.00.
- **`partition` OVERSHOT A SHARE IT WAS TOLD TO LAND ON, AND THAT WAS THE REST OF THE DAMAGE
  (WP-11.18).** The growth loop is `while acc < target`, so the room that CROSSES the target
  decides how far past it the group lands. A coin-flip share does not care -- the share moves.
  A STATED share does: the caller has already chosen the rectangles and `slice_rect` tiles
  whatever it is handed, so an overshooting group is a stretched room and its neighbour a shrunk
  one. Measured: a 495.9 sf target took `passage` (408) AND `drawing` (396) -- **804 into a
  567.9 sf rectangle, 62% over** -- and left `stair` alone in the slab above, **drawn 567.9 sf
  against 126 declared, 4.5x**. Scoped to `frac is not None`, so the ten plans that state no
  entrance face are byte-identical. **It is most of the corpus movement**: fatal 153 -> 145,
  serious 712 -> 707, unplaced doors 235 -> 213, over six plans.
- **THE COST IS FOUR DRAWS IN TWO HUNDRED AND FIFTY, AND TWO WAYS OF CLOSING THEM WERE BUILT AND
  REVERTED (WP-11.18).** A hosted anchor is best-effort -- a host holds two or three rooms rather
  than the element's seven -- so porch-on-the-entrance-front reads **246 of 250** against
  WP-11.17's 250 of 250 (the other five anchored plans are unchanged, and the winner is still at
  y = 0.0). **Making the chain ATOMIC restores the census and loses the door**: the chain is
  refused on the candidates that win, so fatal 7 -> 9, serious 57 -> 62, doors 20 -> 32.
  **Falling back to the full-face strip restores it and the WINNER TAKES THE VERANDA** -- porch
  45 x 4.95 = 222.8 sf against a declared 72, serious 57 -> 65. The assumption behind trying that
  was that `drawn-vs-declared` would rank a veranda out. **It does not**, which is exactly what
  WP-11.17 removed the strip for, met one layer down.
- **THE BANDED ANCHOR IS LAID FIRST AND THAT IS A PROPERTY OF THE BAND, NOT A PREFERENCE
  (WP-11.18).** Laying the entrance first and chaining the pantry was measured and is worse than
  doing nothing: fatal 10, doors 24, and the pantry lands at (0.00, **30.72**) -- in the west
  slab and ABOVE the band -- so both doors still fail. A centred band position needs a slab
  either side and each slab needs a room, so it wants the rectangle with the most rooms in it,
  which is the element; the entrance anchor has no band and can take an end position, which needs
  one slab fewer, which is what a hosted rectangle can give it. **Two more refusals with their
  numbers**: letting the anchor take its host's full depth is fatal 10 and doors 24; ranking the
  growth loop by which room best fits the remaining target is BYTE-IDENTICAL (connectivity
  dominates the key) and was deleted rather than left inert.
- **BOTH HALVES OF THE ARGUMENT THAT DEFAULTED `STACK_HARD` HAVE NOW MOVED, IN OPPOSITE
  DIRECTIONS (WP-11.18).** The merge inverted the SPANS half (the rule removes two rather than
  introducing two); this package inverts the ROOMS half -- on `spec-builder-colonial` the rule
  OFF leaves one under-band room at 11% and the rule ON adds the stair hall at **65%**, 4 sf
  short against **53 sf**. Neither is evidence about the rule, which has not changed in either
  package: what moved both times is the placement the comparison is made against. The `<= 20`
  ceiling was NOT raised to keep the sentence green -- the thing it guarded has happened, so it
  is re-stated as the measurement with the direction named.
  `oq/the-measurement-that-defaulted-the-stacking-rule-has-inverted` carries both halves.
- **BOTH OF THAT QUESTION'S STATED HYPOTHESES WERE WRONG, AND MEASURING THEM WAS THE WHOLE VALUE
  OF RAISING IT (WP-11.17).** It named two mechanisms "worth measuring before anything is
  changed". *`entrance_score` gets no per-element `bounds`* is TRUE AND IRRELEVANT here -- the
  porch stands in the MAIN block, whose element box IS `(0, 0, 45, 37.24)`, and
  `_touches_wall(rect, "S", W, H)` is `y <= tol`, which does not read `H` at all. *A squarer pile
  makes front and rear interchangeable* is marginal reasoning about a CATEGORICAL effect. The real
  causes are two and neither is visible by reading: **the pool held no candidate with the porch on
  the front at all** (0 of 250; `hyphen_anchors` lays the butler's pantry as a full-depth strip on
  the W face and the remaining six rooms never reach y = 0 -- 60 of 250 with that anchor
  suppressed, 159 of 250 with the tags stripped), and **where a mixed pool does exist the charge
  is never read**, because `_key` is `(viol, tot)` and front candidates bottom out at viol 3
  against the back's viol 1 while the ground score preferred the front by 92.3 points. **ONE EXTRA
  OUT-OF-BAND ROOM OUTRANKS A FATAL-TIER ENTRANCE VIOLATION, UNCONDITIONALLY**, which contradicts
  `entrance_score`'s own docstring -- WP-11.8's band-first ruling silently won. That second cause
  is REPORTED and not fixed: stating the front means every candidate has the porch on it, so the
  key is never asked and WP-11.8 stands untouched.
- **THE ENTRANCE FRONT IS STATED NOW, AS THE CORPUS ALREADY STATES A FLANK AND A RING
  (WP-11.17).** `geometry.entrance_anchors` names the one ground room that must stand on it --
  `entrance_faces` stated, `function_class: threshold`, declaring one of the entrance walls, and
  where two qualify the one with a door `to: exterior` -- and `_partial_flank` gives it a
  rectangle of its own DECLARED AREA on that face in three guillotine cuts before the rest is
  sliced. **Six of sixteen plans are reached and `good-02-portico-library-house` is refused BY
  NAME**: its portico and its foyer both declare the entrance wall, neither declares a door
  outside, and the two door into each other, so no door graph breaks the tie either; choosing by
  TYPE would be inventing the answer the record declines to give. Porch-on-the-entrance-front goes
  **0/250 -> 250/250** on the tagged Tidewater and to 250/250 on all six, each anchor drawn at its
  own declared rectangle. **THE ACCEPTANCE TEST IS THE CENSUS AND NOT THE WINNER** -- a winner can
  be right by the luck of one draw -- and the mutation (`entrance_anchors -> {}`) returns the six
  to 0, 246, 150, 118, 105, 212, reproducing the baseline exactly.
  **A FULL-FACE STRIP WAS THE OBVIOUS REUSE AND IS WRONG BY A FACTOR OF THREE**: `flank_slice`'s
  strip spans the whole face, which is right for a hyphen crossing (a wing runs the depth) and
  draws a declared 6 x 12 = 72 sf porch as **45 x 4.95 = 222 sf**, a veranda across the whole
  house. `partition` grew a stated `frac` for the partial branch, because `slice_rect` tiles
  whatever rectangle it is handed with whatever rooms it is handed and a group whose area does not
  match its rectangle is not a smaller room, it is a STRETCHED one.
- **SIX OF SIXTEEN PLANS MOVED AND TEN ARE BYTE-IDENTICAL, WHICH IS THE WHOLE EVIDENCE
  (WP-11.17).** Re-derived per plan on a `git worktree` of the parent commit -- placement digest,
  openings digest, rendered sheet, finding digest and the severity counts. The six that moved are
  exactly the six the selector reaches; `good-02`, the plan it refuses, is unmoved on all four,
  which is the sharpest evidence a refusal is real rather than a silence. Corpus **fatal 156 ->
  153, serious 714 -> 712, minor 1085 -> 1077, over-capacity spans 27 -> 25.**
  **AND THREE PLANS ARE WORSE ON AN AXIS, STATED RATHER THAN NETTED OFF**: `good-03` and `good-07`
  gain two serious apiece, `spec-builder-colonial` gains seven (almost all UPPER-floor churn --
  its porch was already on the entrance front, so the anchor fixes nothing there and only
  re-places), and `good-04` gains a span. **Two plans had the defect and are fixed**
  (`tidewater-georgian-careful`, `good-03`), one improved, three were re-placed with the entrance
  already right.
- **THE TWO ANCHORS GENUINELY COMPETE, AND THREE WAYS OF HAVING BOTH WERE BUILT, MEASURED AND
  REVERTED (WP-11.17).** The loop takes the FIRST anchor that lays and the entrance is laid first,
  so the tagged Tidewater's W hyphen anchor is pre-empted. Doors the placement cannot draw on that
  record: **12** with the hyphen anchor alone (and the house drawn back to front), **18** with
  neither, **23** with the entrance anchor; corpus-wide 223 -> 235, essentially all of it on this
  one plan, and `plan_check` reads one new fatal (`unreachable: butlers`) out of it. The three
  refused routes: letting `partition` decide is INERT (the pantry declares `exterior_walls:
  ["N"]`, its x-bias is exactly 0, and the W slab held it in **0 of 841 draws**); adding the
  anchor's stated direction to that bias did not move it either and cost **6 serious**; putting it
  in that slab OUTRIGHT works and is worse, 672.3 -> 753.5 with serious 55 -> 62 and doors
  23 -> 24. **A pantry laid as a full-face strip down a 16.5 ft slab is a worse room than one the
  guillotine places.** The corpus's own arbiter prefers the entrance across the trade -- serious
  60 -> 55 and minor 111 -> 105 against that one fatal.
- **THE TIDEWATER SPINE IS COULD-NOT-EVALUATE ON THE SEARCH NOW, AND THE CAUSE IS THAT A PORCH IS
  DRAWN INSIDE THE BLOCK (WP-11.17).** The passage stands directly behind its own porch -- the
  sequence the record describes -- and therefore no longer spans S to N, so the axis reader has no
  spine to measure and says so; under the proof it is still `on-centre`. **The placer tiles the
  footprint exactly**, so a porch on the S wall takes that stretch of wall from whatever is behind
  it, where a real Georgian portico projects in FRONT of the block. Same question as
  `oq/an-at-grade-appendage-is-drawn-and-not-judged`, one room over. `could-not-evaluate` is not a
  pass and the guard names which state it expects, so a search that started reading `off-centre`
  again would fail there too.
- **`principal_and_service_score` CANNOT SEE A WING ROOM, SO SERVICE ON THE FRONT GOES UNPUNISHED
  (WP-11.17).** A dependency room at x = -34 satisfies `_touches_wall(..., "W", ...)` (`x <= 0.6`)
  and can satisfy N, S or E for no placement whatever, so each service room is charged a flat 2.0
  for "not at the rear" and the 3.0 for *service ON the front* **can never fire**. That is the
  missing `bounds=` of the open question's first hypothesis under its REAL symptom, and it is why
  `test_composition.py`'s service-room clause stays split by engine while its entry-porch
  neighbour folds back. `geometry_cp._score` states the asymmetry deliberately (*"they measure the
  main block"*), so changing it is its own package.
- **A CEILING THAT RISES IS NOT ALWAYS THE RANKING FAILING, AND THE MESSAGE HAD TO SAY SO
  (WP-11.17).** `test_shape_pins`' band ratchet went 28 -> 31 under an assertion reading *"A RISE
  means the ranking stopped governing"* -- and WP-11.8's key is untouched. A HARD statement removes
  candidates from the pool before the soft key ever runs, so the key still picks the fewest
  violations among fewer candidates. Derived per plan rather than taken as a total: **nine rooms
  joined and six left**, over five plans, which a net of +3 hides entirely -- and one of the six
  that left is `good-04`'s `entry`, the anchor itself, drawn at its declared 6 x 8. The message
  asks for the per-plan derivation now.
- **DRAWING A ROOM AT ITS DECLARED SIZE CAN SURFACE A FAULT THE RECORD ALREADY COMMITS
  (WP-11.17).** The same fault pair moved both shipped plans in OPPOSITE directions: the Tidewater
  porch went 12.93 x 5.73 -> 12.00 x 6.00 and `porch-nobody-can-sit-on` (at-least 6.0) CLEARED
  (serious 29 -> 28), while `spec-builder-colonial`'s went 6.0 deep -> 5.5 and it FIRED (56 -> 57).
  That record declares a **4 x 6** stoop, which fails an at-least-6.0 rule as declared; the old
  placement exceeded it by the guillotine's luck and was hiding it. **Do not recover that number by
  loosening `_partial_flank`'s `module * 0.55` floor** -- that is tuning a constant until a fault
  goes green.
- **FOUR GUARDS LOST THEIR SUBJECT AND ONE WAS A PROXY ALL ALONG (WP-11.17).**
  `_hyphen_fixture()` inherited `entrance_faces` from the shipped record, so the entrance anchor
  pre-empted the hyphen one and four tests about `hyphen_anchors` stopped exercising it -- WP-8.11's
  rule met again, and the fixture drops the field now. `test_facade.py` NAMED the room it drives
  and that room is no longer on the front, which is the same mistake as reading the shipped
  placement one step later; both facade specimens are chosen FROM the reading now.
  `test_stacking.py`'s landing-over-the-well fixture ran out of room (the well is 11.68 x 7.2
  inside a hall of 12.0 x 7.37 -- clear strips of 0.32/0.00/0.00/0.17 ft), so the state is DRIVEN
  rather than the assertion deleted. And `test_composition.py`'s dining-room clause asserted
  *rear-of-centre* for a room declaring **N and W**: it now takes its W wall instead of its N one,
  one declared wall either way, and corpus-wide declared `exterior_walls` not reached is **67 of
  170 before and after**. Report: `docs/reports/wp-11.17-the-entrance-front-stated.md`.
- **AND WP-11.16's OWN REPORT PUBLISHED "did not reproduce" ABOUT IT, MEASURED ON ONE ENGINE AND
  PRINTED WITH NO ENGINE NAMED.** The same trap that cost two numbers at WP-11.8, committed in a
  report whose own Status line tells its reader to re-derive rather than quote. Corrected in the
  report's §VIII rather than silently overwritten.
- **THERE WERE TWO CAUSES IN ONE RECORD EDIT, AND STRIPPING THE TAGS ONLY UNDOES ONE (WP-11.16).**
  Twenty-one guards asserted, directly or through a fixture, that `tidewater-georgian-careful` is
  one rectangle. Stripping `block`/`hyphen` restores the width (63) and the relaxation count (7)
  and does NOT restore the score (**775.2 -> 761.2**) or the `plan_check` digest (**210 -> 212
  rows**), because the dropped `butlers`-`kitchen` door is gone from the record whether or not its
  rooms carry a tag. **Any repair presenting a pin as "restored by stripping" is wrong by a
  measurable amount.** And the four moved rows were DIFFED rather than counted: two are the same
  findings reworded and the real +2 are the wet-room pair, which is
  `oq/the-servicing-layer-does-not-know-about-massing-elements` speaking. A net count hides
  substitutions.
- **A SWEEP THAT ASSERTS "EVERY SHIPPED PLAN IS ONE RECTANGLE" BECOMES A CENSUS, NOT A SKIP AND
  NOT A LOOSENING (WP-11.16).** Four of them. `len(els) >= 1` is vacuous and is what those tests'
  own docstrings forbid; skipping the tagged plan removes the one record that exercises the layer
  at all. **15 one-element, 1 named three-element**, so a seventeenth tagged plan fails them again
  -- which it should, because each one takes a plan out from under `tests/test_elements.py`'s two
  corpus digests. **The census made one half STRONGER**: the integer-origin claim that sweep is
  actually for is asserted on the main block of all sixteen now, and measured, it holds everywhere.
- **AND ONE OF THOSE TESTS HAD NEVER EXERCISED THE BRANCH IT NAMES (WP-11.16).**
  `test_the_lot_cap_is_on_the_built_extent` asserted `elements == 1` and then that the built extent
  equals the footprint width -- **true by construction on a one-rectangle house**, so every
  assertion after the first was a tautology and the gap-exclusion rule its own note describes had
  no test. **The first replacement assertion was an ASSUMPTION and failed**: it required the built
  extent to be strictly less than the bounding box's span, and it is EQUAL, because the three
  elements are contiguous (dependency -34 to -7, hyphen -7 to 0, main 0 to 45). That is right --
  WP-11.9's ruling 2 is that the hyphen is roofed ground -- so **the gap-exclusion half has no
  instance in this corpus and is not asserted**; a test demanding it would drive the layer to
  produce a house that does not exist here.
- **A SPECIMEN CAN RUN OUT, AND DELETING THE ASSERTION THAT NOTICES IS THE WRONG REPAIR
  (WP-11.16).** `spans_no_bay` had no instance left -- all four of the Tidewater's remaining
  ground-front rooms span at least one bay -- so `none_` came back empty and the `for x in none_`
  loop had nothing to run. Deleting `assert none_` leaves every assertion below **vacuously true
  on a corpus with no example at all**. The state is DRIVEN instead, with the untouched rooms
  asserted alongside so one room moved off the facade cannot be mistaken for the rhythm collapsing.
  Two facade tests lost their subject the same way by a number moving the RIGHT direction (the
  passage/facade share went 0.1359 -> 0.2027, INTO its band), which is the failure a bare re-pin
  hides best.
- **THE FIXTURE GUARANTEE IS KEPT AND THE REFUSAL NAMED, NOT RATCHETED (WP-11.16).**
  `fixtures_unplaced == 0` had no ceiling in it; `<= 1` would say nothing about WHICH fixture and
  the next refusal would hide behind this one. `KNOWN_REFUSALS` names the item -- `primarybath`'s
  shower with bench, refused with a full reason naming all four walls it tried -- **and the list
  may only shrink.** CP refuses zero on the same record and nothing left the upper floor (still
  1,621 sf declared), so it is the search drawing badly, not the programme failing to fit.
- **A DIGEST THAT MOVES IS RE-DERIVED PER ENTRY, WHICH IS HOW "the roof changed" IS TOLD FROM
  "the roof's INPUT changed" (WP-11.16).** The roof sweep's own assertion message demands a
  pristine checkout; run that way, **165 of 180 entries moved and that is the expected shape** --
  1 is the tagged plan and 164 are the style sweep built on it as its base, while the 15 unmoved
  are the records with a base of their own. `build/roof.py` and `build/threshold.py` are
  byte-identical across the package, which is the proof. The two corpus digests got the same
  treatment: exactly one of sixteen plans differs, on both.

- **THE DISCLOSURE PUBLISHED A JOIST RUN OVER OPEN SKY, AND THE COUNT NEVER MOVED (WP-11.15).**
  `geometry._disclose_spans` built its element map as `{idx: [every element] for idx in
  rooms_by_level}` — every level, every element — so a house with a ground-floor dependency was
  published with a **30 ft clear span on the UPPER storey of a single-storey wing**, at
  x −37..−7 where that wing has no rooms at all. `spans_over_capacity` takes that map keyed by
  level *precisely* so this cannot happen and says so in its own comment; **the call site did the
  one thing the function it calls forbids in writing.** WP-11.9 had established the rule three
  packages earlier — *an element with no rooms on a level has no walls on that level* — and
  `structure.build_section` and `export_ifc` both obeyed it. `elements.elements_on_level` is the
  one spelling now and all three read it.
- **THE FIX FOR A FALSE MEASUREMENT INTRODUCED A FALSE MEASUREMENT, IN THE OTHER DIRECTION, AND
  AN AUDIT FOUND IT (WP-11.15).** The first draft ended `...] or None`. A level on which every
  room fails `element_of` then handed `spans_over_capacity` a `None`, `structure.wall_lines` took
  its `elements or [(0, 0, W, H)]` default -- the MAIN BLOCK -- and a dependency's own 30 ft
  over-capacity span VANISHED. Reachable at **0.51 ft** of overshoot, because `elements.TOL` is
  0.5 and `_absorb` is documented to grow a room past its element. **The code it replaced got it
  right by accident**, never producing an empty list at all. **And the first FIX of that was
  wrong too**: it tested `if not here`, the all-unresolvable case, when the realistic one is that
  SOME rooms fail -- one stray room can be the last room of an element, the element vanishes, the
  list is still non-empty and the empty test never fires (measured: both of a wing's spans lost,
  no flag). It is `if _stray or not here` now, and an unresolvable level charges EVERY element
  and states `element_membership_unresolved`. **Over-reporting is the only safe direction**: a
  false positive is visible on the plate and in the findings, a false negative is invisible
  everywhere.
- **THE ANTI-DUPLICATION GUARD WAS A TEXT SELECTOR AND A FIFTH SPELLING WAS ALREADY LIVE
  (WP-11.15).** `test_no_module_rebuilds_the_per_level_element_comprehension` matched the source
  substring `" is e "` -- A LOOP VARIABLE NAME WITH A TRAILING SPACE. Three evasions were
  demonstrated: `structure.py`'s own copy wraps the line right after `is e` so the pattern never
  matched the file it policed; renaming `e` to `_el` evaded it; a fresh copy in another module
  passed all eight tests. Its docstring claimed to read the property. **And
  `render_plan.py::_blocks_here` was a live fifth spelling the whole time** -- a hand-rolled
  containment test with its own `0.5` literal, written by WP-11.9 and citing the very rule it
  duplicated -- while the guard reported zero offenders. It reads the AST now (an `element_of`
  call in an identity comparison against an ELEMENT, nested in two loops), narrowed twice: once
  because it convicted `multi_element_disclosure`, which asks the different question "which rooms
  belong to each element", and once because it convicted the `is None` could-not-evaluate test in
  its own package's new code. **A source-text guard cannot see a copy that spells the arithmetic
  out**; the behavioural one -- render a two-element two-level record, assert the upper plate
  draws no dependency ring -- can.
- **TWO RENDERERS, TWO TOLERANCES, AND TWO ROUNDINGS (WP-11.15's audit of WP-11.14).**
  `Sheet.jsx` transcribed the containment test at **0.01 ft** under a comment calling it
  "`build/elements.py::element_of`'s own rule". `elements.TOL` is **0.5** -- fifty times looser.
  Any room 0.01-0.50 ft outside its block was in its element for `render_plan.py` and in NO
  element for the bench sheet, which is the one question WP-11.14 exists to make them answer
  once. **And they rounded differently**: Python writes every `edge_ft` through `round(edge, 3)`
  and the JS wrote the raw float, so a room set back a non-binary fraction gave 32.6 in one and
  32.599999999999994 in the other -- found by a guard written for a different gap. `EL_TOL` and
  `edge3()` are the one tolerance and the one rounding now.
- **A FIXTURE WHERE BOTH BRANCHES RETURN THE SAME NUMBER GUARDS NEITHER (WP-11.15's audit of
  WP-11.14).** Deleting the element-box branch of `_edge_of` outright left Python 9/9 and JS
  17/17 GREEN: the fixture's kitchen fills its element exactly, so the element's face and the
  room's face are both 33.0 on all four walls, and three tests asserting `33.0` differed only in
  an argument that could not change the answer. A room set back 0.4 ft -- inside
  `_boundary_wall`'s 0.6 ft tolerance -- separates them (33.0 against 32.6), and the window is
  not merely moved but RECOVERED. **Choose fixture numbers that straddle the branch**, which is
  WP-10.1's `round(542/22/10) == round(542/36/10)` lesson in a new place.
- **THE COUNT AND THE MARKS WERE COMPUTED BY TWO ELEMENT MODELS, AND CP PASSED NONE (WP-11.15;
  SETTLED AS WP-11.16's PRECONDITION, 14 Sep 2026).** `geometry_cp._score` called `_span_charge`
  with no `elements=`, so on a CP placement `over_capacity` and `charge` were footprint-wide
  while `marks` was per element -- and `plan_check` publishes CP's count beside one finding per
  mark, so `tests/test_span_findings.py`'s `len(findings) == over_capacity` would have gone red
  the moment a tagged plan was CP-solved. **It was not a disagreement, it was a false clear**:
  measured on `geometry_cp._multi_element_fixture()`, `over_capacity` **0** against **1** mark,
  and the mark is a **37.5 ft clear run inside the dependency against its own 24.0 ft
  capacity** -- a record asserting nothing exceeded capacity over a drawing holding a run half
  again over it, which is the OQ 52 family inside the prover's own score rather than an
  inconsistency between two readers. `geometry_cp._build`'s span term has been per element
  since WP-11.11; only the post-solve scoring was not, so the model did not move and the four
  proto hashes in `tests/test_cp_elements.py` are untouched. **It is its own commit and not part
  of the record edit**, because `_finish_feasible` ranks its hard-valid candidates by that score
  and the fixture's winner really moves (polish-from-the-hint -> hard-only phase A, and the
  worst span with it, 37.5 -> 28.25 ft). The shipped corpus is one rectangle everywhere, passes
  `None`, and is byte-identical. **The guard is BEHAVIOURAL and reads both directions** -- a spy
  on `_span_charge`'s `elements=` over the tagged fixture and over the SAME fixture with its
  tags stripped, which is the control that makes it a statement about massing elements rather
  than about one plan; both mutations bite. **It does not close the underlying question**: the
  two numbers now agree by TWO DEFINITIONS OF MEMBERSHIP -- `spans_over_capacity` selects
  geometrically at `EL_TOL = 0.5` because the search hands it rooms with no tag at all, and
  `_disclose_spans` selects by tag -- so the agreement is a property of the placements this
  corpus produces. Driven at 0.6 ft of overshoot the two part in OPPOSITE directions, marks
  1 -> 2 with `element_membership_unresolved` set while the count stays 1.
  `oq/the-span-count-and-the-span-marks-read-membership-two-ways`. Report:
  `docs/reports/wp-11.16-the-prover-that-charged-the-wrong-rectangle.md`.
- **THE DXF DRAWS ITS OWN WINDOWS, TODAY, ON THE SHIPPED CORPUS (WP-11.15's audit).** Measured
  independently rather than taken on report: `export_dxf` draws **16** ground-floor windows on
  `tidewater-georgian-careful` where the sheet draws **15**. It spaces them evenly
  (`t = (k+1)/(cnt+1)`) instead of reading the `positions_ft` `openings.place` wrote, and tests
  boundaries against the FOOTPRINT -- so it will also drop every dependency window once a record
  is tagged. WP-6.4 fixed "a drawing set is ONE building" at the PLACEMENT level; this is the
  same finding surviving in the window path. `oq/the-dxf-draws-its-own-windows`.
  **CLOSED 27 SEP 2026 (the audit of Phase 14, `843b1a3`):** the DXF draws exactly the windows
  `derive_openings` gives the sheet, where it gives them, and says the units it does not draw. The
  unfixed exporter disagreed with the sheet on 8 of 16 plans.
- **THE PHANTOM REPLACED A REAL SPAN RATHER THAN ADDING TO ONE, SO EVERY COUNT WAS IDENTICAL
  (WP-11.15).** The invented 30 ft run at −37..−7 displaced a real 29.9 ft run at 0..29.9:
  `over_capacity` **4**, `len(marks)` **4**, `worst_span_ft` **40.0 ft**, the same three numbers
  whether the code is right or wrong. **A ratchet on the count could not have failed here.** Only
  the CONTENTS differ — and the contents are what `plan_check` names in a finding, what
  `critique` classes as `placement`, and what the plate prints. Every guard in
  `tests/test_elements_on_level.py` asserts WHERE a mark is; not one asserts how many.
- **A SECOND COMPUTATION OF A CHARGED QUANTITY IS A SECOND ANSWER, AND THE DOCSTRING PROMISED
  OTHERWISE (WP-11.15).** WP-11.12's own rule: *"these are the spans `SPAN_W` charged, and a
  second computation could convict a placement on numbers it was not chosen by."* The disclosure
  **was** a second computation — the search builds its own map at `geometry.py:1984` — so the
  record carried a list the placement was not chosen by, under a docstring saying it could not.
  Measured directly: `published == charged` was **False**, `charged == per-level` was **True**.
  The guard asserts equality against the SEARCH's own map, never against a remembered number.
- **FOUR SPELLINGS OF ONE RULE, AND THE ONE WRITTEN LAST WAS THE WRONG ONE (WP-11.15).**
  `structure.build_section` ✓, `export_ifc` ✓, the search's `_span_elements` ✓ (keyed to level 0,
  because the placer reads a `block` tag on the ground level only), `_disclose_spans` ✗. The
  search KEEPS its own map deliberately and that is not a fourth copy: it runs before a record
  exists and holds raw blocks rather than placed rooms, so it is a different input shape.
  Filtering by which elements hold rooms reproduces what it charges exactly, and keeps doing so
  if the placer ever reads an upper tag.
- **A GUARD THAT RUNS ONLY WHERE THE BUG CANNOT OCCUR IS NOT A GUARD, AND THE FIXTURE SAYS WHEN
  IT STOPS BEING THE ONLY ROUTE (WP-11.15).** `len(_els) > 1` is false on all sixteen shipped
  plans, so the defective branch was unreachable and the corpus is BYTE-IDENTICAL across the fix
  (23 span marks over 13 plans, digest `10c5577097b5ec0e`, measured before and after rather than
  asserted). The guards are therefore hand-built records on WP-11.10's precedent, with the
  dependency at **negative x on purpose** — the defect published −37..−7, and a fixture with both
  elements at positive x would let a wrong answer look plausible. And
  `test_the_fixture_really_exercises_the_multi_element_branch` asserted that **no shipped plan
  carries a `block` tag**, so WP-11.16's record edit would fire it and send that reader here.
  **IT DID, ON 14 SEP 2026, AND THAT SENTENCE IS NOW HISTORY**: one shipped plan is tagged,
  `plans/tidewater-georgian-careful.json`, so the byte-identity argument above holds for the
  FIFTEEN that are still one rectangle and the sixteenth is measured per plan instead. The guard
  is kept and re-cut to name that one plan, so a SECOND tagged plan still fires it.
- **`test_shape_pins` FAILS ONE RUN IN FOUR ON THE PRISTINE TREE, AND THE RATE WAS MEASURED
  RATHER THAN ASSUMED (WP-11.15).** A full `check_all` came back `1 of 50 checks failed` and the
  failure was `test_no_room_is_drawn_outside_its_own_band_when_the_pins_hold` on `engine="auto"`.
  Calling that a flake and re-rolling was available and wrong. Sixteen runs of that one test,
  **alternating trees to control for machine load**: pristine `85ba5e0` **2 failures in 8**,
  working tree **2 in 8** — the same rate, with the first pristine run failing. **The
  discriminator is the SOLVER STATUS, not the machine**: it passes on `FEASIBLE — kept polish
  from the heuristic hint` and fails on `OPTIMAL (hard-only) — kept hard-only phase A`, where
  `chamber3` is drawn 315 sf against 208 declared at 1.40 to 1 against a 1.35 band **while
  `downgraded_shape_pins` is EMPTY**. `_absorb` is NOT the grower and that is worth stating
  because it has undone a proof four times and is the obvious suspect: it is called once with
  `ratios=` populated for every non-downgraded room and its `_fits` would refuse 21 × 15 at a
  1.35 ceiling (limit 20.26). **This is not a fifth `_absorb` defect** — the placement it was
  handed was already out of band.
  `oq/a-held-shape-pin-is-not-held-on-the-hard-only-path`, raised with the measurement and NOT
  fixed there, because every plausible fix moves a placement and that package's guarantee is
  that nothing shipped moves. **Do not loosen the `+ 0.02` tolerance to make it green.**
  **AND THE DISCRIMINATOR SENTENCE ABOVE IS FALSIFIED (re-measured 9 Sep 2026 during WP-12.2's
  verification, when a full `check_all` came back `1 of 53 checks failed` on this same
  assertion).** Eight runs alternating trees -- `9aa3a35` before WP-12.2 against the working tree
  after it -- came back **4 failures of 4 on each**, which settles the attribution: the failure is
  not that package's, and `tests/test_cp_elements.py` passed in the same build, so the prover was
  handed a byte-identical model. **But all eight failed on `FEASIBLE — kept polish from the
  heuristic hint`, which is the status this entry calls the PASSING one.** The pin is not held on
  the polish path either, so the slug is narrower than the defect (kept, because ids are stable).
  The convicted population differs with the path -- the hard-only solve convicted `chamber2` and
  `chamber3`, every polish solve convicts `chamber3` alone -- and `downgraded_shape_pins` is EMPTY
  on all eight, which is the entry's central fact and survives. **THE RATE IS A PROPERTY OF THE
  MACHINE AND THE DAY**: 2 in 8 on each tree on 8 Sep, 8 in 8 on each tree on 9 Sep. Quote neither
  as the frequency; what is stable is that the two trees agree.
  **AND ON 15 SEP, 6 OF 6 -- 3 ON EACH TREE, AGAINST A `git archive` OF `840c7f1` WHICH CARRIES
  NEITHER PHASE 13 PACKAGE -- WITH ALL SIX CONVICTIONS IDENTICAL**: `('chamber3', 1.4, 1.35)`,
  the same room at the same ratio against the same ceiling, `downgraded_shape_pins` EMPTY every
  time. A third rate confirms the rate is not quotable; what is new is that the two trees agree
  on the **VERDICT** and not merely on the frequency, which is a stronger attribution than this
  entry had. (The solver status was not captured -- `pytest -q` does not print it -- so which
  path produced it is unmeasured; `chamber3` alone is the polish-path signature this entry
  records, and that is consistency rather than evidence.)
- **WP-11.13's "PROVED OPTIMAL WITH ZERO PINS DOWNGRADED" DOES NOT REPRODUCE (WP-11.15, measured
  while costing WP-11.16).** The tagging that proves — service programme in a west dependency,
  back hall as hyphen, butler's pantry in the BLOCK per its own OQ 59 clause, the redundant
  direct butlers↔kitchen door dropped — gives **OPTIMAL in 8.9 s with 7 wall pins and 1 shape pin
  downgraded**, against a baseline that is **FEASIBLE at the 40 s budget** with 9 wall pins and 0
  shape pins. So tagging buys the PROOF (feasible → optimal, 40.4 s → 8.9 s, objective
  541.2 → 407.8) and costs the Centre Passage's own proportion band. On `heuristic`:
  fatal 8 → 7, serious 65 → 54, minor 83 → 82 — and the one new fatal is `unreachable: butlers`,
  with a severed entrance sequence beside it. **Re-derive these in WP-11.16; do not quote them.**

- **THE PROOF CLOSES ON THE TAGGED RECORD, AND THAT IS THE RESULT RATHER THAN THE SPEED
  (WP-11.16).** Untagged, `engine="cp"` returns FEASIBLE at the 40 s budget on three runs with a
  minor count of 107, 108, 108 -- CP under a wall clock is not reproducible. Tagged, it returns
  **OPTIMAL in 9.5-9.9 s with objective 308.1, 4 downgraded wall pins and 1 shape pin, IDENTICAL
  on three runs**: a CP run that closes is reproducible, and one that spends its budget is not.
  Wall pins 6 -> 4 with not one declared fact touched, which is the diagnosis's own sentence
  measured a second time. The price is the one shape pin, and it is **`L0 pantry`** and not the
  Centre Passage the package predicted. Spans 3 -> 4 (a wing is a second mass with its own floor
  to span) and this plan's worst FALLS 63.0 -> 45.0 ft; `stacks_over` kept 2 -> 3, the landing
  over its stair again, with **no key changed** -- the house is a different shape because 617 sf
  of service programme left the block.
- **THE PREMISE OF THE PACKAGE DID NOT HOLD, AND THE DOOR IS DROPPED ON OTHER GROUNDS
  (WP-11.16).** WP-11.13's ladder said the redundant direct `butlers`-`kitchen` door is what makes
  CP refuse the tagging. Measured on the merged tree: **with the door KEPT the tagging still
  proves OPTIMAL in 9.4 s, objective 308.1, same pins** -- and two minors BETTER (94 against 96).
  The ladder no longer binds because `geometry_cp` refuses to MODEL a door between elements that
  do not abut and says so in `refinements`; the door survives un-modelled rather than as a
  conflict. It is dropped because `rooms/butlers-pantry.json` has said since OQ 59 that in this
  type *"the pantry is in the block and the kitchen is in another building"*, and because with it
  kept **both engines report it permanently unplaced** -- 2 of the 4 unplaced doors on the proved
  placement. A record declaring a door the drawing can never realise is a record that does not
  describe its own house.
- **A DOOR BETWEEN TWO MASSING ELEMENTS IS A MASSING STATEMENT, AND `check_plans`' OWN DOCSTRING
  HAD THE ARGUMENT (WP-11.16).** Doors are TOPOLOGY there and fail the build, so dropping that
  door took `check_plans` to exit 1 against a parti that still declares it. The file had already
  carved out `exterior_walls` one field over -- *"a plan that recasts a room's exposure is making
  a MASSING statement, which decision #3 puts outside a parti's authority ... erasing it to make
  this checker quiet would delete the record's own account of the house"* -- and whether two rooms
  CAN share a door is the same kind of statement. `door-across-elements` is REPORTED and ratcheted
  at 2, with **its own ceiling** rather than joining the exposure count, because one number for
  both would let a new door hide behind a corrected exposure. **NARROW AND MUTATION-CHECKED**:
  only where the PLAN puts the two rooms in different elements; a same-element miss still fails
  (driven by dropping `dining`-`drawing`, exit 1, restored byte-identically).
  **AND BOTH CEILINGS WERE COUNTS THAT COULD NET, WHICH IS THE SENTENCE'S OWN ARGUMENT ONE LEVEL
  DOWN (the audit of 30 Oct 2026).** Recasting `backhall` to E/N (one finding corrected) and
  `library` to S (one added) left the exposure count at 2 and `check_plans` at exit 0. Both are
  identity sets now: `EXPOSURES_REPORTED`, keyed (plan, room, missing walls), and
  `CROSS_ELEMENT_DOORS_REPORTED`, keyed (plan, room, to). This is `WET_FILED_AS_STRUCTURAL`'s rule
  applied to its two neighbours.
- **THE SERVICING LAYER PASSES A WET PAIR ACROSS A 27 FT GAP (WP-11.16).** Tagged with the door
  KEPT, `plan_check`'s servicing layer calls the butler's pantry and the kitchen a wet pair --
  a shared plumbing chase between two buildings. Controlled: with the door dropped it correctly
  reports both as having no wet neighbour, and those two minors are the DOOR and not the tagging.
  It reads the declared door graph and is element-blind, and it was never in
  `not_element_aware`'s list because that list is of PLACEMENT readers.
  `oq/the-servicing-layer-does-not-know-about-massing-elements`.
- **A DUPLICATE JSON KEY IS INVISIBLE TO EVERY READER IN THIS TREE (WP-11.16).**
  `plans/tidewater-georgian-careful.json` carried `"stacks_over"` TWICE on `landing` and twice on
  `upperpassage`, with identical values, since WP-11.6 -- whose entry above says it *"now declares
  the two `stacks_over` claims its own parti had always made"*. It declared them twice.
  `json.loads` keeps the LAST and drops the rest in silence, so no reader was ever wrong, and
  **nothing here could see it**: `jsonschema` validates the PARSED object and every checker and
  test parses first. It surfaced because a git diff showed two lines removed that nobody had
  edited. Swept over the committed tree: **2 in 1,437 JSON files**, both in that one plan.
  `tests/test_duplicate_json_keys.py` is the guard -- a TEST and not a checker, on WP-11.6's
  precedent, so `TOTAL_CHECKS` does not move -- mutation-checked by injecting a real duplicate
  into a real corpus file. **The day the two values DIFFER, the file says one thing and means
  another**, which is *an edit that reports success and changes nothing* one layer down in the
  data.
- **A CORPUS DIGEST MOVED FOR ONE PLAN, AND THE PER-PLAN PASS IS WHAT MAKES IT EVIDENCE
  (WP-11.16).** Both the placement digest (`68b102ff6a724e47` -> `c61e23256e559eb2`) and the sheet
  digest (`373d0116be7cecb8` -> `d148650a79e3a5d1`) had to move. A corpus digest is ONE number
  over sixteen houses and says nothing about which one moved, so both were re-derived per plan on
  a `git worktree` of the parent commit: **exactly one of sixteen differs, on both, and it is the
  tagged plan.** Re-pinning a corpus digest without that pass is a bump wearing a measurement's
  clothes.
- **THE TERRACE IS A NAMED REFUSAL NOW, AND CP HAD ALREADY REFUSED IT (WP-11.16).** With
  `breakfast` in the west dependency its east face looks back across the gap, the both-readings
  rule admits `E` alone, and the intersection with the faces the placement put outside is empty.
  **Measured before publishing it as a cost**: on `engine="cp"` this terrace was ALREADY refused
  with this same code before the tagging -- only the hill-climb placed it, and the shipped sheet
  is drawn on `auto`, which takes the proof. WP-11.10's *"4 placed, 2 refused"* was one engine's
  figure. The edit made the two engines agree.
  `oq/the-terraces-declared-faces-were-written-for-a-house-its-room-has-left`, and do not
  re-author the declared faces to place it.
- **`test_growth_steps_by_two` WENT BLIND A SECOND TIME, AND THE LOT CAP IS WHY (WP-11.16).** Its
  fixture inflates every room by 1.9 to force the growth loop; tagged, that scales the DEPENDENCY
  too, `flank_sizes` widens the wing, the wing eats the 140 ft lot, `lot_maxbay` caps the main
  block and the bay count goes **DOWN** -- 7, 6, 5 at x1.9, x2.5, x3.0 with `grown` empty at all
  three. Coherent, and not that test's subject: bay parity is a question about ONE RECTANGLE, so
  the fixture strips the tags. **A driven fixture must not inherit whatever the shipped record
  happens to declare** -- WP-8.11's rule, met for the third time.
- **THE DRAWING WAS THE SEVENTH LAYER, AND IT TOOK FOUR PACKAGES TO FIND (WP-11.14).**
  WP-11.9 taught six layers below the placer about massing elements; `render_plan.py` and
  `derive.js` were not among them, and drew every exterior opening at `0`/`W`/`H` — the
  FOOTPRINT's edges. On the hand-tagged Tidewater: **2 exterior doors drawn in open space** (by
  12.00 and 8.98 ft) and **5 windows standing on their own element's face dropped as
  "off-footprint"**. Fixed on both sides: `_boundary_wall` / `boundaryWall` take the room's own
  element box from `elements.bounds_index` — **the same reader `openings.py` has used since
  WP-11.9**, so the placer and the drawing answer "which of this room's walls are exterior" with
  one function — and every exterior entry carries `edge_ft`, the coordinate ACROSS the wall.
  Doors 2 → 0, windows drawn 7 → 11. **Found by rendering the sheet and looking at it**, which is
  now seven packages running.
- **`at_ft` MEANT TWO THINGS, WHICH IS WHY THERE WAS NOWHERE TO PUT THE ANSWER (WP-11.14).** On
  an INTERIOR entry `at_ft` is the coordinate ACROSS the wall; on an EXTERIOR entry it is the
  position ALONG it. One key, two meanings, in one returned structure — so the exterior entry had
  no field for the perpendicular and the drawing fell back to the footprint. `edge_ft` is that
  field. **Its fallback is the ROOM's own face and never the footprint's**, which is the whole
  reason the fix is the IDENTITY on a one-rectangle house: all sixteen shipped sheets hash
  `4cfba3a0885ddccb` across it. The interior branch three lines above had been right all along.
- **THE 16 REFUSED WINDOWS WERE 5 DEFECTS AND 11 CORRECT REFUSALS, AND THE SPLIT IS THE
  DELIVERABLE (WP-11.14).** `windows_off_footprint` counts a window whose room the placement put
  inland, which is a real and wanted refusal. Publishing 16 as the defect would have been a
  number three times its true size, in the flattering direction for the fix. Measure which
  refusals stand on the room's OWN element face before calling any of them wrong.
- **THE FROZEN FIXTURE WAS NEVER THE OBSTACLE, AND `--expected-only` IS THE TOOL (WP-11.14).**
  WP-11.13 refused this work because changing `derive_openings`' output shape needs
  `tests/fixtures/sheet_symbols/`'s `expected` rewritten, and regenerating re-solves on `auto` —
  the README measures **825 insertions and 804 deletions on the pristine tree with no code change
  at all**. But `freeze()` re-solves only to obtain the ROOMS; `expected` is derived FROM them
  and the rooms are already committed as contract INPUT. `generate.py --expected-only` re-derives
  `expected` with no solver: **verified as a byte-for-byte NO-OP against the pristine renderer
  before it was used**, and it produced **39 insertions, 0 deletions** for this package. Any
  later package changing a renderer's output shape has this now; do not reach for the full
  regeneration.
- **A MUTATION FOUND THE ONE GUARD THAT MATTERED MISSING, AND THEN FOUND THE REPLACEMENT BLIND
  TOO (WP-11.14).** Six mutations; five bit at once. The sixth — *the drawing ignores `edge_ft`*,
  the single line that put the doors in mid-air — passed every test in the file, because every
  assertion read `derive_openings`' OUTPUT and none read the DRAWING. That is WP-11.10's finding
  one package later in the same file. The replacement (render twice, once with `edge_ft`
  stripped, require the plates to differ) **stripped `exterior` and `windows` at once**, so a
  mutation to the door path alone still moved the plate via the windows: it strips ONE KEY AT A
  TIME now. **And the code was really wrong in the way the mutation exposed** — `_frame` read
  `d["edge_ft"]` while `_door` read a local, so reverting either still moved the other. One
  opening has one face; computing the edge once and handing it to both is what makes the guard
  able to fail.
- **AND A THIRD GUARD PINNED A LITERAL SIGNATURE, IN TWO PACKAGES RUNNING (WP-11.14).**
  `test_both_renderers_read_the_record_and_derive_nothing` asserted
  `"def derive_openings(rooms, W, H, tol=0.6, appendages=None):"` verbatim and its JS twin the
  same way, so adding an argument AFTER `appendages` broke a guard about appendages with a change
  about massing elements. Its own comment already said the property -- *"in the same argument
  position"* -- so it reads the PARAMETER ORDER now (`inspect.signature`, and a regex over the JS
  parameter list), mutation-checked by swapping the last two. With WP-11.13's source grep for
  `">= int(COVERAGE * _eW * _eH)"` that is two in two packages, and the failure modes differ:
  a stale SELECTOR goes quietly blind and a pinned LITERAL fails loudly on an unrelated change.
  The second wastes a reader's afternoon; the first lies. Neither is the property.
- **THE FROZEN FIXTURES CANNOT HOLD A MULTI-ELEMENT CASE, AND BOTH SIDES SAY SO (WP-11.14; the
  first clause of its reason expired at WP-11.16, the conclusion did not).** One shipped plan
  carries a `block` tag now -- but `tests/fixtures/sheet_symbols/generate.py`'s `ROOM_KEYS` does
  not copy `block`, so a regenerated fixture would still hold one element, and the fixture is
  contract INPUT that is never re-solved anyway. When this was written no
  plan in the corpus carried a `block` tag, so every fixture had one element and
  `tests/fixtures/sheet_symbols/` can hold the two renderers to one answer only on the case where
  the defect does not appear. `tests/test_exterior_faces.py` and
  `workbench/app/src/derive.test.mjs` assert the same three numbers on the same two hand-built
  rectangles instead, on WP-11.10's stated precedent. A guard that runs only where the bug cannot
  occur is not a guard.

- **AN EXTERIOR DOOR IS DRAWN ON THE FOOTPRINT'S WALL AND NOT ITS ROOM'S, AND THAT IS A SEVENTH
  LAYER (WP-11.13).** `render_plan.render()` has
  `px, py = (p_, 0.0 if wl == "S" else H) if horiz else (0.0 if wl == "W" else W, p_)` — `W` and
  `H` being the FOOTPRINT's — and `_frame` twenty lines above carries the same two expressions,
  which is why the sill and the glazing float with the leaf. `derive.js` has it too and its own
  docstring states it as intended: *"exterior doors as openings on the footprint edge."* On the
  proved hand-tagged Tidewater that draws **two doors in open space north of the whole building**
  — `backhall` at 42.0 ft against its own face at 30.0, `kitchen` at 42.0 against 33.02. The
  record is right and `openings.place` seated both on their own element's boundary; the drawing
  throws it away, and **the INTERIOR branch three lines up is already correct** and is the model.
  On a one-rectangle house the two lines coincide, so nothing shipped moves.
  `oq/an-exterior-door-is-drawn-on-the-footprints-wall-and-not-its-rooms`. **Found by rendering
  the sheet and looking at it — six packages running.** Not fixed in WP-11.13 because the honest
  form adds a key to `derive_openings`' output in BOTH spellings and
  `tests/fixtures/sheet_symbols/` holds them to one contract against a fixture its own generator
  re-solves on `auto`.
- **AN ELEMENT'S BOX WAS SIZED TO EXACTLY ITS ROOMS AND THEN ROUNDED INWARD, SO IT COULD NOT
  HOLD THEM (WP-11.13).** `dependency_sizes` set `H = need / W` — zero slack by construction —
  and `geometry_cp._element_boxes` then `ceil`s the low edge and `floor`s the high one, which is
  WP-11.11's deliberate ruling so nothing CP proves sits outside the stated mass. `blocks_for`
  centres a dependency on the main block's axis, so its origin is a half-foot and BOTH roundings
  bite. Measured on the hand-tagged Tidewater against a floor of 0.97: **dependency 690 sf of box
  for 701 sf of rooms (1.016), hyphen 105 for 112 (1.067)** — the rooms could not fit AT ALL, at
  any floor. `grid_allowance_ft()` is two quanta per axis, one per inward-rounded edge, DERIVED by
  solving `(W − 2g)(H − 2g) ≥ need` rather than chosen. **The hyphen takes it in DEPTH only**: its
  width is the gap between two masses, a real dimension of the house, and its origin is integral.
- **AND THE COVERAGE FLOOR ROUNDED THE SAME BOX A SECOND WAY (WP-11.13).** The floor computed the
  element's box with `int(round(...))` while containment used `_element_boxes` — one quantity,
  two roundings, so the model demanded 97% of the LARGER be packed inside the SMALLER. On the
  hyphen that is **108.6 sf into a box holding 105: infeasible by construction**, before a single
  declared fact was read, which is exactly why every tagging of that record came back with
  *"the rooms cannot tile any footprint this parti and lot allow, even with every declared
  requirement dropped"*. The engine was right and it was answering a question about arithmetic.
  `elements.integer_box` is the one spelling now, in the leaf both the model and the disclosure
  load. **A conflict core that blames the tiling is the shape this defect makes** — read it as an
  instrument reading before reading it as a fact about the brief.
- **WHAT A COVERAGE FLOOR IS STATED AGAINST DEPENDS ON HOW THE BOX WAS DERIVED (WP-11.13).** The
  main block's box is grown independently by `derive_footprint` until the programme fits, so
  "fill 97% of your box" is a real question about the rooms. A dependency's box is derived FROM
  its rooms, so asking whether they fill it is asking the box about itself — and **the quantised
  answer cannot be made to land: the floor needs the box within 3% of the rooms' area and one
  foot of a 30 ft dependency is 5%.** For a non-main element the floor is stated against the
  rooms' OWN DECLARED AREA, which is the guarantee it was for (rooms may not shrink and leave the
  element half empty) in a form the grid cannot falsify. **`COVERAGE` is unchanged at 0.97**, and
  the question that asked whether 0.97 was the right number for a dependency was aimed one layer
  above the cause.
- **THE CORPUS SAID WHERE THE BUTLER'S PANTRY GOES A FORTNIGHT BEFORE ANYONE TAGGED IT
  (WP-11.13).** WP-11.11 tagged it into the dependency and CP refused; **the refusal was right
  and the tagging was wrong.** `rooms/butlers-pantry.json`'s `must_adjoin kitchen` has carried
  `via: [back-hall, gallery-corridor]` since OQ 59 (24 Aug) with a note saying that in *"a
  Tidewater plantation house … the pantry is in the block and the kitchen is in another
  building"*. **The two crossings are not equivalent and that decides it**: `must_adjoin
  dining-room` is hard with NO `via`, so a pantry in the dependency must cross and cannot;
  `must_adjoin kitchen` is hard WITH one, and the plan already carries `butlers → backhall →
  kitchen` in full. The ladder is the deliverable — butlers in the dependency cores on the dining
  door, butlers in the block cores on the kitchen door, that redundant door dropped proves
  **OPTIMAL in 12.3 s with zero pins downgraded**. **The shipped record is still NOT tagged**:
  that is a record edit moving a shipped placement, and a package doing two things can only be
  reasoned about as one. `oq/the-parti-dissolved-its-own-dependencies`.
- **WP-11.11's "2 OF 16 CROSSING PAIRS" IS 1, AND THE FIRST INSTRUMENT HERE REPRODUCED THE VERY
  DEFECT IT WAS AUDITING (WP-11.13).** The second pair was `breakfast ↔ terrace`, and a terrace
  takes no rectangle (WP-11.10), so it stands in NO element and cannot cross a boundary. The
  sweep written to check this read *no element* as *the main block* — WP-11.9's own rule, broken
  inside the package auditing WP-11.11 — and was corrected by filtering on
  `stacking.takes_a_rectangle`, the way every other reader does, before the number was believed.
- **`capacity_report` REPORTED UNJUDGED AS PASSED TWICE BEFORE IT WAS RIGHT, IN A PACKAGE ABOUT
  DISCLOSURE (WP-11.13).** It returned `fits: true` on an EMPTY SUM — and that was not
  hypothetical: `footprint.blocks` on a placed record carries no room list, so the disclosure's
  first run called every element `rooms: 0, fits: true`. Membership is the geometric join
  (`elements.element_of`) now and an element with no members is `null`. And it judged the MAIN
  BLOCK on the integer grid, convicting it on every heuristic placement — `_snap_fpd` makes the
  footprint integral before any element is built, so a grid figure from an unsnapped record
  describes a box CP never uses. **Both were found by running it, not by reading it.**
- **A GUARD CAN GO RED ON THE RIGHT EDIT, WHICH IS THE SELECTOR FAULT WEARING THE OTHER SIGN
  (WP-11.13).** `test_the_coverage_floor_is_per_element` asserted the literal source string
  `">= int(COVERAGE * _eW * _eH)"` — the very expression carrying the second rounding — so it
  broke on the fix to the defect it was guarding. A guard that reads a selector rather than a
  property can neither survive a rewording nor tell a fix from a regression. Two more in the same
  package pinned a dependency's exact DEPTH as a proxy for the pile rule and for an unplaced
  terrace's area; all three are re-cut against the property they name, none bumped.
- **A MUTATION CAN BITE ONE GUARD AND NOT THE OTHER, AND THE WEAKER ONE MUST SAY SO
  (WP-11.13).** Deleting the depth term from `dependency_sizes` leaves the WIDTH half of the
  allowance in place, and on the tagged Tidewater the actual rounding then loses less than the
  worst case — so the per-plan row still fits and only the arithmetic test
  (`(W − g)(H − g) ≥ need`, the guarantee) goes red. One asserts the guarantee and one asserts
  one plan's luck; both are kept because they fail on different mutations, and the test file
  names which is which so a green row is not read as the arithmetic being proved.

- **THE SEARCH CHARGED A SPAN FOR TWO PHASES AND THE CRITIC HAD NO FINDING FOR IT (WP-11.12).**
  `structure.span_check` has measured the clear span between bearing lines since WP-3.1 and
  `geometry` has CHARGED it since WP-7.4 (`SPAN_W = 20`, mirrored soft in CP) — and `plan_check`
  emitted nothing, so a **60 ft clear run with no bearing line in it** on the Tidewater upper
  floor, against the 20 ft its framing tradition states, got a clean verdict from the validator
  the bench shows, the fidelity score the composer ranks on, the critique and every
  `revision_report`. A quantity a SCORE knows about and a CHECKER does not is invisible in
  exactly the surfaces a person reads. **The finding READS `geometry_report.span_capacity.marks`
  and does not recompute**: these are the spans `SPAN_W` charged, and a second computation could
  convict a placement on numbers it was not chosen by. *Serious rather than fatal* on the
  corpus's own words — `span_check`'s note asks for an intermediate support or an engineered
  member, which is a floor framed differently, not a plan that cannot be walked. Corpus serious
  **685 → 708**, exactly the 23 spans over 13 plans; placement and openings byte-identical.
- **EVERY SPAN COUNT IN THIS CORPUS IS A FLOOR, AND THE COUNT SAYS SO IN FOUR PLACES (WP-11.12).**
  `span_check` reads each wall's `position_ft` and never the `lo_ft`/`hi_ft` extent `wall_lines`
  computes beside it, so a bearing line is credited across the whole plate however short the wall
  runs — the Tidewater upper y-wall at 30.0 runs **20 of the 60 ft** it is credited across. That
  is OQ 98's measurement half, HALF CLOSED and still wanting the ruling it asks for. Publishing
  the reporting half without the caveat would be the OQ 52 family in a new place, so
  `span_capacity.understated` is on the record, inside every finding's own statement, and on both
  plates. **And both plates print the ZERO too**, because *"no span exceeds capacity"* is exactly
  the claim the understatement can make falsely.
- **A `placement` CLASS THAT STRETCHES ITS OWN DEFINITION, SAID IN THE CODE (WP-11.12).**
  `critique._is_placement`'s other five kinds are each decided against something the record
  DECLARES — a door, a stack, a size, a passage width. **A plan record states no wall positions
  at all**, so a clear span has nothing declared to disagree with; it is classed on the other
  half of the definition, that an engine setting really does change it (WP-11.8 roughly doubled
  the count by making rooms squarer, because the only way this slicer creates a bearing line is
  to cut on one), and under CP-SAT `_lever` then honestly says there is no setting left. No move
  answers a span: a move edits the record and cannot ask for a cut.
- **AN UNLABELLED `auto` FIGURE COSTS TWO NUMBERS AND SITS BESIDE A THIRD THAT IS RIGHT
  (WP-11.12).** WP-11.8 published *"over-capacity clear spans 13 → 25 and the worst 40.0 →
  60.0 ft"*. Re-derived on `git archive` checkouts of the commit before it and of it, the
  deterministic pair is **11 → 23** and the worst-span pair was right; `auto` gives 28 on one run
  of the current tree. This file's own standing rule is RATCHET THE DETERMINISTIC FIGURES ONLY,
  and the correction is written beside the original with the engines named rather than into
  WP-11.8's report, which is left as written.
- **A CALL-SITE COUNT THAT READS TEXT COUNTS DOCSTRINGS (WP-11.12).** The guard holding
  `span_check` to one call site in the tree — the point of the one-arithmetic-two-adapters split
  — first counted the string and found three, two of them PROSE in `render_section.py`'s
  docstrings describing what the function does. It walks the AST for real `Call` nodes now. The
  same class as *"a guard that reads a selector rather than a property"*, one layer down: read
  the structure, not the characters.
- **AN ASSERTION CAN STATE A FALSE REASON AND STILL PASS, AND ITS OWN FIRST RUN CAUGHT THIS ONE
  (WP-11.12).** A new test said `plan_check` cannot load `structure.py`; it can and does, lazily
  and inside a try, in the elevation block at the foot of the file, and has since WP-3.2 — and
  the comment in `plan_check` said the same. The reasons the finding reads the record are that
  there is one spelling of the arithmetic and that these are the spans the search was chosen by;
  both are better than the false one. **A test that passes for a reason that is not true teaches
  the next reader the untrue thing.**

- **THE PROVER PLACES A SECOND MASSING ELEMENT NOW, AND THE GUARANTEE IS THE MODEL RATHER THAN
  THE PLACEMENT (WP-11.11).** `geometry_cp` built every room as `x = NewIntVar(0, Wi)` and
  REFUSED a tagged plan; `_element_boxes` is the one reader now and eight statements the model
  made about "the block" are made about the room's own element (containment, the coverage floor,
  a declared exterior wall, a spanning room's through-axis, an exterior door reaching the
  envelope, the bay grid, the span capacity, `_absorb`'s four growth limits). **CP under a
  wall-clock budget is not reproducible, so pinning what it FINDS would pin the machine** — what
  is pinned is what it is ASKED: four `CpModel` proto hashes for both shipped plans in both
  phases, byte-identical across the package (`tests/test_cp_elements.py`). Three guards exist
  only to keep them and each is a CONDITION rather than a branch: `gx0 < ex`,
  `len(els.get(lvl) or []) > 1`, `if base:`.
- **`test_no_new_by_path_loader_outside_modcache` HAS NOW CAUGHT TWO PACKAGES RUNNING, BOTH IN
  THE FULL SUITE (WP-11.10, WP-11.11).** A local `spec_from_file_location` in `appendages.py`'s
  `main()`, and another in `geometry_cp.py`'s new selftest fixture. Each surfaced fifty minutes
  in, and in neither case did a checker, the package's own test file or the app suite notice.
  This file's *"do not reinstate a local loader"* has a test behind it and the test is the only
  thing that reads it. **Run `check_all` whole, not the parts you think you touched.**
- **THE GUARD WRITTEN FOR BYTE-IDENTITY CREATED THE DEFECT IT WAS GUARDING AGAINST (WP-11.11).**
  The containment lower bound first read `if ex:` — *"on a one-rectangle house `ex` is 0 and
  `x >= 0` is already the domain"* — true of the OLD domain and false of the new one, because
  `gx0` is the leftmost element's edge and a west dependency puts it at −34. Every MAIN-BLOCK
  room then had a domain reaching 34 ft west of the house and nothing holding it back: **five
  untagged rooms placed or absorbed in no element at all.** `gx0 < ex` is the honest test.
  **Caught by a probe running `elements.element_of` over every placed room** — not by a test and
  not by reading.
- **AND A MEASUREMENT TAKEN ON THE MODEL WITH THAT BUG REPORTED A PROOF THAT DID NOT EXIST
  (WP-11.11).** The affordability spike reported a tagging as **"SOLVED, OPTIMAL in 13.5 s"** and
  that number was one edit from being the package's headline; it was rooms roaming into negative
  x. With containment enforced the same plan is INFEASIBLE in 1.6 s. *An instrument that cannot
  fail is worse than a test that cannot fail* — and this one produced the FLATTERING number,
  which is the direction that gets published.
- **`_absorb` UNDID A PROOF FOR THE FOURTH TIME (WP-11.11).** CP proved the breakfast room at
  y ≥ 4.95, the west dependency's own south edge; the absorb pass grew it to y = 1.6 — 3.35 ft of
  drawn floor outside the mass it belongs to, in a record that looks exactly like a solved plan.
  It takes `bounds` now beside `caps`, `keepout` and `ratios`, which are the other three. Anything
  that runs AFTER a solve is outside its proof and has to be held to it separately.
- **THE SEARCH REWARDS A TAGGING THE PROVER REFUSES, AND ONE DOOR DECIDES IT (WP-11.11).** On the
  hand-tagged `tidewater-georgian-careful`, `engine="heuristic"` reports an IMPROVEMENT (fatal
  8 → 6, serious 61 → 53) and `engine="cp"` proves it INFEASIBLE in 1.5 s with a minimized core
  of one door — *"Dining Room and Butler's Pantry share a door"*. **That count was published as
  2 of the 16 ground-floor door pairs and it is 1** (corrected by WP-11.13): the second pair was
  `breakfast ↔ terrace`, and a terrace takes no rectangle (WP-11.10) so it stands in no element
  and cannot cross a boundary — the instrument had read *no element* as *the main block*, which
  is the defect the whole of WP-11.9 exists to remove. **And the one real crossing was the
  TAGGING's fault rather than the record's**: `rooms/butlers-pantry.json` has said since OQ 59
  (24 Aug) that in *"a Tidewater plantation house … the pantry is in the block and the kitchen is
  in another building"*. Put where its own record says, the core moves to
  `butlers ↔ kitchen` — whose `must_adjoin` carries `via: [back-hall, gallery-corridor]`, a route
  the plan already holds in full — and dropping that redundant direct door proves OPTIMAL. **Every boundary `blocks_for` can draw through this
  record cuts a declared door**, which is `oq/the-parti-dissolved-its-own-dependencies` measured
  for the first time: a finding about the RECORD, not the engine. So the shipped tags are still
  not authored, and the reason has changed from *the prover cannot look* to *the prover says no*.
  **At the shipped `COVERAGE = 0.97` a second, independent reason binds first** — per-element
  coverage on boxes `dependency_sizes` sizes to exactly their rooms' areas is an exact cover, and
  the core is the tiling rather than the door; below 0.97 the door surfaces.
  `oq/the-coverage-floor-is-an-exact-cover-per-element`. Quote both, and never lower the floor to
  make a refusal go away.
- **TWO SOFT TERMS COULD HAVE DECIDED A PLAN CANNOT BE BUILT (WP-11.11).** `AddModuloEquality`
  truncates toward zero, so the bay-snap term's `[0, bay-1]` remainder domain is INFEASIBLE on a
  negative edge — a scoring preference silently refusing a house. The edge is shifted by whole
  bays first, so the grid's own phase is untouched. And the span-capacity term drew grid lines
  across the gap between two detached elements, which is WP-11.9's `structure.wall_lines` defect
  arriving in the objective. Both found by running, not by reading.
- **A PACKAGE'S OWN GATE CAN BE A CONSEQUENCE OF A READING NOBODY RE-EXAMINED (WP-11.10).**
  `PLAN-OF-ACTION.md` gated the terrace on
  `oq/the-proving-engine-cannot-place-a-second-massing-element` because the plan file called an
  at-grade appendage *"a third massing role"*. The CP refusal keys on the room's `block` TAG
  (`geometry.py:2399`, `is_block_tag`), not on `footprint.blocks`, so a pass that writes no tag
  never reaches it. **Ruled 7 Sep 2026: an at-grade unroofed appendage is NOT a massing element**
  — it is a plan-level record on `plan.threshold`'s precedent, the question stays open and still
  gates the dependency tags, and the gate cost nothing because it was read before it was obeyed.
- **THE ROOM KEEPS NO `geometry`, AND THAT IS THE WHOLE MECHANISM (WP-11.10).** `build/
  appendages.py` places the terrace OUTSIDE the block and writes the rectangle to
  `plan.appendages`, never to the room. Three filters already in the tree then stay blind BY
  CONSTRUCTION — `structure.wall_lines` filters `r.get("geometry")`, `plan_check`'s
  `rooms_unplaced` filters `takes_a_rectangle`, `geometry._record_prep` filters `is_placed` — so
  WP-11.9's six taught layers are not reopened for one rectangle. **Writing the rectangle onto the
  room would be invisible: the drawing would look identical**, and a test mutating it red is the
  only thing that catches it. The stated cost is that the drawn rectangle is held against no band:
  `oq/an-at-grade-appendage-is-drawn-and-not-judged`.
- **THE DOOR WAS SEATED AND THE SHEET SAID IT COULD NOT BE DRAWN (WP-11.10).** With the terrace
  placed and the door in the record carrying a wall, a position and a hinge, BOTH plates went on
  printing it under *"N DECLARED DOOR(S) WITHOUT A DRAWABLE OPENING"* — `good-02`'s schedule named
  `FAMILY–TERRACE` outright. `render_plan.derive_openings` builds `idx` from rooms carrying
  `geometry`, and an appendage's room deliberately carries none, so the lookup missed and fell into
  *"the other room is not placed on this level"*. **The record said seated and the drawing said
  undrawable** — WP-6.1's own finding, arriving through the door this package had just opened. Both
  spellings take an `appendages` argument now (`derive_openings` and `derive.js::doors`, same
  position), and the plates read 14 → 13 and 6 → 5. **Guarded by a HAND-BUILT pair in each language
  rather than through `tests/fixtures/sheet_symbols/`**, because that fixture's generator re-solves
  on `auto` (its own README) and regenerating it for this branch is eight hundred lines of solver
  noise round two rectangles. **And the first guard could not fail**: a test reading
  `derive_openings` directly stayed green with `render()`'s call site reverted, so it reads the
  rendered plate's schedule instead — the number a person actually sees. **Nothing in the suite
  could have caught it and looking at the sheet did**; that is six packages running.
- **THE PASS RUNS FIRST, BECAUSE `_place_interior` DOES (WP-11.10).** `entrance_pass` (WP-11.4)
  runs LAST because it reads placed doors; the appendage pass runs BEFORE the level loop because
  `_place_interior` is the first pass inside it and an appendage derived afterwards could never
  seat the door it exists for. Two at-grade passes, opposite ends of `place()`, for opposite
  reasons. `_rect` is deliberately unchanged and the rectangle is threaded into that ONE reader on
  WP-11.9's `bounds=` precedent — six other call sites must go on seeing a terrace as unplaced.
- **`exterior_walls` MEANS TWO DIFFERENT THINGS ON AN OUTDOOR ROOM, AND THE FIGURE IS THE
  INTERSECTION (WP-11.10).** `tidewater-georgian-careful`'s terrace declares E, N and S, which can
  only be *the free faces* — a rectangle cannot be attached on three sides. `good-02`, `good-04`
  and `good-07` each declare exactly one, which reads as *the side of the house it is on*.
  **Neither reading resolves the six records on its own**: the free-face reading turns one declared
  wall into three candidates and the side-of-the-house reading turns three into three. Both admit
  `w` exactly when `w` is declared and `OPPOSITE(w)` is not, and that one line is what is taken —
  WP-11.4's *"three statements of one depth, the figure is the intersection and never an average"*
  one layer up. Intersected then with the faces the placement put outside (`elements.
  boundary_walls`); unique, or UNJUDGED. **4 placed, 2 refused by name and neither patched.**
- **ONE FATAL CLEARED, TWENTY-SEVEN CREATED, AND THE 27 WERE ALREADY TRUE (WP-11.10).** Seeding the
  reachability walk's `outside` from a placed, at-grade, unroofed appendage clears
  `drawn:breakfast` on the Tidewater plan (its own `unreachable` count 9 → 8) and turns **three
  COULD-NOT-EVALUATE verdicts into 27 `unreachable` fatals** — `good-02` 7, `good-04` 10,
  `good-07` 10 — because **those three plans have NO placed exterior door at all** and the walk had
  nowhere to start. Their whole report of that was one `info` line. fatal 136 → **162**, serious
  681 → 685, info 167 → 164, refused doors 243 → 236: **27 created against 1 cleared, which is the
  net +26**, and both halves are quoted because the net alone hides which way either went.
  **Read it as three plans becoming judgeable, not as 27 new defects**; and because ten fatals with
  one cause is a report a reader has to reconstruct, the cause gets its own finding beside them
  (`outside-is-only-an-appendage`), on those three plans and not on the Tidewater plan, which has a
  front door as well.
- **THE TIDEWATER FATAL HAS TWO CAUSES AND THE TERRACE IS ONE (WP-11.10).** `breakfast` declares
  two doors and both were refused: the kitchen one for want of a shared wall (the placer's, at
  x 0–20 against x 47.5–60, untouched here) and the terrace one because the terrace had no
  rectangle. **Placing the terrace removes the second reason only.** Any report saying this package
  cleared that fatal by seating a door is wrong; it was cleared by the reachability ruling above.
- **TWO EXISTING GUARDS CAUGHT THIS PACKAGE, BOTH FIFTY MINUTES INTO THE FULL SUITE
  (WP-11.10).** Neither appeared in a checker, in the package's own test file or in the app
  suite. `test_ingest.py::test_provenance_validates_and_gates_method` pins the CURRENT plan
  schema version and **caught the bump a seventh time** — its own comment records the sixth in
  the same words. And `test_modcache.py::test_no_new_by_path_loader_outside_modcache` caught a
  local `spec_from_file_location` inside `build/appendages.py`'s `main()`, which is this file's
  own standing trap with a test behind it; **the `main()` was removed rather than routed through
  `modcache`**, because every other leaf in `build/` carries no CLI at all and the pass's whole
  output is already on the record. **Run `check_all` whole, not the parts you think you touched.**
- **THREE NEW GUARDS COULD NOT FIRE, AND ALL THREE WERE BRANCHES THE CORPUS CANNOT REACH
  (WP-11.10).** The `roofed` refusal (no record says `within_footprint: false` AND `roofed: true`),
  the `no-depth`/`no-run` refusals (every terrace record states both figures) and the run clamp
  (none of the four asks for more run than its face has). Each is a real guard against a record
  this corpus does not yet have, so each got a synthetic fixture proving it bites — deleting them
  would have been the other honest answer and leaving them green is not. **Nineteen mutations were
  run and every one now bites.** A fourth assertion was written wrong and died on its own first
  run: a whole-file check that `render_plan.py` never mentions `exterior_walls`, which it
  legitimately does for the openings it derives — a guard that could only ever be deleted.

- **SIX LAYERS READ THE MAIN BLOCK AS THE WHOLE BUILDING, AND ALL SIX ARE TAUGHT NOW
  (WP-11.9).** `build/elements.py` is the ONE reader of which massing element a room stands in —
  a LEAF, on `stacking.py`'s precedent, because `geometry.py` loads `plan_check.py` and
  `structure.py` loads `geometry.py`, so the six sit on three rungs of one import ladder.
  **Four rulings, taken 5 Sep 2026 before any code**: per-element envelope with the union
  reported beside it; the lot cap on the BUILT EXTENT, elements only, gap excluded; a hyphen is
  an element and abutment is a constraint; `touches` is measured against the room's own element's
  face (*exterior is exterior* — a face across a gap is exterior too and is counted separately as
  `faces_across_a_gap`). Measured on a hand-tagged Tidewater, one layer at a time: outward
  openings on their own element's real faces **18 → 23** and refusals 11 → 6 (five AUTHORED
  windows recovered from *"the placement puts this room on no such boundary wall"*); exterior
  walls **4 → 12** on the ground and **4** upstairs; unsupported upper wall lines **20 → 27** on
  one record with only the instrument changed; built extent **97 → 77 ft**; rooms reaching no
  exterior wall **8 → 1**; one IFC slab per element per storey. **A room in NO element is
  unjudged, never assigned to element zero** — defaulting there is the defect itself.
- **THE GUARANTEE IS BYTE-IDENTITY, AND IT IS HOW THAT PACKAGE IS READ (WP-11.9).** Every plan
  in this corpus is one rectangle, so teaching six layers a new concept must be invisible on all
  sixteen: placement, footprint, openings, fixtures, furniture and the corpus findings are all
  unchanged, hashed on a `git archive HEAD` checkout before and the working tree after.
  `geometry_report` is deliberately NOT hashed — it grew `lot_extent`, which is the disclosure.
  **A package that teaches six layers and moves a shipped placement has done two things and can
  only be reasoned about as one.**
- **A DEFINITION CAN LAND TWICE AND THE SECOND ONE WINS (WP-11.9).** Rewriting
  `multi_element_disclosure` left TWO `def`s in `geometry.py`, new above old, and Python took the
  last: the record went on carrying `not_element_aware: [openings, structure, …]` under a
  docstring explaining all six had been taught, while the edit had unambiguously landed and
  re-reading the function's text showed the new words. This file already says *assert that an
  edit landed and then re-read the file*; the corollary is **assert that it landed ONCE**. A test
  counts the definitions.
- **THE MAIN BLOCK WAS SIZED FOR ROOMS THAT GO IN THE DEPENDENCY (WP-11.9).** `derive_footprint`
  summed EVERY ground room into `need`, so a tagged plan got a full-programme main block AND a
  dependency beside it — 3,106 sf of floor for 2,405 sf of rooms, and a 97 ft extent on a 60 ft
  house. `blocks_for`'s own docstring has always said a dependency is sized from its own rooms
  *"never from a share of the main block's"*; this is that sentence applied to the OTHER side of
  the same rule, and it was missing. `dependency_sizes` is the one spelling both readers take.
- **AN ELEMENT WITH NO ROOMS ON A LEVEL HAS NO WALLS ON THAT LEVEL, AND THE FIRST VERSION DID NOT
  SAY SO (WP-11.9).** Handing every level all three elements gave the UPPER storey a dependency
  envelope with nothing inside it — 12 exterior walls over 0 dependency rooms, phantom structure
  of exactly the kind the package removes, one level up. Caught by reading the counts PER LEVEL
  rather than in total. `export_ifc`'s slab loop takes the same rule.
- **THE ABUTMENT CONSTRAINT IS INERT ON EVERYTHING THE PLACER PRODUCES, AND SAYING SO IS THE
  DELIVERABLE (WP-11.9).** `oq/a-massing-element-is-placed-and-nothing-below-the-placer-knows-it`
  records a hyphen missing its neighbour by 0.64 ft with both doors unplaced. Tried at five
  hyphen depths on a hand-tagged Tidewater and on a composed `five-part-palladian` with FIVE
  elements: the count is zero every time, and deleting the new ranking term changes no outcome
  anywhere in the tree. `blocks_for` clamps the hyphen's depth to the dependency's
  (`hh = min(H, …)`) and centres all three on one axis, so a shared wall exists by construction.
  It shipped as a **guard against a regression in `blocks_for`**, the test says that in its own
  name, and the detector is proved to bite on a hand-built record — because a term that cannot
  fail is worse than no term.
- **TAGGING THE SHIPPED RECORD IS NOW AN IMPROVEMENT AND IS STILL REFUSED (WP-11.9).** With the
  six layers taught, hand-tagging `tidewater-georgian-careful`'s service rooms as a dependency
  gives fatal **9 → 6**, serious **61 → 53**, relaxations 8 → 6, rooms outside their own band
  **6 → 2** — where WP-10.1 measured the same tags TREBLING the fatals. It is not authored
  because `geometry_cp.py` builds every room as `x = NewIntVar(0, Wi)` and REFUSES a
  multi-element plan, so the tag would trade one of the two plans this corpus PROVES for a
  searched one. That is a precondition, not a cost:
  `oq/the-proving-engine-cannot-place-a-second-massing-element`, and WP-11.10 is gated on it too.
- **THE RENDERERS WERE AHEAD OF THE STRUCTURE LAYER FOR TWO PHASES (WP-11.9).**
  `render_plan.py` has drawn the exterior envelope PER ELEMENT since WP-11.1's poché, one ring
  per element with its index on every band, while `structure.wall_lines` still swept every room
  into one envelope and `plan_check` convicted a dependency room of reaching no exterior wall.
  The drawing, the structure layer and the critic each held a different answer about one wall.
- **AND THE THIRD INSTANCE OF THE SAME DEFECT WAS FOUND BY LOOKING AT THE SHEET (WP-11.9).**
  `structure.build_section` and `export_ifc` were both given "an element with no rooms on this
  level has no walls on this level", each caught by reading a COUNT. The renderer had it too and
  publishes no counts: the tagged sheet's UPPER plate carried a **30 ft poché rectangle enclosing
  nothing**, an envelope around no rooms, which says the house has a storey it does not have. It
  was invisible to 1,675 tests and obvious in one screenshot. All sixteen shipped sheets hash
  byte-identical across the fix. **Render the sheet and open it** — that is now five packages
  running where it found something nothing else did.
- **THE SEARCH RANKS THE BAND ABOVE ITS OWN SCORE, BECAUSE IT CANNOT REFUSE TO PLACE (WP-11.8).**
  `SHAPE_W = 6.0` charged a room drawn past its own proportion ceiling and a candidate won while
  paying it — the flat-12 width charge in a second place. Measured: **77 of 219 placed rooms, 35%,
  drawn outside their own band** on the search, worst a dining room at 5.0:1 against a ceiling of
  1.8. **Rejection was never available and that was measured before it was written**: over 250
  slicings of the Tidewater ground floor the distribution of out-of-band rooms runs 3 to 10 and
  **ZERO conform**, so "hard" in an engine with no conflict set means the band is the FIRST KEY of
  the acceptance and the score the second. Corpus-wide 77 → **30**, serious 745 → 681, minor
  1031 → 992, and rooms under their own AREA floor 15 → **13**. **The span-charge prune had to be
  tiered with it** — `if part >= best["_raw"]: continue` across violation tiers would skip a
  candidate with fewer rooms out of band for scoring worse, and the first key would not be a key.
- **AND THE KEY HAD TO COUNT THE BAND IN BOTH DIRECTIONS, WHICH A WP-7.4 GUARD FORCED (WP-11.8).**
  Shipped as the proportion CEILING alone it took under-band rooms **15 → 21** and put
  `spec-builder-colonial`'s dining room back at 87 sf against a 122 sf floor — undoing WP-7.4,
  and caught by the assertion WP-7.4 had left behind saying in as many words *"the dining room is
  under band again … something has undone that"*. **A ranking that honours one band by breaking
  the other is not the room's own record winning; it is one term winning.** Counting both
  (`band_violations` + `under_band`, the same reader the report uses) costs two rooms over their
  ceiling and about 7% of the search's wall clock, and buys eight under their floor — better than
  the BASELINE as well as the intermediate. The intermediate is kept in the code comment because
  it is a correct measurement of a wrong key, and anyone deleting the area half reproduces it.
- **AND THE SAME GEOMETRY HAS A STRUCTURAL PRICE NO CRITIC LAYER REPORTS (WP-11.8).**
  Over-capacity clear spans **11 → 23 and the worst 40.0 → 60.0 ft**; relaxations 64 → 86.
  (**The pair published at the time was "13 → 25" and it was an unlabelled `auto` reading.**
  Re-derived by WP-11.12 on `git archive` checkouts of the commit before WP-11.8 and of WP-11.8
  itself, `engine="heuristic"`, the deterministic pair is 11 → 23; `auto` gave 28 on one run.
  The worst-span pair is right. This file's own rule is RATCHET THE DETERMINISTIC FIGURES ONLY,
  and this is what an unlabelled one costs.) A
  squarer room puts fewer cuts on the bay module, and **the only way this slicer creates a bearing
  line is to cut on it** — which is WP-7.4's own mechanism running backwards (its span term pulled
  cuts ONTO the grid and took relaxations 9 → 7). The 20 ft capacity and `bearing_lines`' 0.75 ft
  tolerance are UNTOUCHED, which this file forbids moving. **`plan_check` has no span finding at
  all**, so none of these twelve reaches a sheet or a critique — OQ 98 — and the cost is disclosed
  in WP-11.8's report and nowhere else. Recorded as a real argument against the ranking rather
  than netted off against what it buys.
- **THE COST IS SIXTEEN FATALS AND THE MOVE REGISTRY IS WHAT SETTLED IT (WP-11.8).** fatal
  113 → 136, and **every one of the twenty-three is `unreachable`** — adjacency (38) and fault (17)
  fatals do not move. A squarer room shares less wall, so its declared doors lose their run. **A
  door-seating count was built and ranked FIRST to protect the more serious fact, and measured
  worse on every axis at once**: 68 out of band, 131 fatal, 780 serious — because it is a PROXY
  for the drawn layer's rule (which seats openings through `openings.place`, reading walls and
  obstructions) and not the rule. Optimising a proxy optimises the proxy; it was deleted rather
  than reported, so nothing reads it as the drawn layer's own number. **What settled the trade is
  what the corpus can DO with each defect**: all 81 `unreachable` fatals carry `adjacent_placed`
  (re-derived after the key changed, not carried over), so `critique._intended_move` answers every
  one with `add-the-grammar-door`, while `drawn-proportion-above-band` returns None — no move
  exists. 49 defects nothing can fix, traded for 23 the loop is built to clear.
  **AND THE SECOND HALF OF THAT SENTENCE WAS FALSE FOR ELEVEN DAYS, IN FOUR FILES (WP-13.9).** It
  read "so `critique._intended_move` answers every one with `add-the-grammar-door` and the
  revision loop runs by default". The EVIDENCE half is exact — 10 of 10 on the Tidewater plan
  re-derived. The CONSEQUENCE half described a tree nobody had: `classify` tests `_is_placement`
  BEFORE it asks `_intended_move`, and that function returned `engine != "cp-sat"` for
  `unreachable`, so on the only engine that produces these fatals in bulk the move was never
  offered and the loop converged with nothing to do. Measured: all 10 classed `placement` with
  lever `search-harder`; relabelled `cp-sat`, 9 `actionable` and 1 `architect`. **No test pinned
  the class** — `tests/test_critique.py` asserted `adjacent_placed` is a LIST — which is why a
  sentence about a counterfactual survived four files and an adversarial audit. Ruled and closed
  19 Sep: a stranded room with a placed neighbour is answerable on either engine.
- **TWO BUDGETS, BECAUSE ONE NUMBER WAS SERVING TWO CALLERS (WP-11.8, ruled 5 Sep).**
  `BUDGET_BATCH_S = 40.0` is `solve()`'s default — `check_all`, `corpus.drawing()`, the CLI, the
  reference plans, where a proof is worth waiting for. `BUDGET_INTERACTIVE_S = 25.0` is passed BY
  NAME by `workbench/server/evaluate.py` and `mcp_server/core.py`'s `place_plan`, the routes the
  infrastructure audit measured as the whole server's bound with a person waiting behind a 400 ms
  debounce. **`spec-builder-colonial` is CP-solved again at the batch budget**, FEASIBLE in
  40.7 s with 0 rooms outside its band — it had been falling back to the search since WP-11.7 by
  five seconds. Raising the batch number is cheap; raising the interactive one is not.
- **THE FURNITURE RATCHET MOVED FOR THE THIRD TIME AND THIS ONE IS AN IMPROVEMENT (WP-11.8).**
  86/70 → **65/65**. WP-11.3 moved that pair because the CATALOGUE was corrected, WP-11.6 because
  the PLACEMENT moved, and WP-11.8 because the placement got BETTER — twenty-one short-axis and
  five long-axis shortfalls stop existing. Which is Lucas's own opening complaint of Phase 9
  (*"the breakfast room is drawn 7.0 x 27.0 and cannot take its table"*) answered from the placer
  rather than from the furniture layer. **Three moves, three different causes, one number**:
  re-derive which layer moved it every time.
- **A FURNITURE RECTANGLE WAS JUDGED AT FULL PRECISION AND WRITTEN ROUNDED (WP-11.8).**
  `_overlaps` and `_inside` tested the computed rectangle and the record wrote `round(v, 3)`, so
  two hall chairs computed to abut a coat closet exactly were WRITTEN 33.574 against 33.573 — a
  thousandth of a foot of overlap, in the record, on a sheet, latent since the pass was written
  and exposed only by a placement that moved. `furniture.to_record()` rounds ONCE, BEFORE the
  collision and containment tests, so what is judged is what is written; the chairs are a named
  refusal now instead of a drawn collision. **That file's own WP-7.4 note two functions below is
  the same defect one step earlier** (position and extent rounded to different precisions, with an
  outside-the-room guard loosened enough to hide a real 0.04 ft error). Round at the boundary of
  the record, not after it.
- **FOUR GUARDS PINNED AN OUTCOME THE PLACER IS FREE TO CHANGE, AND EACH SAID SO IN ITS OWN
  COMMENT WHILE DOING IT (WP-11.8).** A fixture test required `spec-builder-colonial`'s
  primary bath to use two walls — the bath is drawn 20.00 × 12.44 now instead of 9 × 18 and one
  wall holds all four fixtures honestly. A refusal test required some refusal to state a figure —
  every refusal on the Tidewater plan is "no shared wall", which states none. A stacking test
  required `landing-off-well` to fire — it hangs off the KEPT list by design, and the landing is
  drawn clear. Two more required `spec-builder-colonial` to flag an over-capacity span, and it
  has none now (21 wall lines, 13 bearing, 0 over) while the corpus has 25 — **and that pair is
  the one to read twice, because the honest fix looks exactly like the forbidden one**: the
  capacity and the tolerance did not move, the plan got better and the corpus got worse, and both
  halves are pinned so a regression in either direction shows. **All of them failed on placements
  that had got better.** Each is rewritten against
  the BEHAVIOUR: a synthetic 9 × 14 ft bath no placement can outgrow, a COULD-NOT-EVALUATE skip
  with a pair-wise guard so both plans cannot go quiet at once, and a landing moved onto its stair
  by hand into the strip clear of the well. A fourth was retired outright — an assertion that the
  worst under-band room is ≥20% short is a FLOOR on how bad the engine is, and it is 6% now; it is
  a ceiling instead, failing on a regression and not on an improvement.
- **A NUMBER READ OFF THE DELIVERABLE IS NOT A MEASUREMENT OF THE CHANGE (WP-11.8).** The new
  sheet was rendered and looked at, which is this repository's own highest-yield technique — and
  the Tidewater upper passage is drawn 26′-10″ × 20′-1″, **539 sf against a declared 360**. Read
  beside the record that is damning, and the report very nearly went out saying the first key had
  bought shape with area. **It was 587 sf before**, at 2.74 : 1; it is 539 sf now, at 1.34 : 1 —
  the package REDUCED an overrun by 48 sf and halved the aspect. Corpus-wide the same way: rooms
  drawn a tenth or more off their declared area **164 → 148 of 231**, the BEFORE re-derived on a
  `git archive HEAD` checkout rather than remembered. Looking at the sheet finds a defect; only
  running the old code on the same plan says whether the change caused it. **Both halves are
  required, and this one was nearly published backwards.**
- **AND THE ROOM THAT LOOKS WORST ON THAT SHEET IS CONFORMING (WP-11.8).** The Tidewater ground
  passage is drawn 9.9 × 40.1, **4.05 : 1**, and `band_violations` counts it as inside its band —
  `rooms/centre-passage.json` states a ceiling of 5.0, which is the corpus's own reading of what a
  passage is. The key does what the corpus says, including where the corpus is permissive; do not
  read a long circulation room as evidence the ranking is not working. `centre-passage` states its
  band and is JUDGED; a type that states none (`ASPECT_FALLBACK`) is not counted at all, which is
  *unjudged is not passed* and not a silent pass.
- **TWO AUTHORED FACTS COULD NOT BOTH BE HARD, AND CLAUDE.MD HAD SAID WHICH ONE WINS SINCE
  WP-2.2 (WP-11.7).** CP held every room's declared `exterior_walls` as a pin. WP-11.7 added the
  room record's own `dimensions.proportion` band as a second hard pin and the model went
  INFEASIBLE at every footprint to ten bays. Measured: **band held + all 22 wall pins released →
  OPTIMAL; band held + pins held → INFEASIBLE**, and the ladder gives up 14 or 15 of the 15 shape
  pins at EVERY coverage floor from 0.97 down to 0.60 — **so coverage and packing are not the
  blocker** and `oq/the-placement-carries-no-wall-bands` is not what is in the way. The first
  conflict core says it in three literals: the Back Hall's declared N wall, its declared S wall,
  and its 7 × 16 ft programme — a room declaring an opposite pair must span the 40 ft depth, and
  at 112 sf that is 2.8 ft wide against a band of 5. **The entry six hundred lines below has
  carried the answer all along** — *"exterior_walls are aspirations, not rectangle edges … they
  are weights, at the 14 points `exterior_score` charges. Do not promote them to constraints"* —
  and `geometry_cp.py` promoted them from the day it was written. **Ruled 5 Sep: the band
  outranks the pins**, and a released pin keeps its 14 points in the objective, which is what
  that entry always said it was worth. Measured on `auto`: **serious 79 → 56, stacks kept 0 → 3
  of 5, no room outside its own band** (the worst had been a 13 × 16 ft bedroom drawn 45 × 7),
  and the passage 22 × 19 → **9 × 40, spanning again**. **Not one plan in the corpus has a shape
  pin downgraded** — the band is holdable everywhere it was tried; only the wall pins could not
  co-hold with it. **RATCHET NONE OF THESE**: they are `auto` figures and `auto` is not
  reproducible under a wall-clock budget — two runs of the unchanged baseline gave serious 79 and
  75 on this plan. The heuristic is untouched by the package and its figures are the
  deterministic ones.
- **`_RANK` IS THE LADDER NOW, AND A ROUND RELEASES THE WHOLE OF A RANK (WP-11.7).** It read
  `[key for _t, k, key in core if k == "wall" and key]` — one kind, hard-coded — so any
  requirement added after it was either un-downgradable (taking the placement to INFEASIBLE) or
  soft, which on this plan means INVISIBLE: `_finish_feasible` keeps the hard-only phase A
  placement whenever the polish times out and the objective never runs. `_RANK = ("wall", "axis",
  "shape")`, lowest authority first. **Whole-rank release is measured, not lazy**: downgrading
  only the cored pins needs EIGHT rounds and the intermediate states are the expensive ones —
  at a 6 s per-round cap round 2 returns UNKNOWN and the ladder never converges inside any
  bench-sized budget. `_reinstate` already exists to win back an over-release ("a solver core is
  SUFFICIENT, not minimal") and wins one of 22 back in budget. **`downgraded` now holds keys of
  two ARITIES** — `(level, room, wall)` and `(level, room)` — and three readers unpacked three
  names from every one; `_reinstate`'s own label would have raised IndexError inside the
  reinstatement pass. Split by arity, never by position, and both kinds are on the record.
- **`_absorb` UNDID A PROOF FOR THE THIRD TIME (WP-11.7).** CP proved every room inside its band;
  the post-solve absorb pass grew three straight back out of it — **library 1.69 against a
  ceiling of 1.6, powder room 2.66 against 2.2, a closet 4.21 against 4.0**, all with their pin
  still HELD. That function's docstring already recorded the same defect twice (a 2.8 sf linen
  press stretched to 8; OQ 55's upper room grown across a courtyard). It takes `ratios` beside
  `caps` and `keepout` now, and a room whose pin was RELEASED is deliberately absent from it.
  **Found by a test on its first run, not by reading.** Anything that runs AFTER a solve is
  outside its proof and has to be held to it separately.
- **THE OBVIOUS CP SPEED-UP IS 1.7x SLOWER, AND THE MEASUREMENT THAT SAID SO NEARLY DIDN'T RUN
  (WP-11.7).** `max(w,h) <= c * min(w,h)` is exactly `w <= c*h AND h <= c*w`, needs no
  `AddMaxEquality`/`AddMinEquality` pair, and reads as strictly cheaper. Measured: spec-builder
  **29.6 → 48.2 s**, tidewater **11.3 → 20.4 s**. CP-SAT's max/min propagators beat two reified
  linear constraints here. **The first attempt to measure it reported `exit code 144`, did not
  land, and the timing run after it compared the max/min encoding against ITSELF** — 29.9 s
  against 29.6 s, which is exactly what a null result looks like. A `grep` guarding the edit
  printed nothing and the shell's `&&` swallowed it. **Read the exit code of the EDIT, not only
  the output of the run after it** — the sibling of this file's own "an edit that reports success
  and changes nothing".
- **AN AXIS RULE THAT NAMES TWO ROOMS NAMES NONE (WP-11.7).** "Every circulation room declaring
  an opposite pair" selects TWO on the Tidewater record — the Centre Passage and the Back Hall,
  which is circulation and declares N and S as a HYPHEN. Two rooms pinned to one centre line
  cannot both hold, so the ladder released both and the passage went back to running across the
  house. It is the room the FRONT DOOR OPENS INTO now, which is the relation `plan_check`'s own
  entrance-axis census walks; where that picks out no room or more than one, the axis is UNJUDGED
  and nothing is pinned. **And the centring is REFUSED with its measurement**: `2x + w == W` is
  INFEASIBLE in 0.9 s with every wall pin already released, because a 10.2 ft passage centred on
  a 60 ft front leaves two strips holding 2,000 sf of programme in 1,992 sf of floor. A symmetric
  passage needs the footprint to gain slack, not a harder constraint.
- **`stacks_over` HAD SEVEN READERS AND FOUR DEFINITIONS OF "BELOW", AND EVERY ONE DECLINED IN
  SILENCE (WP-11.6).** Two engine terms and `geometry.bias` hard-wire level 0 as "below";
  `plan_check`'s drawn layer had `if level_of[rid] == level_of[so]: continue` with no note; its
  REACHABILITY reader and its SERVICING reader had no level test at all; `check_partis` checked
  the id and not the relation. The field's own schema description said why —
  *"room id on the level below, **for plumbing and structure**"*, two duties in one field — and
  there was an instance: `plans/tidewater-georgian-careful.json`'s ground-level powder room
  declared `stacks_over` a ground-level cellar stair, which three readers dropped, so **the plan
  carried four claims of which three were judged and no surface said which three**. Plan schema
  **0.8.0** splits it: `stacks_over` STRUCTURAL (exactly one level below, strict positive
  rectangle intersection), `wet_stack_with` SERVICING (any level including its own, and **the
  target need not be wet** — a stack needs a chase and a stair shaft is one; do not "correct" that
  record by re-pointing it at a bathroom). `build/stacking.py` is the one spelling and is a LEAF
  because `geometry.py` loads `plan_check.py`; `geometry_report.stacking` asserts
  `claims == kept + broken + unjudged` with a reason from a CLOSED set on every unjudged entry;
  `build/check_stacking.py` is the 50th check. **It cannot check that a plan states what its
  parti declares, because no plan record names a parti** — 0 of 16 — which is how WP-11.6's own
  two missing claims had to be found by hand: `oq/a-plan-does-not-name-the-parti-it-was-built-from`.
- **A RECORD EDIT MOVES THE PLACEMENT WITH NO ENGINE CHANGE, BECAUSE `bias` READS THE FIELD
  (WP-11.6).** `geometry.py:168` pulls a room toward its `stacks_over` target while the level is
  being SLICED, so authoring two claims changes which layouts are PRODUCED and not merely which is
  ranked. Measured on `heuristic`: claims 3 → 5, kept 1 → 3, serious 62 → 55, fatal 3 → 4,
  relaxations 7 → 9, transfer beams 9 → 14, and the upper floor stops being slivers (the landing
  6.0 × 15.4 ft → 12.1 × 13.5). **On `auto` the same edit buys nothing and costs 6 serious**: CP
  returns `OPTIMAL (hard-only) — kept hard-only phase A`, so its objective never runs and the soft
  stacking term is dead — 5 of 5 broken, `primary → drawing` included, which the search keeps.
  That is the measurement WP-11.7 rests on: **on this plan only a hard constraint moves the engine
  that draws the sheet.** The one new fatal is `unreachable: chamber3` and is NAMED, not absorbed —
  clearing it means authoring a door from a bedroom into a closet, which is a placement failure
  written into the record.
- **THE PLACER PLACES TWO LEVELS AND SAID NOTHING ABOUT THE THIRD (WP-11.6).**
  `_finish` writes `best["ground"] if idx == 0 else (best["upper"] if idx == 1 else {})` and
  `solve_heuristic` is written against `prep[0]`/`prep[1]`. `plans/reference/bad-03-narrow-lot-
  townhome.json` declares three levels; its one level-2 room came back with **no geometry, no
  finding and no note** — all eight findings naming it were DECLARED-layer findings, and the sheet
  drew the house without its top floor in silence. Disclosed now on `multi_element`'s exact
  precedent: `geometry_report.multi_level`, `plan_check.drawn`'s `rooms_unplaced` with a `serious`
  finding, and `check_stacking.py`. **The discriminator already existed and is exact** —
  `geometry.is_placed` tells a terrace outside the footprint (no rectangle, correct) from a level-2
  great room (no rectangle, a defect), and collapsing them is how a missing storey reads as a
  design decision. Placing a third level is NOT built:
  `oq/the-placer-places-two-levels-and-says-nothing-about-the-third` names what must be ruled,
  including what `index: -1` means — the schema documents a cellar and no record uses one, so the
  placed window is not simply "the first N levels".
- **A DISCLOSURE WIRED INTO ONE RECORD WRITER AND NOT THE OTHER IS NO DISCLOSURE (WP-11.6).**
  `multi_element_disclosure` (OQ 40) was called by `write_record` and NOT by `_finish`, so every
  CP-produced multi-element placement has shipped with no disclosure since the day OQ 40 was built.
  Found while adding the second one beside it. There is one `_disclose(plan)` now, called by both
  writers, so a third cannot be added to one and forgotten in the other.
- **WHEN A RATCHET MOVES, RE-DERIVE WHICH LAYER MOVED IT — THE ANSWER CHANGES (WP-11.6).**
  `test_furniture_drawn.py`'s pair went 86 → 88 at WP-11.3 with the placement BYTE-IDENTICAL (the
  catalogue moved) and 88 → **86 / 70** at WP-11.6 with the catalogue byte-identical (the placement
  moved). The two look identical in that file and have nothing in common; both notes are kept side
  by side so the next reader cannot assume the last cause was the cause.
  **And WP-11.4's roof pruning earned itself here**: across a commit that moved the placement, the
  PRUNED hash is unchanged at `0d94e0cd...` while the RAW `build_roof` return goes
  `4335d9e1... -> d8107962...`. The pin said "the roof did not change" about a change to the
  placement, which is exactly what it was re-cut to answer. Do not un-prune it.
- **`tests/fixtures/sheet_symbols/` IS REGENERATED BY SOLVING AND ITS OWN README SAYS WHY THAT
  CANNOT WORK (WP-11.6, found in ordinary work).** The README: *"a fixture generated by solving
  would pin the machine as much as the code."* `generate.py:40`: `geometry.solve(plan)` — no
  engine argument, so `auto`, so CP-SAT under a wall-clock budget. Measured **on the pristine tree
  with no code change at all**: regenerating gives `825 insertions, 804 deletions`, and
  `spec-builder-colonial.json` moves as much as the Tidewater one. So "regenerate and read the
  diff" hands the reader eight hundred lines of solver noise with the renderer's change buried in
  it. **Do not regenerate it to "keep it current"** — it is contract INPUT, never re-solved by the
  suites that read it. `oq/the-frozen-fixture-is-regenerated-by-solving`.
- **DO NOT `git stash` WHILE A BACKGROUND SUITE IS IN FLIGHT (WP-11.6).** A stash run to measure
  the pristine tree landed inside a running `pytest` and produced two failures — `assert 7 == 9`,
  the new source against the old data — that were entirely an artefact of the tree changing under
  the runner. It looks exactly like a real regression. The same three suites had passed minutes
  earlier and passed again after.
- **AN EDIT THAT REPORTS SUCCESS AND CHANGES NOTHING IS INVISIBLE FOR THREE LAYERS (WP-11.3).**
  A step that was to add `marks` to `schema/plan.schema.json` ran a `replace` whose target was
  not in the file, asserted nothing, re-parsed the unchanged JSON successfully and PRINTED ITS
  OWN SUCCESS. The consequence: the solved record failed its own schema, `core.check_plan`
  returned `{"error": ...}`, and `workbench/server/evaluate.py`'s early
  `if "error" in check: return out` sits ABOVE the branch that attaches the placement -- so the
  API answered **200 with neither `placement` nor `placement_error`** and the Plan Workbench sat
  on "placing…" for ever. No exception, no console error, nothing in a log; 1,796 unit tests and
  a clean `vite build` all passed. It took a probe on the evaluate RESPONSE BODY to see that both
  fields were absent. **Assert that an edit landed and then re-read the file** -- this file
  records that rule for a corrected NUMBER and it is exactly as true of a schema key. And when a
  surface hangs with no error, read the response body before reading the code: a 200 that is
  missing a field is the shape an early return makes.
- **A RECORD CAN CONTRADICT ITS OWN NOTE, AND A REGEX CANNOT FIND IT (WP-11.3).**
  `rooms/library.json` authored its table `placement: "against-wall"` while the item's own note
  reads *"the table is in the MIDDLE of a library and against a wall in a study, and that
  difference is what distinguishes the two rooms"* -- the STUDY's answer, on the LIBRARY's record,
  and `rooms/study.json` has its desk correctly against a wall. **The sweep for this class returned
  one hit and it was a false positive** (`nursery`'s glider, whose note says it *cannot* go against
  a wall, agreeing with its `freestanding`) and missed the real one, because the library's note
  names both placements in order to contrast them. That is `check_grouping_rules.py`'s lesson in a
  new place: author the field, never tighten the regex until the number looks better. Correcting
  the one record moved `tests/test_furniture_drawn.py`'s short ceiling **86 -> 88** with the
  placement BYTE-IDENTICAL -- a table in the middle takes clearance on two sides, 6.83 ft becomes
  10.33, and two `good-*` reference plans are convicted correctly. **When a ratchet moves, re-derive
  which layer moved it**: this one was the catalogue and not the drawing, and the byte-identity of
  the fixtures, the geometry and the relaxation counts is how that was isolated rather than guessed.
- **`kind` ON A FURNITURE ITEM, AND THINNESS IS NOT ONE OF ITS VALUES (WP-11.3).** 278 items,
  `object` 241 / `reservation` 23 / `variant` 6 / `placed-elsewhere` 5 / `covering` 3, required by
  `check_rooms.py` on `placement`'s WP-7.2 precedent. `reservation` is OQ 92's own named class --
  *"clearance reservations wearing an item's shape"*, a clear route or a standing person, carrying
  a footprint and a clearance and not being a thing. **`placed-elsewhere` has one member and it is
  the sharp one**: `rooms/stair-hall.json` carries *"the stair itself, dog-leg with half landing"*
  as furniture at 120 x 78 in and `openings.stair_pass` already draws it. `variant` is an
  alternative to an object listed EARLIER in the same room -- `bedroom` states a queen bed, a full
  bed and twin beds, all `essential` by default, and a naive pass draws three beds in one room.
  **A television is an `object` that has no plan bulk**, so thinness is a SCALE rule
  (`fg-too-thin-to-draw`, citing `plan_check.py`'s own `fw < 8`) and not a kind. And
  `footprint_in` means one piece for some items and the whole group for others, over 38 that name
  a count -- drawn once and disclosed,
  `oq/a-furniture-footprint-is-sometimes-one-and-sometimes-the-group`.
- **EVERY FURNITURE RULE DECLARES A GRADE, WHICH IS "UNJUDGED IS NOT PASSED" APPLIED TO
  PROVENANCE (WP-11.3).** `furniture/grammar.json`: `reading` where the record states the rule AND
  the figure, `editorial-from-prose` where it states the rule in words and the number is ours,
  `editorial` where no sentence exists at all. Ten rules -- four editorial, three readings, and
  **three STATED AND NOT EXECUTED** (the library table centred *because it is a library*, the
  parlor's peripheral arrangement, the hall's high table facing down the room), each needing a fact
  no record carries. `build/check_furniture.py` **calls** `check_openings.check_basis` rather than
  copying it -- that function already walks `furniture[<item>].note`, so the reuse needed no change
  -- and an `editorial` rule that QUOTES a record is an error in the other direction, because a
  judgment wearing a citation reads as sourced.
- **THE MARKS GO ON THE RECORD, WHICH IS WP-6.2'S RULE A LAYER UP (WP-11.3).**
  `furniture/symbols.json` states each symbol as primitives in a unit square; `furniture.marks_for`
  maps them into the item's own rectangle ONCE, in Python, and writes the result. Both renderers
  draw what is there and derive nothing -- handing them a symbol id beside a rectangle is exactly
  the invitation that put the two 0.7 in apart on the first plan WP-6.2 tried it on. **The JS port
  was written and then deleted because there was nothing left to port.**
  **THE ARC THAT LEFT THE ROOM IS THE ENTRY'S OWN LESSON**: the piano's first symbol drew a grand's
  bent side as an arc whose radius scaled off the item's SHORT side, and it swept outside the item
  **13 times in 1,078 marks while every item RECTANGLE stayed inside its room the whole time**. The
  rectangle guard could not see it; it was found by looking at the sheet. There are two tests now
  and the second says in its own name that it is not the first. `arc` left the vocabulary with the
  curve, because a primitive no symbol uses is an unreachable branch in two renderers.
  And `symbol_for` matches WHOLE WORDS where `_FIXTURE_ALIASES` matches substrings: bare substrings
  drew *"desk (any BEDroom occupied by anyone under twenty-five)"* as a bed.
- **THE SHEET CARRIES ITS OWN FACE NOW, AND THE MARGIN SAYS WHICH (WP-11.5).** Graphic Standard
  No. 1 names one serif voice and every plate this system had ever produced asked for it in a
  `font-family` stack and carried no font -- which is half of the "three typefaces on one plate"
  that opened Phase 11. `build/gen_sheet_font.py` subsets **EB Garamond 1.003 to printable ASCII
  plus a named extras list: 127 glyphs, 15,016 bytes WOFF, 20,024 base64**, committed under
  `assets/generated/` with the SIL OFL beside it; `sheet_style.font_face_rule()` puts it in each
  sheet's own `<style>`. The Tidewater plate goes **43,141 -> 63,555 bytes, +47%**, per sheet,
  because an exported SVG has to stand alone. `face_status()` is what the margin prints and it has
  TWO states and never a silence -- `FACE EMBEDDED — EB GARAMOND VERSION 1.003 …` or `FALLBACK`
  with the reason. **WOFF and not WOFF2** (Brotli is absent here) **and not the TTF** (26,280
  bytes against 15,016), and **it reaches no desktop drawing program**: Inkscape resolves type
  through fontconfig and loads no `@font-face` in any format, so an embedded face reaches every
  browser and nothing else. `fontTools` is in `requirements.txt` for the GENERATOR alone and a
  test walks the five renderer sources to keep it out of render time.
- **`recalcTimestamp=False`, AND IT IS THE WHOLE OF WHY A GENERATED FONT CAN BE VERIFIED
  (WP-11.5).** fontTools writes `head.modified` as the time of the save by default, so two builds
  of one font from one source differ in four bytes and every hash of the output differs with them
  -- measured twice before the line existed, and `gen_sheet_font.py --check` would have been a
  command that always says FAIL. **A generated artefact nobody can rebuild identically is an
  artefact nobody can verify.** The same `--check` had a second defect of the family: it printed
  the docstring and returned 0 when given no source, which is a check reporting success by doing
  nothing.
- **THE DIVERGENCE MARK IS IN NEITHER FACE THE SHEET NAMES (WP-11.5).** `∗` is U+2217 ASTERISK
  OPERATOR -- not the typographic asterisk U+002A -- and it is the mark a working sheet puts on
  every room drawn at a size the record does not declare, defined in the sheet's own margin.
  Measured: it is in **neither EB Garamond (2,091 cmap entries) nor Courier Prime (383)**, the
  first family of each of the sheet's two stacks, and every OTHER character the shipped sheets
  draw is supplied by its own class's first family. It renders today only because Chromium falls
  past both stacks into a system font -- so the plate carries a third face for one glyph, which
  is Phase 11's own complaint at one character. **NOT CHANGED**: the symbol is the standard's and
  swapping a glyph a standard chose is the same class of edit as reconciling two records by
  picking the number that makes a checker green.
  `oq/the-divergence-mark-is-in-neither-face-the-sheet-names`.
- **THE PYTHON FITTER MEASURES THE FACE IT DRAWS IN, FOR THE FIRST TIME (WP-11.5).**
  `render_plan._adv` was a five-branch estimate -- `uppercase or digit -> 0.66` -- which is one
  number for a three-to-one spread: EB Garamond's `I` is 0.34 em and its `W` is 0.916, and its
  `.` is 0.23 where the estimate said 0.28. `workbench/app/src/sheet/label.js` has measured the
  real glyphs in a canvas since WP-5.2. The widths come off the subset's own `hmtx` into the
  sidecar; **34 room labels across 10 of the 16 plans change size** on them. The estimate is KEPT
  for a tree with no committed asset, and a test says which one is running.
- **A GUARD OVER "WHAT THE SHEETS DRAW TODAY" CANNOT SEE A NARROWED SUBSET, AND SAYING SO IS THE
  FIX (WP-11.5).** `test_every_character_the_sheet_sets_in_the_serif_is_in_the_subset` is the
  obvious guard and it is blind in one direction: every character the two shipped plans set in the
  serif is a capital, a digit or ASCII punctuation, because room names and plate titles are
  upper-cased before they are drawn. A regeneration cut to those 42 glyphs saves 8 KB a sheet
  (11,984 base64 against 20,024), leaves that test GREEN, and breaks the first mixed-case name
  anybody writes. The guard that bites is over the PROMISE -- the subset must cover printable
  ASCII -- not over today's traffic; both are kept and the mutation was run both ways.
- **A PARAMETER'S PRECONDITION CAN BE THE FIRST SIX WORDS OF ITS OWN SLOT'S PROSE, AND NOTHING
  READS PROSE (WP-11.4).** `porch_type.portico_bays` resolves to 1 on `tidewater-georgian` and
  `PLAN-OF-ACTION.md` asked for "columns and their answering pilasters where `portico_bays = 1`".
  Read that way it puts a portico on **5 of the 8 nodes that resolve one** -- all `stoop-only` --
  including a shipped reference plan whose kit calls the entry portico ATYPICAL and says why. The
  condition is the slot rule's own opening clause: *"WHERE A PORTICO OCCURS it is one bay wide"*.
  That is WP-8.4's `granted_when` finding in a new place, and worse, because here the condition is
  not a field at all. **And where a portico IS canonical the column has no width**: 23 nodes have a
  canonical portico, 8 resolve a `portico_bays`, and **exactly 1 of the 159 that carry a kit states a
  diameter in inches**
  (`neoclassical-revival`, and it states no bay count) -- the intersection of the three facts a
  drawn column needs is EMPTY, so this corpus can draw no column anywhere. `build/check_threshold.py`
  re-derives all four numbers every run and WARNS the moment a node acquires all three.
- **THE DRAWN STACK REACHES ONE NODE IN 159, AND THAT IS THE CORPUS RATHER THAN THE CODE
  (WP-11.4).** Swept over all 159 kits with the Tidewater block: 15 styles draw a stoop and **1
  draws stacks**. It decomposes -- **14 of 159 make a hearth position canonical in their OWN kit**
  (the reader `roof.py` argues for at length and this pass adopts), **3 of those name a gable end**,
  **1 names a side**. Do not read a low count here as a thin implementation; read it as the
  measurement it is, and see `oq/which-rooms-take-the-hearth` and
  `oq/the-massing-states-its-hearth-in-prose-and-a-substring-test-reads-it` for the two gaps that
  produce it.
- **THE ANSWER TO A SLOT'S QUESTION CAN LIVE IN A DIFFERENT SLOT, AND THE ONTOLOGY SAYS WHICH
  (WP-11.4).** `tidewater-georgian`'s `chimney` slot makes BOTH `gable-end-paired-interior` and
  `gable-end-exterior` canonical -- the same mass on opposite faces of one wall -- so the
  roof-expression slot cannot decide a plan fact. `hearth_position`'s own note is the authority:
  *"Kept separate from `chimney` because the ontology separates the roof expression from the plan
  fact."* Its canonical `exterior-end` settles it. `build/roof.py` reads `chimney` for the stack's
  HEIGHT; `build/threshold.py` reads `hearth_position` for its PLAN; the split is the ontology's
  and not a convenience.
- **THE MASSING'S `hearth` IS A SECOND VOCABULARY, IN PROSE, AND SEVEN OF FORTY STATE A
  DISJUNCTION (WP-11.4).** Kits name variant ids (`exterior-end`, `gable-end-paired`); massings
  write sentences -- `gable-end or corner`, `gable-end-paired or central-stack`, `party-wall or
  end`, `central or end`, `central or none`, `interior or end`. **`roof.py::chimney_positions`
  reads that field with `"gable-end" in hearth`**, which answers TRUE for two disjunctions, and
  that fallback fires on **135 of 159 styles**; neither shipped plan is affected, which is why
  nothing has caught it. `build/threshold.py` carries `SIDE_OF` and `MASSING_HEARTH` as two CLOSED
  tables, proved total by `check_threshold.py` -- **which failed on its own first run**, on twelve
  massing values the kit vocabulary does not use. `roof.py` is NOT changed: it decides a height and
  the measurement belongs to whoever moves it.
  `oq/the-massing-states-its-hearth-in-prose-and-a-substring-test-reads-it`.
- **A CHILD BAND REPLACES AN ANCESTOR'S DERIVATION AND THE RESOLVED RECORD LOSES IT -- 224 TIMES
  (WP-11.4).** `georgian-colonial-american` derives `steps_and_stoop.riser_count_from_grade` as
  `ceil(part * 2.4 / 6.75)` = 4 from `storey-graduation`; `tidewater-georgian` `extends` the slot
  with a `[3, 6]` band, the child's object replaces the parent's whole object (correct, and what
  `extends` means), and the resolved kit then holds a range where one step up the corpus holds an
  expression with a source pack. `resolve_kit.py federal-style --verbose` prints the 4; the same
  command on `tidewater-georgian` prints nothing. **224 (node, slot, parameter) triples over 58
  nodes and 7 distinct parameters** -- `casing.width_in`, `height_proportion.second_over_first`,
  `pediment.rise_over_span`, `pilaster.projection_in`, `pilaster.width_in`,
  `steps_and_stoop.riser_count_from_grade`, `window_sill.projection_in`.
  `oq/a-child-band-replaces-an-ancestor-derivation`.
- **THREE STATEMENTS OF ONE DEPTH, AND THE FIGURE IS THE INTERSECTION AND NEVER AN AVERAGE
  (WP-11.4).** The stoop's depth is `platform_depth_in` [36, 60] in, `porch_depth.stoop_depth_ft`
  [4, 6] ft and `porch_depth.stoop_min_depth_in` 48 in -- and a 36 in stoop is inside the first and
  below the third. 48 in is the only value all three admit, and it is drawn for that reason rather
  than as anybody's midpoint. Where three statements do not intersect the figure is UNJUDGED and
  nothing is drawn; a test fails when the pass splits the difference. Do not edit any of the three
  to agree with the others -- `oq/a-grouping-rule-and-a-room-record-can-disagree`'s standing rule,
  one layer up in the kit.
- **A BYTE-IDENTITY PIN CAN BE MEASURING THE PLACEMENT AND CALLING IT THE ROOF (WP-11.4).**
  `build_roof`'s return embeds `section`, which embeds the PLACED plan. The pin taken across the
  move of `roof_form_for` / the ridge axis / the two gable-end points into `build/threshold.py`
  went green across the move and RED two commits later, on a change that added two keys to the
  placed record and touched no roof code at all. **A pin that reads "the roof changed" when the
  roof did not is worse than no pin.** It hashes `main`, `chimneys`, `checks`, `outline`,
  `elevation_profiles` and `footprint` now, measured on a `git archive HEAD` checkout of the
  pristine tree and again on the working tree: `0d94e0cd...`, over 180 records.
- **TWO OF THE FOURTEEN REFERENCE PLANS HAD BEEN FAILING THEIR OWN PLAN SCHEMA SINCE OQ 55
  (WP-11.4, found in ordinary work).** `geometry.py` writes `{"heated": false, "roofed": ...}` into
  `geometry.void` and the schema's `void` object forbade `heated` under
  `additionalProperties: false`. **Nothing validates a PLACED plan** except the API's own gate
  (WP-10.1), and a reference plan never goes through it. The `geometry` object's own 0.3.0
  description records the identical shape one nesting level out -- fixed there, left open in its
  child. Admitted at 0.7.0; 16 of 16 validate now, and
  `tests/test_threshold_pass.py::TestThePlacedRecordValidates` is the guard, reporting COULD NOT
  EVALUATE without `jsonschema` rather than passing.
- **THE BROWSER WALK IS RUNNABLE IN A SESSION AND IT CATCHES WHAT THE UNIT TESTS CANNOT
  (WP-11.2).** `workbench/app/e2e/walk.mjs` needs a built app and a live server, and this tree
  ships no `node_modules` -- so it had never been run in a session on this branch. It runs:
  `cd workbench/app && npm install && npm run build` (the registry is reachable),
  `pip install uvicorn fastapi httpx`, and Chromium is already at `/opt/pw-browsers` where
  `walk.sh` looks for it. **151 checks, about two minutes.** It was GREEN on the pristine tree and
  RED on WP-11.2's change, on a defect 81 passing unit tests and a clean `vite build` had both
  missed: `ReferenceError: LABEL_PAD is not defined`, a third use of a constant replaced by a
  function, in the divergence mark for a room too small to carry its dimension string. **There was
  no console error for the first twenty seconds** -- the throw only happens on the render that HAS
  a placement, which arrives after an evaluate, by which time the walk had timed out on
  `svg[role="img"]`. Instrument it with a probe that logs `pageerror` AND every `/api/` response
  and polls for a minute; the error is there, it is just late.
  **And `vite build` WARNS and still builds on a duplicate `style` attribute** -- React keeps the
  last, so the drag handle's gilt stroke was silently dropped and the affordance would have gone
  invisible. Read the build's warnings, not only its exit code.
- **A GUARD THAT READS A SELECTOR RATHER THAN A PROPERTY GOES BLIND ON THE NEXT EDIT, AND THIS IS
  THE FOURTH INSTANCE (WP-11.2).** `walk.mjs`'s drag-preview check filtered lines on the `stroke`
  ATTRIBUTE containing "gilt". The pen ladder moved every stroke into `style=` -- `var(--lw-cut)`
  does not resolve in an SVG presentation attribute, so it had to -- and `getAttribute('stroke')`
  then returns null on every mark on the sheet: the check would have counted zero previews on a
  working drag and passed nothing while looking green. It reads COMPUTED STYLE now, which is what
  the pen check thirty lines below it already does and says why (WP-5.7's `stroke-width` inversion).
  Two more in the same package: `test_every_level_plate_shares_one_top_edge` selected the plate by
  its dark HEX and `test_the_building_outline...` selected `<rect class="wl">`, both retired by
  WP-11.1; and this package's own new band selector over-specified the attribute ORDER and went
  stale the moment the band gained a `data-wall`. Select on the property, and put `[^>]*?` between
  attributes you do not control the order of.

- **THE PLAN SHEET IS DRAWN IN GRAPHIC STANDARD No. 1 NOW, AND THE STANDARD WAS ALREADY WRITTEN
  DOWN (WP-11.1).** `workbench/app/src/theme/tokens.css` has carried it verbatim since WP-5.2 --
  cream ground, a warm graphite ink ladder, five named line weights, poche as *"a body: coal skin,
  salmon flesh"*, letterspaced roman capitals, and *"Color names things; it never outlines them"* --
  and `build/render_plan.py` obeyed none of its GRAMMAR while `svg_theme.py` translated its COLOURS
  on the way to the browser. **`build/sheet_style.py` is the one spelling now**: `LIGHT`, `LW`,
  `INK_FOR`, `POCHE`, `FACE`, `TRACK`, `DASH`, plus `DARK` for the three renderers still in the dark
  register. **Hex literals in the four renderers: 52 -> 0**, and all ten sheets `corpus.drawing()`
  produces hash byte-identical across that move.
  **THE WALL IS A BODY AND NOTHING ABOUT IT IS NEW DATA**: `structure.wall_thickness(plan)` has read
  `declared.construction_type` against `construction/wall-assemblies.json` since WP-3.1 and no
  drawing had ever read it (Tidewater 15.5 / 11 / 4.5 in declared; the spec Colonial 8 / 5.5 / 4.5
  **defaulted, and the sheet says so**). The envelope is drawn OUTWARD from the block because the
  rooms tile it exactly, so the block edge is the wall's INSIDE face; interior walls are centred on
  the shared line and therefore eat half a thickness from each room, which the schedule states on
  every plate -- `oq/the-placement-carries-no-wall-bands`. An opening is a HOLE cut from
  `derive_openings`' own spans, so a gap and the leaf in it cannot disagree.
  **TWO REGISTERS, ruled 4 Sep 2026**: `presentation` (drawing and names) and `working` (dimension
  strings, the `∗`, the `△` on the field). `render()` defaults to **working** and
  `corpus.drawing()` to **presentation**, deliberately -- a machine that does not choose keeps every
  disclosure (`test_measurement_honesty` counts one triangle per relaxation off a bare
  `render(out, path)`), and the surface a PERSON reads is the clean one. Nothing is deleted by
  either: the six banner lines are a MARGIN SCHEDULE below the border on both, wrapped to it.
  **The scale is 13 px/ft, `--px-per-ft` from the standard**, and it is a floor rather than a taste:
  at the old 7 a 4.5 in partition is 2.6 px of body between two 3 px cut lines.
  **ONE TOKEN IS USED AGAINST ITS OWN NAME AND THE REASON IS SCALE**: `--poche-partition` is
  `--sepia-pale`, which reads as a field in a large-scale DETAIL and, at plan scale, leaves under
  two pixels of fill eight values off the vellum -- measured, a partition read as a HOLLOW TUBE
  beside a solid exterior wall, which says something about the record that is not true. The
  partition takes `--sepia` (the standard's own "timber & age"), a choice between named duties and
  not a new colour; `sheet_style.POCHE.partition_large` keeps the token's own value for the
  register it was written for.
  **THREE GUARDS HAD SELECTORS THIS PACKAGE RETIRED AND ALL THREE WOULD HAVE PASSED VACUOUSLY** --
  the plate-top check selected the paper ground BY ITS DARK HEX (the ground is gone; the plate
  states `data-plate-top` now), the per-element outline check read `<rect class="wl">`, and the
  palette-totality check scanned four renderer sources that now hold no hex at all. **And widening
  that last one opened a hole a mutation found: `LIGHT` vouched for itself**, so
  `"smuggled": "#123456"` in it passed. `test_the_light_register_quotes_the_standard_and_does_not_
  invent_it` holds every `LIGHT` value against `tokens.css`. Report:
  `docs/reports/wp-11.1-the-sheet-in-its-own-standard.md`.
- **A SCREENSHOT WHOSE WINDOW IS EXACTLY THE CANVAS SIZE LIES ABOUT THE BOTTOM OF THE SHEET
  (WP-11.1).** Rasterising the new sheet at `--window-size=W,H` for the SVG's own W and H showed the
  title block truncated after two of six lines, and two crops agreed. Every line was in the file, at
  the right `y`, inside the viewBox -- `getBoundingClientRect()` in the page put all six exactly
  where the renderer had -- and the missing 60 px were the page's own body margin pushing the
  document down. **Twenty minutes went into a defect that was not in the drawing.** Shoot with
  padding, and measure the drawing (`getBBox`, `getBoundingClientRect`, a pixel profile) before
  believing a picture of it.
- **THE CHECK SUITE IS SIX PARALLEL JOBS NOW, AND THE SLOWEST THING IN IT WAS A CONVENIENCE
  WRAPPER (WP-11.12, 7 Sep 2026).** The `corpus` job had reached **39 min 32 s** and was the
  entire wall-clock of a pull request; the other two jobs are eight minutes and one. Measured
  before anything was touched, which is the only reason the fix went where it did: **`pytest
  tests/` 2,070 s against 197 s for all 44 checkers**. Nothing in it was slow. 2,267 s of
  independent work was running on one core.
  **`build/check_all.py --shard i/N`** partitions it -- 126 units, the CHECKS entries and a
  glob of `tests/test_*.py`, packed longest-first onto N shards. `--shard 1/1` is what
  `make check` always did, byte for byte. **SIX is measured and not chosen**: the makespan is
  bounded below by the largest INDIVISIBLE unit and `tests/test_score.py` is **422 s** by
  itself, so six lands 422 s and a seventh buys NOTHING. **Re-measure with `--list-units`
  before changing N**; the flat spot is a property of the corpus.
  **MEASURED ON THE FIRST SHARDED CI RUN (34162261372): 11 min 17 s against 39 min 32 s, a
  3.5x CUT AND NOT THE SIXFOLD THE LOCAL COSTS PREDICTED.** The six shards came back 306, 315,
  346, 423, 465 and **645** s against a predicted flat 421.
  **THE COST TABLE'S TOTAL WAS RIGHT TO 0.2% AND ITS DISTRIBUTION WAS WRONG BY FOUR MINUTES OF
  WALL CLOCK, AND THAT IS THE FINDING** -- 2,503 s predicted against 2,499 measured, because
  TWO OPPOSITE ERRORS CANCELLED IN THE SUM: the per-file sweep ran three files at a time, so
  contention inflated most of them (shards 4-6 landed at 0.73-0.82 of prediction), while the
  CP-SAT-bound files are far slower on a smaller runner (shard 3 at 1.62). **AN AGGREGATE THAT
  AGREES IS NOT EVIDENCE THAT THE PARTS DO**, and only the aggregate had been checked. The
  costs were re-derived from that run, as per-unit CI measurements for the checkers and
  `test_score.py` and as a shard's group ratio spread over its files for everything else.
  **THE NEXT RUN THEN MEASURED THE RE-COSTING AND THE SECOND INSTRUMENT HAD THE FIRST'S DEFECT
  ONE LEVEL DOWN (run 34163342215): 10 min 3 s against a predicted 7.5, makespan 571 s against
  421.** Scaling every file by its shard's own measured/predicted ratio makes that shard's TOTAL
  right BY CONSTRUCTION -- it cannot be wrong, so it cannot be evidence -- and leaves the shape
  INSIDE the shard exactly as assumed as before. The two ends prove which half is which: shard 1
  holds one unit carrying an EXACT CI figure and came in **+4%**, while shard 3, whose largest
  file carries a SPREAD one, came in **+37%**. The fix had been applied to the number and not to
  the instrument, four paragraphs under the sentence that names the error.
  **THE FIGURES ARE PYTEST'S OWN NOW, PER FILE**: `--junitxml` carries a time per test case and
  the case's classname names its module, so `check_all.per_file_seconds()` costs a shard's files
  from that shard's own run. Attribution is EXACT rather than by substring -- `tests.test_score`
  must never collect `tests.test_scoreboard`, on the one file the makespan is bounded by -- and
  time it cannot credit to exactly one file is REPORTED as `_unattributed`, never shared out over
  the files that did match. Collection, imports and the session fixtures are a cost of running a
  SHARD and not of any file in it (1.2-1.4 s), so they are printed apart as
  `_pytest_overhead_per_shard`. **And the same work summed 2,499 s then 2,675 s on two runs**, so
  no table is right to better than 7% and the flat spot is a band rather than a number.
  **AND THE STALE-KEY GUARD EARNED ITSELF ON THAT REFRESH**: the block a shard prints named
  `build.py`, which FRAMES every shard and is not a schedulable unit, so pasting it back
  wholesale added a key that is not a unit -- caught by
  `test_the_cost_table_names_units_that_exist` on the first run after the paste. The remedy was a
  warning in a header telling a reader not to paste something; **the block does not offer it
  now**, which is the half that does not depend on the warning being read.
  **THE SPLIT IS BY JOB AND THAT IS THE POINT.** Six test files mutate repository data in place
  and restore it in a `finally` (`test_kit_cascade`, `test_manifest_io`, `test_render_profile`,
  `test_ontology`, `test_constraints`, `test_open_question_ids`), so `pytest -n auto` in one
  checkout would let one worker read `assets/manifest.json` while another has it truncated --
  intermittently, and blamed on the reader. Separate runners have separate checkouts and each
  shard is still one serial pytest process. **Do not "improve" this into xdist.**
  **AND THE HAZARD DEMONSTRATED ITSELF BY ACCIDENT**, which is why it is stated this strongly:
  the verification harness copied the tree with `rsync`, which this container does not have, so
  every `cd` into a shard failed and all six ran in the ONE live checkout. Four `build.py`
  processes raced on each other's `kits/*.tmp` and one shard's test failed on a corpus file
  another shard had mid-mutation -- and **neither failure named its cause**: one reads as a
  corrupt kit, the other as a composer regression. The `finally` restores held (`git status` was
  clean afterwards); what did not hold was everything reading while they ran.
  **AND THE FAILURE IT COULD HAVE INTRODUCED IS THIS REPOSITORY'S OWN**: a unit in no shard
  runs nowhere and reports success. So nothing is enumerated by hand -- `units()` globs, and
  `assign()` is total onto `0..N-1`, so a unit lands in exactly one shard by construction.
  `tests/test_check_all_shards.py` holds it as a partition for every N and is mutation-checked
  four ways; the guard worth knowing about is **`ci.yml`'s matrix against `ci.yml`'s own
  `--shard i/N`** -- two numbers in one file that nothing else compares, where `[1..5]` against
  `/6` runs five sixths of the suite behind five green ticks.
  **THE 46 SECONDS THAT WERE A WRAPPER: `jsonschema.validate(instance, schema)` REBUILDS THE
  VALIDATOR ON EVERY CALL**, and five checkers called it in a loop. `check_assets.py` spent
  **36.1 s of the suite's 197** constructing the same validator 1,850 times; compiled once it is
  **0.35 s**, and validate/check_kits/check_constraints/check_orders came 5.95→0.19, 5.35→0.72,
  1.79→0.08, 1.89→0.38. `build/schema_validators.py` is the one spelling, and `raise_first()`
  reproduces `validate()`'s own `best_match` choice EXACTLY -- a faster validator reporting a
  *different* error would silently change every failure this corpus can produce, which is why
  the test holds the two against each other on real records rather than timing them.
  **This defect was already in this file**, as WP-10.1's plan gate at 60.5 ms a call and 17.9%
  of `/api/plan/evaluate`. What that entry did not say is that the same wrapper was being paid
  about 2,400 times a build one directory over. **MEASURE WHAT YOU ADD TO THE HOT PATH has a
  companion: then go and look for the shape somewhere else.**
  **AND THE ONE THING THIS PACKAGE SHIPPED BROKEN IS THE ONE WORTH KNOWING**: `--shard 1/1` is
  supposed to be `pytest tests/` verbatim, and it was not -- `assign()` hands a shard its files
  LONGEST-FIRST and the branch compared that against a SORTED list, so at 1/1 the comparison was
  False and the unsharded run passed pytest 78 explicit paths in cost order. All 1,923 tests ran
  and passed; every guard was green; **the only witness was a line of output** --
  `=== pytest tests/ (78 of 78 files) ===` in a forty-minute log. The decision is a pure function
  now (`pytest_target()`) with three tests over it, one of which refuses to run if `assign()` ever
  starts returning sorted files, because it could then no longer tell the two apart and would be
  green without being about anything.
  Report: `docs/reports/wp-11.12-the-suite-that-ran-on-one-core.md`.
- **THE DEPTH A ROOF NEEDS IS DERIVABLE FROM THE FAULT'S OWN RULE, AND DERIVING IT IS WHAT SHOWS
  IT CANNOT BE ENFORCED (WP-11.10).** `derive_footprint` bounds depth from ABOVE
  (`H <= depth_for(W) * 1.18`) and from below by NOTHING, so moving a programme into a wing makes
  the block shallower without limit -- measured, a main block of 45 x 28.89 ft convicted at 0.4066.
  **THREE FRAMINGS OF THE FIX WERE FALSIFIED IN A ROW, EACH BY MEASUREMENT AND NONE BY READING.**
  A floor at the massing's pile moves `spec-builder-colonial`, a SHIPPED plan, 30.75 → 36.0 ft --
  **262 sf of empty floor, 17.1% over programme** -- to satisfy a rule not convicting it; a pile is
  a TYPICAL depth, and reading a typical value as a hard one is what the 3 Sep ruling removed 35
  proportion floors for. `build/depth_floor.py` inverts
  `faults/truss-flattened-pitch.json`'s own test instead (a LEAF, for `storeys.py`'s reason; the
  threshold READ from the record and an AST guard failing if it appears as a constant; agrees with
  the fault's forward verdict **2–0, 14 unjudged**).
  **AND THE DERIVATION IS THE REFUSAL**: `good-05-lobby-gallery-mansion`, a `good-*` reference
  plan, is convicted FATALLY at **0.2509** by a licence naming `italianate-american` where its
  style is `italian-renaissance-revival` -- `oq/a-licence-matches-the-style-id-exactly-and-never-its-descendants`
  -- and the floor that implies is **69.31 ft against a drawn 38.64**. A cap would make a
  known-broken licence a hard constraint on the placer. Only **3 of 16** plans have a style with a
  migrated pitch at all. It is reported by the INSTRUMENT and read by nothing;
  `oq/the-depth-a-roof-needs-is-known-and-cannot-be-enforced`.
  **`spec-builder-colonial` does not PASS that fault -- it is UNJUDGED** (no migrated pitch, so no
  ridge height). I wrote "passes" and that is the collapse this corpus names first.
- **A THIRD COPY OF A SHARED READING WAS WRONG TWO WAYS ON ITS FIRST RUN (WP-11.10).**
  `_style_roof_pitch` is spelled identically in `structure.py` and `roof.py` (roof.py's comment
  says so) and `depth_floor.py` needed a third because it must stay a leaf. Mine walked
  `constraints/*.json` on `applies_to_styles` where the real one reads the constraints ON THE STYLE
  NODE, and dropped the `direction == "between"` branch -- `None` where structure returns 8.0.
  **Caught by comparing against the function it was copied from, not by reading it**; the guard is
  agreement on all 164 styles. **Do not add a fourth without extending that test.**
- **A SIGNATURE THAT LETS A CALLER SUPPLY THE WRONG NUMBER WILL BE HANDED THE WRONG NUMBER
  (WP-11.10).** `wall_height_ft` first took a list of heights and its OWN CLI passed
  `floor_to_ceiling_ft` (21 ft) where the fault's denominator wants the STOREY heights
  `storeys.py` derives (23.44) -- an 11.6% error in the direction that makes the floor look
  smaller and the house look better. It takes the PLAN now and derives them itself.
- **A TEST THAT MUTATES A TRACKED CORPUS FILE AND RESTORES IT IN A `finally` IS A DATA-LOSS BUG
  (WP-11.10).** To prove a threshold is read rather than transcribed, the first version wrote to
  `faults/truss-flattened-pitch.json` in place. **A `finally` does not run if the process is
  killed, and this session alone had two container restarts mid-run** -- leaving a corrupted
  threshold in the corpus, looking exactly like an authored change, in the file every other reader
  of that fault trusts. Redirect the module's path constant at a temp COPY instead; nothing a test
  does may write inside the repository.
- **SOLVE A RULE BOTH WAYS AND COMPARE -- IT IS THE ONLY REAL CORRECTNESS TEST FOR AN INVERSION,
  AND IT FOUND THE THIRD TEST LOCATION (WP-11.10).** The floor's first run agreed with the fault
  on 2 plans and DISAGREED on `good-03`, which the fault convicted at *"22.6 against between 33.7
  and 39.8"* -- a band in different units, because `greek-revival-american` carries an
  `exceptions[].bounds_test` that SUBSTITUTES for the primary. **A fault's tests live in three
  places and the third is the one that bites**; the floor was right about the primary and the
  primary was not the rule in force.
- **THE WP-11.6 FINDING DIGEST IS OVER EVERY FINDING, NOT ONLY THE DRAWN ONES, AND WP-11.9 SHIPPED
  RED ON IT (found by the build, 6 Sep 2026).** `test_a_one_rectangle_plan_is_UNTOUCHED_finding_
  for_finding` hashes `PC.check(q)["findings"]` ENTIRE, so a new ROOM-layer finding moves it just
  as a drawn one does. WP-11.9 was committed at about 10% of the suite at a stop hook's request
  and the run failed here **forty-nine minutes in**. **That is the mechanism working exactly as
  this file records it**: a package that commits before its build finishes learns what it broke
  from the build. Nothing was wrong with the change -- the pin's job is to make a movement
  ACCOUNTED FOR rather than accepted. Tidewater `de953067f3b99ad2 -> 70be99010403c9f3` (192 -> 208
  rows), spec Colonial `5c76fc98f526d55a -> b5b33adeb258e516` (225 -> 238), every row attributed
  in the test's own docstring.
  **TWO ROWS LEAVE BOTH PLANS AND THAT IS THE SHARPER HALF**: the two `centre-passage-core` rules
  that GAINED a test stopped being handed to a reader, and on the Tidewater record both evaluate
  and PASS, so they emit nothing at all.
  **AND THE FIRST DIFF READ "+23 -7" AND LOOKED ALARMING.** Seven of those were the hand-off
  REWORDED (`check by hand:` -> `check by hand (strong, no machine test):`), counted once as a
  removal and once as an addition. **Normalise a rewording before reading a diff, or a real
  removal hides inside the noise of a cosmetic one** -- two real removals survived the
  normalisation and they are the two that matter.
- **A PART VI IS ENUMERATION AND A PART II IS RESEARCH, AND ONLY ONE OF THEM CAN BE GENERATED
  (WP-11.11).** `build/parti_prose.py <parti-id> [--md] [--all]` reads a parti's own groupings,
  massing and room records and sorts every sentence into `executed` / `reported` / `by hand`, plus
  the prose figures no band carries. The Tidewater diagnosis's twenty-row Part VI took a session by
  hand; **for that same parti the generated table is FIFTY rows -- 24 executed, 6 reported, 20 by
  hand, 7 prose figures** -- because the hand table was a reading of ONE SHEET and caught what that
  sheet broke, while the generated one is the whole surface. `--all` prints one line per parti
  (`five-part-palladian` largest at 30/9/26, `single-cell-hall` smallest at 12 rows).
  **A ROW THAT HAS LEFT THE TABLE IS THE ONLY EVIDENCE IT IS WORTH GENERATING**: all twenty of
  this parti's room-orientation rows moved out of `by hand` at WP-11.9 (15 executed, 5 reported).
  **The prose meter is `check_grouping_rules`'s, IMPORTED**, with a source-reading test that fails
  if this file grows `re.finditer` or its own `_WORDS` -- a second crude regex is how a corpus ends
  up with two upper bounds for one question. **A rule with no test is NOT a defect**: one is a
  REPORT by ruling, several are a reader's, and WP-11.9's §IV refuses nine with reasons; a file
  calling them all debt would argue for the mechanical execution the facade ruling refused.
- **A BLIND MUTATION IS A MEASUREMENT AND IS WORTH RECORDING RATHER THAN PATCHING (WP-11.11).**
  One of six mutations left the suite green: widening `room_figures`' room filter to the whole
  corpus changes nothing, because `prose_meter`'s room population is keyed on the GROUPINGS it is
  handed, so the grouping scope already constrains it (it reaches `bedroom` and `centre-passage`,
  both named by the parti). The filter is KEPT with its reason written above it and a test pins
  the equality, whose failure message says the comment has become wrong -- so the day the meter
  grows a room-side population, the claim stops being true loudly instead of the line quietly
  starting to matter. Patching it with a test that passed for the wrong reason was the available
  alternative and is the thing this corpus keeps catching.
- **SIXTY ROOM RECORDS STATE AN ASPECT AND NOTHING READ ONE, AND THE READING IS AUTHORED RATHER
  THAN PARSED (WP-11.9).** `daylight.orientation` is on every record in `rooms/` and had ZERO
  readers -- the same shape as `structural_logic`'s zero and `grows_by`'s one. `daylight.aspect`
  is the compass reading beside each sentence, `build/compass.py` is the ONE reader, and
  `check_rooms.py` holds each `basis` against the prose it quotes. **A regex was refused and the
  reason is one layer over**: WP-11.4's `opening_width_in` searched `servicing.heat` for `NN in`
  and gave `rooms/closet.json` -- *"None required and none wanted"* -- a 30.0 in MEASURED
  fireplace opening off a sentence about a drywall hatch. Four jobs share this syntax too:
  `larder`'s governing *"NORTH, and it is not a preference"*, `terrace`'s CLIMATE-CONDITIONAL
  aspect whose two branches point opposite ways, `breezeway`'s axis of DOORS across the breeze,
  and `garage`'s *"Any"*, which is an ANSWER. **35 state an aspect, 5 hard, 25 answer with
  something that is not a compass** -- and `applies: false` is the state a two-state reader loses,
  WP-11.4's `wants_a_hearth` lesson exactly. **A CAPITALISED PREFERENCE IS STILL A PREFERENCE**:
  the library's NORTH is shouted and licensed two sentences later, so `strength: hard` is taken
  only from words like *"and it is not a preference"* and *"HARD CONSTRAINT"*.
  **The first version of the refusal check exempted the short ones by a LIST OF FIVE LITERAL
  STRINGS** -- it fitted the corpus that existed rather than stating a rule. Five notes were
  written and the exemption deleted.
- **PLAN-N IS TRUE-N UNLESS A BEARING SAYS OTHERWISE, AND THE COST IS PAID IN THE FINDING RATHER
  THAN IN THE CODE (ruled 5 Sep 2026, built WP-11.9).** The convention `render_plan.py` has
  printed as **NORTH IS UP** since WP-2.4, made a rule. `compass.assumption()` returns one sentence
  and **all 63 aspect findings carry it**, because a reader told a library faces south deserves to
  know whether the record said so or the checker assumed it; a mutation deleting it turns the suite
  red. `site.street_bearing_deg` is the bearing that says otherwise and **0 of 16 plan records
  state one** -- `oq/no-plan-record-states-its-bearing`, which names the two readings the corpus
  cannot separate and forbids defaulting a bearing (zero is not a measured north).
  **A STATED BEARING WITH NO STATED FRONT IS COULD-NOT-EVALUATE, not the S default**: taking
  `axis.DEFAULT_FRONT` there would silently turn a real house by whatever the difference happened
  to be. `SECTOR_TOL_DEG = 22.5` is editorial and decides NOTHING on an unrotated plan -- every
  face lands exactly on a cardinal -- so widening it to lower a count would be tuning the wrong
  instrument. It is also the only route to an intercardinal at all: a window's `wall` enum is
  N/E/S/W, so `NE` cannot be written on a wall and arrives only by rotation.
- **THE ASPECT CHECK IS A ROOM-LAYER CHECK, AND THAT IS WHY IT IS NOT SILENT ON 94% OF THE CORPUS
  (WP-11.9).** A window's `wall` is AUTHORED and a door's is solver output, so an aspect is a fact
  of the DECLARED record -- WP-11.4's rule, ask what a check READS. It therefore speaks on **16 of
  16** plans instead of joining `oq/fifteen-of-sixteen-plans-name-no-parti` and
  `oq/fourteen-of-sixteen-plans-name-no-massing` in speaking on one or two. Measured: **40 rooms
  take none of the light their record asks for, 23 are glazed on an aspect it rules out, and
  exactly ONE is serious** -- `good-04`'s enclosed porch is a NORTH sunroom, which
  `rooms/sunroom.json` calls a cold glass box unusable in January. **Serious and fatal are UNMOVED
  on both shipped plans**, as for WP-9.6 and WP-11.4 -- three packages running; every movement is a minor or an info and
  every one is attributed in the report's §III.
- **TWENTY-EIGHT OF EIGHTY-SIX GROUPING RULES WERE EMITTING NOTHING AT ALL (WP-11.9).** The
  grouping layer's no-test branch read `elif hard`: a hard rule with no test was handed to a human
  by name, a rule with `measures.reported_by` said so (WP-11.7) -- and **every `strong` and
  `preferred` rule with neither was silent**, which reads exactly like a rule that passed. 28 carry
  a test, 1 reports, and 57 are now named with their severity. **It was found by a test asserting
  that a split rule's untested half was named, which came back empty**, and the guard is a COUNT of
  all three states rather than an assertion about one rule -- WP-11.7's own lesson, where a removed
  serious and an added duplicate cancelled and 63 stayed 63.
- **BOTH PASSAGE VARIABLES READ THE FLATTERING WAY, IN THE FUNCTION WHOSE OWN COMMENT FORBIDS IT
  (audit, 7 Sep 2026).** `passage_ends_with_a_door` counted qualifying DOORS against a rule whose
  `measures.quantity` is `passage_ends_reached`, and accepted any threshold-class room whether or
  not it had a way out: **two doors into one porch scored 2.0, and a porch plus a LANDLOCKED
  vestibule scored 2.0** — false passes on a `hard` rule, three statements below the comment
  saying *"reporting the best would be the flattering direction, which is the OQ 52 family"*. It
  counts DISTINCT reaches now and a threshold room must itself door the outside; both driven cases
  read 1.0 and the shipped record is unmoved at 2.0. **And what it measures is a NECESSARY and not
  a sufficient condition, which is a property of the LAYER**: a door's `wall` and `position_ft` are
  solver output and only its `to` is authored, so the declared record can say a passage reaches
  outdoors twice and cannot say those reaches are at its two ENDS — which is the alignment half,
  split out at WP-11.9, untested, and named to the reader.
  **`stair_hall_opens_off_the_passage` was the same error with the opposite fix**: it took the BEST
  of several halls, so a principal stair off the passage excused a service hall reached only from
  the dining room. **`min` is not the answer either** — a service stair that does not open off the
  passage is correct in a house of this kind, and this model cannot tell one from the other. Where
  the ground-floor stair halls DISAGREE the variable is withheld and `plan_check` reports the rule
  unjudged naming the variable it could not get. Three states, not a corrected second one.
- **THE PASSAGE RULES PASS ON THE TIDEWATER RECORD, AND THAT IS THE FINDING (WP-11.9).** The
  diagnosis's B4 -- *a centre passage whose rear door read as a window* -- is a defect of the
  DRAWING: `passage_ends_with_a_door` is 2.0 and `stair_hall_opens_off_the_passage` is 1.0. A
  package assuming the record was at fault would have "fixed" a correct record. **An end counts as
  doored through a THRESHOLD ROOM as well as directly**, because that passage's front door is
  `to: porch` -- counting only `to: exterior` reports B4 against a record that does not commit it.
  **The rule was SPLIT** (count vs alignment) exactly as rule 2 was split out of the facade share,
  and the alignment half carries no test and is named to the reader, which is what stops the count
  passing from reading as the alignment passing. And *"the stair rises in the passage"* is tested
  only in its SECOND half: `openings.stair_pass` puts a stair in a `stair-hall` and nowhere else,
  so the first half is true by construction and a test of it would be an instrument that cannot
  fail.
- **A CHECKER'S FINDINGS ENTER THE COMPOSER'S FITNESS FUNCTION THE DAY THEY STOP BEING `info`, AND
  WP-11.9'S REPORT DOES NOT CONTAIN THE WORD `score` (audit, 7 Sep 2026).** The aspect findings are
  `serious`/`minor`; `compose.SCORE_LAYERS` already maps `daylight` to the 18-point `rooms` axis;
  so the composer began ranking houses on the compass the day that layer landed. **Measured: the
  rooms axis moves −3.00 of 18 on `good-05-lobby-gallery-mansion`, −2.16 on the Tidewater plan and
  0.00 on six of the sixteen** — and on a real compose at 8 candidates the WINNER is unchanged on
  both shipped briefs while the ORDER BELOW IT MOVES (`family-georgian` swaps positions 3 and 4,
  `bungalow-small` reshuffles 4 through 7). **The penalty lands hardest on the cleanest candidate**,
  because `_axis_from_layers` takes `min(per_room, credit)` and a room already carrying a finding
  absorbs the aspect finding free. Not reverted, and the argument is in
  `oq/the-composer-ranks-on-an-assumed-bearing`: it reads the DECLARED record, every candidate is
  judged under the same north, and plan-N-is-true-N is a ruling. What is unruled is that the ruling
  was taken about a CHECKER, which reports, and this is a fitness function, which decides — on a
  site fact 0 of 16 records state. **When a layer's findings are not `info`, say what they do to
  the score in the report that adds them.**
- **AND THE FIRST MEASUREMENT OF THAT SAID 0.00 EVERYWHERE, BECAUSE THE SUPPRESSION NEVER LANDED
  (audit, 7 Sep 2026).** `plan_check` reaches `compass` through its own `_load`, which delegates to
  a `modcache` imported inside that function; a harness that loads `modcache` with raw `importlib`
  gets a SECOND cache and a second module object, so monkeypatching `compass.read` there patched
  nothing and every delta read zero — indistinguishable from an inert term, and believed once.
  **Patch what the code under test is actually holding** (`PC._load("compass", ...)`), and assert
  the suppression bit before reading any delta: `tests/test_compass.py` asserts the finding count
  falls to 0 first, for exactly this reason. This is the repo's own *a mutation that silently does
  not apply looks exactly like a guard that works*, met in a measurement rather than a test.
- **A FINDING'S IDENTITY MOVES WHEN AN UNRELATED SIBLING CLEARS, AND THE FIX WAS BUILT, MEASURED
  AND REVERTED (audit, 7 Sep 2026).** `Findings.add` separates two findings of different kinds
  about one room in one layer by an insertion ORDINAL, and its docstring calls that ordinal
  *"stable for a given plan and a given checker, which is what a diff between two evaluations of
  the same record needs."* **Driven, and that sentence is false**: shrink `backhall` until its
  depth finding clears and the aspect finding beneath it, unchanged in kind, room, layer and
  statement, moves `daylight:backhall#1` → `daylight:backhall`, so the bench
  (`PlanWorkbench.jsx` diffs on `f.id`) reports a row cleared and a new one opened for a finding
  nothing touched. Six ids churned that way at WP-11.9's merge with byte-identical statements;
  472 of 1,620 ids carry an ordinal.
  **PUTTING `kind` IN THE KEY FIXES IT (472 → 395, 0 collisions) AND WAS TAKEN BACK OUT**, because
  `tests/test_critique.py::test_the_finding_id_is_unchanged_by_the_evidence_it_carries` states the
  opposite contract citing OQ 32 -- *"evidence ... must never enter it"* -- and lists `kind` among
  the evidence beside `need_ft` and `axis`. **The full build caught it**, and changing a pinned
  contract on one session's reading is the move this same audit criticised WP-11.9 for making to
  the score. It also cost citability: finding ids expressible as a `finding:<id>` citation
  **55 → 12 of 1,620**, because `ID_CHARS` excludes the colon each segment adds
  (`oq/a-finding-citation-cannot-name-a-finding`). The twelve grouping `F.add` calls KEEP the
  `kind` they gained -- it is useful and enters no id.
  `oq/a-findings-ordinal-is-not-an-identity` asks the real question: is `kind` evidence, or is it
  identity? The test does not draw the distinction and there is one -- `need_ft` moves as the plan
  moves, a kind does not.
- **A NEW FINDING KIND COSTS MORE THAN ITS CHECK, AND THE COST LANDED IN `critique._intended_move`
  (WP-11.9).** All nine aspect findings reached the critique as `architect` -- the right class,
  since rotating a house is not a move -- **carrying "the depth rule does not govern this room
  type"**, the `daylight` layer's fall-through, a true sentence about a DIFFERENT rule handed to a
  finding it was not written for. WP-11.4's *a refusal with one message for three causes* in a new
  place, arriving the moment a second kind joined that layer. **Found by running `classify` on the
  plan, not by reading the file.** When adding a finding kind, run the critique and read the `why`
  it comes back with.
- **THE PLAN LAYER HAS A FIRE NOW, AND FOURTEEN OF THE SIXTEEN PLAN RECORDS CANNOT BE JUDGED BY
  IT (WP-11.4).** `hearth` is an ARRAY on a plan room (schema **0.7.0**), `build/hearths.py` reads
  it, `render_plan.py` draws the breast as poché, and `roof.py` stands its stacks over stated flues
  instead of at the centre of each gable end -- the Tidewater stacks moved 6.2 and 8.6 ft onto real
  fires. **A HEARTH IS AUTHORED AND NEVER INFERRED**, because `rooms/bedchamber.json` says an
  unheated chamber is historically normal and *"should be said out loud rather than quietly given a
  register"*: a checker demanding a fire wherever a type usually has one invents what that sentence
  forbids. `wants_a_hearth` returns **FOUR** verdicts -- `stated` 12, `optional` 1, `none` 5,
  `unstated` 42 of 60 records -- and `none` is the one a two-state reader loses, because
  *"Historically none"* carries no fireplace word, so the centre passage would be filed `unstated`
  and hunted for a fire the corpus positively refuses it. **The 42 are not a gap**: the records
  speak two vocabularies, period rooms stating a fire and modern rooms stating ductwork, so a
  Georgian plan built from modern room types has no room-level statement about its fires at all.
  **The massing is read conservatively -- six forms, everything else refused BY NAME** (a compound
  like *"gable-end-paired or central-stack"* is a statement about a type that admits both, and
  resolving it is authoring), which is `massing_bays`' discipline and the same reason.
  **AND FOURTEEN OF SIXTEEN PLAN RECORDS STATE NO `massing` AT ALL** -- every record in
  `plans/reference/`, the seven `good-*` included -- so every massing-gated check is silent on
  87.5% of them, and two more do not say so (`plan_check.py`'s grouping `attaches_to` branch and
  its style `massing_affinities` branch). Corpus census: 3 stated, 1 absent, 15 declined, **219 unjudged of 238 rooms**.
  `oq/fourteen-of-sixteen-plans-name-no-massing`. **Do not close it by deriving the massing from
  the parti**: that would make all three checks live on a fact the author declined to state.
- **A TABLE IS NOT THE RULE, AND INTERPOLATING ONE CLAMPS AT BOTH ENDS (WP-11.4).** The
  fireplace opening came off two rows of Morris 1734's chimney table with a LINEAR interpolation
  clamped by `max(0, min(1, t))`, so every room under a 12 ft cube got 36.0 in flat and every room
  over a 22 ft cube 49.0 flat: **6.6 in too wide on a small room, 7.9 too narrow on a large one,
  and 0.3 out in the middle** where a fixture probing one point would have called the change
  cosmetic. Morris introduces the table as *"a Table of all the foregoing Proportions calculated in
  the [preceding] Manner"* -- the rule is the source and the table is its arithmetic. **Lecture VI
  Rule II is recoverable from the 1734 first edition** (`sqrt(L + B + H) / 2` in feet, the room's
  three dimensions) and reproduces both discarded anchors to a quarter inch, which is a CONSISTENCY
  CHECK and not an independent corroboration -- where those anchors came from is unrecorded, so a
  common origin cannot be excluded. **And Rule II wants a ceiling the plan STATES**
  (`floor_to_ceiling_ft`, 11 and 10 on the Tidewater plan; `build/storeys.py` has read that field
  for two packages) while the code reached for an editorial constant on every room, one function
  from the comment refusing exactly that. The three authored openings moved 46.3/43.7/41.8 ->
  42.8/41.1/39.8 and a test holds each against the rule, which is what makes an authored figure
  checkable at all. **Still `judgment: true`, and recovering the rule does not weaken that**: no
  facsimile page has been read here, and a rule read correctly out of an English treatise is still
  an English rule. **RULE I IS CORRUPT IN THE ONLY REACHABLE TEXT** (*"add the Length 1 Bo Height of
  the Room together"*), so the DEPTH keeps its two anchors and the constant records that the rule
  behind them is UNRECOVERED rather than absent -- a third state, not a gap.
- **THE ONE GATE THAT WAS COMPILED WAS THE CHEAP ONE, AND THE ROUTE VALIDATED TWICE (audit,
  7 Sep 2026; pre-existing since WP-10.1).** `app._plan_validator` compiled the plan validator at
  the door and recorded in its own docstring that `jsonschema.validate(instance, schema)` rebuilds
  it on every call — *"the `copy_json` lesson in the other direction"*. The lesson stopped at the
  door: `core.check_plan`, `core.critique_plan` and `core.revise_plan` each still called the
  uncompiled form, so **`/api/plan/evaluate` paid 4.2 ms at the gate and then 79.1 ms again inside
  `check_plan`, on the same document — 23% of the whole server's measured 338 ms bound, spent
  re-deriving a verdict it already had.** `core.validator(name)` is the one compiled spelling now
  (`_schema_error` is its reader, three call sites), `app._plan_validator` delegates to it, and
  `corpus.invalidate()` clears it — **which `test_invalidate_clears_every_cache_that_exists_and_
  not_only_the_named_ones` demanded on the first run, naming the new cache**: that guard walks
  `core`'s module dict rather than listing caches, and it is the fourth time it has earned itself.
- **AN ABSENT OPTIONAL DEPENDENCY WAS REPORTED AS A FAILURE, AND IT HAD BEEN MASKING REAL ONES
  (found 4 Sep 2026).** Three `workbench/server/tests` asserted through packages this machine does
  not have -- two import `anthropic` (not in `requirements.txt`) and one posts to an ingest route
  that answers **501 Not Implemented** without `ezdxf`, which is the CORRECT answer and not the
  422 the test is about. All three FAILED rather than skipping, so `check_all.py` reported
  `FAIL pytest workbench/server/tests` for a reason with nothing to do with the code. **That is
  the direction this corpus names as the dangerous one, and it had a measured cost**: the build
  was red anyway, which is exactly the noise that let WP-11.4's two REAL pin failures sit
  unnoticed in the same run. Every sibling that needs an optional package already used
  `pytest.importorskip` -- `test_export_cad.py` for ezdxf and ifcopenshell, `conftest.py` for
  fastapi -- so the convention existed and these three were outside it. **A red build nobody can
  act on is worse than no build**, because the next real failure arrives inside it.
- **AND THE TWO REAL FAILURES WERE WP-11.4'S, BOTH PINS DOING THEIR JOB (4 Sep 2026).** The plan
  schema version pin in `test_ingest.py` (0.6.0 against a schema at 0.7.0 -- **caught by that pin
  for the third time in two days**) and `spec-builder-colonial`'s declared minor count in
  `test_plan_validator.py` (74 -> 75, the dining room with no fire under a massing that draws
  paired end stacks). WP-11.4 measured that movement on the PLACED key and did not run either
  suite. **Both are the same root cause as the layer-map miss**: a package that commits before its
  build finishes learns what it broke from the next package's build.
- **`openings` READS THE ROOM'S OWN MASSING ELEMENT NOW, AND THE DISCLOSURE FELL FROM SIX TO FIVE
  (WP-11.6, layer 1 of 6; it is at ZERO after layer 6 -- read `not_element_aware` in the record,
  never a count written in a sentence, including this one).** `oq/a-massing-element-is-placed-and-nothing-below-the-placer-knows-it` is RULED
  (4 Sep: an element has its own envelope and its own roof; the lot cap is on the BUILT EXTENT
  hyphen included; the hyphen is a THIRD ELEMENT carrying one room; the drawn layer measures
  `touches` against the room's OWN element) and **the ruling's operative half is the ORDER**:
  openings first, then structure, vertical_score, the lot cap, plan_check.drawn, export_ifc,
  measuring after each -- because an element-aware `openings` makes a dependency's windows real
  and therefore turns `structure`'s missing envelope into a DRAWN collision rather than a silent
  absence. **The check is a FALLING COUNT in `geometry_report.multi_element`**, six names down to
  none; do not remove a name until the layer it names reads the element.
  **THE OLD READING DID NOT LOSE THE DEPENDENCY'S WALLS, IT ASSERTED ONE FORTY-ONE FEET AWAY** --
  `x <= tol` is satisfied by any x at or west of 0.6, so a room at x = -41 tested as sitting on
  the main block's WEST face, which is the mechanism behind the entry's "a window drawn fourteen
  feet from the room". Measured on the reference fixture, refused dependency openings **9 -> 5**,
  and the five that remain are honest. **The join is the room's own `block` tag, NOT a room list
  on the block**: `blocks_record` writes id, role, x, y, width, depth and area and no membership,
  so a first version read `b["rooms"]`, found nothing on every plan, and left all nine refusals in
  place while reporting success.
- **`structure` IS PER ELEMENT NOW, AND THE DEPENDENCY'S OWN SPANS FAIL THE MOMENT THEY EXIST
  (WP-11.6, layer 2 of 6).** `build_section` runs `wall_lines`/`bearing_lines`/`span_check` ONCE
  PER ELEMENT over that element's own rooms at that element's own origin, tagging each wall and
  span. Measured: walls tagged `main` outside the main block **1 -> 0** (a dependency partition at
  x -23.3 on a 0-63 block), the dependency's own envelope walls **0 of 2 -> 2 of 2**, and a span
  across the gap is now IMPOSSIBLE BY CONSTRUCTION rather than filtered. **And its structure,
  judged for the first time, immediately fails** -- 27.0 and 20.07 ft against a 20 ft hand-framed
  cap. That is the ruling's own predicted shield lesson: teaching openings made its windows real,
  teaching structure makes its spans real. A one-element plan takes the same path with one element,
  so the sixteen one-rectangle records stay byte-identical by construction rather than by a branch,
  and neither grows an `element` key.
- **`vertical_score` IS ELEMENT-AWARE, AND HALF OF WHAT THE ENTRY SAID ABOUT IT WAS NEVER
  REACHABLE (WP-11.6, layer 3 of 6).** The entry's support credit -- an upper wall within 0.75 ft
  of a dependency line scoring as "continues to a wall below" -- **CANNOT FIRE**: `blocks_for` lays
  only level 0 into elements, so every upper room is inside the main block and every dependency
  line outside it, 14 ft away at the closest (the hyphen's own default gap) against a 0.75 ft
  tolerance. Measured, not reasoned, and PINNED so that if the placer ever lays an upper level into
  an element the claim becomes real. **What WAS reachable is the opposite sign**: a `stacks_over`
  claim naming a room in another element was CHARGED 40 points and told "is drawn clear of it",
  for a failure no placement could avoid -- the OQ 52 family. COULD NOT EVALUATE now, with its
  reason; `vertical_score` 114 -> 74 on the driven fixture. **The wet-stack test needed no change
  and that was measured too**: an upper bath over a kitchen that has moved into a detached
  dependency really does sit over no wet room. **The check lives in the ONE spelling** --
  `declared_stack_breaks` returns both states and `stack_breaks_only` is what a charge or a
  rejection may act on, so WP-11.5's hard rule and this charge cannot disagree about one claim.
  **And the join is the room's own `block` tag, NOT `footprint.blocks`**: `blocks_record` writes
  that list inside `write_record`, AFTER the search loop the map is used in, so a first version
  built an empty map exactly where the charge is decided.
- **THE LOT CAP IS ON THE BUILT EXTENT, AND ITS BYPASS WAS NEVER ABOUT MASSING ELEMENTS AT ALL
  (WP-11.6, layer 4 of 6; disclosure at TWO).** Ruling 2: *"the hyphen is roofed ground; a building
  whose covered area overruns its lot has overrun it"*, so the flank is `gap + width` per element
  and never width alone. `flank_sizes` is the sizing `blocks_for` already did, LIFTED OUT so the
  cap reads one spelling -- a dependency's width comes from its own rooms over a single-pile depth
  and never from `fp["W"]`, which is what makes the flank computable BEFORE the main block's bay
  count is chosen. Measured at an 80 ft lot: main block **63 -> 45 ft**, built extent
  **104 -> 86 ft**, `lot_capped` **false -> true**.
  **THE BASELINE WAS ITSELF WRONG -- THE THIRD PROBE OF SIX TO BE WRONG, AND THE SECOND TO READ A
  KEY THAT IS NOT THERE** (the structure probe read `bearing_lines_x`, which the section does not
  carry). The table published `lot_capped: null`; there is no such value, the probe had read
  `footprint.lot_capped`, and the record carries it at `geometry_report.lot_capped` as **`false`**.
  **That is worse than the `null` it was reported as**: `null` reads as a record declining to
  judge, `false` is the placer ASSERTING the lot did not constrain a house 24 ft wider than its
  lot. A false positive reported as an unjudged state -- the OQ 52 family in the instrument
  instead of in the code.
  **AND CHASING IT FOUND A SECOND BYPASS ON EVERY PLAN IN THIS CORPUS, WITH NO DEPENDENCY
  INVOLVED**: the centre-bay parity bump (`if odd_wanted and start % 2 == 0: start += 1`) never
  consulted the cap, so a lot holding six bays got a SEVEN-bay one-rectangle house, 3 ft over.
  **It had also made a named refusal unreachable** -- `bay_count_forced_even`'s own comment says
  *"today the only way here is a lot too narrow to hold the odd count"*, and the bump forced the
  count odd before the lot was consulted while both loops step by two, so `bays % 2 == 0` could
  never happen. Clamped to `lot_maxbay`; it fires for the first time (60 ft lot, six bays, 54 ft).
  **The massing's own stated minimum bay count STILL outranks the lot and that residue is
  DISCLOSED rather than capped**: `start = max(mb["min"], from_area)` does not consult `maxbay`, so
  a five-bay diagram on a lot holding four is 9 ft over -- shrinking below a diagram's own floor is
  decision #11's ordering run backwards and nobody has ruled it.
  `geometry_report.lot` answers in THREE states (no lot -> COULD NOT EVALUATE, never a fit) and its
  note names the floor, the lot's count and
  `oq/a-lot-too-narrow-for-the-diagrams-own-minimum-bay-count`. A lot the flank has already eaten
  refuses NAMING THE FLANK, because *"50 ft cannot hold two bays (18 ft)"* is absurd on its face.
- **THE CRITIC READS THE ROOM'S OWN ELEMENT NOW, AND IT IS THE LAYER WHOSE SYMPTOM HAD ALREADY
  GONE (WP-11.6, layer 5 of 6; disclosure at ONE).** `plan_check`'s landlocked test short-circuits
  at `if seated: continue` -- it runs ONLY on a room whose windows are all unplaced. Seating the
  dependency's windows at layer 1 took "reaches no exterior wall" findings from **2 to 0** while
  the `touches` arithmetic four lines below still read `fp_w`/`fp_h` and was still wrong. **A meter
  watching the FINDING would have crossed this layer off four commits early.** Drive the condition
  instead -- strip the placement from those windows and the test runs.
  **THE CONTROL IS WHAT MAKES IT A FIX RATHER THAN A LOOSENING**: `kitchen` and `breakfast` read
  `[]` against the main block and **`['S','W']`** and **`['S','E']`** against their own element,
  while `chamber2` and `stair` read `[]` on BOTH -- two false convictions removed and two true ones
  kept. A change that moved all four would have been a check switched off.
  **RULING 4'S SECOND HALF IS REACHABLE HERE RATHER THAN UNREPRODUCED** (contrast layer 3):
  `openings.faces_across_a_gap` returns `{face: neighbour_element}`, so the breakfast room's east
  wall reads *"exterior to the weather and interior to the view: they look across the gap at the
  main element"* while the kitchen's south and west faces, which look at open ground, take no such
  note. **The diagonal case is REFUSED rather than modelled, in one condition** -- a face counts
  only where the other element overlaps it on the perpendicular axis, because a block past the
  corner is yard.
  **The regression is pinned as a DIGEST over every finding's kind, room and statement**, not a
  count: both shipped plans are identical before and after, which is what `envelopes` returning
  `{}` below two elements buys. **When a symptom vanishes after you changed something else, find
  out which.**
- **`export_ifc` GETS A SLAB PER ELEMENT, AND THE FIX HAD TO BE WRITTEN WHERE IT COULD BE MEASURED
  (WP-11.6, layer 6 of 6; DISCLOSURE AT ZERO).** `ifcopenshell` is optional, absent here and absent
  in CI, so `export_ifc.py selftest` reports COULD NOT EVALUATE in every run `check_all.py` has ever
  made -- **a slab rule written inside the writer would have been "fixed" against a check that
  never runs.** `export_ifc.slab_boxes(plan, section, t_ext)` is PURE ARITHMETIC over the section
  and the blocks and only the entity emission needs the library: computed where a test can read it,
  emitted where it cannot. The defect: ONE slab per storey sized `W + 2t` on the MAIN BLOCK while
  every `IfcSpace` is placed from its room's own ABSOLUTE rectangle, so the main slab spanning
  `x[-1.29, 64.29]` left three rooms at `x[-41.0, -14.0]` over nothing -- **3 -> 0**. **The
  single-slab baseline is reconstructed as a test of its own**, so the pair has something to be
  measured against rather than being one number standing alone. A dependency gets a GROUND slab and
  no upper one, which is the building rather than an omission (`blocks_for` lays only level 0 into
  elements) -- the function reads the placed ROOMS rather than crossing every element with every
  storey, which makes that true by construction. The main block's slab keeps its old name and
  `tdl_id` exactly; only a second element's carries a suffix.
- **THE DISCLOSURE REACHED ZERO AND THE BLOCK DID NOT VANISH WITH IT (WP-11.6).** The ruling's check
  was a falling count -- "six today and must name five, then four, then none" -- and
  `not_element_aware` is `[]`. **The note may no longer say COULD NOT EVALUATE**, and that is the
  harder half: with nothing unjudged those words are a FAKE UNJUDGED, which this corpus treats as
  exactly as dishonest as a fake pass. The block kept TWO facts that outlive the six layers and
  **ITEM 4 KILLED ONE OF THEM IN THE SAME PACKAGE**: it said `engine="cp"` refuses a multi-element
  plan, "so the engine that PROVES is unavailable" -- and the prover places per element now, so
  that sentence became a false statement about the engine in the FLATTERING direction, the same
  fake-unjudged shape one paragraph up. What survives is that **the roof is still derived for the
  main block alone** with no stated ridge relation per element, and that the abutment between two
  ADJACENT elements is nobody's rule (refusing a door across a gap and stating why is honest, and
  is not the same as knowing when two elements ought to touch).
  **AN EMPTY LIST IS NOT THE QUESTION CLOSED**: two of the ruling's four items are unbuilt (the
  per-element roof, and the abutment between adjacent elements), and
  `oq/a-massing-element-is-placed-and-nothing-below-the-placer-knows-it` stays open on them.
- **CP-SAT PLACES PER ELEMENT, AND TWELVE DOWNGRADED WALL PINS BECOME FOUR (WP-11.6 item 4).**
  `geometry_cp._boxes` gives each room its own element box, read from `geometry.blocks_for` -- the
  ONE spelling both engines share, taken from the plan rather than passed by the caller because
  seven `_build` call sites would each have had to pass one and a reader that forgot would model a
  wing inside the house, which is the very defect the refusal existed to prevent arriving through
  its fix. **With one element every room maps to `(0, 0, Wi, Hi)`**, the pair the model spelled
  inline at every site, so the sixteen one-rectangle records take the same path -- and the guard is
  the MODEL, not a placement: the serialised `_build` proto is **byte-identical on all sixteen,
  hard and objective**, which is stronger than sixteen ninety-second solves and costs nothing.
  **AND THAT SENTENCE WAS PUBLISHED ONCE BEFORE IT WAS TRUE, ON AN INSTRUMENT THAT COULD NOT
  FAIL.** The harness called `m.Proto().SerializeToString()`, which this build of ortools does not
  have (`CpModelProto` is the C++-backed helper here); it threw `AttributeError` on BOTH sides, so
  `diff` compared two identical tracebacks and printed BYTE-IDENTICAL. Believed three times, and it
  reached this file and the report. Re-derived with `str(m.Proto())` -- plus an assertion that a
  model serialises to more than 5 KB, so an empty read cannot pass again -- **the objective model
  had moved on seven of the sixteen**: `_EXT` widened four variable domains unconditionally, on the
  argument that a looser domain cannot change an answer. **A DOMAIN IS AN INPUT TO PRESOLVE, NOT A
  COMMENT.** `_wide` widens only above one element and
  `test_no_shipped_plan_gets_a_WIDENED_domain` computes the bound the way `_build` does rather than
  quoting it, with a multi-element control so it cannot pass by never widening.
  Measured on the Tidewater record at 90 s, seed 7: one rectangle **12** downgrades, the same
  record with the three service rooms tagged into a west dependency and NOTHING else changed
  **4**, the package's fixture (tagged and walls re-declared) 5. **Twelve to four with not one
  declared fact touched** -- the diagnosis's own sentence measured, because a service room
  declaring N/S/W is declaring the exposures of a WING.
  **THE HYPHEN'S ABUTMENT NEEDED NO NEW CONSTRAINT, WHICH THE PLAN TEXT HAD CALLED "THE SEVENTH
  DEFECT"**: `_build`'s door rule is already a hard abutment (`a.x + a.w == b.x`), vacuous while
  every room shared one rectangle and real the moment the elements are. What it needed was the
  OTHER half -- a door between elements that do NOT touch is not the model's fact, stated in
  `refinements`, because a detached dependency is detached and proving a buildable house
  impossible is the one thing a hard constraint here must never do. `_abuts` is the test and a
  shared CORNER is not one: no leaf fits in a point.
- **A SEARCH THAT TOLERATES AN OVER-SIZE AND A PROVER THAT REFUSES IT ARE THE SAME DEFECT READ
  TWICE, AND ONLY ONE OF THE TWO SAYS SO (WP-11.6 item 4).** `derive_footprint`'s
  `a0 = sum(r["_area"] for r in prep[0])` counted a dependency's rooms into the MAIN block while
  `flank_sizes` sized that dependency from the same rooms and laid it BESIDE the block -- the
  wing's area counted twice, **2,405 sf of main block for 1,863 sf of main-block rooms, 29% over**.
  The hill-climb absorbed it silently as empty floor. CP-SAT, which has a coverage floor, reported
  the house INFEASIBLE at every bay count *"even with every declared requirement dropped"*. Sizing
  it from its own rooms moved the main block 63 x 38.17 -> 45 x 41.4 **and every measurement
  WP-11.6 had published on its own fixture with it**: layer 1's refusals 9 -> 5 became 9 -> 5 ->
  **0**, layer 5's landlocked control fell from two rooms to one (`chamber2` reaches its east wall
  in an honestly-sized block), the kitchen's lit walls went `["S","W"]` -> `["N","S","W"]`, and the
  three-element built extent 118 -> 100 ft with `flanking_ft` unmoved at 55. **The identities held
  and the literals moved**, which is the difference between a guard and a measurement.
  And the multi-element DISCLOSURE was attached in `write_record` only -- the heuristic's writer --
  so the one engine every multi-element plan was SENT AWAY FROM was the only one that disclosed
  anything about them; the first proved dependency placement came back `multi_element: null` on a
  record carrying two blocks. Also found: `_score` never passed `bounds` to `exterior_score` while
  the hill-climb has since layer 4, so a wing room's declared walls were charged against the WING
  on one engine and the main block on the other.
- **AN UNREACHABLE BOUND LOOKS EXACTLY LIKE NO BOUND, AND A SATISFIABILITY TEST CANNOT SEE A
  LOOSER MODEL (WP-11.6 item 4).** Every site in `_build` that read the footprint as the whole
  building had to become the room's own element; all but one were found by reading, and the one
  that was not is `m.NewIntervalVar(x, w, m.NewIntVar(0, Wi, ""))` -- **the interval's END
  variable**, which
  carries no constraint of its own, so nothing in the source reads as a bound on where a room may
  be. A west wing's rooms end at x = -14 and that domain cannot hold a negative number, so the
  model came back INFEASIBLE with every assumption cleared and NO CONFLICT TO NAME. Found by
  bisecting the model, not by re-reading it.
  **SEVENTEEN MUTATIONS. THE FIRST SWEEP OF FIFTEEN CAUGHT ELEVEN, THE FOUR MISSES SHARED ONE
  SHAPE, AND RE-RUNNING THE CONTAINMENT MUTATION AGAINST ITS NEW GUARD EXPOSED A FIFTH** (the DEPTH
  bound, unreachable from the corpus because a dependency is centred on the main block's axis and
  never deeper than it, so it is DRIVEN by replacing `blocks_for` as layer 6's garage branch had to
  be; seventeen of seventeen on the re-run). The shape of the four:
  the tests asserted that the tagged model is SATISFIABLE and that the returned solution sits
  inside the wing, and satisfiability is a weak instrument -- a LOOSER model is still satisfiable
  and a returned solution can happen to be contained, so every mutation that merely WIDENED a
  bound passed. Three lessons: an **assumption literal is invisible to a test that clears
  assumptions** (the wall pins); a suite that only ever builds the HARD model **has not tested the
  objective at all** (the bay grid, whose `ev` domain of `[0, span]` makes a negative edge
  infeasible rather than merely worse); and **a west wing tests only the lower half of every
  bound** -- `x + w <= Wi` is LOOSER than the wing's own east face at negative x, so the first
  containment guard passed under mutation for the wrong reason (the coverage floor refused the
  intruding rectangle). An EAST wing is the discriminator and there is a fixture for it now; the
  DEPTH bound is the fifth miss named at the head of this entry, and has none.
- **A NEW FINDING IN THE DRAWN LAYER MUST GO THROUGH `_add`, AND A RULE THAT BECOMES A REPORT MUST
  NOT GO SILENT (WP-11.7/11.8, found by a RED BUILD after a hook-driven commit).** Four failures,
  all mine, all caught by guards that already existed. **`F.add` instead of `_add`**: WP-9.1 set
  the engine once in `drawn_layer` and passed it through one wrapper *"so no call site can omit
  it"*, and the facade block's two `info` findings omitted it -- `test_evaluate_matches_cli` fails
  because the bench's drag path places with the SEARCH by name while everything else takes the
  proof, so a drawn finding with no engine breaks the parity that stops a mid-drag fatal reading as
  the house changing. There is a source guard now (the layer holds exactly ONE `F.add(`, the
  wrapper's own definition) beside a behavioural one.
  **AND A RULE THAT LOST ITS TEST WENT SILENT**: turning `centre-passage-core`'s facade-share test
  into a report left it emitting nothing at all in the grouping layer -- no evaluation, no unjudged
  note. `measures.reported_by` was added for exactly that and its schema description says *"it
  exists so that a rule with no `test` cannot read as a rule nobody executes"*; **the field's
  purpose was written and then not honoured.** `plan_check` emits `REPORTED, not required` naming
  the reporter and the advisory band. The other two were an unsorted directory read in a new test
  and the WP-11.6 finding digest moving by exactly the facade rows (+13 Tidewater, +1 spec
  Colonial) -- re-pinned with the count, because **a digest that moved by MORE than the change
  accounts for is the failure that pin exists to catch**.
- **A PROOF OF FEASIBILITY IS NOT A PROOF OF COMPOSITION, AND THE DEMERIT SCORE ALONE LIES ABOUT
  WHICH HOUSE IS BETTER (WP-11.8).** CP-SAT's phase A proves the hard set; phase B carries every
  compositional term the corpus has, and when it times out `objective` is null and the drawn house
  is whatever the solver reached FIRST -- no term for the front, the axis, the mirror pair or the
  stack was evaluated on it. `geometry._offer_the_alternative` then runs the hill-climb (~0.3 s,
  that branch only) and records `geometry_report.solver.alternative`.
  **IT RECORDS TWO NUMBERS AND THE SECOND ONE IS THE POINT.** On `spec-builder-colonial` the search
  scores **592.3** against the proof's **789.3** -- 197 points better -- and buys it by breaking
  **SIXTEEN declared facts the proof holds** (0 against 16). The ruling says to offer the search
  "with its demerit score" and that score ALONE reads as the better house; it is the cheaper one.
  The comparison is judged against the PROOF'S downgrade list, because a heuristic record carries
  none of its own and charging it for pins CP-SAT proved impossible would rig it the other way --
  `hard_fact_violations` takes `extra_downgraded` for exactly this and its docstring already said
  so. **No surface may print one number without the other**, and the plate line, the bench
  paragraph and the record all carry both.
  **THE BENCH SAID "PROVED, NOT SEARCHED" OVER EXACTLY THAT PLACEMENT** -- `PlanWorkbench.jsx`,
  the diagnosis's J2 -- and says **proved feasible** now, with the composition's absence stated.
  `corpus._placed` records `solver.drawn_by` including an `input_digest` taken BEFORE the solve,
  which is J6: two CP runs of one record agree to the foot, so when two sheets of "the same house"
  disagree the INPUT differed, and the plate carried nothing that would let a reader tell.
- **WHICH PLAN DEMONSTRATES A BUDGET-DEPENDENT DEFECT IS ITSELF BUDGET-DEPENDENT (WP-11.8).**
  `oq/a-proof-of-feasibility-is-not-a-proof-of-composition` was ruled on
  `tidewater-georgian-careful`, and on this machine that plan no longer reaches CP at all: `auto`
  spends its 25 s and falls back to the hill-climb (`fallback: budget`). The live case is
  **`spec-builder-colonial`** -- the OTHER shipped reference plan, which the diagnosis never named
  for this. **Quoting the Tidewater run as the live example would now be wrong**, and the register
  entry is corrected rather than left to read as current. The same reason makes the test fixture
  DRIVEN rather than the corpus: a fixture that IS a shipped plan would make these tests
  statements about a 25-second budget.
- **THE FACADE IS A RESULT NOW, AND THE FINDING OF THE PACKAGE IS A COINCIDENCE (WP-11.7).**
  `build/facade.py` derives the rhythm the plan's own `footprint.bays` imply, compares the drawn
  front against it and REPORTS -- it composes nothing, because the ruling's second half is that the
  commitment sequence is how findings are EXPLAINED and not how they are resolved (Glassie's own
  rule sets are order-independent). It lives in `plan_check`'s **drawn** layer because everything
  it reads is a placement, which is WP-11.4's rule for choosing a layer.
  **MEASURED on `tidewater-georgian-careful`: serious 63 -> 62, minor 88 -> 101.** The serious is
  the ruling's own first commitment landing: `centre-passage-core`'s facade-share test was HARD and
  convicted this house at a measured **0.136** against 0.18-0.27, and under the ruling the share is
  a CONSEQUENCE reported rather than an input the passage may be sized from. Its `test` is gone,
  its severity is `preferred`, the band survives as `measures.advisory_band` -- and the 8 ft floor
  is a DIFFERENT rule and stays hard. `passage-that-is-a-corridor`'s `correct_practice` no longer
  opens *"Size the passage from the facade"*. The thirteen new minors are seven bays of the front
  carrying no opening and six rooms whose declared window count disagrees with the bays their front
  wall spans -- `chamber2` spans two bays and declares none.
  **`elevation._face_bays` COMPOSED THE FRONT FROM A PACK FORMULA AND NEVER READ `footprint.bays`**
  -- two records built from different rules with nothing comparing them, OQ 85's shape, four hundred
  lines from OQ 85's own fix. **They AGREE on both shipped plans (7/7 and 5/5)**, so the elevation
  takes the plan's count now and the corpus output is byte-identical: a second rule removed, not a
  new answer. Only the faces spanning the WIDTH take it -- a gable end's span is the depth and
  handing it the width's count is the OQ 48 error in a new place. **And because they agree, the
  corpus cannot test the join**: a mutation deleting it leaves every natural assertion green, so
  the guard DRIVES the plan to nine bays, which the formula would never pick (WP-8.11's rule).
- **A BAND STATED IN A RECORD AND TRANSCRIBED INTO ITS READER, FOUND BY `check_rooms.py` AND NOT
  BY `validate.py` (WP-11.7).** Adding `advisory_band`/`reported_by` to a grouping rule's
  `measures` failed `check_rooms.py` -- the sub-schema is `additionalProperties: false` -- **while
  `validate.py` passed**, which is worth knowing: the two do not check the same things about a
  grouping. Chasing it found the code half: `facade_share` had the pair written into it as a
  literal beside the rule that states it, one rule in two places, **committed inside the function
  whose whole subject is one rule in two places**. The schema is widened and its field description
  says a rule carrying `advisory_band` may NOT also carry a `test` on the same quantity, because
  that is requiring and reporting one number at once.
  **AND THE GUARD AGAINST IT FLAGGED THE FIX'S OWN COMMENT**, which quoted the figures to explain
  the defect -- the note demonstrating the finding by committing it. Reworded rather than exempted,
  which is the move this file already records for the citation guard. Its first version was also a
  bad instrument, flagging any file containing both numbers anywhere and matching three unrelated
  files' constants; it searches for the literal pair's SHAPE now.
- **TWO ERRORS CANCELLED AND THE TOTAL DID NOT MOVE, WHICH IS HOW THEY WERE FOUND (WP-11.7).**
  The first draft of `facade.compare` emitted `front-door-off-the-centre-bay` while `plan_check`
  already emits `drawn-door-off-the-centre-bay` from WP-11.3's axis reading -- **the same rule
  spelled twice, in the package whose own ruling is about not saying one thing in two
  vocabularies** -- and the two DISAGREED about the number, because `axis.door_bay` returns a
  ZERO-based index and the older finding adds one for the reader. A sheet carrying both would have
  given one door two bay numbers. It was invisible in the totals: removing the facade-share hard
  test took one `serious` away and the duplicate put one back, so 63 stayed 63. **Found by asking
  why a serious finding had been added and the serious count had not moved**, then reading the
  findings rather than the totals.
- **FIFTEEN OF SIXTEEN PLAN RECORDS NAME NO PARTI, so the facade layer is silent on 94% of this
  corpus (WP-11.7).** `facade.rhythm` derives for ONE record -- `tidewater-georgian-careful`, which
  WP-11.2 authored. Every reference plan **and `spec-builder-colonial`** name none, so the whole
  block is one `info` naming the reason, which is not a pass. **The refusal is correct and the
  count is the deliverable**; `oq/fifteen-of-sixteen-plans-name-no-parti` is the sibling of
  `oq/fourteen-of-sixteen-plans-name-no-massing` one field over, and it forbids deriving the parti
  from the massing, the style or the room list in the same words the massing entry uses. **Do not
  close either by lowering the finding's severity**: an `info` on fifteen records is already close
  to invisible.
- **A PARTI MAY STATE ITS OWN MASSING ELEMENTS NOW, AND THE CORPUS REFUSED THE FIRST DIAGRAM THAT
  DID, THREE TIMES (WP-11.6).** A parti room carries `block` and `hyphen` (parti schema),
  `compose.py` copies both onto the plan record exactly as it copies `stacks_over` -- **the
  composer wrote no `block` on any room until this**, so the only route into the multi-element
  machinery was a caller-supplied record. Re-authoring `centre-passage-double-pile` with its
  service in a dependency was then refused by `check_partis.py` in all THREE arrangements, each
  time by a HARD room rule: all six service rooms out -> *"Butler's Pantry does not reach a dining
  room through a direct door"*; butler's pantry kept in the main block with a `gallery-corridor`
  hyphen -> *"Hyphen does not reach a stair hall through a direct door"*; the same with a
  `breezeway` -> *"Butler's Pantry does not reach a kitchen through a direct door"*. **The three
  are jointly unsatisfiable once the elements are real**: the butler's pantry must directly door
  BOTH the dining room and the kitchen, a door between two elements cannot be placed unless the
  rooms abut (measured 5 of 5 unplaced, one reason), and any boundary between dining and kitchen
  cuts one of the two. **`five-part-palladian` appears to do this correctly and only appears to** --
  it satisfies every rule because NOTHING READS ITS COMPOSITION, and the rules were never tested
  against a diagram whose elements exist. `oq/three-hard-room-rules-forbid-a-detached-kitchen`.
  **The change is worth making and that is measured**: on `family-georgian`, fatal findings
  **17 -> 10**, serious 76 -> 72, cross-element doors unplaced **0 of 1**, the whole service block
  and the stair no longer unreachable -- **while `compose.score_candidate` rates the better house
  SEVEN POINTS WORSE**, 73.5 -> 66.5, which is its own question. The parti is reverted until ruled.
- **THE FLANK IS STATED RATHER THAN SEARCHED FOR, WHICH IS `courtyard_slice`'S OWN MOVE (WP-11.6).**
  `geometry.hyphen_anchors` reads the door graph for a crossing THROUGH A LINK and
  `geometry.flank_slice` lays those rooms against the element's shared face as a strip, then slices
  the rest -- *"the search is good at slicing a range and has no way to know which of its edges
  matters."* **The search really cannot find it and that was SWEPT**: `adjacency_score` already
  charges every non-touching door pair, so the placement pays at every candidate, and at the
  shipped **250** the butler's pantry never reaches the shared face on either seed, at **1,000** it
  does on both, at **2,000** on one. **Four packages have now measured a placement rule whose
  verdict is a property of the pool** (`oq/a-placement-rule-is-free-at-a-pool-the-server-cannot-afford`),
  and this is the sharpest, because here the pool decides whether the house is drawn CONNECTED.
  **SCOPED TO THE LINK, and the scoping is what keeps the fixture honest**: a first version
  anchored on any cross-element door, and four of them on this package's own fixture cross OPEN
  GROUND with no hyphen room, where no laying of rooms can place a door -- a detached dependency is
  detached. Unscoped it moved the placement for nothing and turned FIVE of the package's own
  published measurements red; scoped, that fixture is byte-identical and the fixture that has a
  link keeps every gain (`butlers -> hyphen` places, `butlers -> kitchen` correctly does not).
  **The centre passage is not available as a house-side anchor**: stating a strip for it put the
  passage **5.85 ft outside the main block** and took the composed house from 11 fatal findings to
  14, so `flank_slice` takes the anchors that FIT, smallest first, and refuses the rest.
  **And the garage joins the element its anchor is in** -- `attach_garage` doors its mudroom onto
  the kitchen, which may now be in a wing. **That branch is unreachable from the corpus and a
  mutation deleting it left the whole suite green** until a driven test existed (WP-8.11's rule);
  six of six caught on the re-run.
- **A MULTI-EDIT SCRIPT THAT ASSERTS BETWEEN ITS EDITS WRITES NEITHER, AND THE COMMIT SAYS IT WROTE
  BOTH (WP-11.6, found at layer 6).** Two replacements went into one `PLAN-OF-ACTION.md` script,
  the SECOND assertion failed, and the script died before `write_text` -- so the first did not land
  either. Re-running only the second put the layer-5 section in **beneath a status line still
  saying "layers 1 through 4" and "two"**, and that shipped in a pushed commit whose message says
  the plan board was updated. It is `65901a2`'s shape exactly, which this file records as *"the
  hand correction itself failed to land"*. **Assert before editing anything, or write what
  succeeded -- and RE-READ THE FILE after correcting a number in it**, which is still the only
  thing that has ever caught one of these.
- **TWO OF THE SIX PROBES READ ZERO ON THEIR FIRST RUN AND NEITHER ZERO WAS A DEFECT'S ABSENCE
  (WP-11.6).** The openings probe looked for a window drawn FAR FROM its room and found none,
  because the real defect is a window REFUSED outright ("the placement puts this room on no such
  boundary wall"); the structure probe read a `bearing_lines_x` key that does not exist. **A probe
  pointed at the wrong defect and a probe reading a missing key both report 0, and 0 reads as
  nothing-wrong** -- the same shape as the stacking meter's missing `vertical` key one package
  earlier, twice in two packages. **A THIRD was wrong and was only caught at its own layer**: the
  lot probe read 0 honestly on the shipped 140 ft lot and needed an 80 ft one to fire, and then
  published `lot_capped: null` off `footprint.lot_capped`, which does not exist -- the record says
  `false` at `geometry_report.lot_capped`, which is worse (see the lot-cap entry above). So of six
  probes, three were wrong and two of those read a key that is not there.
  `vertical_score`'s probe read 0 and was recorded as NOT REPRODUCED rather than as absent, and
  that judgment SURVIVED layer 3 -- the support credit it looked for really cannot fire -- but the
  layer had a defect of the opposite sign the probe was not pointed at.
  **Before believing a meter's zero, make it report non-zero once** -- and before believing its
  non-zero, check the key it read.
- **DECLARED STACKING IS A RULE IN THE SEARCH NOW, AND ITS COST IS A PROPERTY OF THE POOL RATHER
  THAN OF THE RULE (WP-11.5).** `geometry.declared_stack_breaks` is the ONE reader of a
  `stacks_over` claim against a placement, on `plan_check`'s own strict-intersection rule; the
  search keeps TWO incumbents (best overall, best breaking no declared claim) and prefers the
  second when it exists. **It is not a rejection**: an emptied pool is a placement failure where
  the corpus wants a stated compromise, and when no strict candidate exists
  `geometry_report.stacking` SAYS SO and names the count -- a hard rule that quietly becomes a
  charge is worse than the charge. `geometry.STACK_HARD` is the switch; clear `_SOLVE_CACHE`
  between settings. **MEASURED: 70.5 points at the shipped 250 candidates, 24.9 at 500, and
  NOTHING at 1,000**, where the unconstrained winner already satisfies every claim. Broken claims
  4 -> 1 at 250 and 4 -> 0 at 1,000 on the spec Colonial, 8 -> 2 and 3 -> 0 on the Tidewater.
  **IT SHIPS DEFAULTED OFF (`STACK_HARD = False`) AND THE NUMBER THAT DECIDED THAT IS
  STRUCTURAL**: on `spec-builder-colonial` the strict candidate introduces **two over-capacity
  clear spans where there were NONE, the worst 40.0 ft against a 20 ft capacity**, while on the
  Tidewater plan the same rule takes spans 2 -> 4 with the worst falling **53.9 -> 36.0 ft**. Two
  shipped plans, opposite structural verdicts. Better rooms against worse structure is a trade for
  a person; `tests/test_stacking_rule.py` DRIVES the flag rather than reading the corpus's own
  state (WP-8.11), so the other setting is guarded rather than dead. **The one blind guard of the
  package was the no-strict-candidate DISCLOSURE** -- both shipped plans always find a strict
  candidate at 250, so that branch never ran and deleting it left the suite green. A pool of ONE
  forces it; six of six mutations caught on the re-run.
  **THREE PACKAGES HAVE NOW MEASURED A TERM WHOSE VERDICT DEPENDS ON THE POOL** -- WP-7.4's
  stacking weight looked inert at 250 and moved 12 candidates at 2,000, WP-11.3's centre-bay term
  changed behaviour at 1,500 -- **and the pool has never been the subject**:
  `oq/a-placement-rule-is-free-at-a-pool-the-server-cannot-afford`.
  **AND THE CRITIC'S KEY DOES NOT SEE THE BENEFIT, WHICH IS IN THE ROOM SIZES.** On the spec
  Colonial, rule off against on: the **Stair Hall goes from 36 sf against a 76 sf floor (53%
  SHORT) to 64 sf (16%)**, the Mud Room 16% -> 6%, the Study joins at 16%, total shortfall
  **46 sf -> 30 sf**. The minor-finding count ROSE while the house got materially better, because
  a finding count weights a waste stack landing on nothing the same as a label. **Read the rooms
  before quoting the key on a placement change.**
  **The massing selector this package was written around DOES NOT EXIST**: all 40 massings carry a
  `structural_logic` string and NOT ONE says the upper floor repeats the lower. The corpus's one
  such sentence is on a parti, and one instance is not a population a prose reader may be built
  on. `stacks_over` is the authored, machine-readable statement and it needs no selector.
  **OQ 95's refusal of the CP HARD PIN STILL STANDS** -- the downgrade loop reads
  `kind == "wall"`, so a stack pin outranks every authored exterior wall and a stack-only core
  reports infeasible rather than relaxing. Teaching it a second kind needs an ORDERING ruling
  between an authored `stacks_over` and an authored `exterior_walls`, and the corpus says both
  things: exterior walls "are aspirations, not rectangle edges", and OQ 95 MEASURED an authored
  kitchen wall being downgraded to serve a stack.
- **A NEW FINDING LAYER MUST BE MAPPED TO A SCORING AXIS, AND WP-11.4 PUSHED WITHOUT DOING IT
  (found by WP-11.5).** `plan_check` gained a `hearth` layer and `compose.SCORE_LAYERS` did not
  gain a `hearth` key, so both findings landed in `score_unclassified_layers` and no axis counted
  them. **The guard worked exactly as designed** --
  `test_score.py::test_every_layer_the_validator_emitted_is_classified` went red naming the layer
  AND the remedy in its own assertion message -- and the reason it was not seen before the push is
  the process, not the guard: **a stop hook asked for a commit while the full build was still
  running, and the build was the only thing that could have caught it.** A `check_all.py` that has
  not finished is not a green build; if a push has to go out first, say so and re-run.
  **`SCORE_LAYERS` IS PINNED BY A TEST WHOSE MESSAGE IS AN INSTRUCTION**: *"Re-measure the returned
  sets before re-pinning"*, because a layer is worth a different number of points on a different
  axis and an independent audit once moved `grouping` from canon to rooms and got a DIFFERENT
  returned set with the whole suite green. Measured three ways on family-georgian before re-pinning
  -- unmapped / rooms / canon return the SAME SET IN THE SAME ORDER, and only the two candidates
  carrying hearth findings move (78.7/68.7, 78.4/68.4, 78.1/68.3). The axis choice changes nothing
  today, so the argument decides it: `rooms`, because a room's fire is read from that room's own
  `servicing.heat` and `servicing` already maps to `rooms`. The compromise is stated beside the
  mapping -- `hearth-off-the-stack-wall` is a record-against-massing fact that belongs on `canon`,
  and splitting one layer across two axes is the re-weighting the `drawn` note declines.
- **THE HEARTH CHECK WENT INTO THE ONE LAYER THAT CANNOT RUN IT (WP-11.4).** It was written into
  `plan_check.drawn_layer`, which early-returns on a record with no placement -- and NOTHING
  `hearth_report` reads is a placement: the room's authored `hearth`, the massing's `hearth`, the
  room type's `servicing.heat`. So `spec-builder-colonial`'s dining room, which has no fire under a
  massing that draws paired end stacks, produced **no finding, no census and no reason** until
  somebody placed it -- a check that could not fire reading exactly like a check that passed, in
  the package written to stop that. It runs beside the other declared-record layers now and
  `hearth_summary` is published on an unplaced record; the finding kinds lost their `drawn-` prefix
  (`room-without-a-hearth`, `hearth-off-the-stack-wall`). **`breast` and `stack_axes` DO read
  placement** and belong to the renderer and the roof; a placed hearth check -- a breast
  overlapping a door or a furniture run -- would belong in `drawn_layer` and is not built. **Ask
  what a check READS before choosing its layer**, not what it is about.
- **THE ROOF'S HEARTH RECONCILIATION SWALLOWED ITS OWN FAILURES, AND `hearth_report`'S BRANCH
  ORDER IS LOAD-BEARING (WP-11.4).** `roof.py` wrapped `stack_axes` in a bare
  `except Exception: axes = None`, which reverts to the centre-line rule SILENTLY and then says
  *"this record states no hearth"* about a record carrying three -- the sheet drawing stacks over
  nothing while the plate asserts there is nothing to stand over. That is WP-9.1's `except: pass`
  exactly. **Four note states now**: positioned over N stated flues / states N and none could be
  positioned / COULD NOT BE READ, with the exception text / states none, *"not a house with no
  fires"*. And in `hearth_report`, **`none` is tested BEFORE the unreadable-massing branch**, so a
  room the corpus positively refuses a fire (`rooms/centre-passage.json`: *"Historically none. The
  passage is the unheated buffer between two heated rooms"*) stays `declined` whatever the massing
  says; reversed, the corpus's own refusal is downgraded to "nobody could tell", which is the
  fake-unjudged direction and is as dishonest as a fake pass. WP-8.11's `kit.forbidden` ordering
  lesson in a new place, with its own guard, because the test that happened to catch the mutation
  was about the readable case.
- **A NOTE ON A DATA RECORD CAN CLAIM A CHECK THAT DOES NOT EXIST, AND THIS ONE WAS WRITTEN BY THE
  PACKAGE REMOVING THE SAME SHAPE ONE LAYER DOWN (WP-11.4).** The Tidewater dining hearth was
  authored on the W gable with a note saying its disagreement with `rooms/dining-room.json`'s
  *"interior wall opposite the sideboard"* *"is reported by build/hearths.py rather than resolved
  silently."* **It is not.** The only comparison made is against the MASSING's stack walls, and W
  is exactly where `gable-end-paired` puts them, so it passes in silence. Corrected, and
  `tests/test_hearths.py` pins the actual scope so an absent finding cannot be read as a comparison
  that came back clean. **The obvious fix was measured and refused**: a prose reader over
  `servicing.heat` for a named wall returns five hits of which **two** are the thing sought --
  `dining-room` and `bedchamber` real, `drawing-room`'s *"compositional centre"*, `library`'s
  *"clear of the chimney breast"* and `breezeway`'s *"each pen has its own gable-end hearth"* three
  different jobs sharing one syntax. That is
  `oq/a-room-records-prose-states-a-floor-its-own-band-does-not` exactly.
  `oq/a-room-record-names-the-wall-its-fire-stands-on-and-nothing-compares-it`.
- **A FIGURE LIFTED OUT OF PROSE ABOUT SOMETHING ELSE WAS PUBLISHED AS MEASURED, BY THE PACKAGE
  WRITTEN TO STOP A VERSION OF THAT (WP-11.4).** `opening_width_in` searched a room record's
  `servicing.heat` for `NN in` and took the first hit. `rooms/closet.json` opens *"None required
  and none wanted"* and four clauses later describes a closet ceiling *"drywalled from a stepladder
  through a 30 in opening"* -- an air barrier, about a DOORWAY -- so a room that wants no heat at
  all published **30.0 in at `judgment: false`**, a measured fireplace opening. **The gate is
  `wants_a_hearth`'s verdict, NOT a tighter regex**: a pattern cannot tell a doorway from a
  chimneypiece and the verdict already can, and tightening the pattern until the number looks right
  is the move `check_grouping_rules.py`'s prose meter exists to refuse. After the gate,
  `bedchamber`'s *"30-36 in opening"* is the ONE own-figure in all 60 records, which is what
  `build/hearths.py`'s docstring had been claiming while there were two. **It was found by
  re-DERIVING a claim in the package's own report rather than re-reading it** -- WP-9.5's
  technique, and still the only thing that has ever caught one of these here.
- **A REFUSAL WITH ONE MESSAGE FOR THREE CAUSES TELLS MOST OF ITS READERS THE WRONG THING
  (WP-11.4).** `flue_walls` refused with *"a compound is a statement about a type that admits both
  arrangements"* and handed that to every plan stating no massing at all -- a true sentence about a
  different situation, on 14 of 16 records. The three cases call for three different actions
  (author a `massing`; author the `hearth` field in the catalogue; rule on the compound), so there
  are three messages, held distinct by a test. **A refusal's value is its reason; one reason for
  three causes is a refusal that has stopped being one.**
- **THE PHASE'S SIX NUMBERS DID NOT SEE TWO CHIMNEYS MOVE EIGHT FEET (WP-11.4).** `key`,
  `diverged`, `windows_unplaced`, `downgraded`, `transfers` and `score` were byte-identical on both
  plans across eight seeds while `roof.py` moved the Tidewater stacks 6.2 and 8.6 ft off the gable
  centre line onto stated flues. They are a PLAN-LAYER instrument and a roof or elevation change is
  invisible to them. The one movement they did report was real -- the spec plan's minor count
  `89-98 -> 90-99`, its dining room having no fire under a massing that draws paired end stacks.
- **A DRIVEN FIXTURE MUST NOT ACCIDENTALLY BE THE SHIPPED CORPUS, AND THAT IS NOW THE SECOND
  PACKAGE IT HAS BITTEN (WP-11.4, after WP-8.11).** Twelve mutations, three blind on the first
  pass: the breast guard asserted only that the breast lies INSIDE the room's x-extent, which is
  true of either wall, so swapping east for west stayed green; `drawn-hearth-off-the-stack-wall`
  had no fixture driving it, because all three shipped hearths sit on E/W, which is exactly where
  `gable-end-paired` puts its stacks; and nothing validated a plan against `plan.schema.json` at
  all, so the `wall` enum could have become a bare string. **And the harness itself had a typo**
  (`_h` for `h`), so one mutation reported NO MATCH -- this repo's own lesson, *a mutation that
  silently does not apply looks exactly like a guard that works*, met while applying it. Assert the
  match count before believing the colour.
- **THE SHEET NOW SAYS WHAT THE PLACEMENT GAVE UP, AND THE FIVE COUNTS WERE ALL ALREADY IN THE
  RECORD (WP-11.1).** The plate read *"PLACEMENT PROVED (CP-SAT) AGAINST THE RECORD'S DECLARED
  FACTS"* over a placement carrying `downgraded_wall_pins` of length SIXTEEN and `objective: null`.
  `build/disclosures.py` is the ONE spelling of every banner line; `render_plan.py` draws them and
  the bench renders the same list through `placement.disclosures`. **Do not add a third.** The
  lines: declared exterior walls set aside, the objective that did not run (gated on
  `engine == "cp-sat"` — the hill-climb's score IS its objective and a first draft published the
  opposite about it), undrawn window units, transfer beams, a style/title disagreement, and a table
  under the plates giving every ∗ room's declared figure. **A banner line WRAPS rather than
  truncating** and `top` reserves per ROW, not per line: the first draft ran 160 characters off the
  canvas edge, which is a disclosure the sheet does not make, produced by the package sent to make
  the sheet disclose.
- **A PLAN NAMES ITS PARTI NOW, AND THAT IS HOW THE DIAGRAM REACHES THE PLACER (WP-11.2, plan
  schema 0.6.0).** An id, never a record, through `core.load_parti` — not a fourth copy of that
  join. Until it, `centre-passage-double-pile`'s 9 ft module could not reach `derive_footprint` at
  all: the CLI, the bench's drawing route and both shipped plans passed no parti, so every sheet was
  drawn on the placer's 10 ft default. `massing_bays()` reads the massing's own `bays` (two forms
  accepted, five prose forms refused BY NAME — `"5-7 main"` is refused because `main` is doing work)
  and growth steps by TWO where the diagram wants a centre bay. **`build/check_plans.py` holds a
  hand-authored plan to the parti it names**: the shipped Tidewater record had dropped two of its
  five `stacks_over` claims and nothing could notice, because `compose.py` copies them and NOTHING
  CHECKED A PLAN THE COMPOSER DID NOT WRITE. **The cost is stated**: the odd bay count costs about
  three fatal findings on the hill-climb (8-seed means 6.2 → 9.2) and zero on CP-SAT, and the drawn
  furniture along-axis ratchet went 69 → 74. **The parti's 9 ft module contradicts its own
  exemplars** (Gunston measures 12.17 over five bays) — `oq/the-partis-bay-module-contradicts-its-own-exemplars`.
- **A SINGLE-SEED COMPARISON OF A HILL-CLIMB NUMBER COMPARES TWO DRAWS (WP-11.2).** The first
  before-and-after of the bay change read fatal 3 → 8 and looked decisive; at three seeds the same
  footprints gave 3–8 and 8–10, and at eight they gave two overlapping distributions whose means
  differ by three. `build/diagnose_sheet.py --seeds` reports every column as a spread, and
  `--baseline` prints the six numbers every Phase 11 package is held to, on BOTH engines. WP-9.6's
  rule (ratchet the deterministic figures, never the ones that drift) one layer up.
- **THERE IS AN AXIS VOCABULARY NOW, AND A SCORE TERM FOR IT WAS REFUSED WITH THE MEASUREMENT
  (WP-11.3).** `build/axis.py`: the footprint's centre line, the bay a door stands in, the mirror,
  vertical alignment — each COULD NOT EVALUATE with a reason rather than a zero, and an EVEN bay
  count is that state rather than a pass, because six bays have no middle bay for any door to stand
  in. The tolerance is half a bay module, **editorial, ruled 4 Sep 2026**, marked in the field that
  carries it. **Symmetry and alignment are REFUSED on an incomplete front** — seven undrawn window
  units on the Tidewater plan — because convicting that facade of asymmetry charges the house twice
  for one cause. A `centre_bay_score` was built and swept: paid at every weight, moving the winner
  at none, and at 1,500 candidates it moves the door to the wrong side of the centre. **A door in
  the centre bay is a property of a plan organised about an axis, not of a placement scored for
  one.** Deleted rather than left inert at weight zero.
- **THREE OF ONE SESSION'S OWN NEW GUARDS WERE BLIND, ALL THREE FOUND BY MUTATION AND NONE BY
  RE-READING (WP-11.1 through 11.3).** A canvas-height comparison that held for a second reason (a
  plan with no diverged rooms also loses a banner line); an `all(... for b in [])` over a growth
  loop that never ran on the fixture; and a refusal test that accepted the right answer for the
  wrong reason (delete the gable guard and the reader returns COULD NOT EVALUATE anyway, because
  the E wall has no openings). **Assert the REASON, not only the verdict, and check the fixture
  enters the code under test.**

- **A BAKED SNAPSHOT IS NOW JUDGED AGAINST ITS OWN EXPRESSION, AND THE EVALUATOR THE QUESTION
  ASKED FOR HAD EXISTED ALL ALONG IN TWO PLACES (3 Sep 2026).**
  `oq/a-baked-pack-value-is-a-second-delivery-path` said 143 kit parameters carry both an `expr`
  and the `computed_at.value` it produced, that exactly one was of a shape a reader could
  evaluate, and that the count of stale snapshots was therefore "unknown, not zero". It is
  knowable: `check_kits.py::check_baked_snapshots` re-derives each one AT THE CONTEXT THE SNAPSHOT
  RECORDS — **135 judged and all agreeing, 8 that cannot be judged, 0 stale.**
  **`proportion_engine.evaluate_expr` parses every shape in use, and `resolve_kit.eval_parameters`
  has been re-deriving every baked parameter and comparing it to the stored value all along**,
  setting `r["stored"]` on a disagreement. `stored` is a display field: nothing reads it, nothing
  fails on it. What was missing was never an evaluator, it was a verdict.
  **The 8 are unjudged because `computed_at` records three bindings and the expressions read
  five**: seven read `span` and one reads `room_width`, neither ever recorded. They all reconcile
  at a span of 540 — `check_kits.REF_CTX`'s value, and evidently what they were baked at — but
  that is a RECONSTRUCTION of the context, not a record of it, and a check may not convict or
  acquit on a number nobody wrote down. All eight are on `georgian-colonial-american`.
  **THE CHECKER'S OWN RATCHETS CANNOT GUARD IT, which is why the identity of the eight is pinned
  as a SET in `tests/test_baked_snapshots.py`.** Deleting the gap detection sends them to be judged
  against `DEFAULT_BINDINGS`, whose `span` is 240 — measured, that CONVICTS SEVEN as stale and lets
  the eighth pass in silence, both wrong directions from one deletion, while `baked_judged` rises
  135 → 143 (above its floor) and `baked_unjudged` falls 8 → 0 (below its ceiling) and neither
  ratchet notices. The remedy for the eight is one field: `computed_at` reads `<name>_in` as the
  binding `<name>` for ANY key, so writing `span_in` makes them judgeable with no code change.
  **Do not quote this against `baked_vs_refused`**: that is the OTHER half of the same question — a
  snapshot delivering a value the live rule REFUSES, ratcheted at 71 — and a snapshot can be
  perfectly faithful to its expression and still be a delivery nobody authorised. Two halves, two
  meters, neither quotable for the other.
- **THE DIFF GUARD WAS BLIND FOUR WAYS, AND THE MOVES BEHIND IT WERE WRONG IN FIVE MORE (the
  session's audit of WP-9.4).** `_paths_written` stopped at a list whose length changed, so a
  move that ADDED a room hid every other write behind `levels[].rooms[]` and
  `split-per-grouping` re-derived openings plan-wide under the guard built to catch that; it
  could not see a rewrite inside a list a move appended to, a write to the first of two rooms
  sharing an id, or a dict added whole (`setdefault("declared", {})` refused two moves on every
  record without the key). Beside it: two widen moves read the LONG side as the width where
  `plan_check` swaps before judging; `narrow-the-window` widened a bath's 2 ft window to 2.73;
  `add-the-grammar-door` duplicated a door on an asymmetric record; `resolve_kit`'s
  `SystemExit` escaped two of the three re-deriving moves (one guard in `apply()` now); and the
  three successor moves were unreachable once their predecessor was tabu. **The budget of a
  compose is the SET's** (`revise_budget_s`, spent in rank order; a candidate it does not reach
  says `revision_skipped`), the bounds on every loop knob are `core`'s constants and the MCP
  tools read them, and a revised plan's `revision_summary` is admitted by the plan schema so
  the DXF round trip reads back. `tests/test_moves.py::TestTheSessionAuditOfTheGuard` and
  `tests/test_revise.py::TestTheSessionAuditOfTheLoop` are the guards.
- **A CALLER-SUPPLIED PLAN REACHED THE SOLVER UNVALIDATED, AND NINE OF ITS FIELDS CRASHED IT
  (WP-10.1).** `/api/plan/evaluate`, `/api/drawings/{kind}` and `/api/export/{fmt}` read
  `body.plan` and handed it straight to `build/geometry.py`, while their siblings
  `/api/plan/critique` and `/api/plan/revise` validate inside `core`. Fuzzed at `solve()`'s entry:
  **9 of 16 probed fields raise** on a value of the wrong type -- `room.type`, `room.id`,
  `room.width_ft`, `room.length_ft`, `room.exterior_walls`, `room.doors`, `plan.style`,
  `plan.massing`, `plan.levels`. `C["rooms"].get(rtype, {})` on a dict is `TypeError: unhashable
  type`, so it is a 500 and a traceback from an UNAUTHENTICATED route for a field the schema types
  `string`. `app._plan(body)` is the one reader now and answers 422 naming the path. **The half
  that matters more than the refusals is that it refuses nothing**: all 16 plan records in the tree
  and the composer's own DECLARED output validate, checked before the gate went in, because the
  bench client posts the declared record and a gate that rejects its own traffic is worse than the
  crash it replaces. A tenth field, `room.block`, is answered at the GEOMETRY layer instead --
  ignoring a malformed tag is a conservative reading that is available there and is not available
  for `type`: there is no conservative reading of a room whose type is a list. **And the gate had to be COMPILED, which
  is the `copy_json` lesson in the other direction**: `jsonschema.validate(instance, schema)`
  rebuilds the validator on every call, measured at **60.5 ms on the largest shipped plan --
  17.9% added to `/api/plan/evaluate`, which the infrastructure audit measured as the whole
  server's bound**. Compiled once (`app._plan_validator()`), it is **3.9 ms, 1.2%**. Measure what
  you add to the hot path BEFORE you add it.
- **A MASSING ELEMENT IS PLACED AND SIX LAYERS BELOW THE PLACER READ THE MAIN BLOCK AS THE WHOLE
  BUILDING (WP-10.1).** OQ 40 is ruled and `geometry.blocks_for` places a dependency beside the
  house; `openings`, `structure`, `vertical_score`, the lot cap, `plan_check`'s drawn layer and
  `export_ifc` all still read `footprint.width_ft`/`depth_ft`, and each was MEASURED wrong on a
  dependency room in its own direction -- a garage window drawn 14 ft from the garage, a clear span
  manufactured across the hyphen gap, an upper wall "supported" by a wall under no upper floor, a
  house reporting `lot_capped: true` at 34 ft wider than its lot, a critic convicting a dependency
  room of reaching no exterior wall, and IfcSpaces floating clear of their slab.
  **`geometry_report.multi_element` DISCLOSES all six** and names any room above the ground level
  whose `block` tag the placer does not read. `engine="cp"` REFUSED a multi-element plan outright
  (one rectangle, `x = NewIntVar(0, Wi)`) and `auto` fell back saying why -- so on a plan with a
  dependency the engine that PROVES was unavailable and the engine that SEARCHES carried the
  findings. **That is no longer true: WP-11.6 item 4 gives each room its own element box and the
  prover places per element** (see the CP-SAT entry above). The sentence is kept in the past tense
  because it is what WP-10.1 measured, not because it still holds. **The composer writes no `block` on any room**: C2/C3 were reverted when the audit found
  five more defects below them, so the only route in is a caller-supplied record, which is exactly
  the reader who cannot know. `oq/a-massing-element-is-placed-and-nothing-below-the-placer-knows-it`
  carries the four things that must be ruled before this is built. Report:
  `docs/reports/wp-10.1-the-audit-of-the-dependency.md`.
- **A VALUE DERIVED FROM A THRESHOLD AND THEN TESTED AGAINST IT IS UN-FAILABLE, AND THERE ARE THREE
  IN ONE FILE (WP-10.1).** `roof.py::wing_step_down` picked its ratio INSIDE the band it then tested
  against; `gambrel_break_check` tested `GAMBREL_BREAK_FRACTION_DEFAULT = 0.625` against the fault's
  own `[0.55, 0.65]` -- `_style_gambrel_geometry` initialises `break_frac = None` and **has no branch
  that ever assigns it**, so `break_ok` was `True` on all 164 styles, forever. Both report `None`
  with a reason now. The chimney `style_check` is the third and is still un-failable for the one
  style that can run it. **The second was dismissed on a docstring and died on a run**: the hedge
  cited to wave it away is about `diff_ok`, a real comparison of two stated pitches. **And fixing it
  convicted a house on a plate** -- `roof.py`'s CLI and `render_roof.py` both did
  `'OK' if x else 'FAIL'`, so an unjudged verdict printed as FAIL on the one surface a reader looks
  at, one line from where the first fix had been made; `render_roof` had also ANDed the gambrel's
  two halves into one word, so an unjudged break convicted a passing pitch. **One word cannot carry
  three states for two rules.** **Sweeping for the DISPLAY half of the pattern found a THIRD
  FILE**: `proportion_engine.py`'s `show --invariants` printed FAIL for a `holds: None` -- a pack
  convicted of breaking its own invariant on the strength of a crash -- while the SELFTEST twenty
  lines below had always read `is not True` correctly. The tri-state is handled where the number is
  COMPUTED and collapsed where it is DISPLAYED, so sweep the plates and the CLIs, not the checkers.
- **A MUTATION THAT CHANGES NOTHING IS NOT EVIDENCE THAT NOTHING IS WRONG -- IT IS EVIDENCE THE
  FIXTURE IS BLIND (WP-10.1).** Four guards in this session could not fail, and two were written BY
  the audit inside the class that exists to catch that. `b["x"] == 0` **cannot fail against a
  float** (`0.0 == 0` is True) while its own comment claimed to pin the integer origin -- assert the
  TYPE, excluding `bool`. A single-pile sizing guard ran a 542 sf fixture where
  `round(542/22/10)` and `round(542/36/10)` are BOTH 2, so the rule under test made no difference to
  the answer; choose areas that straddle the rounding boundary. A hyphen-gap guard pinned a constant
  to itself rather than to the grouping file the band lives in. **And one asserted a consequence
  that does not exist**: `slice_rect` confines a room to its element, so no score can pull a
  dependency room back into the house -- `bounds=` changes the SCORE (28 points on the winning
  placement) and therefore which candidate wins, and the honest guard measures that and then reads
  the call site, which is the weaker form and says so.
- **A MOVE'S `touches` IS ENFORCED AT APPLY TIME NOW, AND THE REPORT THAT SAID IT WAS TESTED WAS
  WRONG (WP-9.4).** `apply()` diffs the record before and after, holds every written path
  against the move's declaration in the registry's spelling (`levels[].rooms[].windows[].wall`),
  and REFUSES, restoring the record, on a write outside it or one `changed` does not report.
  Before that, `touches` was an allow-list check on a string, and `add-the-grammar-door` ran the
  composer's `derive_openings` over the WHOLE plan for one door: 253 paths in 25 rooms, nine
  authored window counts among them. `derive_openings` takes `rooms=`, `doors=`, `windows=`,
  `pairs=` now and a move derives the openings it added and nothing else. **A caller-supplied
  parti is an ID, never a record**: `critique()`/`revise()` accept a record for the sweep, and
  the routes and `core.critique_plan`/`revise_plan` refuse one — a dict reached
  `geometry.py`'s `bay_module_ft` unchecked.
- **A CRITIQUE WHOSE PLACEMENT COULD NOT BE EVALUATED REPORTS THE DECLARED KEY, WHICH IS LOWER BY
  ABSENCE (WP-9.4).** No placement, no drawn findings, and `[fatal, serious, minor, faults]` falls
  — the Tidewater plan read `[0, 29, 60, 19]` unplaced against `[3, 44, 70, 19]` placed. The loop
  accepted a state with no placement after a proof timed out inside a round. `_improves` refuses
  an unjudged placement and a placed loop with an unjudged first placement does not run
  (`placement-could-not-be-evaluated`). **Any comparison of keys across a could-not-evaluate
  boundary is a comparison of two different instruments**; check `placement.could_not_evaluate`
  before reading a key as better.
- **A LEVER'S VERDICT RIDES ON THE MOVE ENTRY, NOT ONLY ON THE ROUND (WP-9.4).** `revise.py`
  wrote `refused_by_measurement` on the round and `accepted` nowhere for a lever; the summary,
  the sweep's `per_move`, the CLI and the bench's `round` event all read the move entry. An
  accepted proof counted as 0 moves applied; a proof rolled back by measurement reached the
  bench as "applied; its finding persisted". The tabu is forgotten only when the ENGINE
  changes — `search-harder` changes the candidate count and a refusal under 250 says the same
  under 1,000. `before` is a copy: on a run that accepts nothing it was `after` under a
  second name.
- **THE LITERAL DETECTOR READS SIX SHAPES NOW, AND ITS CEILING WENT UP TO SAY SO (WP-9.4).** A
  constant dict read by subscript (`SASH_FRAME["stile_in"]`, four measurements), a ternary with
  a literal branch, an `or 3` fallback, a literal inside `max(1, …)`, a literal one level down a
  `BinOp` (`4 * width`), and `0.5`/`2.0` struck off the unit-conversion exemption — none of
  them a "unit conversion". `LITERALS_CEILING` 35 -> 44 and `RATIOS_CEILING` 4 -> 7, the jump
  named in the checker's own comment. A same-commit ceiling change is how a blinded detector
  gets ratified; `tests/test_critique.py::TestTheInstrumentOnTheRealFile` names the shapes on
  the real file so the count cannot fall by the instrument going blind.
- **THE COMPOSER'S OLD `repair` ACCEPTED THE WORSE RESULT ON A NON-IMPROVING ROUND, AND FOUR
  MORE THINGS BESIDES (WP-9.2).** It parsed a ROUNDED figure out of a finding's prose (a 12.3
  ft dining room needing 12.333 never moved); its `need < width * 1.8` gate silently skipped
  any room needing more (three chamber closets at 2.1 ft needing 5.2); the minor branch's
  "needs about" made `float()` raise and `continue`; one round applied every finding's move
  from a stale list (a pantry widened twice, +72%); and there was no rollback at all. It is a
  wrapper over `build/revise.py` now, which snapshots, applies, re-judges and restores
  byte-identically. **Acceptance is a strict lexicographic improvement of `[fatal, serious,
  minor, faults present]`; a tie is a refusal.** Do not loosen it to "not worse": the
  search engine re-places the house on every declared move and a refused round on the
  heuristic is usually the engine's noise, not the move's — `widen-for-furniture` was refused
  84 of 182 times on the search and 1 in 12 under CP-SAT. Read `revision_report.rounds[].engine`
  before blaming a move.
- **THE RECLAIM AFTER THE LOOP CAN OPEN A FATAL THE LOOP REFUSED ALL DAY (WP-9.2).** The
  sweep's first run handed back `tower-villa` at `[3, 36, 46, 0] -> [4, 23, 49, 0]`: six
  rounds each refused a new fatal, then `compose.reclaim` — run once after the loop under the
  brief's area tolerance — re-placed the house and opened one. A reclaim that raises the fatal
  count is rolled back and stated (`revision_report.reclaimed.rolled_back`); the area
  discipline does not outrank the rule the rounds were held to. Anything else that runs
  AFTER the acceptance rule is outside it, and has to be held to it separately.
- **A FAULT'S EXCEPTION MATCHES THE STYLE ID EXACTLY AND NEVER ITS DESCENDANTS.** All three
  selection sites in `core.py` test `e["style"] == style`, so a licence on
  `georgian-colonial-american` never reaches `tidewater-georgian` — `porch-too-shallow-to-inhabit`
  on the Tidewater plan is not the Georgian licence failing, it is the licence never being
  consulted. `applies_to_styles` walks the chain; `exceptions[].style` does not. That is
  `oq/a-licence-matches-the-style-id-exactly-and-never-its-descendants`, unruled; do not
  "fix" it by copying exceptions down the tree.
- **XDATA IS CAPPED NEAR 16 KB PER ENTITY, AND A `revision_report` CAN BE LARGER.** The DXF
  marker carries `revision_summary` only and says the full report is not in the drawing; the
  round trip returns the declared fields the loop moved, as authored, and not the account of
  why. A plan the loop has worked does not round-trip whole through the DXF, on purpose, and
  the plate says so.
- **`critique(place=False)` IS A DIFFERENT CRITIC FROM `critique(place=True)`, AND THE
  DECLARED ONE SEES NO DRAWN FINDING.** `compose.repair` is the declared loop (0.9 s a
  critique); the placed loop on the returned candidates re-solves on every re-place move
  (0.2 s on the search, ~25 s a proof). A `placement`-class finding is decided against the
  DECLARED record before anything is called `actionable` — a stair the declared hall would
  have held is the engine's, not the record's — and a proved placement with no lever left is
  handed to the architect rather than counted as something a move could fix.

- **Module loading.** Everything in `build/` and `mcp_server/` loads siblings *by file path*
  so each script also runs standalone. That returns a fresh module per call and the loads
  nest — one `check()` used to execute plan_check 16x, geometry 8x. `build/modcache.py` now
  caches by realpath and every local `_mod`/`_load` delegates to it. **Do not reinstate a
  local loader**; `tests/test_modcache.py` counts module executions to catch it.
- **Inheritance transmits more than anyone bound, in three places.** `hybridizes_with` transmits a
  donor's whole kit (OQ 58 scoped it); a BINDING used to transmit a pack's whole rule set (OQ 49
  scoped it); and `descends_from` still transmits an ancestor's whole set of proportion packs, which
  is **OQ 51** and is the one with 2,762 instances. Read it before trusting "132 of 132 bound".
  OQ 51 is now RULED and HALF-BUILT (WP-8.2) -- a node may DECLINE a pack, and the live backlog is **180 unjudged** gaps, not the 233 published --
  so this trap is a work list rather than an unanswered question. It is still live until that list
  is worked; nothing about the mechanism has changed yet.
- **`hybridizes_with` transmits a donor's whole kit**, not the one trait the edge was drawn
  for. ~26 real merge problems surfaced this way in WP-4.2, patched node by node. A
  slot-scope allowlist would fix the class — needs a ruling before anyone spends a schema
  change on it.
- **BOTH ENGINES CHARGE DECLARED STACKING AND OVER-CAPACITY SPANS NOW (WP-7.4, OQ 95 and OQ 97
  CLOSED), AND THE WEIGHTS ARE BALANCED AGAINST EACH OTHER RATHER THAN SET SEPARATELY.**
  `geometry.STACK_W = 40.0` and `SPAN_W = 20.0`; `geometry_cp.py` carries soft mirrors of both
  in its objective block, never pins. Measured over the 14 partis that declare `stacks_over`:
  broken claims **27/49 -> 15/49**, over-capacity spans **29 -> 23** with the worst falling
  **80 -> 60 ft**, `serious` findings **703 -> 685**; the price is fatal 89 -> 90 and rooms
  below their band **17 -> 19**. **Three published refusals died on the way here and none of
  them was wrong as a measurement.** WP-6.3's byte-identical output at 100x and 10,000x was of
  a charge keyed on landing-over-stair, a pair NEITHER shipped plan declares. WP-7.1's
  level-aware generator really did leave stacking flat (26/47 -> 27/47) — moving a cut line
  moves a wall, not a room. What made a term look inert was the POOL: over 2,000 candidates
  instead of the shipped 250 at one seed, 12 tidewater candidates beat the winner's 3 broken
  claims while keeping the porch on the entrance front, at +41.3 points. **OQ 95's CP blocker
  was true of a PIN and never of a PENALTY** — a penalty creates no assumption literal and
  never enters a conflict core, so the `kind == "wall"` downgrade loop is untouched and an
  inferred stack still cannot displace an authored wall.
- **A NEW SEARCH TERM CAN BE WORSE IN THE MIDDLE OF ITS RANGE THAN AT EITHER END (WP-7.4).**
  The span term is byte-identical to no term below weight 2, and between 2 and 20 it is worse
  than both: fatal findings 89 -> 94 at weight 2, 100 at weight 10, back to 90 at 30-60. It
  perturbs the hill-climb into a worse basin long before it is strong enough to steer it into
  a better one. **A sweep that stops at "small weights are safe" ships the worst setting.**
  And the two terms are not separable: at `SPAN_W = 40` a 60 ft span over a 20 ft capacity
  costs 120 points — `entrance_score`'s fatal-tier scale — and swamped the stack term
  completely, `STACK_W = 16, SPAN_W = 40` giving output identical to the span term alone.
- **`geometry._SOLVE_CACHE` IS KEYED ON CALL ARGUMENTS, SO A SWEEP OVER A MODULE CONSTANT
  SILENTLY MEASURES THE FIRST VALUE (WP-7.4).** `STACK_W` and `SPAN_W` are module-level, and
  the cache key is (plan, parti, candidates, seed, engine, time_limit). The first weight sweep
  run came back flat at every weight INCLUDING zero, which read as "the term is inert" and was
  the same conclusion two earlier packages had drawn. Clear the cache between settings.
- **The level-aware generator is for the PLACEMENT and not for the CP HINT, and that split
  is measured (WP-7.1).** `solve_heuristic(level_aware=...)` is True everywhere except
  `geometry_cp._hint_heuristic`, which asks for the blind run. A hint's only job is to be
  REPAIRABLE and a placement's is to be right. Also: the two `snap` forms are NOT
  interchangeable — the slab branch snaps a WIDTH and a wall line below is an absolute
  position, and quietly changing one into the other moved the GROUND placement, cost CP-SAT
  its proof of `tidewater-georgian-careful` (OPTIMAL -> UNKNOWN at budget), and took an
  afternoon to find. The blind path must stay byte-identical.
- **`span_check` NEVER READ THE BEARING FLAG IT WAS HANDED, so every partition counted as a
  support (WP-7.4).** Its docstring said "clear span between consecutive bearing lines" and it
  read every wall's `position_ft`, discarding the `bearing` flag `bearing_lines()` had computed
  one call earlier — including that function's own `why: "not on the bay grid -- a partition"`.
  On the reference plan the x axis reported a worst gap of 23.37 ft over 7 lines, 4 of them
  partitions; between the 3 real bearing lines the clear span is **49.93 ft against a 20 ft
  capacity**. Corpus-wide: spans 236 -> 126, over-capacity 9 -> 20, worst 36.57 -> 60.00 ft.
  **A defect reported SMALLER than it is — the OQ 52 family wearing the safe-looking sign.**
  Both shipped reference plans now fail their own capacity loudly and that is the check
  working. Do not loosen the 20 ft capacity or `bearing_lines`' 0.75 ft tolerance to make the
  number smaller. Nothing pinned it for three packages; two tests do now.
- **An over-band charge is an under-band charge plus a constant, because the slicer tiles
  exactly (WP-6.3).** `Sum max(0, got-hi) == (T - Sum hi) + Sum max(0, hi-got)` is an
  identity, verified to under 0.5 sf. Three formulations were run through the whole search
  and **not one room changed size**. Over-size is already billed symmetrically by
  `level_score`'s `abs(got-want)/want*10`. `over_band()` REPORTS and deliberately does not
  charge, and it carries `declared_over_ceiling` because 5 of the 12 rooms over their
  ceiling on the Tidewater placement are over it AS DECLARED too — blaming the placement
  for those is the OQ 52 error in a new place. (SIX rooms are declared over their ceiling;
  `passage` is one and is then placed under it. Two questions, two counts; say which.)
- **`_absorb` can break a keep-out and can never break a contact or a stack (WP-6.3).**
  Every branch moves one face outward and `max(w, cap/h)` floors each candidate at the
  current extent, so there is no shrink path and the shared face is algebraically frozen.
  Growth is monotone: upper bounds are unsafe, lower bounds are safe by construction. That
  is what OQ 55 actually established. Fuzzed over 4,000 layouts — worst shrink 0.014 ft
  against a 0.4 ft tolerance. Do not add a keep-out for doors or stacks; there is nothing
  there to fix.
- **A door's required shared wall is the door's own leaf and jambs, in ONE place
  (WP-6.3, OQ 41 closed).** `openings.required_wall_ft`, used by both renderers, both
  exporters, the CP model and `hard_fact_violations` — which had carried a second
  transcription of the old rule, which is how an arbiter comes to convict placements the
  solver proved legal. The rule it replaced (`min(4, floor(0.9*min(maxside)))`) **never
  once fired its own protective branch**: `maxside` is the LONGER side, and 0 of 238 rooms
  in the corpus qualify, so every closet in the corpus was being asked for a parlour's 4 ft.
  Fixing it let CP-SAT solve `tidewater-georgian-careful` for the first time — a *stricter*
  rule for most pairs made the model easier — and took that plan's undrawable doors from 11
  to 1 and its fatal findings from 3 to 0.
- **"Until X lands" is a lie the moment X lands and is refused (WP-6.4).** Auditing 6.1-6.3
  found **eleven claims in source, schema and docs that those packages falsified and nobody
  updated** — `geometry.py`'s docstring promising a charge WP-6.3 measured and refused;
  `compose.py` saying "a corruption the drawn layer now reports" when nothing in the repo
  compared a door's two records; `plan.schema.json` advertising a `severed_doors` field
  nothing has ever produced; `docs/workbench.md` saying `render_plan.py` "omits [exterior
  doors] entirely" when it has drawn them since WP-6.1. **No test catches any of these,
  because they are prose.** When you refuse a planned change, go back and correct every
  comment that promised it, in the same commit. When a package supersedes a deliverable, say
  *superseded* in the refusals list rather than letting it vanish.
- **A drawing set is ONE building, and it was not (WP-6.4).** `corpus._placed()` places a
  plan once on `auto` and every sheet takes it. Before it: the plan SVG used `auto`,
  `export_dxf._solved_copy` forced `heuristic`, and `structure.build_section` took its own
  heuristic default — so a reader looking at a CP-proved sheet **downloaded a DXF of a
  different placement of the same house**, with a third under the section beside it. The
  client posts the DECLARED record, so the exporter's has-geometry short-circuit never fired.
  `build_section` KEEPS its heuristic default (it is the derivation step inside plan_check's
  elevation layer and the composer's scoring loop — a CP solve there is 25 s x N in
  `check_all`); what changed is that every user-facing caller passes `geometry_result`.
- **The bench draws on `auto` now, and the caption must READ which engine ran rather than
  assert one (WP-6.3, extended WP-6.4).** The disclosure lives on the PLATE in both
  renderers, not only in the page prose beside it: a printed or exported plate leaves prose
  behind, and a reader then cannot tell a proof from a search. Three defaults had to flip, not one: `evaluate.py`, `corpus.py`,
  and `app.py`, whose route default `body.get("engine", "heuristic")` shadowed both others
  and was the one that mattered. The moment it flipped, the sheet's own paragraph — "each
  edit re-scores on the fast search … nothing it draws asserts that feasibility was proved"
  — became false in the direction that matters, because a reader could no longer tell a
  proof from a search. It now reads `geometry_report.solver.engine` and names the fall-back
  reason when `auto` tried the proof and did not get one; `e2e/walk.mjs` checks that claim
  against the API's report, not against a phrase. **The wall drag is the one caller that
  asks for the hill-climb by name**, and there is deliberately no settle-timer re-proof
  behind it: a second render landing mid-gesture replaces the handle under the pointer and
  the drag dies.
- **A relaxation △ goes on a wall or it goes in the caption, and an annotation must not eat
  the click under it (WP-6.3).** The CP counter emitted a line with no extent, refusing to
  invent one; both renderers then drew it as a 5 ft tick at **the middle of the plan**,
  which put a mark inside the drawing room six feet clear of any wall, over that room's own
  name. That is the "arrows over walls between spaces … they seem to point to anything and
  everything" of Lucas's review, and WP-6.1 read it as a missing legend — owed, and the
  smaller half. `_count_relaxations` was looping over the very rectangles whose faces lie on
  the line, so it now carries `runs`: measured, possibly disjoint. **`relaxation_marks`
  (`render_plan.py`) and `relaxationMarks` (`derive.js`) are the one rule** — do not add a
  third. A mark locatable on no wall of its own level is NAMED, never placed somewhere
  plausible. The dashed run carries `pointerEvents: none` because it was swallowing the
  click that selects the room under it: four e2e interaction checks failed for a week and
  were misdiagnosed as CP latency, and a settle timer was written for that wrong cause and
  made it worse. `e2e/walk.mjs` measures each drawn △ against each drawn room.
- **A door is a thing with a place now, and three files must agree about it (WP-6.2).**
  Until 26 Aug a door was `{"to": id}` with an optional width — no wall, no position, no
  rank — so each renderer invented a position and each invented it differently. Plan schema
  **0.3.0** admits the PLACED plan as a record (`geometry`, `footprint`, `stair`,
  `fixture_layout`, and per-opening `wall`/`position_ft`/`positions_ft`/`hinge`/`rank`), and
  `build/openings.py` writes them from **one call site inside `geometry.solve()`** so both
  engines produce the same kind of record. The rule that matters: **an opening the placement
  cannot realise is marked `unplaced` with a reason and never deleted** — and a window's
  DECLARED `count` is never overwritten with what was placed, because losing an author's
  intent to a placement outcome is the silent overwrite this whole package removed. The
  jamb allowance (0.35 ft) and the minimum solid (1.0 ft) are duplicated on purpose in
  `render_plan.py`, `derive.js` and `openings.py`, and
  `tests/fixtures/sheet_symbols/` holds all of them to one contract; change one and two
  suites fail. **The DXF exporter strips placement output from its XDATA** so the round trip
  still returns the AUTHORED record — and `wall` is authored on a WINDOW and solver output on
  a DOOR, which cost one round-trip failure to discover.
- **THE FIXTURE PACKER TURNS THE CORNER NOW, AND THAT UNSHIELDED WHICH WALL IT DREW AGAINST
  (WP-7.4).** WP-7.2 made `fixture_pass` pick the wall with the longest CLEAR run because "a
  fixture refused on a wall nobody tried is a false cannot-fit", then packed everything onto
  that one wall — the same error one level up: `spec-builder-colonial`'s primary bath is 9 x 18
  ft, its four fixtures want 22 ft, its longest clear run is 17.2 ft, its other three walls
  stood empty. **And the off-wall coordinate was the room's LOW edge for all four walls**, so a
  fixture on the N wall was written at the room's south edge and one on the E wall at its west
  edge. That could not show while everything sat on one wall — they were wrong together, so
  nothing overlapped and the drawing merely put the bath on the wrong side of the room. Turning
  the corner made it 5 overlapping pairs immediately; 15 of 67 placed fixtures sit on N or E.
  **A fix that removes a shield has to look at what the shield was covering.** The corner
  reserve is crude and conservative on purpose: a newly opened wall starts past the deepest
  fixture placed anywhere in the room, which OVER-reserves, and the failure that prevents is a
  drawn collision while the failure it causes is a NAMED refusal.
- **`needs_uninterrupted_wall_ft` is a READING and the test enforces that (WP-7.4).** OQ 92
  published that exactly one furniture item states a wall run in words; five do, and the figure
  must appear in the item's own note in feet or inches or the basis test rejects it. It rejected
  a sixth of mine — `keeping-room`'s hearth at 9.0 ft from *"its chimney breast is 9 to 10 ft"*,
  a band explaining why first-period halls are wide rather than a run the hearth requires. The
  figure was withdrawn rather than the test loosened. A room stating a band, or none, is handed
  to the architect.
- **`openings/grammar.json` is editorial and its citations are CHECKED.** Every rule quotes
  the room-record prose it reads, and `build/check_openings.py` verifies that the record
  exists and that the sentence is really in it. An editorial call whose citation cannot be
  checked is a guess wearing a citation. It also proves totality — all 1,890 room pairs
  resolve to a named rule, the default included, so no opening is ever dimensioned from
  nothing.
- **`plan_check` has a `drawn` layer and it is the ONLY layer that may read placement.**
  OQ 54 ruled the opposite in August and Lucas reversed it on 26 Aug. Every other layer
  stays geometry-blind, which is what keeps the original ruling's real concern intact: an
  unplaced record reports COULD NOT EVALUATE and takes no drawn finding at all. Do not read
  `room.geometry` from any other layer.
- **Two placement engines, and the default is the weaker one.** `build/geometry.py` searches
  and `build/geometry_cp.py` proves; every caller defaults to the search. The search will place a
  room below the floor of its own band and say nothing — the spec Colonial's dining room comes
  out 26% short on every seed — because `level_score` charges a flat 12 points and a candidate
  can win while paying it. **The last two sentences of this entry used to read "the plan record
  still reads 12 x 12 and `plan_check.py` never reads `room.geometry`, so no layer of the critic
  sees it. That is OQ 54, unruled." Every clause of that was false**: OQ 54 was ruled twice, the
  second time on 26 Aug when Lucas reversed the first, and the `drawn` layer described eight
  lines above this one has read `room.geometry` since WP-6.2. The entry contradicted its own
  neighbour for three phases. **The critic now sees the SHAPE too (WP-9.1)** — the drawn layer
  holds each placed rectangle against its room's own `width_ft` floor and `proportion` band, so
  a 16 x 20 kitchen drawn 10 x 30 at the same area is a finding rather than a silence. What
  remains true, and is the reason this entry exists: the SEARCH still charges a flat 12 and
  still wins while paying it. The critic can now name what the search will still do.
- **REGISTER IS A FIRST-CLASS AXIS, NOT STYLE — RULED BY LUCAS 1 SEP 2026, NOTHING BUILT.**
  `oq/register-is-not-style`. His words: *"register is a first-class axis, not style."* Everything
  after this sentence is CONSEQUENCE drawn from that ruling, not more of it. Folk and polite are
  ONE type at two registers, not two styles, so
  register may NOT be encoded by adding style nodes: `styles/` says what a building is made of and
  looks like, register says how far up the social scale this instance sits. What follows -- the
  passage's four contradictory floors, `dining-room`'s 12 ft against the Kerr it cites, the trim
  grade and the service arrangement -- are CONSEQUENCES, not further rulings. **What is NOT ruled
  and must be before anything is built**: where register lives (plan record, brief, or a
  precondition vocabulary on the bands), how many values it takes and whether they are ordered,
  whether it conditions a band or selects between bands, and what a record says when its register
  is unknown (*unjudged is not passed* -- never quietly pick the permissive end). **The predictable
  trap, stated in the entry**: a licence to condition a band is a licence to invent, because
  "16 ft if polite, 12 ft if folk" makes two numbers where one was authored and only one has a
  source.
- **THE MODEL IS A GOOD CHECKER AND A BAD GENERATOR, AND THE STUDY SAYS WHY (WP-9.2, second
  report).** `docs/reports/wp-9.2-what-the-tradition-actually-does.md` is the study Lucas asked
  for before any more generator code -- five research passes over the treatises and the measured
  record, an adversarial sourcing pass that rated the whole "partly-sourced", and a synthesis. Its
  diagnosis, and it is Lucas's own complaint stated precisely: **"an area band plus a width band
  plus a proportion band plus adjacency edges is a good CHECKER and a bad GENERATOR, because a
  band carries no direction of causation."** Four bands over two free variables is
  under-determined and a thousand rectangles satisfy it -- **area was satisfiable at any shape, so
  area is what the generator satisfied.** The tradition never had that freedom because it never
  chose two numbers at once: four period sources (Glassie, Ware, Palladio-and-Scamozzi, Kerr) and
  the corpus's own four-caps reasoning -- which is NOT independent of the corpus -- describe a
  SEQUENCE OF COMMITMENTS
  (establishment -> storey height -> breadth from span/hearth/daylight -> pile -> hall and stair
  -> length from each room's own arithmetic -> doors -> **facade as a RESULT** -> bands as the
  TEST, never the input). **Read §6 "what must not be coded yet" before building anything from
  it**, and read the preface: the period quotations reach the tree at one remove and NO FACSIMILE
  HAS BEEN READ HERE -- strong enough to stop a rule being built, not to build one. Two of the
  study's own claims were corrected on verification and the corrections are in the preface:
  `critical_dimension` is parsed by nothing but `openings.py::stair_pass` HAND-PORTS the
  stair-hall's arithmetic while its own docstring says it has "been read by nothing" (two
  spellings of one rule, unheld); and `room-harmonic.json`'s suite rule is not unreadable, it is
  permanently UNJUDGED by `check_addresses.py` for want of a `quantity`.
- **THE CORPUS FORBADE THE SQUARE AND THE TRADITION PREFERRED IT — RULED AND EXECUTED 3 Sep 2026.**
  **Every floor is 1.0 now; 0 of 60 room records carry a `proportion` lower bound above 1.0.**
  `build/compose.py`'s `UNBANDED_PROPORTION` carries the same floor for the six types that state
  no band, named and commented rather than inline, because a literal `[1.2, 1.4]` in the composer
  would have been a 36th floor surviving the removal of 35. The CEILING is untouched and is the
  well-sourced half. **The measurement that decided it against the study's own preference: of 220
  declared rooms carrying a band across the 16 plans, 38 sat BELOW their floor and 14 of those were
  in `good-*` reference plans — a floor charge in any spelling convicts all seven good plans.**
  What follows is the reading as it stood before the ruling, kept because the argument is why:
  35 of 60 room records
  carried a `proportion` LOWER bound above 1.0 and **29 of those are NON-CIRCULATION** (35 minus the
  6 circulation rooms; the parallel study's "13 of 23 habitable" is a narrower denominator and both
  are right -- an earlier version of this line said "habitable" for the 29, which is wrong): `drawing-room`
  [1.25, 2.0], `hall` [1.3, 2.2], `parlor` [1.1, 1.45], `dining-room` [1.15, 1.8]. Mount Vernon's
  **Front Parlor is 16'9" x 16'6" = 1.015** -- the room Washington called "the best place in my
  House", and whose own FAQ says he "described the room as being 18 feet square" -- and its Dining
  Room is 15 x 17 = 1.133. Both fall BELOW their band. No period source found states a minimum room
  ratio; Palladio's seven shapes begin with the round and the square, Morris 1734 reports "the nearer
  a Room ... is to a Square, the more uniform and commodious" -- **and the audit found the
  grammatical subject of that sentence is PALLADIO, so Morris is Palladio at one remove and NOT an
  independent English witness** -- and Kerr's own recommended bedrooms are 16 square, 16x20, 20
  square, 18x24. **The floors CONVICT nothing today, but they are NOT inert -- an audit
  corrected this**: `compose.room_default_dims()` sizes every instantiated room from
  `ratio = (pr[0] + pr[1]) / 2`, so the FLOOR shapes the declared width and length of every room
  the composer makes -- it does not fail a house, it silently aims every room away from square.
  What convicts nothing is the reading side: `plo` is unpacked at `plan_check.py` 706 and 1237 and used for nothing but
  the message, both checks charge `ar > phi` alone, `geometry.shape_band()` returns the ceiling
  only, `WIDTH_W` ships at 0.0. **WP-9.4 nearly built the charge**, saw it convict both good
  reference plans and deleted it as unsupported -- the truer reason is that it is BACKWARDS, and 29
  records still told the next package to build it again **until the 3 Sep ruling removed the floors
  that were saying so. That sentence is why the ruling was worth taking rather than leaving the
  floors inert: an inert wrong number is an instruction to the next reader.** The ceiling is the well-sourced half and
  it has no floor: Morris's "the Length of no Room exceed a Double Cube" and Scamozzi 1615's same
  2:1 with its reason -- beyond two squares one gets "halls, galleries or passageways rather than
  rooms to live in" -- which makes a room over 2:1 out of CATEGORY rather than out of band, and
  makes the passage exempt BY DEFINITION rather than by a wider band.
  `oq/the-proportion-band-forbids-the-square`. **Provenance, because it decides what may be
  built:** the corpus counts and the Mount Vernon dimensions were verified here directly; the
  Morris/Scamozzi/Palladio/Kerr quotations come through ONE adversarial sourcing pass that checked
  them against reproductions and no facsimile was read -- strong enough to stop a rule being built,
  not strong enough to build one. And Wells 1998's caution travels with them: "Mount Airy is the
  only surviving colonial Virginia house to manifest a clear compositional debt to an English
  pattern book", so the Palladian shape rules are NOT rules of the American tradition.
- **THE FURNITURE CHECK NOW READS THE DRAWING, AND IT IS ONE FUNCTION WITH TWO CALLERS
  (WP-9.6 built this; WP-9.2 found it).** `plan_check.furniture_shortfalls(rt, w, l)` is the ONE
  spelling of the fit arithmetic; the room layer hands it the DECLARED width and length and the
  drawn layer hands it the PLACED rectangle. **Do not transcribe those expressions anywhere else,
  and do NOT cite `openings.required_wall_ft` as the precedent for a shared rule** -- that one is
  deliberately spelled three times, one of them JavaScript, held to one contract by
  `tests/fixtures/sheet_symbols/`; the discipline transfers, the mechanism does not.
  **The measurement that proved the blindness, and it is the cleanest in the phase: the furniture
  layer emitted exactly 137 findings over the sixteen plans WHETHER OR NOT the plan carried
  geometry.** Deterministic, `engine="heuristic"`. After WP-9.6: the drawn layer carries **86
  across-shortfalls and 69 along-shortfalls** (drawn findings 419 -> 574), and the declared
  furniture layer went 137 -> 178 from the `elif` split alone. On `auto` -- the engine that drew
  the sheet Lucas read -- the Tidewater `breakfast` room is drawn 7.0 x 27.0 and the critic now
  says *"cannot take its table, seats 4: needs 9.0 ft"*, which is his second complaint, computed
  since WP-6.2 and stated for the first time. `tests/test_furniture_drawn.py` ratchets 86/69 and
  is mutation-checked four ways. **RATCHET THE DETERMINISTIC FIGURES ONLY**: the same sweep on
  `auto` returned 130, 132 and 133 on one unchanged tree.
  The history below is kept because the defect is instructive: `plan_check.py` read
  `w, l = r.get("width_ft"), r.get("length_ft")` and nothing else. Swept over all 16 plans, not the 2
  that ship: **231 placed rooms and 73 across-fails on the DECLARED record, both deterministic.**
  The DRAWN figure **depends on the engine and the default one is not reproducible**:
  `engine="heuristic"` gives **86 drawn fails and 25 rooms (11%)** failing an item their own record
  passes, identical on three cold runs; `engine="auto"` gives **130, 132, 133** on one unchanged
  tree, because it solves 15 of 16 plans with CP-SAT and CP-SAT under a time budget is not
  deterministic under load. **An earlier version of this entry published 133 and 50 with no engine
  named, and the correction then STOPPED MID-BULLET and left the per-type block and the
  `spec-builder-colonial` illustration below as unlabelled `auto` readings -- a third pass caught
  it.** Per type, on `engine="heuristic"` (deterministic): `entry-porch` 8/16, `bedroom` **8/19**,
  `dining-room` **8/13**, `stair-hall` 7/13, `kitchen` 2/16. On `auto`, one run: `bedroom` 12/19,
  `dining-room` 11/13, `kitchen` 5/16, `closet` 8/11.
  **And the engine comparison is a finding in itself: CP-SAT, the engine that PROVES, draws about
  131 unfurnishable items where the hill-climb draws 86** -- it proves what it is told and nothing
  tells it about shape, which sits exactly opposite WP-9.4's result that the same engine change
  takes fatals 123 -> 36. **RATCHET THE DETERMINISTIC FIGURES (86 and 25), never the `auto` ones**:
  a ratchet on a number that drifts +/-3 is a build that fails for no reason. A dining table needs
  (40 + 2 x 54)/12 = 12.33 ft across; the slicer draws dining rooms 10, 11, 6 ft wide against
  records declaring 14-18. **`spec-builder-colonial`'s `bed3` is engine-dependent and the extreme
  figure is `auto`'s**: `auto` draws it **6.0 x 38.0 ft** with two closets **1.0 ft wide**;
  `heuristic` draws it 8.4 x 22.8 with closets of 6.0 and 4.0 ft. The 1 ft closet is real and it is
  drawn by the engine that PROVES. Where the check DOES fire it quotes the declared figure, so every
  shortfall in the set is understated (the OQ 52 family). Fix in the `drawn` layer — the only layer
  that may read placement (OQ 54) — as ONE function with two callers, never a second
  transcription (**and do NOT cite `openings.required_wall_ft` as the precedent for that: it is
  deliberately spelled three times, one of them JavaScript, held together by
  `tests/fixtures/sheet_symbols/`; the discipline transfers, the mechanism does not**); and ratchet -- see the corrected figures above, NOT 50/133 -- because they are the honest measure
  of whether a placement change helps. **THE "SECOND DEFECT" THIS BULLET USED TO NAME WAS NOT ONE, AND IT
  SURVIVED THREE AUDIT PASSES (corrected WP-9.6).** It said `sorted(it["footprint_in"])` "assumes
  every item rotates", turning the kitchen island `[84, 27]` sideways so a 10 ft kitchen passes at
  9.25 ft where 14.0 is needed. **False.** `sorted()` pairs the item's SHORT side with the room's
  WIDTH and its LONG side with the room's LENGTH -- that IS the paired-axis rule, already there:
  `need_short = (fw + sides*cl)/12` against `w`, `need_long = (fl + 2*min(cl,36))/12` against `l`.
  The island's long axis is checked at 13.0 ft and FIRES on `bad-03` (10x11) and `bad-04` (10x12);
  a 12x16 kitchen holds it and should. The 10 x 30 sliver is caught by the drawn PROPORTION band
  (3.0 against a 1.8 ceiling), not by furniture. **No typed orientation field is wanted** -- the
  correction removes the reason for it, and authoring one would have been the expensive half of
  the mistake. **The real defect was the `elif`**: the long axis was tested only where the short
  axis had PASSED, dropping **41 declared and 15 drawn** shortfalls the check had already
  computed. Both are independent checks now. **The sentence was re-read three times and survived;
  it died the first time anyone executed the function it described.**
  **The relation itself is right and is not the bug: furniture sets FLOORS, never sizes** (OQ 92,
  "the tail wagging the dog"). A whole-room furnishability test was tried and REFUSED with its
  number — against-wall runs summed against the room perimeter flag nothing (the kitchen's five
  appliances are 12.75 ft against an 80 ft perimeter) because perimeter is not available wall; a
  real one needs the placed openings. `docs/reports/wp-9.2-the-parti-is-not-the-type.md` §8.
- **ONE STOREY DERIVATION, AND `build/storeys.py` IS A LEAF ON PURPOSE (WP-9.6).**
  `storey-graduation.json` says *"Dimension the STOREY, not the ceiling"*, and its
  `ceiling_height_rule` (`module - part * 1.25`, `part = module/12`) inverts to give storey height
  from the ceiling a plan states. `structure.py` had always done that. `openings.py::stair_pass`
  instead wrote `storey_in = (ch + 1.0) * 12.0` beside `ch = ... or 9.0` -- **a flat twelve inches
  of floor assembly and an invented ceiling, two constants where the corpus has a derivation.**
  The deduction is NOT constant: 15.35 in at an 11 ft ceiling, 11.86 in at 8.5 ft. On
  `tidewater-georgian-careful` that was 144.0 in against 147.3 -- **20 risers against 21, two
  records of one stair in one house.** Both callers read `storeys.py` now and agree by
  construction (20/20, 17/17 at the ruled divisor; 21/21 at the old one). **It must stay a LEAF**:
  `structure.py` loads `geometry.py`, which calls `openings.stair_pass`, so openings importing
  structure closes a cycle. `structure.py` re-exports `storey_heights` and
  `STOREY_CEILING_FRACTION` under the old names.
  **Where no ceiling is stated the stair is REFUSED with a reason, never assumed** -- 0 of 16
  plans take that branch today, recorded so the refusal is not read as dead code.
  `tests/test_storeys.py` pins the transcribed fraction against the pack's own expression.
- **THE RISER DIVISOR IS READ FROM THE PACK, AND LUCAS MOVED THE PACK TO 7.5 IN (2 Sep 2026).**
  It had been a bare `7.25` in `openings.py` AND in `structure.py`, each commented with the name
  of the pack it was copied from -- so moving the pack would have moved neither, which is the
  whole shape of `oq/the-stair-run-is-spelled-three-times`.
  `build/storeys.py::riser_divisor_in` matches `storey-graduation.json`'s `stair_type` expression
  against `ceil(module / <number>)` and **REFUSES any other shape rather than falling back**; a
  test scans every file in `build/` for a stray divisor. Two data records had to move by hand and
  the second is a trap: the pack's expression, and its **baked copy** in
  `kits/georgian-colonial-american.kit.json` at `/slots/stair_type/parameters/risers_per_storey`
  (`oq/a-baked-pack-value-is-a-second-delivery-path`, met in ordinary work -- **nothing in the
  corpus would have failed had the second been missed**, and the first attempt DID miss half of
  it: the expression moved and the baked `value` beside it did not, so one object read
  `ceil(module / 7.5)` and `17` where 7.5 on its own stated 120 in module gives 16.
  `check_kits.py` came back OK and `check_addresses.py --strict` came back at its ratchet of 32
  with that defect in place -- the first `continue`s on the `value` key by design, the second
  measures a snapshot the live rule REFUSES, which is a different question. **That open question's
  own closing sentence had predicted this exact case four days earlier** and had no instance;
  it has one now. **143 baked derived parameters carry both an `expr` and a `computed_at.value`
  and exactly ONE is of a shape a narrow reader can evaluate** -- the other 142 are UNJUDGED, so
  the count of stale snapshots here is unknown, not zero. The guard added is scoped to this one
  rule on purpose; a general one is that question's to rule on). Measured: only 2 of 16 plans place a
  stair hall, `tidewater-georgian-careful` 21 -> **20 risers at 7.367 in**, `spec-builder-colonial`
  **17 unmoved at 7.092**; neither near the IRC advisory 7.75; and the pack's own 120 in default
  now gives **16 risers at exactly 7.500**, reproducing the worked example in
  `rooms/stair-hall.json`'s `critical_dimension`. **The riser count moved on both engines and NO
  CRITIC LAYER NOTICED** -- `plan_check` has no stair finding, and the pinned reference-plan counts
  are identical at both divisors. **And the ruling leaves the corpus disagreeing with itself,
  recorded in three places and reconciled in none**: that same room record's `conflict` note calls
  the historic comfortable band *"7 to 7.25 in rise"*, so the default stair now sits just outside
  a band the corpus states about itself. It is written into the pack note, the room record's own
  `conflict`, and the register entry. **Do not edit either number to make them agree** -- that is
  `oq/a-grouping-rule-and-a-room-record-can-disagree`'s class and its ruled checker's job.
  **7.5 in is NOT sourced and the ruling does not claim it is**: it is the figure the corpus
  already worked its own example at, which is consistency, not evidence.
- **THE ONE FIGURE A CHECKER DID NOT DERIVE IS THE ONE THAT ROTTED (WP-8.14, 4 Sep 2026).**
  `check_counts.py` derives SIX values for OQ 51 -- `role_gaps`, `inherited_packs`, `unendorsed`,
  `endorsed`, `declined`, `judged` -- and holds this file's prose to each. **`unreached` was not
  among them**, and it is the one that went wrong: this file said **111 slots survive a flip
  whatever it does** for three flips after it stopped being true (179 → 111 → 96 → **47**), while
  `tests/test_stranding.py` was re-pinned at every one. **The test knew and the prose did not** --
  WP-9.5's second-commonest shape, occurring inside the register entry that documents that shape.
  Of seven figures the layer publishes, exactly one was unpoliced and exactly that one rotted;
  nothing about that is coincidence.
  **Closed as a three-link chain rather than a re-pin**: `unreached` joins `STRANDING`, where the
  sweep's drift check -- generic over `STRANDING.items()`, which is why adding the key was the
  whole of the fix -- holds it to the corpus; `check_counts.py` reads the constant and holds the
  prose to it (88 → 89 claims); `test_stranding.py` asserts the key is IN the dict, so a future
  flip cannot unguard the prose by dropping it. The middle link reads a constant rather than
  re-running a 6.5 s sweep every build -- a deliberate weaker link, complete because the first
  link closes it.
  **The general rule: when a layer publishes N figures and a checker derives N-1, name the one it
  does not.** It is not safe by being small; it is the one nobody will re-measure.
  And the same audit found the staging paragraph carrying THREE spent instructions in the present
  tense -- advice for a decision nobody can make again -- which is WP-6.4's *"until X lands is a
  lie the moment X lands"* at the scale of a whole entry: four packages of guidance accumulated
  and none retired when the thing it guided finished.
  **AND THE COMPANION RULE, WHICH THE AUDIT EARNED BY BREAKING THE FIRST ONE: NAME THE SURFACE THE
  CHECKER DOES NOT READ.** Correcting those three instructions here and not sweeping for them left
  SIX live across five files, the substantive one being what `check_inheritance.py` PRINTS on every
  `--strict` run -- a superseded ruling (*"flip NOW, one pack at a time"*, after the 4 Sep ruling
  flipped five together), a spent instruction (*"read `--stranding <pack>` before flipping"*, with
  nothing left to flip) and TWO counterfactuals that re-derive to **0** (`storey-graduation` 9 of
  23 gaps, `facade-gable` 32 of 16 -- a flipped pack has nothing left to withhold). Forty lines
  above them, `judged` *"does NOT move here"* -- the claim WP-8.13 falsified and corrected at
  `measure()`, 700 lines away IN THE SAME FILE. The sixth is the same file's `--stranding`
  ARGPARSE HELP (*"the flip may not land without ... which is how the flip IS staged"*): two
  printed surfaces in one file, neither of them prose any checker opens.
  **`check_counts.py`'s `CLAIMS` list is
  (file, key, regex) over MARKDOWN and never opens `build/*.py`**, so a number a checker prints is
  outside every guard in the tree for exactly the structural reason `unreached` was -- and it
  carries the authority of having been computed while being hand-typed.
  **The fix carries no number**: the footer states the programme finished and the two
  illustrations are DELETED rather than restated in the past tense. They stay past-tense HERE,
  where they are the record of why the flip order was chosen; a CLI says what is true now, and an
  illustration with no reader is an instruction to the next one. Removing a rottable number beats
  guarding it where the number has no live use. **No checker was extended to scan `build/*.py`** --
  telling a live claim from a historical one inside a print string is the code-span exemption in a
  new place, and inventing a mechanism late in a session is how WP-9.4 shipped four guards that
  could not fail.
  **And the correction to two test docstrings carried the same defect a third time**: the new
  prose for `test_loud_stranding.py` claimed the rule was held by *"the assert below"* and that
  file has none -- `test_opt_in_packs.py` does. Caught by RUNNING the mutation (flipping
  `trim-craftsman` for real in the pack file and `dist/taxonomy.json`, reading it back first)
  rather than by re-reading the sentence, which is the only thing that has ever caught one of
  these.
  Report: `docs/reports/wp-8.14-the-number-nobody-policed.md`.
- **AN UNVERIFIED RULING READS EXACTLY LIKE A RULING, AND NOTHING HERE CHECKS ONE (WP-8.13,
  4 Sep 2026).** PR #26's body was published carrying *"(Ruled 4 Sep: flip all five remaining packs
  in ONE package)"* when no such ruling had been made: the refill's concentration on the gated packs
  was a FINDING and the next step was a question standing to be asked. Lucas ruled exactly that
  hours later, which does not make the sentence true when it was written -- it asserted an
  authorisation that did not exist. Corrected in the PR's own Amendment 2 rather than silently
  overwritten, on PR #21's precedent.
  **THE CLASS IS THE POINT AND IT IS UNGUARDED.** `check_counts.py` polices numbers derived from
  the corpus, `check_citations.py` polices ids, `check_openings.py` verifies a quoted sentence
  against the record it names, and `check_moves.py` holds every move's `basis` to a sentence really
  in the record -- **the corpus checks its sources harder than it checks its authorisations.**
  Every "RULED BY LUCAS", "ruled 25 Aug", "re-ruled 3 Sep" line in this file is unguarded prose,
  and a wrong one is worse than a wrong measurement: a measurement can be re-derived from the
  corpus, and a ruling exists only in a conversation the corpus cannot read. *Sources or
  `kind: editorial`* is the rule for facts; there is no equivalent for permissions.
  **The remedy is not a checker** -- nothing in the tree can verify a conversation -- it is to
  write the question and the answer as two separate acts, and to date the second from when it
  arrived rather than from when it was expected. First known instance, and it was Claude's.
- **A MUTATION THAT SILENTLY DOES NOT APPLY LOOKS EXACTLY LIKE A GUARD THAT WORKS (WP-9.6).**
  Mutation-checking the baked-value guard, the replacement matched an EARLIER occurrence of the
  same snippet in a 6,000-line kit file and never touched the parameter under test; the suite
  stayed green and read as "the guard is fine". It is the family this repo keeps meeting -- a
  negative assertion whose selector broke, a `class="ch"` pin that stopped matching -- wearing
  the tester's own clothes. **Assert the mutation LANDED** (count the match, or read the value
  back) before believing the colour. Re-run anchored, the guard went red both ways.
- **A MUTATION CAN LAND, GO RED, AND STILL PROVE THE WRONG PROPOSITION (WP-11.7's audit, 7 Sep
  2026).** The companion to the bullet above and the harder half of it: that one is a mutation that
  does not APPLY, this one applies perfectly and interrogates something else. A sweep asserting that
  no higher-rank node cites a hazard string was reported as mutation-checked; the mutation SKIPPED
  EVERY NODE and a `checked > 0` counter went red. That exercises the ITERATION and never the
  ASSERTION -- and the assertion was a tautology, `x not in (a set defined to exclude x)`, unable to
  fail at any corpus state. **Prefer a mutation that INJECTS THE DEFECT the guard claims to catch
  over one that disables the guard**: injecting a real hazard string into a real node went red the
  moment the rule was right and stayed silent while it was wrong, which is the proposition anybody
  cares about. **And the first repair was no better** -- it put the corrected rule in a NEW test
  while the sweep restated the old one, so reverting the scoping stayed GREEN in both. One function,
  two callers, and both mutations pinned.
  **THE SAME RUN DESTROYED AUTHORED RESEARCH IN THREE `styles/` FILES, TWICE.** `set_sources` took
  an injectable `nodes` dict for every READ and derived its write path from module-level `ROOT`, so
  mutating away the gates that keep the writer off the corpus pointed it AT the corpus. Restored
  from git both times; the mechanism was a property of the shipped code, not of the test. **A writer
  under mutation test needs its `root=` seam before the FIRST mutation, not after** -- and the write
  is atomic now (tmp then `os.replace`, `build/build.py`'s own idiom and comment), because
  `open(path, "w")` truncated hand-authored research AFTER the safety gate had passed.
  `build/family_specimens.py` carried the same non-atomic write twice and is fixed with it. The
  class was named in `build.py` in August and never generalised; it is three call sites and one
  pattern.
- **A FIGURE FROM A HYPOTHETICAL INPUT IS NOT A MEASUREMENT, AND THE CAVEAT FALLS OFF (WP-9.6).**
  The finding above was first published as "16 / 17 / 21 risers, 3.3 ft apart, because openings
  falls back to a hardcoded 9.0". **Every number in that was wrong.** The 17 came from feeding
  `stair_pass` a 9 ft ceiling BY HAND -- the prose's own worked example -- on a plan that declares
  11. The audit that produced it said "fed the prose's own input" and was honest; **the next pass
  quoted the number without that clause**, and it then travelled into a commit message, this file
  and a register entry as though measured. The gap is 3.3 INCHES of floor assembly, out by a
  factor of twelve, and the `or 9.0` fallback fired on no shipped plan at all. **A caveat that
  survives one paragraph and then drops is worse than none**, because downstream the figure looks
  measured. It was caught by running the function, which is the only thing that has ever caught
  one of these.
- **A LOCAL NAMED `top` OVERWROTE THE SHEET'S TOP MARGIN, AND A THIRD OF THE UPPER FLOOR WAS
  NOT DRAWN (WP-9.6).** `render_plan.render()` computes `top` once, uses it for `total_h` AND for
  `oy = top + extra_top` inside the level loop -- and the room-label block then did
  `top = cy - block/2`. The first plate was placed from the real margin and every plate after it
  from wherever the last room's label began. On `tidewater-georgian-careful` at `engine="auto"`:
  ground plate y=134, **upper plate y=378.2, running to y=658 on a canvas sized 498** -- 160 px
  outside the viewBox, not drawn, and the levels no longer aligned. It is `label_top` now.
  **Eight lines below that assignment sits a paragraph about an inner loop rebinding `i` in the
  same block** -- someone found and fixed that one and did not see this one. **Lucas found it by
  looking at the sheet; nothing in the suite could.** `tests/test_sheet_canvas.py` holds two
  guards and THEIR SENSITIVITIES DIFFER, which is written down because a reader will assume
  otherwise: the plate-alignment test catches this bug (red on the revert), the
  no-rect-leaves-the-canvas test does NOT on `heuristic` (~18 px of drift, inside the sheet's
  84 px of bottom padding) and fires only past that padding. Both are kept because they fail on
  different mutations.
- **THE CITATION GUARD VALIDATES 16% OF THE NAMED NAMESPACE, BY TWO MECHANISMS, AND THE SECOND
  IS BIGGER THAN THE FIRST (WP-9.2 audit, corrected by a later pass).** **The second one first,
  because two audit passes missed it and it GROWS.** `check_citations.py` does not scan the tree:
  `tracked_files()` is `git grep --untracked -lE "OQ [0-9]+"`, so **a file carrying no NUMBERED
  citation is never opened and nothing in it is checked in any context, plain prose included**.
  Mutation-tested: the identical dangling slug in PLAIN PROSE is caught in
  `wp-9.2-the-parti-is-not-the-type.md` and passes SILENTLY in
  `oq-the-proportion-band-forbids-the-square.md`, `oq-the-parti-dissolved-its-own-dependencies.md`
  and `oq-the-passage-is-divided-and-the-corpus-has-no-word-for-it.md` -- three question files this
  session authored. Eleven files are never opened; **eight are entries in the register itself**.
  **And the numbers froze at 99, so a question raised today has no reason to carry an `OQ <n>` at
  all: every new named entry is born outside the guard and the validated share falls with each
  one.** Measured with the checker's own `tracked_files`/`CODE`/`SLUG_CITE`, excluding the
  generated index: **164 mentions = 26 VALIDATED (15.9%), 120 hidden by the code-span exemption,
  15 in never-opened files (9 of them plain prose), 3 in `SPECIMEN`. Unguarded 82.3%.**
  **RE-MEASURE rather than quote these**: every one has moved in every pass that touched the entry,
  and the entry carries the fifteen-line recipe. An earlier
  version of this entry said "two thirds" and "56 in plain prose (checked)"; 26 of those 56 are
  checked. **The fix is not the one the question first proposed**: checking code spans leaves the
  9 prose citations unread and the count climbing, so `tracked_files()` must select on the slug
  pattern too -- one regex, and the cheaper half.
- **AND THE FIRST MECHANISM, WHICH IS STILL REAL: A SLUG IN A CODE SPAN IS NOT CHECKED.**
  `check_citations.py` blanks inline code spans before scanning -- deliberately, so a document can
  write `OQ 82 and 84` to illustrate a bug. **That exemption was written for the NUMBERED namespace
  where prose is the citation form; for slugs the convention is inverted** and
  `` `oq/the-raw-kit-read` `` in backticks IS how this corpus cites a named question. **120 of the
  164 mentions this tree, on the buckets above.** The count MOVES as documents discuss it -- it was
  100 at `025329c` and 113 at `84314fa` -- because every document describing the problem writes
  more slugs in backticks, the finding demonstrating itself, most recently in the correction that
  produced this sentence. **QUOTE ONE DENOMINATOR.** Earlier versions of this bullet published a
  TREE-WIDE walk (126/56/182) beside the checker's own (121/26/165); the difference is almost
  entirely `docs/open-questions.md`, the GENERATED index, which carries 19 mentions and which
  `tracked_files()` excludes by name. The checker's denominator is the one that answers the
  question, because the question is about the checker. Mutation-tested -- a fake slug in prose is
  caught in an opened file, the same fake slug in backticks passes silently. **Do not just delete
  the exemption**: of the 120, 12 name no entry and all are deliberate --
  `oq/no-such-question` is this checker's own test fixture, `oq/span-partial-bearing-wall` is the
  illustrative slug `oq-two-id-namespaces` uses to explain the scheme, and the placeholder below
  accounts for the rest. The blind spot is load-bearing, which is why this is a question and not a
  patch. **And the entry's own proposed fix contained the bug**:
  it offered a slug-shaped placeholder as a safe illustration form, and `SLUG_CITE`
  (`\boq/[a-z0-9][a-z0-9-]*`) matches any such thing exactly. Only a form the character class
  cannot match is safe -- `oq/<slug>` is, because `<` is outside it. **This entry deliberately does
  not repeat the offending string**, because writing it here would raise the unchecked count by one
  in the paragraph reporting the unchecked count.
  `oq/a-slug-in-a-code-span-is-not-checked`. Nothing is dangling today; the guard would not notice
  if it were.
- **A GROUPING RULE AND A ROOM RECORD CAN DISAGREE, AND `check_grouping_rules.py` COUNTS THE
  CLASS NOW (WP-9.2 audit found it; WP-9.7 built the checker).** `check_addresses.py` polices
  pack-vs-pack and kit-vs-pack at one address and **does not see groupings, room bands or fault
  tests at all**, so `build/check_grouping_rules.py` holds a grouping's `internal_rules` against
  the room record it constrains and against a grouping some parti carries alongside it. The join
  is an authored `measures` object on all 26 tested rules of the 84 -- **no grouping test name
  matches any room band key**, so `piazza_depth_ft` has to be TOLD it means that record's
  `width_ft`. Live: **3 band disagreements, 2 co-carried, 22 rules and 35 prose figures COULD NOT
  BE COMPARED**, all ratcheted, plus a `compared` FLOOR because deleting an annotation makes every
  ceiling look better. Report:
  `docs/reports/wp-9.7-the-checker-that-must-not-say-agrees.md`.
  **THE RULING'S OWN SCOPE CLAIM WAS WRONG AND THE MEASUREMENT IS THE ENTRY'S MAIN LESSON**: the
  register said the checker catches five of the six, and it catches THREE -- the passage's figure
  was in prose (authored into a test by WP-9.7, and it then surfaces), the keeping room is
  internal, and **the sleeping porch REPORTS AGREES**, because the rule's 8 and the band's floor
  of 8 coincide exactly while the record's real floor is conditional prose. A green tick on a
  recorded contradiction is worse than a miss, which is why the checker carries a prose meter at
  all. Two more counts moved: the ridge pair is **two** co-carried pairs (`five-part-palladian`
  carries `georgian-service-core` alongside both hyphen groupings) and the keeping room is
  **three** statements, not two -- `rooms/keeping-room.json` says the radiant reach "IS 10 FT"
  beside the grouping's 12 and its test's 14, found by a machine on the first run of a checker
  after the entry had been audited twice.
  **`quantity` is inside `measures` rather than beside it, deliberately**: the ridge pair measures
  a building-level ratio with no room and no band, so a `{room, band}`-only field would have lost
  it. And the pack `units` enum was NOT widened -- it is closed at in/parts/modules/ratio/count,
  761 rules depend on it, and room bands are in feet, so the grouping layer got its own.
  The six instances as first found, all pre-existing, all by hand:
  the passage (**seven statements across five files spanning 3.0 to 10 ft**, and
  `passage-that-is-a-corridor`'s own note contradicting its own unconditional test -- the sharpest
  being `room-vernacular.json`'s rule 8, which carries `quantity: passage_clear_width`, states
  `range: [36.0, 120.0]` in, and has an `authority_note` in the same object saying 6 to 12 ft; its
  ceiling of 10 ft is exactly the Georgian kit's floor); **the piazza**, where `piazza-and-single-house-core`
  demands `piazza_depth_ft at-least 10` HARD while `rooms/piazza.json` bands [8,14] and cites
  *"the measured Charleston piazzas run 8 to 12 ft"* -- so a 9 ft piazza is inside the band, inside
  the cited measurement, and fails a hard rule; **the bedroom**, where the grouping says at-least
  10, the band floor is 11 and the record's own prose says the ABSOLUTE floor is 9 -- on
  `secondary-bedroom-cluster`, which **14 partis carry, more than any other**; the sleeping porch,
  where an unconditional at-least 8 meets a record whose floor is conditional ("NINE FEET IF THE
  BED RUNS ACROSS, seven if it runs along"); **the keeping room, whose own prose and own test
  disagree with no second record involved** (`keeping-room-hearth-cluster` explains why 12 ft is
  the radiant reach of an open hearth and then tests `hearth_to_far_wall_ft at-most 14`); and the
  ridge pair under two names.
  `oq/a-grouping-rule-and-a-room-record-can-disagree`. **The WP-9.2 report originally called the
  ridge pair "the first instance found in it" -- extending the method found three more in twenty
  minutes, and auditing THAT found two more**, which is WP-8.6's lesson applied twice to the same
  report. Nobody knows the true count because nothing counts them.
  **Do not reconcile any of them by picking the stricter or the looser number to make a checker
  green**: three have a source on one side only and it is not consistently the same
  side, and at least one is a conditional floor with no axis to be conditional on, which is
  `oq/register-is-not-style`'s first customer. The three band disagreements are the DELIVERABLE
  and their ratchet is not a debt to pay down; nor are the 22 uncomparable, which are mostly
  correct and permanent -- a building-level quantity has no band to be held against, and binding
  one to a band it does not mean would be the OQ 48 error in a new place.
  **The prose meter is a crude regex that says so, and the way to lower it is to AUTHOR a figure
  into a test, never to tighten the regex until the number looks better.** Its first version
  scanned digits with any unit, returned 50 figures of which ~45 were inch-steps inside an
  arithmetic derivation, and missed the sleeping porch's NINE FEET because it is spelled in
  WORDS -- the single case it exists for. Four different jobs share one syntax in that prose (a
  governing floor, a reasoned two-tier statement, an arithmetic step, a cited measurement of the
  historical population), which is why the residue is a question rather than a patch:
  `oq/a-room-records-prose-states-a-floor-its-own-band-does-not`.
- **THE FOOTPRINT'S AREA IS A PURE FUNCTION OF THE PROGRAM'S AREA, AND ADDING A BAY IS
  AREA-NEUTRAL (WP-9.2 audit).** `derive_footprint` sets `need = max(ground area, upper area)` from
  the rooms' own declared `_area`, then loops `W = bays * bay; H = need / W`. **Because H is DERIVED
  from need, every bay count gives the same area** -- measured 2,405.0 sf at 4, 5, 6, 7, 8, 9 and
  10 bays on the Tidewater plan, identical to a tenth of a square foot. The loop trades DEPTH for
  WIDTH and cannot make a house bigger; its exit condition is a DEPTH test
  (`H <= depth_for(W) * 1.18`), so shape has no vote in the sizing at all. On that plan it did not
  run (`grown: []`, `slack: -0.2 sf`): 2,405 sf of declared program in a 2,405 sf footprint, with
  no allowance for walls -- the placed rectangles tile 97.6% of it. **This is the mechanical root of the slivers in the PLACER.** An audit corrected the
  sweeping version of this claim: `compose.repair()` DOES widen a room's declared `width_ft` on a
  furniture finding (`need + 0.2`) and on a width-floor finding, and since `need` is the sum of the
  rooms' `_area`, that grows the footprint on the next pass. The lever exists in the COMPOSER, not
  the placer -- **and it reads furniture findings computed from the DECLARED record, so it widens
  rooms that were already adequate and never sees the one drawn as a sliver.** Flagged rather than called a defect: the loop's own comment says *"grow the footprint
  before compromising a room -- the stated infeasibility ordering"* (decision #11, settled and not
  to be reopened), and the loop grows the WIDTH at constant area and never the area. A reader who
  takes that comment at face value will believe the generator has a lever it does not have.
- **THE PARTI IS NOT THE TYPE, AND NO SCORE TERM CAN FIX THAT (WP-9.2).**
  `centre-passage-double-pile` names eleven enclosed ground rooms and a porch; **its own three
  named exemplars have six enclosed spaces EACH WHERE THE COUNT IS ESTABLISHED, which is two of
  the three** — Gunston Hall's six are enumerated by HABS VA-141 and Drayton Hall's six are named
  in SC-377; **Hammond-Harwood's is NOT established here** and is a five-part scheme whose main
  block is not comparable to a bare double pile without care. An earlier version of this line said
  "apiece" of all three. Drayton Hall 70'-5" x 52'-2" (HABS SC-377),
  Gunston Hall 60'-10" x 40'-11½" (VA-141), Hammond-Harwood **49 ft wide on the house's own institution's
  figure** (MD-251's 1940 "approximately 44x42'" is an approximation and is low). The placed
  Tidewater plan is 60.0 x 40.0 ft of ROOM EXTENT with no wall thickness, against Gunston Hall's
  60'-10" x 40'-11½" EXTERIOR FOUNDATION over two-foot walls — **a clear extent about 3 ft larger
  on each dimension, and 2,400 sf of clear area against 2,100-2,195, 9 to 14% more** (an earlier
  version of this line said "within a foot on both dimensions", comparing an exterior figure to a
  wall-less model) — and
  puts TWELVE enclosed spaces in it. The envelope is right and the subdivision is not. Six of the
  parti's eleven rooms are service, and all three exemplars house their service in a basement, an
  outbuilding or a wing. **Area was never the binding constraint** (the ground program's own bands
  sum to 1,376-4,402 sf against a 2,400 sf floor); every sliver Lucas named is a room INSIDE its
  area band and OUTSIDE its width or proportion band — the kitchen at 10 x 30 = 300 sf sits inside
  its 120-340 band while standing 67% over its proportion ceiling of 1.8. That is why WP-9.4's
  sweeps moved nothing: **you cannot score your way out of a program that does not fit the type,
  and a stated macro-tree would arrange the wrong twelve rooms more tidily.** The corpus states the
  answer three times and can act on none of them — `four-over-four`'s `expansion_logic`
  ("flanking dependencies connected by hyphens ... growth must respect the axis or the whole logic
  fails") has a counter, an HTML dump and an API echo for readers; `grows_by` has ONE reader,
  `core.py:1364`, echoing it; `structural_logic` has **zero**. The generator's only growth mode is
  widening. `partis/five-part-palladian.json` already does it correctly, with two
  `gallery-corridor` hyphens and the whole service program beyond them.
  `oq/the-parti-dissolved-its-own-dependencies`, and read
  `docs/reports/wp-9.2-the-parti-is-not-the-type.md` before proposing a placement change here.
- **WP-9.5 AUDITED WP-9.1 AND WP-9.2 AND FOUND 8 BLOCKING DEFECTS, ALL IN THIS SESSION'S OWN WORK
  AND FOUR OF THEM IN CORRECTIONS IT HAD ALREADY MADE.**
  `docs/reports/wp-9.5-the-corrections-that-were-themselves-wrong.md`, and the one to read first before trusting a
  number WP-9.1 or WP-9.2 published. **The technique that found every one of them: RE-DERIVE THE
  NUMBER, DO NOT RE-READ THE SENTENCE.** Not one blocking finding came from reading. A first fix
  that is itself wrong, and a fix applied in one file and not its neighbour, were the two commonest
  shapes -- so after correcting a figure, SWEEP EVERY FILE for the retired one.
- **THE HABS WRITTEN DATA IS TEXT AT `tile.loc.gov` (WP-9.2) -- and that loc.gov is reachable at
  all was ALREADY RULED, `oq/fetching-through-a-tier-the-proxy-denies`, 31 Aug 2026, the day
  before. WP-9.2 re-derived it, which is precisely what that entry says it exists to prevent.
  Read the register before announcing a route.**
  The plain proxy still answers 403 to CONNECT for www.loc.gov (that is WP-4.4's block and it
  stands), but `mcp__Tavily__tavily_extract` reaches
  `https://tile.loc.gov/storage-services/master/pnp/habshaer/<st>/<st>NN00/<item>/data/<item>data.pdf`
  and those PDFs carry overall dimensions, room-by-room plan descriptions, structural systems and
  fenestration counts as extractable prose. `va0433` Gunston Hall, `sc0132` Drayton Hall,
  `md0035` Hammond-Harwood, `va0313` Shirley. **One extract does not return the whole document** --
  re-query the same URL with a different `query` and a different span comes back, so an agent that
  queries once and reports "the survey does not say" is wrong. This does NOT close OQ 7-11 or
  OQ 18's source half: those need legible FACSIMILES and this is prose about the plates.
- **A plan's `exterior_walls` are aspirations, not rectangle edges.** Three Tidewater ground
  rooms each declare *opposite* walls, so each would have to span the full depth of the house.
  They are weights, at the 14 points `exterior_score` charges. Do not promote them to
  constraints; the corpus does not mean them that way.
- **The composer does NOT refuse a style with no native parti — it borrows another style's
  diagram and says so in a `why` string nobody reads.** WP-4.5 closed the coverage gap (129 of
  132 styles now native) and raised `NATIVITY_W` from 6 to 20 so a borrowed diagram no longer
  routinely outranks a native one — at 6, five serious findings outweighed being the right
  diagram, and a Tidewater Georgian brief came back recommending an octagon. The hard refusal
  still exists only in `core.py`'s `list_partis`.
- **Reserved voids, and the two things they break.** OQ 55 is built: an outdoor room whose own
  record says it sits within the block (courtyard, piazza, loggia) is placed and dimensioned,
  excluded from the heated envelope, and drawn open. Two traps came with it. On a courtyard
  massing `depth_rooms` describes the RANGE, not the block, so the block's depth target is
  `ranges × pile + the void band` — read the massing's own `footprint` field, not its pile. And
  **the heuristic cannot find a ring**: four thousand candidates put the court in the block's
  corner every time, so `courtyard_slice()` states the ring as a guillotine tree rather than
  searching for one. `geometry_cp.py` inherits it, because it reads its topology off the heuristic.
- **The composer refuses on purpose.** It will not invent a room the parti has no place for,
  will not present an assumption as fact, and will not call a plan good. Refusals belong in
  the decision log, stated. Do not "fix" a refusal into a guess.
- **Every parti must work for the style it was written for.** `check_partis.py` check 10
  composes each parti against its own first native style and fails on a fatal. It is
  **differential** against a control diagram: three of the Cape parti's four original fatals
  belonged to `cape-cod-colonial`'s kit and fired for every diagram, and blaming the parti for
  them would make the check a generator of false accusations.
- **A fault's tests live in THREE places and the third is the one that bites.** `test`,
  `secondary_tests`, and **`exceptions[].bounds_test`**, which `core.check_measurements`
  SUBSTITUTES for the primary on a matching style. OQ 84 and OQ 79 guarded the first two; Second
  Empire's bounds_test `dormer_count / bay_count == 1.0` then convicted a house stating NO dormers
  the moment WP-5.13 began supplying that zero, and `craftsman`'s `dormer_count at-most 1` acquitted
  one. Neither reference plan is Second Empire or Craftsman, so 1,018 green tests saw nothing —
  it took sweeping all 164 styles with one plan's measurements. **Guarding a fault means all three
  locations**, and `tests/test_measurement_honesty.py` now enumerates them so a future pass has
  something to check against.
- **Verifying a corpus-wide change on the plans that happen to ship is verifying it on 2 of 164
  styles.** Three separate defects in WP-5.13/5.10 were invisible to both reference plans and fell
  out of a style sweep in seconds. If a change touches the fault corpus or the measurement set,
  sweep the styles.
  **AND IT EARNED ITSELF AGAIN AT WP-12.2, ONE AXIS OVER: SWEEP THE PLANS TOO.** Lifting the
  elevation's opening rectangle was measured on the two shipped plans and reported as changing
  nothing but four pixels. Both are TWO-STOREY; **six of the eleven plans that build an elevation
  state only storey 0**, and on every one of those the old code drew a whole second row of windows,
  because both renderers resolved the upper storey as `next((... index == 1), ground)`. Corpus-wide
  the lift removes **120 window rectangles over 24 plates** -- the largest thing the package did,
  and invisible to the measurement it was first published with. **The remedy was to widen the
  harness, not to re-read the code**: render every plate on both sides and diff them.
- **A NEGATIVE assertion whose selector breaks inverts into a tautology.** `assert 'class="ch"' not
  in text` stopped matching when the stack gained a weight rung, and the suite then held both "no
  chimney on the front" and "two stacks on the front" — green, because only the broken selector
  kept them apart. The same stale pin had been fixed one test earlier in the same diff. Match the
  TOKEN (`class="ch`), and prefer a positive assertion with a count.
- **A fault silenced by a NAME MISMATCH reads exactly like a fault that was checked.**
  `cornice-that-is-a-fascia` carries two RIVAL secondaries on one expression — the domestic boxed
  eave at 0.35–0.55 of its own height and the full entablature case at 0.85–1.2 — so whichever is
  right the other convicts the house. WP-3.2 worked around it by withholding
  `cornice_projection_in` and publishing `cornice_projection_past_wall_face_in` instead: the same
  quantity under a different name. The fault then came back **clear** on one surviving secondary
  while its primary and two others were skipped for want of a NAME rather than a number — 1 of 5
  tests evaluating. Closed at OQ 84 by taking the measurement the fault's own note always asked
  for (*"Choose the test by whether an order is present"*) and guarding both rivals with
  `applies_when`. **The obvious discriminator is a trap and is pinned as a test**:
  `gibbs_order_applies_to_style` is True on `tidewater-georgian` and means only that Gibbs Ionic is
  the order its cornice is GENERATED from — reading it as "an order is applied here" selects the
  entablature test on a house measuring 0.4286 and convicts it. A one-bay portico is not enough
  either; only an order engaging the whole wall makes the eave an entablature.
- **Two records built from different rules, and nothing compared them.** `roof.py` puts the stacks
  at `y_ft` 21.33 on a 42.66 ft gable end — its centre line — and `_face_bays()` independently
  spaces an odd bay count evenly, putting a window centre at 21.33. The elevation drew a window
  where a chimney stands, on every gable elevation this corpus has ever produced, and it was found
  by DRAWING the stack from grade for one revision. Each record is right on its own. OQ 85 closed
  it: the bay a stack stands on is `blind`, no opening at either storey, and
  `window-on-the-chimney-axis` catches the collision where a record states both. The generator
  publishes `count_of_openings_on_the_axis_of_a_chimney_stack` as a MEASURED zero — it resolved a
  collision, it did not fail to have one.
  **AND THAT LAST SENTENCE STOPPED BEING TRUE AND WENT ON READING THE SAME (measured WP-12.2).**
  WP-11.4 moved this house's stacks off the gable centre line and onto the flues the plan states,
  to 11.77 and 14.21 ft, against bay centres of 6.79, 20.38 and 33.96 on a half-stack of 0.92 ft.
  So **all sixteen plan records now produce ZERO blind bays**: nothing is blinded, no
  `blind_bay_reason` reaches any sheet, and the measurement is a zero because there is no
  collision to resolve rather than because one was resolved. The number is identical and what it
  means is not, which is the fake-pass shape one level up. The mechanism is intact and correct;
  what is gone is the corpus's ability to exercise it, so **every guard on the blind bay must be
  DRIVEN** (`tests/test_opening_rects.py`, which asserts the premise as well as the branch).
- **A node's own MEASURED parameter can contradict a pack rule at the same address, and OQ 48's
  checker could not see it.** The kit writes `projection_in`; a pack writes dimension `projection`;
  the two never meet under one name. `tidewater-georgian` authored its brick sill at **0–1 in
  measured** while `sash-light` delivered **2.25 in "sloped about 1 in 6"** to the same slot — in a
  node whose kit FORBIDS the sloped sill and says why. `check_addresses.py` gained `kit_vs_pack()`
  and the first measurement was **62** (OQ 86) -- **and that figure described a per-FILE check wearing a per-node name**. `kit_vs_pack` read `load_kit(nid)`, the node's own file, while the rule that contradicts the parameter arrives through the cascade; reading the resolved kit takes it to **1,231, ratcheted, with 1,562 unjudged**. The jump is the instrument, not a regression. **And the
  rule reaches a node TWICE** — live through `eval_packs`, and baked into an ancestor's kit file as
  an authored parameter carrying `source: <pack>`. Scoping the binding (`slots_except`, new) closes
  one path only; the other is closed at the child.
- **AN EXCEPTION IS A LICENCE AND ITS OWN CONDITION IS READ NOW (WP-8.4).**
  `exceptions[].granted_when` — 331 records — was called `applies_when`, which is ALSO the name
  of the test-level precondition on MEASUREMENTS in the same schema, and that collision is why
  nothing read it for a year. Three verdicts, never a bool: `granted` / `refused` / `unjudged`.
  Where an exception carries a `bounds_test` (which REPLACES the primary test) and its
  precondition cannot be resolved, **both rules are run and compared** — the fault is unjudged
  only where they disagree. `granted_when.construction` resolves through
  `build/construction_vocabulary.py`, a CLOSED table: an agent needing a token that is missing
  REPORTS the gap. `regions` is deliberately not evaluated (78 of 79 uses name a region
  containing the style's own) and `date_range` only where a caller supplies a date; both counts
  are ratcheted rather than assumed harmless. `applies_when` still means two different things
  across three schemas — `oq/applies-when-means-two-things`.
- **A SUBSTRING TEST OVER A SURFACE CANNOT ANSWER A QUESTION ABOUT AN ASSEMBLY (WP-8.4).**
  OQ 88's first fix classified a node masonry/frame by matching `"brick"`, `"stone"`,
  `"stucco"`, `"tile"` in its canonical cladding ids. Measured against each node's own
  `construction_type` it was wrong on 13 of 164 styles in both directions: `cape-dutch` is
  `sun-dried-brick-or-rubble-masonry` with braced timber frame FORBIDDEN and clad
  `lime-plaster-limewash-white`, which contains no masonry word — so the frame-wall sill rule
  was delivered to a mass masonry wall, **OQ 88's own bug surviving inside OQ 88's fix**. The
  vocabulary reads `construction_type` FIRST and falls back to cladding only when that slot
  cannot decide, and **a canonical outranks a permitted**: `jeffersonian-classicism` inherits a
  construction_type where everything is merely permitted and is canonically Flemish-bond brick
  with clapboard forbidden.
- **A GUARD CAN NAME THE FUNCTION IT DOES NOT REACH, AND THIS IS THE THIRD INSTANCE.**
  `proportion_engine.evaluate()` rebuilds each rule row key-by-key and its own comment says
  *"tests/test_wp46_packs.py compares this dict against the schema so it cannot recur."* No such
  test existed; the one that does reads `mcp_server/core.py`'s `RULE_KEYS`, a DIFFERENT rebuild
  one layer out. A new rule field was dropped there exactly as described, and the scope built on
  it refused **0 of 293 deliveries with every check green**. Both rebuilds are pinned now, the
  engine's by reading a REAL EMITTED ROW rather than its source — a key present in the literal
  and overwritten below would still pass a source-reading test.
- **THE ELEVATION READ THE RAW KIT FOR TWO SLOTS UNDER A COMMENT NAMING ONE OF THEM (WP-8.4).**
  `build/elevation.py`'s cascade block says *"the CASCADED dormer slot, not the raw one.
  `tidewater-georgian` binds this slot EMPTY — exactly as it binds `shutter`"* and then read
  `shutter` off `C["kits"]` two lines below. `jeffersonian-classicism`'s raw kit says shutters
  are carried and its CASCADE makes `none` canonical, so `shutter-on-an-unshutterable-opening`
  came back CLEAR on two shutters the style declines — OQ 89's own defect, surviving on the one
  node where the two records disagree. `window_head_masonry` was worse: EMPTY in the raw kit on
  **66 of 164 styles**, so the head radius reached 8 styles and now reaches 29.
- **`open` does not mean open.** `resolve_slots` stops its walk only on `specified` or `forbidden`,
  so a slot bound `open` — the style declining to constrain it — inherits its nearest ancestor's
  record in full. `colonial-revival`'s `dormer` was `open`, and resolved from
  `english-cottage-vernacular` with a thatch dormer canonical and **`boxed-dormer` forbidden**: the
  style could not declare the only dormer it is built with. That instance is bound now; the
  mechanism is OQ 87 and reaches all 97 slots.
- **A pack rule may now be OUT OF SCOPE for a building, and the reading lives in ONE place.**
  `derived_rules` carries a `scope` (OQ 88, closed) and `proportion_engine.rule_scope()` decides it,
  beside the numeric `calibrated_for`/`out_of_calibration()` it is modelled on — a reader looking
  for "when does a rule not apply" should find both together, and **nothing may re-derive "is this
  a brick house" anywhere else**; `resolve_kit.scope_facts()` is the one reader of the kit.
  `eval_packs` drops an out-of-scope rule and RECORDS why. **Three answers, not two, and the third
  is the point**: 13 styles the sill rule reaches make BOTH a masonry and a frame cladding
  canonical, so their construction is a fact about the HOUSE — those are delivered with
  `scope_unjudged` attached rather than resolved or dropped. Measured: 102 deliveries dropped, 120
  flagged. **A scope may only rule on variants somebody has classified**: the first draft read
  "not in my list" as OUT and its `any_of` ids were invented from the rule's prose, matching
  nothing the corpus uses — it would have deleted `facade-gable`'s parapet rule on all twelve of
  its own nodes, silently.
- **A fault can be CLEARED by an invented constant, and `NOT_MODELLED` cannot see it.** OQ 52's
  guard polices measurements that are WITHHELD. `shutter-on-an-unshutterable-opening` returned
  clear at `passes: true` on a house whose kit forbids shutters because `total_shutter_leaves` was
  a hardcoded `2.0` — nothing withheld, something INVENTED, in `_derive_measurements`, beside real
  figures (OQ 89, closed). The fact (`shutters_carried`) had been computed 500 lines away since
  WP-5.9 and was never read. **When adding a measurement, ask what the record already knows before
  writing a literal.**
- **Supplying a withheld measurement arms every rule that presupposed it — including the ones a
  register lists as "not live today".** OQ 89 counted unguarded `bounds_test` divisions and said
  none was reachable; supplying `window_head_radius_in` made one reachable in the same change,
  returning `error: float division by zero`. It was the IDENTICAL expression to a secondary guarded
  in WP-5.10, one field over. **Withholding by a source COMMENT is not withholding**: use
  `NOT_MODELLED` (visible to the honesty test) or state the measurement and precondition the tests
  with `applies_when`.
- **The moment a record can finally STATE a zero, every rule that presupposed the thing runs on it.**
  WP-5.13 gave the plan schema `declared.dormer` with three states — key absent (could not evaluate),
  `"none"` (a measured zero), an object (a house with dormers) — and both reference houses stated
  none. `dormer-off-the-bay`'s parity secondary is `dormer_count % 2 == 1`, which had never run
  because no generator supplied the number; on the first run after they could, both were convicted
  of **"Dormers Off the Rhythm: 0 against equals 1"**. Zero dormers is not an even number of
  dormers. Fault tests now carry **`applies_when`**, a precondition on the MEASUREMENTS in the same
  shape as a test (`schema/fault.schema.json`), beside `applies_to_styles`'s precondition on the
  style; a test whose precondition fails is **not run**, not passed. **Any test whose expression
  divides by a count needs one**, or it errors on the house that has none. This closed
  `docs/elevation.md`'s own open question 1, which had asked for exactly this field after WP-3.2
  found three instances — two of those three are guarded now, and the third is OQ 84.
- **A fault could vanish from every list, and a fault in no list reads exactly like a clear one.**
  `check_measurements` sorted into present / clear / could-not-judge; a fault whose every test
  declines produces no evaluation, no missing measurement and no error, so it was appended to
  nothing and dropped out of the summary counts too. **`not_applicable` is a fourth returned
  state** (surfaced by `plan_check` as `fault_not_applicable`), carrying which precondition
  declined and what it required. Not a pass: the question does not arise.
- **The slot id is singular because the ontology's is.** `declared.dormer`, not `dormers` —
  `plan_check` reads every key of `declared` as an ontology slot, and a plural one earned both
  reference plans a `minor` finding saying it was not in the ontology. A `declared` value may now
  be an OBJECT for a slot of cardinality `many`, and it states its variant under `variant` so the
  forbidden-variant check still reaches it.
- **Unjudged reported as failed is the dangerous direction.** Twice found in one package.
  `elevation.py` reported an unmodelled chimney as `visible_chimney_count: 0`, so the fault
  corpus failed a parti named `cape-central-chimney` for having no chimney; and a fault finding
  quoted `results[0]`, printing a PASSING measurement as the evidence for a failure. When a
  generator did not model something, the measurement must be **absent**, not zero.
  **Found twelve more times and closed 26 Aug 2026 (OQ 52)** — a dormer count written over
  `roof.py`'s explicit refusal, five chimney plan dimensions, a stack cap and its shadow lines, a
  raking-cornice count and a gutter's outlets, all stated as constants, all convicting both
  reference plans. The rule is now enforced rather than remembered: `elevation.py` declares a
  `NOT_MODELLED` dict with a reason per name and **filters it at the point measurements are
  returned**, so this class cannot come back by an `m.update()`. To add a measurement to that
  file, model the thing first; to remove a name from the list, model it and delete the entry in
  the same commit. `tests/test_measurement_honesty.py` is the guard.
- **A test of the MODEL is not a test of the DRAWING, and this corpus has now been caught by that
  twice in two days.** WP-5.11 deleted `TestSegTo` for pinning the control points of curves that
  had silently degenerated to straight lines — then shipped `svg_path()` with an **inverted SVG
  sweep flag**, so every one of the 245 arcs in the corpus was drawn as its own mirror about its
  chord: an ovolo as a cavetto, a torus as a hollow, on all three surfaces at once. It passed 34
  checks, 970 tests, a selftest that proved the constructions, and the browser walk, because every
  one of them interrogated the model and none asked where the ink went. Worse, four constructions
  were ALSO wrong in model space, and the two families of bug **cancelled** on about half the
  corpus — so fixing only the sweep flag would have made the drawings worse, which is
  "a fix that removes a shield is a fix that has to look at what the shield was covering" at
  corpus scale. `tests/test_drawn_geometry.py` is the guard: it reads the emitted path back
  through the W3C endpoint-to-centre rule and asserts the drawn arc is the modelled one. **Both JS copies of the sweep rule are now gone (OQ 83): `build/profiles.py` serves
  finished paths in MODEL space and the two surfaces apply an SVG transform, so a mirror is a
  negative number in a matrix rather than a flag to derive. A source-reading test fails if arc
  arithmetic reappears in either file.**
- **The sweep flag follows the NET handedness of the transform, not the y-flip.** SVG's flag is 1
  when the ellipse's parameter increases in SCREEN space (y down); these angles increase in MODEL
  space (y up). A y-flip reverses it and so does an x-mirror, and two flips cancel. The order tool
  draws its section half with x one way and its mirrored elevation half with x the other, through
  the same y-flip: reading only y gave both halves the same flag and the plate contradicted itself
  down its own centre line.
- **A moulding is CONSTRUCTED, in one place, and JavaScript does not know what a cyma is.**
  `build/profiles.py` turns a member's height and projection into real geometry — a quarter of an
  ellipse for an ovolo, two tangent arcs through the chord's midpoint for a cyma, a half round for
  a torus — and every surface consumes it: `dist/orders.html`, the workbench Proportions plate,
  `render_elevation.py`'s cornice inset and `export_dxf.py` (as bulges, so an arc reaches CAD
  exactly). Pack geometry is **linear in the module**, proved in `tests/test_profiles.py`, which is
  what lets it be computed once and merely scaled. **Do not port these constructions into JS.**
  The file this replaced, `orders_template.html::segTo`, was hand-tuned Beziers — and worse,
  `profile_silhouette_path()` called its Python port with `xa == xb` on EVERY member, so every
  curve degenerated to a vertical face and the cornice drew as steps whatever the data said.
  `TestSegTo` pinned that function's control points exactly and could not see it: **pinning the
  arithmetic of a curve nobody can see is not a guard.** Tests assert geometry — convexity,
  tangency at a cyma's join, scale invariance — never path strings.
- **A pack's `projection_datum` is true of its COLUMN and not of its ENTABLATURE.** OQ 65 declared
  it per pack and `check_orders.py` verifies it against the shaft. But `gibbs-ionic` declares
  `axis` while its frieze face records a projection of **0**, and a frieze cannot stand on the
  column's centre line — so entablature figures there are relief from the naked. Read the
  declaration literally over a cornice and every member narrower than the column radius clamps
  flush, **deleting the bed mould**. That is **OQ 78, closed 27 Aug**: the datum is detected per
  ASSEMBLY-GROUP from the pack's own evidence, in `profiles.py::axis_holds_for` and nowhere else —
  `eave_cornice()` had carried a private copy and now delegates, and `dist/orders.html` stopped
  clamping when it stopped computing geometry at all (OQ 83). Beware also
  a coincidence: the wrong reading put the cornice's relief within 1.7% of `facade-classical`'s
  independent figure, and taking that as corroboration would have shipped the bug.
- **The honesty discipline has to reach the RENDERERS, not just the records.** OQ 52 swept twelve
  invented constants out of `elevation.py`'s measurements and is guarded by a test that reads the
  measurements dict — which cannot see SVG. A hardcoded 36 in chimney width and ±4/±2/±6 px fake
  projections lived happily on the other side of that line for as long as the file existed, drawn
  over the top of real figures sitting unread in the record. Both are fixed; the class is not.
  And a figure the corpus flags **`judgment: true`** may be DRAWN but never published as a
  measurement: the chimney's 22 in is a decision the mason still owes ("18 or 27"), so its
  `NOT_MODELLED` entries stay and the sheet labels the figure.
- **A drawing the reader cannot magnify is a drawing whose dimensions do not exist**, and
  three of the workbench's plate surfaces were fixed at whatever width their column of the
  layout happened to be. `components/PlateViewer.jsx` is the loupe — mounted on the
  Proportions plate, the Plan Workbench sheet and the Drawing Set — and it scales the WHOLE
  plate by a CSS transform, so `getScreenCTM()` still maps back to model feet and the wall
  handles keep working. It measures the outer PANE, never the scroller: a scrollbar
  appearing inside the scroller narrows it, which re-fits the plate, which can make the
  scrollbar go away again. That it magnifies the pen along with the drawing is **OQ 66**.
- **A member's `y_bottom_in`/`y_top_in` are ABSOLUTE in the stack** — `proportion_engine
  .dimension()` has already run the cumulative sum. `OrderPlate` added each assembly's own
  base to them a second time and the Doric order came apart in the frame: the base 90 inches
  clear of its plinth, the cornice out through the top. The captions beside it were drawn
  from a separate and correct total, so the plate labelled a gap CAPITAL. All 26 order packs
  are contiguous 0 → stack with no assembly disagreeing with its stated height; if a plate
  shows a gap, the plate is wrong.
- **A projection means two different things in this corpus, and the pack now says which.**
  Thirteen order packs record `projection_parts` as an offset from the member's OWN NAKED,
  twelve as an absolute radius FROM THE AXIS — split by order, not by authority, across all
  five. Adding a naked to a radius draws the shaft narrower than its own mouldings, and
  `dist/orders.html` did exactly that: Vignola's Ionic came out **2.25× too wide**. OQ 67
  closed by declaring `projection_datum` on the pack — seven declarations, nineteen
  overlays inheriting — and **`check_orders.py` verifies the declaration against each
  resolved pack's own geometry rather than trusting it**, so a wrong one errors on the base
  and on every overlay under it. Read the field; never re-derive it.
- **A click on a wall handle used to be a silent record edit** — `pointerup` committed with
  no movement threshold, so a zero-delta release quantised the dimension to the half-foot
  and snapped it up to 0.75 ft to a bay line, onto the DECLARED record and into
  localStorage. It could not fire while the handle was painted over by its own partition;
  making the affordance work made the bug behind it live. A fix that removes a shield is a
  fix that has to look at what the shield was covering.
- **A room name is an untrusted string and the label fitter was O(W³).** 800 words cost 73
  seconds of CPU, and `POST /api/drawings` takes a plan record verbatim from anyone who can
  reach it. Both fitters cap at twelve words and chunk beyond it.
- **A room's name has to fit in the room, and a fitted size written as an SVG `font-size`
  ATTRIBUTE is ignored.** Both plan renderers now break the name across lines before
  shrinking it, turn it along a slot room, and never truncate — `sheet/label.js` measures the
  real face, `build/render_plan.py` estimates from a per-character table. In `render_plan.py`
  the size must be written `style="font-size:…"`: a presentation attribute loses to that
  sheet's own `.nm`/`.dm` rules, so the fit is computed, discarded, and the label runs through
  the wall anyway. Four more of the same were found in `render_plan.py` and
  `render_section.py` — the infeasibility alarm, both scale bars, every interior room
  outline's weight, the section's red over-span figure — and
  `tests/test_drawn_labels.py` now asserts the GENERAL form: for any property a class sets,
  no element carrying that class may also set it as an attribute. `e2e/walk.mjs` asserts no
  label leaves its room — and asserts the room COUNT and the LABEL count first, because a
  selector matching nothing, or a sheet that draws no labels at all, passes it vacuously.
  **The walk now runs in CI** (`workbench/scripts/walk.sh`); until 26 Aug 2026 this file
  called it a guard and no job ran it.
- **A sync generator handed to `StreamingResponse` holds an anyio threadpool token for its
  whole life**, not for the instant it produces a line. Starlette wraps a sync iterator in
  `iterate_in_threadpool`, one token per `next()`, and `jobs.events` blocked in
  `queue.get(timeout=1.0)` — so readers watching a compose contended with every sync `def`
  endpoint against a pool 40 wide for the whole application, `/api/health` included, which is
  what the platform healthcheck polls. Measured at 25 ms / 194 ms / 1021 ms of health latency
  for 8 / 48 / 80 open streams, flat after. `jobs.events` is `async` now, draining with
  `get_nowait()` and awaiting between drains; the queue stays a thread-safe `queue.Queue`
  because the compose worker puts to it from a plain thread, often before any consumer exists.
  **If you add an SSE route, its body must be an async generator** —
  `test_sse_does_not_hold_threads.py` pins it.
- **Compression must skip SSE *and* `/assets`, by PATH.** `GZipExceptSSE` in `app.py` wraps
  Starlette's gzip. THREE SSE routes go round it -- `/api/rail/messages`, `/api/jobs/*/events`
  and **`/mcp`**, which the first version missed and which survived only on a Starlette
  content-type default no requirements pin guarantees. **`/assets` goes round it for a
  different and sharper reason**: compressing the 1.19 MB bundle per request cost 569 ms at
  Starlette's default level 9 and 38 ms even at level 4, against 8 ms plain -- on the EVENT
  LOOP, because `FileResponse` streams 64 KiB chunks and Starlette only offloads at 128 KiB,
  and on a route outside both the auth gate and the rate limiter. One anonymous caller at
  1.76 req/s saturated the core. `workbench/scripts/precompress.py` writes a `.gz` at build
  time and `ImmutableStatic` serves it: 9.6 ms, better ratio, zero per-request CPU.
  **Never pass only `minimum_size` to `GZipMiddleware`** -- `compresslevel` then inherits 9,
  which is 3.5x the CPU of level 4 for 4.6% fewer bytes. **The obvious test for the SSE half
  cannot fail**: Starlette holds a streaming response uncompressed until it exceeds
  `minimum_size` and the first SSE chunk is a few dozen bytes, so asserting
  `content-encoding != gzip` on a real stream passes with the exemption deleted. Assert the
  middleware's dispatch instead.
- **Do not hand-roll a request body limit; Starlette ships `RequestBodyLimitMiddleware`.** A
  hand-rolled one here was wrong four ways, the sharpest being a 500 instead of a 413 on
  `/api/rail/messages` (it reads its body directly, so nothing converted the `ClientDisconnect`
  the middleware induced). **Register it INSIDE the auth gate.** The gate is a
  `BaseHTTPMiddleware`, which wraps `receive` in an anyio task group; the limiter answers 413
  by catching its own `_RequestBodyTooLarge`, and wrapped that way the exception surfaces as an
  `ExceptionGroup` it never matches. Outside the gate: 500 plus a traceback. Inside: a clean
  413. Both measured.
- **`copy_json` is `json.loads(json.dumps(o))`, so caching a cheap build can be slower than the
  build.** An audit cached `corpus.phylogeny()` on the argument that it was "the same bug as
  the search index, one endpoint over" and made it **7.8x slower**: the rebuild walks
  already-in-memory `core._data()` at 0.23 ms, the cached path pays 1.79 ms to copy 157 KB out.
  The endpoint costs ~20 ms end to end and the build was 1.1% of it -- the rest is FastAPI's
  encoder. `search_index()` IS worth caching (2.74 ms rebuild, re-globs 21 files) and returns
  the SHARED object with no copy. Measure before imitating a neighbouring cache.
- **An instrument that cannot fail is worse than a test that cannot fail**, because its output
  is a number rather than a green tick. `workbench/scripts/load.py` misreported three separate
  times: it timed an IDLE server at its most-loaded point (the job had finished and the streams
  had closed), it read 5.0 ms for an endpoint that costs 215 ms (it replayed one plan into
  `_SOLVE_CACHE`), and it measured the UNCOMPRESSED path throughout while being used to say
  compression was free (`urllib` sends no `Accept-Encoding`). It now refuses a point it cannot
  hold, carries a fresh plan id, and asks for gzip.
- **A caller-supplied parti id becomes a path in exactly one place: `core.load_parti`.** Three
  copies of that join existed and two were unsanitised — `core.place_plan` carried the 25 Aug
  `basename` fix and a comment claiming it covered `/api/drawings/{kind}`, which does not route
  through `place_plan` at all. Same shape as the citation grammar's three spellings. Do not add
  a fourth; `test_parti_confinement.py` scans the tree for one.
- **Benchmarking this server has two traps that both report success.** `build/geometry.py`
  keys `_SOLVE_CACHE` on `json.dumps(plan)`, so replaying one plan measures the cache —
  `/api/drawings/plan` read 5.0 ms that way against a real 215 ms, 43x out. And the heavy
  endpoints are metered at 60/hour per identity, so an unmodified sweep measures
  `limits.py`. `load.py` carries a fresh plan id per request; raise `HEAVY_CALLS_PER_HOUR`
  for the run.
- **Open questions are live**, and this line was stale for a day, which is worth knowing before
  trusting any list of them. **THE REGISTER IS A DIRECTORY** — `docs/open-questions/<nnn>-<slug>.md`
  for the frozen numbers and `docs/open-questions/oq-<slug>.md` for every question raised after
  28 Aug 2026, one file per question, filename == id, exactly as `faults/` and `rooms/` have
  always worked. `docs/open-questions.md` is a GENERATED INDEX; edit the question's own file and
  run `build/gen_open_questions.py`. It holds **293 entries, of which 164 are open**
(7, 8, 9, 10, 11, 18, 36, 37, 38, 39, 64, 66, 67, 68, 72, 73, 74, 75, 76, 77, 86, 87, 91, 92, 93, 94, 96, 98, oq/a-back-hall-cannot-be-a-hyphen-and-stay-inside-its-own-width-band, oq/a-baked-pack-value-is-a-second-delivery-path, oq/a-bare-gable-row-names-no-orientation, oq/a-brief-can-name-a-massing-no-parti-is-built-on, oq/a-child-band-replaces-an-ancestor-derivation, oq/a-clearance-is-sometimes-a-companions-place-and-sometimes-a-prohibition, oq/a-composed-linen-press-is-shorter-than-its-own-door, oq/a-course-depth-is-labelled-a-height-above-the-floor, oq/a-daily-route-is-an-editorial-model, oq/a-declared-measurement-and-a-window-record-state-one-width-twice, oq/a-district-number-on-a-contributing-property-is-not-that-buildings-identity, oq/a-fault-gauge-has-no-extent-the-record-states, oq/a-fault-marked-not-applicable-to-a-style-still-convicts-it, oq/a-finding-citation-cannot-name-a-finding, oq/a-findings-ordinal-is-not-an-identity, oq/a-furniture-footprint-is-sometimes-one-and-sometimes-the-group, oq/a-kit-binding-propagates-to-descendants-nobody-read, oq/a-licence-conditioned-on-the-wrong-axis, oq/a-licence-matches-the-style-id-exactly-and-never-its-descendants, oq/a-lot-too-narrow-for-the-diagrams-own-minimum-bay-count, oq/a-massing-element-is-placed-and-nothing-below-the-placer-knows-it, oq/a-massing-record-carries-no-provenance, oq/a-massing-states-its-structure-and-nothing-reads-it, oq/a-material-neutral-assembly-decides-a-material-question, oq/a-measured-parameter-with-no-source-is-not-metered, oq/a-members-note-states-a-figure-its-record-does-not-carry, oq/a-metric-source-figure-is-carried-rounded, oq/a-node-that-refuses-a-category-must-decline-it-twenty-six-times, oq/a-parameter-has-one-source-field-so-a-building-cannot-corroborate-a-reasoned-figure, oq/a-parti-states-rooms-and-doors-and-no-positions, oq/a-placement-finding-is-classed-by-what-the-engine-is-for-five-kinds, oq/a-placement-rule-is-free-at-a-pool-the-server-cannot-afford, oq/a-plan-does-not-name-the-parti-it-was-built-from, oq/a-porch-on-a-flank-is-roofed-ground-the-lot-cap-does-not-count, oq/a-rake-record-left-uncorrected-on-an-undrawn-style, oq/a-roof-form-is-ranked-in-roof-pitch, oq/a-room-count-cap-on-the-heavy-routes, oq/a-room-name-is-drawn-over-its-furniture, oq/a-room-record-names-the-wall-its-fire-stands-on-and-nothing-compares-it, oq/a-room-records-prose-states-a-floor-its-own-band-does-not, oq/a-round-is-accepted-on-the-key-and-not-on-the-rule-each-move-executed, oq/a-shared-flue-cannot-stand-behind-two-centred-breasts, oq/a-shipped-record-files-a-wet-stack-as-structural, oq/a-shutter-row-is-read-at-no-date, oq/a-side-hall-front-is-convicted-by-a-band-written-for-centred-fronts, oq/a-slug-in-a-code-span-is-not-checked, oq/a-source-is-a-free-string-and-nothing-can-tell-a-book-from-a-fiction, oq/a-source-that-agrees-numerically-may-be-the-wrong-quantity, oq/a-stated-position-on-an-item-too-thin-to-draw, oq/a-survey-contradicts-a-kit-figure-and-nothing-decides-it, oq/a-variant-status-conditioned-on-a-region-or-a-construction-is-never-applied, oq/a-withdrawn-claim-still-steers-the-placer, oq/an-at-grade-appendage-is-drawn-and-not-judged, oq/an-extends-delta-is-applied-to-a-base-it-was-not-written-against, oq/an-exterior-door-is-drawn-on-the-footprints-wall-and-not-its-rooms, oq/an-exterior-stacks-breast-and-shoulders-are-stated-nowhere, oq/an-undecided-scout-releases-every-type-fact-at-once, oq/an-undo-across-a-document-change-restores-the-record-and-not-its-origin, oq/applies-when-means-two-things, oq/build-history-is-shown-in-page-fields-the-description-sweep-does-not-read, oq/clear-counts-a-pass-and-a-tautology-as-one-thing, oq/end-stacks-rise-past-a-hip, oq/fifteen-of-sixteen-plans-name-no-parti, oq/four-assemblies-state-projection-parts-as-a-run-a-face-or-a-width, oq/four-attic-bases-project-a-third-of-a-diameter, oq/four-styles-inherit-a-recessed-loggia-as-their-porch, oq/fourteen-of-sixteen-plans-name-no-massing, oq/no-plan-record-states-its-bearing, oq/no-rake-id-states-a-parapeted-or-tumbled-gable, oq/no-tool-answers-which-styles-use-a-pack, oq/one-work-is-cited-under-several-strings-and-every-source-count-is-inflated, oq/six-order-assemblies-state-a-division-and-carry-no-zones, oq/the-adjudication-cases-the-records-do-not-decide, oq/the-atlas-pane-is-a-different-shape-in-ci-than-in-a-local-walk, oq/the-bay-parity-and-the-band-ranking-compose-worse-than-either, oq/the-canon-axis-counts-two-grains-as-one, oq/the-ceiling-and-opening-sliders-show-on-packs-that-read-neither, oq/the-census-sweeps-every-style-over-one-dated-side-gabled-house, oq/the-centre-holds-and-refuses-a-window-the-floor-would-seat, oq/the-chip-driven-revision-is-judged-on-a-placement-the-sheet-does-not-draw, oq/the-composed-double-pile-cannot-hold-its-facts-at-any-depth-tried, oq/the-composer-ranks-on-an-assumed-bearing, oq/the-composer-returns-a-set-that-satisfies-neither-must-have-room, oq/the-composers-footprint-is-not-the-placed-one, oq/the-depth-a-roof-needs-is-known-and-cannot-be-enforced, oq/the-divergence-mark-is-in-neither-face-the-sheet-names, oq/the-elevation-draws-the-front-door-where-the-composition-wants-it, oq/the-elevation-draws-the-main-blocks-face-and-not-the-buildings, oq/the-elevation-reads-five-packs-whatever-the-style-binds, oq/the-elevation-stands-its-roof-on-a-cornice-band-no-other-surface-draws, oq/the-even-bay-fault-judges-the-drawn-parity-of-an-incomplete-front, oq/the-facade-layer-counts-a-dependencys-windows-as-bays-of-the-front, oq/the-front-door-is-chosen-by-a-width-the-record-need-not-state, oq/the-massing-states-its-hearth-in-prose-and-a-substring-test-reads-it, oq/the-massings-first-roof-default-is-read-raw, oq/the-measurement-that-defaulted-the-stacking-rule-has-inverted, oq/the-model-draws-only-a-gable-roof, oq/the-net-clear-opening-is-half-of-every-sash, oq/the-openings-are-not-set-to-the-brick-courses, oq/the-parti-check-places-a-house-the-product-does-not-build, oq/the-partis-bay-module-contradicts-its-own-exemplars, oq/the-passage-is-divided-and-the-corpus-has-no-word-for-it, oq/the-placement-carries-no-wall-bands, oq/the-placer-places-two-levels-and-says-nothing-about-the-third, oq/the-plan-draws-no-sidelights-the-elevation-draws, oq/the-plate-does-not-read-the-disclosure-module-it-imports, oq/the-privacy-ramp-is-unbounded-and-does-not-cover-the-rank-its-own-band-admits, oq/the-prover-draws-a-centre-passage-that-does-not-go-through, oq/the-rake-the-kit-asks-for-is-drawn-only-where-a-pitch-is-migrated, oq/the-raw-kit-read, oq/the-record-table-draws-an-untrusted-room-name, oq/the-refusal-contract-silenced-three-guards-about-other-properties, oq/the-roof-layer-draws-no-complex-or-polygonal-roof, oq/the-roof-record-and-the-plan-record-do-not-share-an-origin, oq/the-search-is-refused-on-type-facts-nothing-tells-it, oq/the-service-charge-convicts-a-room-for-standing-in-the-wing-it-was-put-in, oq/the-servicing-layer-does-not-know-about-massing-elements, oq/the-shipped-range-is-still-laid-on-the-axis, oq/the-shutter-fault-clears-on-the-rhythm-while-the-sheet-refuses-the-leaves, oq/the-side-hall-partis-stacks-cannot-co-hold-in-band, oq/the-span-count-and-the-span-marks-read-membership-two-ways, oq/the-terraces-declared-faces-were-written-for-a-house-its-room-has-left, oq/the-tiling-fact-cannot-hold-on-a-rounded-or-derived-massing-element, oq/the-title-block-states-the-main-block-as-the-house, oq/the-transfer-count-lives-only-inside-an-english-sentence, oq/the-type-facts-doubled-the-downgrades-on-a-plan-with-no-container, oq/the-wall-at-the-corner-is-ruled-by-nothing, oq/the-water-table-stands-above-the-floor-its-doors-open-from, oq/the-window-surround-slots-were-never-split, oq/thirty-five-measurements-the-elevation-states-as-literals, oq/two-hundred-and-seventy-six-measurements-nobody-refuses-and-nobody-supplies, oq/two-id-namespaces, oq/two-inks-set-as-small-text-read-below-aa, oq/which-end-of-a-moulding-its-projection-names, oq/which-packs-module-is-a-building-input, oq/which-rooms-take-the-hearth).  The tally counts the two HALF CLOSED entries (18, 68) as open, because a half-closed
  question is an open one. **AND THE ENTRY COUNT HAS BEEN THE FILE COUNT, WHICH IS THE
  UNGUARDED-PROSE CLASS ARRIVING IN THIS PARAGRAPH** -- `docs/open-questions/README.md`
  is a file in that directory and not a question, so on the commit before WP-12.9 this
  sentence said 184 against a reader returning 183. It is the ENTRY count now and is
  right for the first time, by arriving at the number it had already been claiming.
  Nothing derives it: the test below checks the LIST, and `check_counts.py` polices
  figures derived from the CORPUS, which neither of these is.
  **AND WRITING THAT NOTE INSIDE THE PARENTHESES BROKE THE TEST ON ITS FIRST RUN**, which
  is the trap the next sentence but one already records: the regex wants a bare
  comma-separated list immediately after `are open**`, so prose there matches nothing and
  the assertion fires on an empty set. Recorded because it was met by the reader of the
  warning, in the paragraph carrying it. That list is DERIVED from the register by
  `tests/test_wp46_packs.py::test_claude_md_open_question_list_is_derived_from_the_file_not_asserted_against_a_literal`,
  which reads `build/check_ids.py`'s own reader rather than re-parsing anything -- the
  status vocabulary is spelled in ONE place. It requires the ids to be a bare
  comma-separated list on ONE line; prose inside the parentheses makes its regex match
  nothing and the assertion fires on an empty set.
  **THE NUMBERS ARE FROZEN AT 99 AND EVERY NEW QUESTION IS NAMED** — ruled 28 Aug 2026, closing
  OQ 99. A sequential id has to be issued from somewhere, and the only
  shared state two parallel sessions have is the repo they both branched from, so both read the
  highest number in THEIR copy and whoever merges second renumbers: FIVE times in four days.
  A slug is derived from the subject rather than issued, so two sessions picking one have raised
  the same question and the conflict is the one you want. `check_citations.py` refuses a numbered
  entry above 99 and `check_ids.py` refuses a numbered FILE above 99, so the old mechanism is
  unavailable rather than discouraged. The legacy numbers
  are NOT migrated and the reason is worth carrying: nothing parses an OQ id -- all 1,640
  citations are prose -- but commit messages carry the old numbers and cannot be rewritten, so a
  uniform scheme was never available and the only choice was which inconsistency to keep.
  **The two mechanisms are complementary and both are needed.** The directory makes a duplicate
  id an add/add conflict git REFUSES instead of a text conflict it merges by juxtaposition; the
  slug makes the id underivable from the working tree in the first place. The fifth collision --
  two different WP-8.1s and two different OQ 99s, 28 Aug -- landed between them.
  The tally counts every HALF CLOSED entry as open, because a half-closed question
  is an open one. That list is DERIVED from the register by
  `tests/test_wp46_packs.py::test_claude_md_open_question_list_is_derived_from_the_file_not_asserted_against_a_literal`,
  which reads `build/check_ids.py`'s own reader rather than re-parsing anything — the status
  vocabulary is spelled in ONE place now, because it used to be spelled in two,
  which also requires the ids to be a bare comma-separated list on ONE line — putting prose
  inside the parentheses makes its regex match nothing and the assertion fires on an empty set,
  which is how this line was broken and caught while writing it.
  **A THIRD PARALLEL-SESSION COLLISION LANDED 28 AUG, and it renumbered twelve.** Two sessions
  again issued from 72. **Main's 72-77 keep their numbers** — the atlas's fine coastline tier and
  the five from the infrastructure audit — because main merged first and its own reports cite
  them. **The dormer and geometry block moved by six: 72-83 are now 78-89**, and the conversion
  table is in the register. `f768c02` and `426ed35` are the two commit messages that carry the
  old numbers and cannot be changed; every reference inside the tree has been converted. Three
  collisions in three days is the procedure, not bad luck — the next session that reads the file
  and adds one will collide a fourth time. **The work-package numbers collided too and were NOT
  renumbered: there are two different WP-5.7s** (main's atlas, this branch's geometry layer), kept
  apart only by their report filenames. That is **OQ 90**, and until it is ruled, cite the report
  and never the number.
  **AND PHASE 9 THEN RAN TWICE IN PARALLEL, WHICH IS OQ 90 AT FOUR TIMES THE SCALE.** Two
  sessions each opened a Phase 9 on 1 Sep 2026 and each numbered from 9.1: one is ARRANGEMENT
  (the arbiter, the precedents, the unit of composition), the other THE CRITIQUE AND THE
  CORRECTIVE REVISIONS (the analyst, the move registry, the revision loop). **There are two
  WP-9.1s, two WP-9.2s, two WP-9.3s and two WP-9.4s**, and neither line is renumbered because
  pushed commit subjects on both branches name them. All eleven Phase 9 reports carry distinct
  slugs and coexist, which is the only reason nothing had to be renamed --
  `PLAN-OF-ACTION.md`'s Phase 9 header carries the number-to-filename table. **Cite the report
  by FILENAME.** The two lines also met in the CODE at the PR #19 / PR #20 merge, and neither
  side was dropped: `plan_check`'s findings carry the critique line's structured evidence
  (`kind=`, `need_ft=`, `axis=`) AND the arrangement line's shape and furniture checks;
  `compose.repair` is the critique line's revision loop; and the arrangement line's style-layer
  passage-floor branch was **PORTED into the move registry** as
  `passage-to-the-styles-own-floor` rather than dropped with the forty-line hill-climb that
  held it. That port is the one thing a "take main's side" resolution would have silently
  lost -- main's registry has `passage-to-its-band`, which widens to the CATALOGUE's 6 ft, and
  a Georgian kit asks for 10; the fault between them is fatal, so the loss would have shown up
  as a Tidewater Georgian brief handed to a side-hall townhouse.
  **88 and 89 came from WP-5.14's own adversarial audit: the sill scope it fixed on one node
  reaches 27 masonry nodes and two more pack rules have the same shape (88), and three
  measurements are still withheld to work around gaps `applies_when` now covers while
  `total_shutter_leaves` is supplied as an unconditional constant of 2.0 whether or not the style
  carries shutters (89).** **84 and 85 closed 27 Aug (WP-5.14) and raised 86 and 87 between them:
  86 is 62 addresses where a node's own MEASURED parameter contradicts a pack rule, which OQ 48's
  pack-versus-pack measurement could not see because the two are written under different names;
  87 is that a slot bound `open` — the style declining to constrain it — inherits its ancestor's
  constraints in full, because `resolve_slots` stops its walk only on `specified` or `forbidden`.**
  **78, 79 and 80 were WP-5.11's, about the geometry layer: the entablature's datum, two sourced
  rules disagreeing about the cornice's projection, and the front elevation that could not draw
  its own chimneys. 78 and 80 are closed — 80 by WP-5.13, which found the renderer still asserting
  in a twelve-line comment the flat-eave-line behaviour the roof layer had stopped having earlier
  in the same package, and two invented constants underneath it putting a brick bar in the sky.**
  **84 and 85 are WP-5.13's, from the dormer layer: `cornice-that-is-a-fascia`'s two rival
  secondaries, where whichever is right the other convicts the house — inert today only because
  it tests on a measurement name nothing supplies — and a gable-end-exterior stack standing on
  the centre line of a gable end whose elevation puts a window there, with no layer asking
  **A FOURTH COLLISION LANDED AT THIS MERGE, AND IT HIT THE SAME BLOCK TWICE.** The third one
  (above) moved the plan-semantics and Phase 7 questions from 72-79 to **78-85**. While that was
  being written, the dormer/geometry session was independently moving ITS twelve into **78-89**
  for the same reason, and merged first as PR #14. So 78-85 collided a second time, in the same
  file, over the same rule, four days running. **Main keeps 78-90; this branch's eight moved
  again, to 91-98**, and the register carries a fourth conversion table showing both hops.
  **A bare "OQ 78" in this branch's history is now ambiguous BY DATE** — it means one thing before
  the third collision and another after it — which is the sharpest argument yet that an id must
  not be issued from the working tree.
  **91-98 are this branch's.** OQ 91 (raised 72): two layers decide — the window grammar says a
  window's ROLE, the kit its SASH KIND, 119 of 159 styles answering *through the lineage* where
  only 39 answer in the flat kit file; the vocabulary half is merged and ratcheted and the AXIS
  half remains. OQ 92 (raised 73): furniture sizing REFUSED ("the tail wagging the dog"),
  arrangement to the rooms' own words — five wall runs, not the one the register claimed.
  **OQ 95 and OQ 97 are CLOSED by WP-7.4**: both engines charge declared stacking and over-capacity
  spans, 27/49 broken stacks -> 15/49. **OQ 98 is new from the WP-7.5 audit** — `span_check`
  still credits a bearing wall across the whole plate however short it is, and `plan_check` has
  no span finding at all.
  whether they collide.** **69, 70 and 71 were raised AND
  ruled on 26 Aug**, all three from WP-5.6 — and all three were raised on that branch as 64, 65
  and 66, colliding with main's block for the second parallel-session collision in two days;
  main keeps its numbers and these were reissued, with the conversion table at the foot of the
  register. 69 is a session-scoped test fixture that gated every test file sorting after it
  (closed — the token is per-test now, and `test_zz_auth_leak_guard.py` sorts last to keep it
  so); 70 the map's gazetteer (closed — and the check was the smaller half: 59 styles had a
  `geography.hearth` naming somewhere finer than their regions, which nothing was reading, so
  locality placements went 15 → 87 without authoring a single new fact); 71 `test_solver.py`'s
  downgrade pin, which measured 9 against a bound of 8 intermittently (closed — it asserts the
  proof rather than the count, and reports COULD NOT EVALUATE when the machine could not run
  CP-SAT at all). **All three were corrected the same day by an adversarial audit that found the
  first fix of each incomplete — read `docs/reports/wp-5.6-navigation-overhaul.md` §8 before
  trusting any of them.** **Ids 32-41 mean something
  different since the 25 Aug merge** — two sessions ran in parallel and both issued that block, so
  main's ten (deployment, the workbench, the export layer) keep those numbers and this branch's ten
  were reissued as **54-63**, with a conversion table at the foot of the register. A commit message
  or report written before the merge still carries the old number. OQ 48, OQ 50, OQ 51 and OQ 16 closed on
  25 Aug; **52 and 53 were raised the same day by an adversarial audit of this session's own work
  and need a ruling** -- 52 is the elevation generator inventing measurements the fault corpus then
  convicts houses on, 53 is `check_addresses.py` comparing `quantity` without `units`, which has two
  live wrong dimensions. The list is DERIVED from the file by a test rather than asserted against a
  literal, and an unrecognised status word now fails that test rather than counting as settled. **OQ 55 reopened at the merge and CLOSED AGAIN 26 Aug 2026**: it had closed with the
  open-void guarantee stated in BOTH engines, and the engine that stated it as a hard constraint
  was the one that did not survive. `geometry_cp.py` now states it again — 0.0 sf over an open
  court where the heuristic still places 296 sf and pays its 40 points. Two things worth carrying
  forward from that fix: a scoring tolerance is **not** a placement licence (mirroring the
  heuristic's 1 ft charge threshold let a room sit 1 ft into the court), and **`_absorb` runs
  after the solve with no cross-level view**, so it grew that room straight through the hole —
  a guarantee proven and then undone by a post-pass. It takes a `keepout` now.
  - **Environment-blocked, not unstarted: OQ 7, OQ 8, OQ 9, OQ 10, OQ 11**, and the source half of **OQ 18**.
    Every one needs a legible facsimile. `loc.gov`, `archive.org` and `hathitrust` all fail to
    connect from here. **None may be closed from a secondary source or a modern redrawing** —
    that is how a guess gets laundered as `measured`.
  - **OQ 18 (half closed)** — the note half is done: **0** editorial parameters are silent now,
    all 162 say plainly that no source is recorded and quote the basis their slot states. The
    SOURCE half is blocked with 7-11. **The breakdown was reclassified on 25 Aug after an audit and
    the earlier one was wrong**: it read "has a `value` key" as "is a figure" and called 82 records
    bare figures when 72 of them are categorical prose ("bay-or-building", "plain, or pulvinated in
    the Gibbsian manner") that no citation would ever sharpen into a number. True shape of the 162:
    **23 a bare single figure** (the weakest form, and where library access should start -- not 82),
    **82 a categorical call** needing a source that the tradition makes this choice, **55 a band**,
    **2 a set**. The quoted basis was also cut at a hard 150 characters, mid-word 148 times; it now
    cuts at a sentence or clause and marks every elision.
  - **OQ 50** — ornament is rationed and not distributed, in 26 nodes across nine traditions, with
    `italian-renaissance` as the one control case. Ruled 25 Aug to stop at the principle
    (`docs/model.md`); a fault would need the elevation layer to model ornament ZONES, which it
    does not.
  - **OQ 51 — RE-RULED 3 SEP 2026: FLIP TO OPT-IN NOW, and this reverses the 25 Aug ruling's
    second half.** The lineage cascade delivers packs nobody bound. Lucas's ruling of 25 Aug was
    *adjudicate first, flip second* — work the unjudged gaps, then add `inherits_packs` when
    `unendorsed` approaches zero, "at which point it is a safety net rather than a cliff that
    strands 287 gaps in one commit". **That is no longer the ruling.** Build `inherits_packs` and
    make pack inheritance opt-in NOW, accepting the stranding.
    **The one new fact that moved it is the measured cost of the alternative**: WP-8.7 read the
    backlog end to end three times and the refill is geometric — **244 → 73 → 50 → 36**, each pass
    surfacing about three quarters of the last, because declining a pack re-attributes the role to
    the next ancestor. Three passes bought `judged` 48 → 249 and left 223 unendorsed; the remainder
    is of the order of a hundred more adjudications over a dozen passes. Adjudicate-first is
    finishable, at a price that now outweighs the stranding it was preferred to.
    **Three things the ruling does NOT say**, because each is a way to over-read it: the 249
    judgments are not wasted (they are why the flip lands on a corpus a quarter of which a person
    has read); the 181 tabled cases in `oq/the-adjudication-cases-the-records-do-not-decide` stay
    open; and the flip does NOT close the second delivery path — a baked snapshot in an ancestor's
    kit file is not a cascade delivery, so `inherits_packs` cannot stop one.
    **THE FLIP MUST STRAND LOUDLY.** A node that stops receiving a pack it was silently receiving
    loses dimensions on real slots, and the failure mode is a slot reading as undimensioned rather
    than as refused — OQ 51's own silent corruption arriving from the other direction.
    **MEASURED 3 SEP 2026, AND THE NUMBER RE-RULED THE RULING.** `--stranding` sweeps all 132
    buildable nodes: gating delivery on a vouch stops **2,963 of 3,158 arrivals** and takes
    **7,830 dimensioned slots to 4,931 — 2,899 losing ALL dimensioning, 37%, over 124 of 132
    nodes**, `egyptian-revival` 65 → 1 and `tidewater-georgian` (a shipped reference plan) −17.
    The ruling had been taken on ~223, which counts ROLE GAPS and not deliveries: a factor of
    thirteen. Put back with the numbers, Lucas ruled **stage it pack by pack** and **a separate
    field, not `applies_to`** — that field already arms five live gates and 57 of the 223 gaps sit
    on them, so gating delivery there would make one endorsement mean three things.
    **THE FIRST PACK IS FLIPPED (WP-8.10, 3 Sep): `trim-classical` declares `delivery: opt-in`,
    six nodes name it in `inherits_packs`, and 10 slots over 10 nodes lost their dimensioning.**
    A pack declares `delivery: opt-in` (`schema/proportion-pack.schema.json`, indexed into
    `dist/taxonomy.json` as `_packs` so the resolver does no I/O); a node names it in
    `inherits_packs` (beside `declined_packs`, whose lie-check `check_opt_ins` mirrors exactly);
    one conditional in `resolve_packs`.
    **THE METER'S GATE IS NOT THE MECHANISM'S GATE, AND THE PUBLISHED NUMBER IS NOT WHAT A FLIP
    LANDS.** `--stranding` drops what `applies_to` does not vouch for; `resolve_packs` drops what
    `inherits_packs` does not name. On `trim-classical` that is **10 against 15** -- the five
    extra are vouched nodes, one of them `tidewater-georgian`, a shipped reference plan. Writing
    the opt-ins first is what keeps the landed cost at the measured one. On `facade-gable` the
    same gap is 32 → 33. **It is a property of the pack: measure it per pack.**
    **A STRANDED SLOT NAMES THE PACK NOW** -- `choose_pack` returns `how: "opt-in.withheld"` with
    the reason, on 2,889 of 2,889. It is tested AFTER `kit.forbidden` and that order is measured:
    testing it first relabelled `scottish-baronial.trim_family`, which binds the slot `forbidden`,
    and offered its author a remedy that would not have dimensioned the slot. Found only by the
    gap between two counters (11 reported withheld, 10 losing dimensioning), which is why the
    sweep prints both.
    **THE CEILINGS FELL WITHOUT ONE CASE BEING ADJUDICATED** -- 264/3158/223 → 258/3123/217,
    because 35 arrivals stopped. **`judged` did not move, at 249**, and that is the entire way the
    two are told apart; `--strict` prints a `withheld` line beside the three saying so. Read that
    before quoting a falling `unendorsed` as progress.
    **THE BACKLOG COUNT WAS A BAD GUIDE TO WHAT A FLIP COST, and this paragraph is the record of
    why the order was chosen rather than advice for a decision anyone can still make** — the
    programme is finished and every pack it named is flipped. The figures below were measured
    against corpora that no longer exist and are kept in the past tense: `storey-graduation` HAD
    23 unendorsed gaps and stranded **9** slots while **45** survived it via inherited slot-level
    `packs` rulings; `facade-gable` HAD 16 and stranded **32** with none surviving. `--stranding
    <pack>` reports 0 for both now, because a flipped pack has nothing left to drop.
    **The corpus-wide figure for slots that survive a flip whatever it does is 47** — it was 179
    before any pack flipped, 111 after the first, and it fell through 96 to 47 as the rest landed,
    because each flip takes its own survivors out of the counterfactual. **This file said 111 for
    three flips after it stopped being true**, while `tests/test_stranding.py` carried 96 and then
    47: a number corrected in the test and not in its prose neighbour, which is WP-9.5's
    second-commonest shape appearing inside the entry that documents it. The mechanism is
    unchanged and is the durable half — `choose_pack` reads the slot record's own `packs` block
    before the rows, and no mechanism about DELIVERY can reach a slot record naming a pack
    directly.
    **AND A CORPUS-LEVEL WRITER COUNT IS NOT A FACT ABOUT A NODE, WHICH IS HOW THIS FLIP WAS
    SOLD.** `facade-gable` was set aside as the corpus's SOLE writer of `cornice_return` (29 of
    its 32 stranded slots) and `trim-classical` preferred because `trim_family` has three writers.
    Measured per node, **zero of the ten stranded nodes have either other writer in their
    cascade** — all ten lose the only account they can reach, exactly the condition `facade-gable`
    was refused for. Size is the only real discriminator (10 / 32 / 70). It is the SAME wrong-grain
    error as `unendorsed`-for-deliveries one package earlier, and the meter had already answered
    it: `stranded` IS the per-node measure and `rehoused` is its complement.
    `oq/a-pack-can-be-the-only-writer-a-node-has` — **RULED AND CLOSED the same day: no new rule,
    stage by size.** Sole-writer status is not a precondition on flipping, because a stranded slot
    now names the pack withheld and why, so the author gets a located question instead of a silent
    wrong dimension. Order is ascending stranded count: `trim-classical` 10, **`facade-gable` 32
    (WP-8.11, flipped)**, `sash-light` 70, the five live-gate packs last. The two options refused —
    a standing sole-writer precondition, and adjudicating each pack's nodes before its flip — are
    recorded in the entry with the costs that refused them.
    **AND A FLIP REFILLS THE BACKLOG EXACTLY AS A DECLINE DOES, which is not what it was ruled
    for.** Withholding `trim-classical` from ten nodes promoted `trim-sawn` and `trim-craftsman`
    into the interior role on four of them -- four live unendorsed gaps nobody has read, created
    by the flip. The refill is a property of the CASCADE, not of adjudication: anything that stops
    a delivery hands the role to the next ancestor. Caught by `test_wp87_adjudication.py`, which
    was written for declines and needed no change to catch a flip.
    **Ten tabled cases were WITHDRAWN and not one was decided** -- the `trim-classical` section of
    `oq/the-adjudication-cases-the-records-do-not-decide` was exactly the ten stranded nodes. Kept
    verbatim under a heading saying so, because a flip is reversible and deleting them would
    destroy ten readings.
    **THE SECOND FLIP IS IN (WP-8.11): `facade-gable`, two opt-ins, 32 slots over 29 nodes.**
    The two-gate gap was 32 against 33 — `applies_to` names 14 nodes but **12 BIND the pack
    themselves**, so only `gothic-revival-american` and `queen-anne-british` are gated at all and
    only the second loses a slot. **29 of the 32 are `cornice_return`, whose only writer corpus-wide
    is this pack** — that is the ruling being exercised, not a surprise. Ratchets 258/3123/217 →
    **256/3056/215**, `FORBIDDEN_RATCHET` 761 → **723**, `STRANDING` before 7820 → **7788**,
    stranded 2889 → **2857**; `rehoused` 1980 and `dimensioned_after` 4931 both UNMOVED, the latter
    for the third package running — the end state was always this corpus.
    **`judged` is STILL 249 after two flips and 102 withheld arrivals.**
    **AND THE REFILL IS NOT FALLING: four new gaps from a ten-slot flip, THIRTEEN from a
    thirty-two-slot one** — and three of the thirteen promote `facade-classical`, one of the five
    packs whose `applies_to` arms a LIVE GATE, so a flip can hand a reader a row where ruling
    authorises a behaviour change rather than restoring a dimension. Marked ⚡ in the register.
    **A DRIVEN TEST FIXTURE MUST NAME A PACK NOBODY HAS FLIPPED**: `test_opt_in_packs.py` and
    `test_loud_stranding.py` both drove the gate through `facade-gable` precisely because the
    corpus left it on `cascade`, and flipping it would have turned every assertion into a statement
    about the shipped corpus — green, and vacuous. Both moved to `trim-craftsman` on
    `mediterranean-revival`. That instruction read *check this before flipping `sash-light`* until `sash-light` was flipped; the durable form of it is in the fixture rule below.
    And the meter had a scoping defect WP-8.10 shipped: `--stranding <pack>` printed "32 slot(s)
    over 36 node(s)" because the slot counter was scoped to the pack and the node counter was not.
    More nodes than slots is impossible for one pack, which is how it showed.
    **THE THIRD FLIP IS IN (WP-8.12): `sash-light`, seven opt-ins, 70 slots over 34 nodes.**
    Two-gate gap **70 against 84**, the largest yet — 40 vouched names but 33 of them BIND the
    pack, so the vouched-and-gated population is what matters and it is no fixed fraction of
    anything. Ratchets 256/3056/215 → **255/3022/214**, `FORBIDDEN_RATCHET` 723 → **721** (two
    pairs, against 15 and 38 — the forbidden meter and the stranding meter are NOT proxies),
    `STRANDING` before 7788 → **7718**, stranded 2857 → **2787**, `baked_vs_refused` 71 → **67**
    (which is NOT the second delivery path closing: those four went because the live rule they
    were measured against no longer reaches those nodes). `rehoused` **1980** for the third
    package running and `dimensioned_after` **4931 for the FOURTH** — the end state has never
    moved. **`judged` is 249 after three flips and 136 withheld arrivals.**
    **THE REFILL IS NOT PROPORTIONAL AND MY OWN TWO POINTS SAID IT WAS**: 4 gaps from a 10-slot
    flip, 13 from a 32-slot one, **10 from a 70-slot one**. WP-8.11 called it "roughly
    proportional" on two points; the third falsified it one package later. What refills is how
    many ROLES the pack was filling and what sits behind it in each chain, not how many slots it
    dimensioned.
    **AND THE REFILL IS CONCENTRATING ON THE GATED PACKS — ten of ten here, every one
    `opening-proportion`, against three of thirteen last time.** It follows from the order: the
    five gated packs flip LAST, so they are what is still delivering when everything else has been
    withheld and they inherit each vacated role. **The order chosen to make the early flips safe
    back-loads exactly the rows whose adjudication authorises a behaviour change.** It was put to
    Lucas as a ruling rather than continued, and he ruled the five go together (WP-8.13, below),
    which ended the concentration: 0 of 36 refill gaps land on a gated pack.
    **A DRIVEN FIXTURE SHOULD NAME A PACK SCHEDULED LAST, NOT ONE SCHEDULED NEXT** — WP-8.11 moved
    `test_stranding.py`'s case to `sash-light`, the very next pack, guaranteeing another move one
    package later. It is `opening-proportion` now (gated, therefore last, therefore stable).
    **And a magic-number floor became a cross-check**: the ruling table's vacuity guard asserted
    ">= 150 rows" and three flips have withdrawn 34, so it is now the pack headings' own counts
    held against the parsed rows — two independent regexes that must agree, mutation-checked both
    ways.
    **THE PROGRAMME IS FINISHED (WP-8.13, 4 Sep): all five live-gate packs flipped TOGETHER --
    `opening-proportion`, `facade-classical`, `storey-graduation`, `timber-bay`, `gibbs-ionic` --
    26 opt-ins, 202 slots over 62 nodes.** Lucas re-ruled the staging when the refill's
    concentration on the gated packs was put to him: staging them singly would have spread over
    five packages the one decision that mattered. All eight packs the programme named are flipped
    and the other 49 are on `cascade` because nothing plans to move them.
    **THE COMBINED FLIP STRANDS MORE THAN THE SUM OF ITS PARTS, and the DIRECTION is the
    surprise**: per-pack 146+25+9+1+0 = **181**, combined **202**. The naive expectation is LOWER
    (a node losing one slot to two packs is counted by each), and it is higher because the five
    REHOUSE EACH OTHER -- a slot stranded by `opening-proportion` alone is picked up by
    `facade-classical`, so neither single-pack sweep counts it. Each per-pack figure measures a
    world in which the other four still deliver. **The sum is a bound in neither direction --
    and WP-8.14 measured the OTHER direction to establish that**, because 181 < 202 alone only
    shows the from-below sum under-stating. Restoring each of the five one at a time FROM the
    all-withheld corpus gives 167+46+9+1+0 = **223**, over-stating by 21 in the other
    direction: 181 < 202 < 223. A per-pack figure is a property of the corpus it was measured
    against, not of the pack. Third
    instance of the wrong-grain shape (`unendorsed` for deliveries, a corpus writer count for a
    node fact) and the FIRST caught before publication.
    **THE FLIP DISSOLVED WP-8.12'S OWN FINDING.** Refill 4 / 13 / 10 / **36** across the four
    flips -- still not proportional, now the largest -- but **0 of 36 land on a live-gate pack**
    against 10 of 10 last time, because all five are flipped and deliver nothing. The
    concentration was a property of the staging order and finishing the programme ended it.
    **`judged` MOVED, 249 -> 250, AND `measure()`'s OWN COMMENT SAID IT COULD NOT.** The route is
    `endorsed`, not `declined` -- the half the comment did not consider. Withholding a pack VACATES
    its role, the role re-attributes to the next ancestor, and where that pack both ARRIVES (the
    node opted in) and VOUCHES (`applies_to` names it) the gap lands in `endorsed`. One instance,
    pinned BY NAME because a count cannot tell it from an adjudication:
    `american-farmhouse-vernacular`/`opening`, vacated by `opening-proportion` and landing on
    `sash-light`. The floor is not violated and the classification is not wrong; **what died is the
    reading three packages rested on, that `judged` tells a flip from an adjudication.** Read
    `--strict`'s `withheld` line for that instead.
    **AN OPT-IN NEEDS TWO CONDITIONS AND WP-8.13 FIRST WROTE ONE.** The list came from each pack's
    `applies_to` minus binders and decliners -- 40 entries -- and `check_opt_ins` refused **14**,
    because `applies_to` says the pack is FOR a style and says nothing about whether the cascade
    DELIVERS it there. All 14 were no-ops, PROVED: removing them left every stranding figure
    byte-identical. 26 written; 41 entries over 24 nodes corpus-wide.
    **And the fixture rule expires**: "name a pack scheduled LAST" had nowhere to point once the
    schedule emptied, so it is "not scheduled at all" now -- `timber-panel` (131 slots) against
    `brick-course` (1 stranded, 66 surviving).
    Reports: `docs/reports/wp-8.10-the-flip-that-was-sold-on-the-wrong-count.md`,
    `docs/reports/wp-8.11-the-second-flip-and-the-fixture-that-would-have-gone-quiet.md`,
    `docs/reports/wp-8.12-the-refill-that-was-not-proportional.md` and
    `docs/reports/wp-8.13-the-programme-that-dissolved-its-own-finding.md`.
    **The meter, corrected 28 Aug 2026 (WP-8.2) and read the correction before any older figure.**
    `build/check_inheritance.py` pins three ceilings that may only go down -- **222 role_gaps**,
    **2,762 inherited_packs**, **180 unendorsed** -- and one FLOOR that may only go up,
    **judged 250** (endorsed + declined). **THE BACKLOG HAS BEEN READ END TO END THREE TIMES AND IT REFILLED EVERY TIME
    (WP-8.7, 2-3 Sep 2026)**: 367 adjudications one node at a time, **211 judged into the corpus**
    (208 declines, 3 endorsements) and **181 put to a ruling** in
    `oq/the-adjudication-cases-the-records-do-not-decide`, which carries a SECOND heading for the
    36 gaps nobody has read -- calling those cases the records cannot settle would be false.
    Declining a pack re-attributes the role to the next ancestor, so **244 read produced 73, those
    73 produced 50, and those 50 produced 36**. **THREE POINTS MAKE IT A CURVE AND THE CURVE IS
    GEOMETRIC**: each pass surfaces about three quarters of what the last one did, so the tail is
    long rather than short -- of the order of a hundred more adjudications over a dozen passes,
    each costing a reader and a check. It terminates; it does not terminate cheaply, and anyone
    costing this work from "36 left" will be wrong by a factor of three.
    **30 of the proposed data changes were overturned by an independent adversarial check**, about
    one in six, and THE RATE HAS NOT MOVED ACROSS THREE PASSES (23 of 317, then 7 of 50) -- which
    is the argument for keeping the check rather than trusting a reader who has read forty of
    these. Two of the third pass's seven were verdicts that were RIGHT resting on records that
    were FALSE (a `soft` constraint called hard; a node said to bind a pack that governs zero of
    its 64 slots), which no rate over verdicts alone would have caught.
    `appalachian-log-house` needs 26 declines over 9 rounds to reach fixpoint on its own.
    Read `oq/a-node-that-refuses-a-category-must-decline-it-twenty-six-times` before costing this
    work from the headline. **`--pair NODE PACK`** is the screen an adjudication needs: the pack's
    own stated subject beside the node's own words, then `--impact`. The published 294/3,367/233 and 293/3,366/222 were both
    wrong in the flattering direction: `measure()`'s ROLE loop lacked the `pack not in own_ids`
    guard its PACK loop had, so 39 role gaps were attributed to a delivery `resolve_packs` can
    never make -- the node binds that pack itself at chain[0] -- and the endorsement test then
    asked the wrong pack's `applies_to`, which named the node precisely because the node binds
    it. **222 unendorsed was really 249; 71 endorsed was really 38.** The floor exists because
    ten correct declines moved `unendorsed` by ZERO: each role re-attributed to the next
    unjudged ancestor. `unendorsed` is a work list, not a score. The split matters — a gap whose
    pack `applies_to` already names the node is the cascade delivering what an author INTENDED, and
    counting those 71 as faults would make the work list wrong. `--unendorsed` prints the list by
    pack, because adjudicating one pack settles every node under it: `opening-proportion` 24,
    `storey-graduation` 23, `facade-gable` 16, `trim-classical` 14, `timber-bay` 12,
    `sash-light` 11. (Re-measured 28 Aug 2026; the earlier list was the pre-WP-8.2 meter's.)
    **The accepted risk, stated because it is real:** wrong dimensions keep arriving while the
    backlog is worked. `--slots ranch-style` showed 69 of 78 dimensioned slots governed by packs
    it never bound when OQ 51 was raised; after three flips it reads **59 of 66**, and the fall is
    the flips REMOVING deliveries rather than the node being any better bound. *(Corrected
    30 Sep 2026: the fourth flip, WP-8.13, took it to 58 of 65 and this sentence did not say
    so. WP-16.2's adjudication then took it to **60 of 67**. Its frieze and water table,
    inherited `forbidden` for another style's reason, are bound permitted upstream now, and
    `palladio-tuscan` and `timber-panel`, packs it never bound, deliver there. The rise is
    OQ 51's delivery through a freed slot, not a flip undone.)* The illustration is
    kept in the past tense because it is what raised the question. That is tolerable only because it is counted.

## Conventions

Commits are written in the project's own voice: what changed, what was found, and what was
deliberately not done. Findings belong in the message, not just the diff. Branch is `main`,
remote is `origin` (github.com/codex-lux/Traditional-Design-Language, private).
