/* Surface ⑦ — the Plan Workbench, live. The drawing with the critique on it.
   The plan record is a document the browser owns; every edit gesture mutates the
   record (never the geometry), a debounced evaluate round-trip re-runs the validator
   and the placement solver together, and findings appear and clear against a diff of
   derived keys. Unjudged is not passed: the could-not-evaluate panel draws from three
   kept-distinct sources and is styled as neither verdict. */
import React from 'react';
import { critiqueOf, ownFindings, OF_WORDS } from '../critiqueOf.js';
import { api, jobEvents } from '../api/client.js';
import { useStyles } from '../api/useStyles.js';
import { planDoc, mutations } from '../state/planDoc.js';
import { session, recordPlanFrom, clearPlanFrom } from '../state/session.js';
import { stampEval, answerIsForHere } from '../journey/journey.js';
import { FindingRow } from '../components/FindingRow.jsx';
import { SeverityTally } from '../components/SeverityTally.jsx';
import { JudgmentMark } from '../components/JudgmentMark.jsx';
import { Eyebrow } from '../components/Eyebrow.jsx';
import { Sheet } from '../sheet/Sheet.jsx';
import { engineClaim, statusHead } from '../sheet/engineClaim.js';
import { evaluateRefusal, placementRefusal, sketchOf, mayDraw, refusalHeadline, errorText }
  from '../sheet/refusal.js';
import { ConflictSet } from '../components/ConflictSet.jsx';
import { nav } from '../state/nav.js';
import { FilterStrip, Chip, ChipGroup, ActionChip, FilterGroup } from '../Chrome.jsx';
import { StylePicker } from '../components/StylePicker.jsx';
import { PlateViewer } from '../components/PlateViewer.jsx';
import { PullPane } from '../components/PullPane.jsx';
import { RevisionPanel } from '../components/RevisionPanel.jsx';
import { classesById, engineLabel, classTag, CLASSES } from '../revision.js';
import { styleFindingMark } from '../judgment.js';
import { Term } from '../components/Term.jsx';
import { useGlossary } from '../api/useGlossary.js';
import { describeTerm } from '../glossary/termView.js';
import { unjudgedReason } from '../faults/unjudged.js';
import { pinsOf } from '../sheet/pins.js';
import { levelRooms } from '../sheet/derive.js';

/* Findings carry a server-minted id now (OQ 32) — built from the layer, the room and the rule
   or fault id, which are what a finding is ABOUT. The hash below is the old client-side key and
   survives only as a fallback for a response from a server older than that change. It hashed the
   STATEMENT, so improving the wording of a finding silently broke every open row, every citation
   and every diff: the UI reported one finding cleared and another opened when nothing had changed
   but an adjective. Prefer f.id; never reintroduce the hash as the primary. */
// WHY A COULD-NOT-EVALUATE FAULT COULD NOT BE EVALUATED lives in `faults/unjudged.js` (lifted at
// WP-16.1 so its clauses are driven under `node --test`; this surface imports React and cannot be).

// the analyst's five classes, as the strip names them (the row's tag is the long form)
const CLASS_SHORT = { actionable: 'a move answers', placement: "the engine's",
  critic_suspect: "the critic's own", architect: "the architect's", advisory: 'advisory' };

function findingKey(f) {
  if (f.id) return f.id;
  const s = `${f.layer}|${f.statement}|${f.room || ''}`;
  let h = 0;
  for (let i = 0; i < s.length; i++) h = ((h << 5) - h + s.charCodeAt(i)) | 0;
  return 'f' + (h >>> 0).toString(36);
}

function adaptFinding(f) {
  const isFault = f.layer === 'fault';
  // only offer the assertion where the statement names the other room in the form
  // the resolver can actually parse — a button that no-ops is worse than none
  const assertable = (f.layer === 'adjacency' || f.layer === 'privacy')
    && /adjoins .+?, which it should not/i.test(f.statement)
    ? 'not-visible-from' : null;
  return {
    id: findingKey(f),
    severity: f.severity, layer: f.layer, statement: f.statement,
    at: f.room, why: isFault ? undefined : f.rule, fix: f.fix,
    rule_ref: isFault && f.rule ? 'fault:' + f.rule : undefined,
    // WP-9.1: every drawn finding carries the engine that placed the house it was read from
    engine: f.engine,
    assertable, raw: f,
  };
}

/* HOW MANY CORRECTIVE ROUNDS AN EXPLICIT SOLVE RUNS (WP-13.9, ruled 19 Sep 2026: "at least
   one or two steps of recursive self-improvement based on the criticisms identified before
   the plan is surfaced"). Two, and the number is the ruling's rather than a tuning: a round
   is a critique, a batch of moves, a re-place and a second critique, and the acceptance rule
   already refuses one that does not strictly improve -- so more rounds buy less each time
   while every one of them is time a person is waiting. The chips in the solver fold still
   offer 6 and 4 for a reader who wants the longer loop and will wait for a job. */
const INLINE_REVISE_ROUNDS = 2;

export function PlanWorkbench({ onCite, selection, lastEval, setLastEval, go }) {
  const plan = React.useSyncExternalStore(planDoc.subscribe, planDoc.get);
  /* Every act in the solver fold says what it does in its glossary record's definition
     (WP-14.31). The tooltips were written here and carried the work package that built each
     act -- a build history, not something a reader of the bench can use. */
  const glossary = useGlossary();
  const [level, setLevel] = React.useState(0);
  const [ghost, setGhost] = React.useState(true);
  const [ov, setOv] = React.useState({ daylight: false, wet: false, privacy: false });
  const [sev, setSev] = React.useState(null);
  const [layer, setLayer] = React.useState(null);
  const [room, setRoom] = React.useState(selection?.room || null);
  const [openId, setOpenId] = React.useState(null);
  const [strict, setStrict] = React.useState(false);
  const [seeds, setSeeds] = React.useState(250);
  const [busy, setBusy] = React.useState(false);
  // true while an evaluate that asked for the rounds is in flight, so the chip can say which
  // of the two waits a reader is in: a solve is seconds, a solve with rounds can be more
  const [revisingInline, setRevisingInline] = React.useState(false);
  /* One list, one order — the shared hook, not a fourth private copy. Three surfaces kept
     calling api.styles({limit: 200}) sorted by id while useStyles asked for 250 sorted by
     name: two cache entries, two round trips and two orderings of the same 164 styles,
     depending which surface you were standing on. The hook's own header claimed it had
     replaced six surfaces; it had replaced three. Found by an adversarial audit. */
  const { styles: styleRecords } = useStyles();
  const styleOptions = React.useMemo(() => styleRecords.map((s) => s.id), [styleRecords]);
  const [examples, setExamples] = React.useState([]);
  const [prevKeys, setPrevKeys] = React.useState(null);
  const [evalError, setEvalError] = React.useState(null);
  const evalRef = React.useRef(0);
  const lastFindingsRef = React.useRef(null);   // keys of the last APPLIED evaluation
  /* WP-9.3: the analyst and the loop. `assessment` is the last critique, keyed by finding
     id AND by the evaluation it was taken against (appliedSeq): the debounce re-evaluates
     on every record change, and a class that labelled a finding of an EARLIER evaluation
     would be a verdict about a house that is no longer on the sheet. `live` is the
     in-flight revise job's rounds; it is cleared on done, on error, and whenever the plan
     changes underneath it, so the panel is the record's own `revision_report` and undo
     takes it away. */
  const appliedSeqRef = React.useRef(0);
  const [assessment, setAssessment] = React.useState(null);
  const [critiquing, setCritiquing] = React.useState(false);
  const [live, setLive] = React.useState([]);
  const [revising, setRevising] = React.useState(null);      // null | 'submitting' | 'submitted' | 'running'
  const [reviseError, setReviseError] = React.useState(null);
  const reviseUnsub = React.useRef(null);

  React.useEffect(() => {
    api.planSchema().then((r) => setExamples((r.examples || []).map((e) => e.replace(/\.json$/, ''))));
  }, []);
  React.useEffect(() => {
/* The URL owns this, so an ABSENT selection must reset to the default rather than leave the
   last one showing. Guarding the sync with `if (selection?.x)` meant pressing Back to a bare
   #/workbench left the panel displaying the record you had just left — the address bar and the
   screen disagreeing, which is the one thing the router exists to prevent. Found by an
   adversarial audit. */
    setRoom(selection?.room || null);
    setOpenId(selection?.finding || null);
  }, [selection?.room, selection?.finding]);

  // set by a wall drag, read once by the debounce below: it decides which engine the
  // next evaluate asks for, because a gesture cannot wait for a proof
  const draggingRef = React.useRef(false);
  /* WP-13.9 (ruled 19 Sep 2026): the corrective rounds run on an EXPLICIT solve. Set by the
     acts a person waits on deliberately -- loading an example, pasting a record, pressing
     re-solve -- and read and cleared by the same debounce that reads `draggingRef`, because
     the two answer one question between them: what changed the record, and therefore what
     this solve owes the reader. A drag owes it a handle under the pointer and nothing else;
     a re-solve owes it the best house the corpus can reach from this record. Undo, redo, a
     style change and an asserted adjacency deliberately do NOT revise: an undo that revised
     would re-apply the revision it was pressed to remove. */
  const reviseNextRef = React.useRef(false);
  /* The record the loop returned, loaded into the document by `runEvaluate` below. The
     debounce skips exactly this object: it has already been solved, judged and drawn by the
     response we are holding, and re-solving it would throw that placement away and put the
     sheet and the panel one solve apart -- which is the whole defect this package removes. */
  const alreadySolvedRef = React.useRef(null);

  const runEvaluate = React.useCallback((p, opts = {}) => {
    if (!p) return;
    const seq = ++evalRef.current;
    // THE DOCUMENT THE LOOP WAS GIVEN, held by identity (WP-13.9's own audit). See the load
    // below: `seq` and this answer two different questions and only this one is the right one.
    const submitted = p;
    /* WHERE THE PLAN CAME FROM WHEN THE REQUEST WENT, not when the answer lands: a reader can
       open another house with the same id in between, and the answer would then be filed against
       it (`journey.js::stampEval`). */
    const fromAtSubmit = session.get().planFrom;
    setBusy(true);
    setRevisingInline(!!opts.revise);
    api.evaluate(p, { strict, place: true, candidates: opts.candidates ?? seeds,
      engine: opts.engine, revise_rounds: opts.revise ? INLINE_REVISE_ROUNDS : 0 })
      .then((res) => {
        if (seq !== evalRef.current) return;
        /* AN ANSWER LANDS ONLY ON THE HOUSE IT WAS ASKED OF. `seq` advances only when the next
           request starts, which is 400 ms after an edit and not at once on opening another
           house; a request in flight for the old house would then file its verdict (and its
           findings, and its error line) against the new record until the new one's own run. */
        { const nowDoc = planDoc.get();
          if (!answerIsForHere(submitted && submitted.id, fromAtSubmit, nowDoc && nowDoc.id, session.get().planFrom)) return; }
        // updaters stay pure: the previous run's keys live in a ref, and both
        // state sets happen at this level (the seq guard already serializes)
        setPrevKeys(lastFindingsRef.current);
        lastFindingsRef.current = res?.check?.findings
          ? new Set(res.check.findings.map((f) => findingKey(f)))
          : null;
        setEvalError(res?.check?.error || null);
        appliedSeqRef.current = seq;
        /* THE LOOP'S RECORD BECOMES THE DOCUMENT, AS ONE UNDO STEP (WP-13.9). The response
           already holds that record's own placement and its own findings, so the ref is set
           BEFORE the load -- `planDoc.load` emits synchronously and the debounce effect runs
           off the new value -- and the sheet the reader sees is the house the loop judged.
           A record the loop did not change still comes back (`revised_plan` is present
           whenever the rounds ran), and loading it is still right: it carries the
           `revision_report` that IS the panel, and undo takes both away together. */
        /* AND IT MAY ONLY LAND ON THE DOCUMENT IT WAS COMPUTED FROM. `seq` asks "has another
           REQUEST started?"; this asks "has the DOCUMENT changed?", and the audit of this
           package found two live paths where the answers differ, because `evalRef` advances
           only inside `runEvaluate` and `runEvaluate` runs only after the 400 ms debounce:

             - an edit in the last 400 ms of a 36 s revise: the timer has not fired, `seq` is
               still current, and the load would replace the edited record with one computed
               from the record BEFORE the edit -- then the effect below sees
               `alreadySolvedRef.current === plan` and returns early, so the edit is never
               evaluated and never drawn, with no message;
             - a sustained wall drag: every drag step re-runs the debounce effect and its
               cleanup clears the pending timer, so `runEvaluate` is never called and `seq`
               never advances AT ALL. A drag held across the revise would be clobbered
               mid-gesture.

           The job path has had this guard since WP-9.3 and says the same sentence; the inline
           path shipped without it. A revision that cannot be applied is STATED, never
           silently dropped and never silently applied over somebody's work. */
        if (res && res.revised_plan) {
          if (planDoc.get() !== submitted) {
            setReviseError('the record changed while the corrective rounds ran — the revision was not applied');
          } else {
            alreadySolvedRef.current = res.revised_plan;
            planDoc.load(res.revised_plan);
          }
        }
        setLastEval(stampEval(res, submitted && submitted.id, fromAtSubmit));
      })
      .catch((e) => {
        if (seq !== evalRef.current) return;
        // a silent catch would leave the OLD verdict rendered against a NEW
        // record — the one failure mode this product must never have.
        // `errorText` is the app's one reader of a thrown client error (WP-13.4): five
        // surfaces dug `e.body?.detail?.error` out by hand, which is five spellings of one
        // join and how a route that starts answering differently goes unnoticed on four.
        setEvalError(errorText(e) || 'evaluation failed');
      })
      .finally(() => {
        if (seq === evalRef.current) { setBusy(false); setRevisingInline(false); }
      });
  }, [strict, seeds, setLastEval]);

  /* WP-9.3: the analyst, on demand. Not per edit: evaluate is this server's bound (the
     infrastructure audit), and a classification is asked for the way a proof is. `auto`
     rather than the last evaluation's engine: the route accepts heuristic|cp|auto and the
     placement reports cp-sat. This said the solve cache made the critique's placement the
     sheet's; it need not (critiqueOf.js), and the panel now says which it judged. */
  const runCritique = React.useCallback(() => {
    const forSeq = appliedSeqRef.current;
    setCritiquing(true);
    setReviseError(null);
    api.critique(plan, { engine: 'auto', candidates: seeds })
      .then((res) => setAssessment({
        forSeq, byId: classesById(res.assessment), counts: res.counts_by_class || {},
        engine: res.engine?.ran, key: res.key,
        couldNot: res.could_not_evaluate?.findings?.length || 0,
        rooms: res.rooms_digest || null,
        own: ownFindings(res.check_summary?.counts),
      }))
      .catch((e) => setReviseError('critique: ' + (e.body?.detail?.error || e.message || 'failed')))
      .finally(() => setCritiquing(false));
  }, [plan, seeds]);

  /* The loop, as a job. Two chips, honest about cost: the search (rounds 6, 60 s) and the
     proof-backed loop (rounds 4, 120 s). The revised record comes back STRIPPED of its
     placement and is loaded through planDoc.load -- one undo step -- so the debounce
     re-solves it as it does every load, and the panel says so. If the record changed
     underneath the job, the revision is NOT applied: loading it would overwrite an edit
     the reader made while waiting. */
  const runRevise = React.useCallback((opts) => {
    const submitted = plan;
    setReviseError(null);
    setLive([]);
    setRevising('submitting');
    let polling = null;
    const finish = (job_id) => {
      api.jobPlan(job_id)
        .then((revised) => {
          if (planDoc.get() !== submitted) {
            setReviseError('the record changed while the loop ran — the revision was not applied');
          } else {
            planDoc.load(revised);
          }
        })
        .catch((e) => setReviseError('revise: ' + (e.body?.detail?.error || e.message || 'could not fetch the revised record')))
        .finally(() => { setLive([]); setRevising(null); });
    };
    /* A dropped stream is not a failed job. jobEvents suppresses EventSource's own reconnect
       and reports 'stream closed'; the loop keeps running and its result is held server-side
       for 30 minutes, so the bench POLLS the job until it ends rather than discarding minutes
       of the one worker's time (the session's audit). A page refresh still abandons the job:
       the record-changed check above is object identity and cannot survive one. */
    const pollUntilDone = (job_id) => {
      setRevising('running');
      const tick = () => api.job(job_id).then((j) => {
        if (j.status === 'done') finish(job_id);
        else if (j.status === 'error') { setReviseError('revise: ' + (j.error || 'failed')); setLive([]); setRevising(null); }
        else polling = setTimeout(tick, 3000);
      }).catch((e) => { setReviseError('revise: ' + (e.message || 'lost the job')); setLive([]); setRevising(null); });
      polling = setTimeout(tick, 3000);
    };
    api.revise(plan, { candidates: seeds, ...opts })
      .then(({ job_id }) => {
        setRevising('submitted');
        if (reviseUnsub.current) reviseUnsub.current();
        const unsub = jobEvents(job_id, {
          stage: () => setRevising('running'),
          round: (d) => { setRevising('running'); setLive((l) => [...l, d]); },
          done: () => finish(job_id),
          error: (d) => {
            if (d && d.error === 'stream closed') { pollUntilDone(job_id); return; }
            setReviseError('revise: ' + (d.error || 'failed')); setLive([]); setRevising(null);
          },
        });
        reviseUnsub.current = () => { unsub(); if (polling) clearTimeout(polling); };
      })
      .catch((e) => { setReviseError('revise: ' + (e.body?.detail?.error || e.message || 'failed')); setRevising(null); });
  }, [plan, seeds]);
  React.useEffect(() => () => { if (reviseUnsub.current) reviseUnsub.current(); }, []);
  // the plan changed underneath the panel (an edit, an undo, a load): the live rounds are
  // no longer about this record
  React.useEffect(() => { setLive([]); }, [plan]);

  /* Debounced re-evaluate on any plan-record change, on the engine that suits WHAT
     CHANGED THE RECORD.

     WP-6.3 flipped the server's default from the hill-climb to `auto`, because the sheet a
     reader judges a house by was coming from the weaker engine — on the shipped Tidewater
     plan the hill-climb draws a kitchen with none of its five interior doors and strands
     three rooms, and CP-SAT draws all of them and strands none. But a CP proof takes
     SECONDS and this fires 400 ms behind every wall drag, so left alone the flip made the
     handle unusable: e2e/walk.mjs failed four interaction checks at once.

     A settle TIMER was tried first and was worse — a second render landing mid-gesture
     replaces the handle element under the pointer and the drag dies. So the choice is made
     by provenance instead: a wall drag asks for the fast engine BY NAME, and every other
     way the record can change (a style switch, a load, an undo) takes the good one. The
     drag is the only interaction with a hand on it, and it is the only one that cannot
     afford the wait. */
  React.useEffect(() => {
    if (!plan) return;
    // WP-13.9: the record the loop just handed back has been solved, judged and drawn by the
    // response already on screen. Skipping it is not an optimisation -- re-solving would
    // replace the loop's own placement with a fresh one and restore the two-placements
    // divergence the inline rounds exist to remove.
    if (alreadySolvedRef.current === plan) {
      alreadySolvedRef.current = null;
      reviseNextRef.current = false;
      return undefined;
    }
    /* THE FLAGS ARE READ WHERE THEY ARE SPENT (WP-13.9's audit). Both were read and cleared
       HERE, four hundred milliseconds before the evaluate that uses them -- so any re-run of
       this effect inside the debounce window (a `strict` toggle, a new identity for
       `runEvaluate`) cleared the timer, re-entered with both flags already false, and the
       explicit solve silently lost its corrective rounds. Read in the callback, a flag
       survives every re-run until an evaluate actually spends it. The cost of the other
       direction is named rather than hidden: an unrelated change landing inside the window
       inherits the pending flag, which is one extra revising solve or one fast engine, both
       correct and both cheap, against a request dropped in silence. */
    const t = setTimeout(() => {
      const dragged = draggingRef.current;
      const revise = reviseNextRef.current;
      draggingRef.current = false;
      reviseNextRef.current = false;
      runEvaluate(plan, { ...(dragged ? { engine: 'heuristic' } : {}), ...(revise ? { revise: true } : {}) });
    }, 400);
    return () => clearTimeout(t);
  }, [plan, strict, runEvaluate]);

  if (!plan) {
    return (
      <div className="tdl-scroll"><div className="tdl-waiting tdl-rise" data-waiting="workbench">
        <Eyebrow>no plan on the bench</Eyebrow>
        <h2 className="tdl-waiting-title">
          Load a plan record
        </h2>
        <p className="tdl-waiting-text" style={{ marginBottom: 24 }}>
          Open one of the corpus's example plans, compose candidates from a brief,
          or paste a record. The drawing is a render of the record — nothing is drawn that
          is not in it.
        </p>
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
          {examples.map((e) => (
            <Chip key={e} onClick={() => api.examplePlan(e).then((p) => {
              reviseNextRef.current = true;          // an example is an explicit solve (WP-13.9)
              planDoc.load(recordPlanFrom('example', p));
            })}>{e}</Chip>
          ))}
        </div>
        <label style={{ display: 'block', marginTop: 30, font: 'italic var(--fw-reg) 15px/1.4 var(--serif)', color: 'var(--text-secondary)' }}>
          …or paste a plan record JSON
          <textarea rows={4} className="tdl-field" style={{ display: 'block', width: '100%', marginTop: 8,
            background: 'var(--surface-well)', border: '1px solid var(--border-hairline)', color: 'var(--text-body)',
            font: 'var(--type-data-s)', padding: 10 }}
            onBlur={(e) => {
              try {
                const rec = JSON.parse(e.target.value);
                reviseNextRef.current = true;        // a pasted record is an explicit solve
                planDoc.load(clearPlanFrom(rec));    // a pasted record is nobody's candidate
              } catch { /* not JSON yet */ }
            }} />
        </label>
      </div></div>
    );
  }

  const check = lastEval?.check;
  const placement = lastEval?.placement;
  const findings = (check?.findings || []).map(adaptFinding);
  const counts = check?.counts || {};
  const shown = findings.filter((f) =>
    (!sev || f.severity === sev) && (!layer || f.layer === layer) && (!room || f.at === room));
  const layers = [...new Set(findings.map((f) => f.layer))];
  const byLayer = layers.map((l) => ({ layer: l, rows: shown.filter((f) => f.layer === l) }))
    .filter((g) => g.rows.length);
  const newKeys = prevKeys ? findings.filter((f) => !prevKeys.has(f.id)).length : 0;
  const assessmentStale = !!assessment && assessment.forSeq !== appliedSeqRef.current;
  const classOf = (id) => (assessment && !assessmentStale ? assessment.byId.get(id) : null);
  const statements = Object.fromEntries(findings.map((f) => [f.id, f.statement]));
  const nonInfo = findings.filter((f) => f.severity !== 'info').length;
  const classified = assessment ? CLASSES.reduce((n, c) => n + (assessment.counts[c] || 0), 0) : 0;

  /* Two kinds of style row reach this panel and they are not one state (WP-14.29): a test that
     could not run is UNJUDGED, and a hard rule the corpus carries no test for is handed to the
     reader, YOURS TO JUDGE. `judgment.styleFindingMark` reads which from the finding's own kind;
     each row is drawn in its own mark and says its own word. */
  const unjudgedConstraints = findings
    .map((f) => ({ f, mark: styleFindingMark(f.raw || f) }))
    .filter((x) => x.mark);
  const faultUnjudged = lastEval?.fault_unjudged || [];
  // THE FOURTH STATE (WP-5.13), which reached this surface only after the WP-5.14 audit went
  // looking. A fault whose every test declined its `applies_when` precondition appears in no
  // other list, so leaving it out of the bench reproduced here the exact collapse the state was
  // invented to prevent: absent from every list reads as clear.
  const faultNotApplicable = lastEval?.fault_not_applicable || [];
  /* THE PANEL IS GROUPED BY MARK, AND EACH GROUP'S COUNT IS THE ROWS IN IT (WP-14.31). Its one
     heading read "could not evaluate · N of this style's constraints · M faults" over rows in
     three states: N was `constraint_summary.unjudged`, which counts the constraints whose test
     could not run and not the hard rules carrying no test, which are drawn here in the
     YOURS-TO-JUDGE mark; and the not-applicable faults, a third state, sat under the same
     heading uncounted. So the heading's figure was not the number of rows beneath it and its
     words were true of only one of the three. Each state is a group headed by its own
     glossary record now, and its figure is the length of the list it heads. */
  const judgmentGroups = [
    { mark: 'unjudged', termId: 'judgment-unjudged',
      constraints: unjudgedConstraints.filter((x) => x.mark === 'unjudged'), faults: faultUnjudged },
    { mark: 'yours-to-judge', termId: 'judgment-yours-to-judge',
      constraints: unjudgedConstraints.filter((x) => x.mark === 'yours-to-judge'), faults: [] },
    { mark: 'not-applicable', termId: 'judgment-not-applicable',
      constraints: [], faults: faultNotApplicable },
  ].map((g) => ({ ...g, n: g.constraints.length + g.faults.length }))
    .filter((g) => g.n > 0);
  const FAULT_ROWS = 8;
  const relax = placement?.geometry_report?.relaxations;
  /* WHICH ENGINE ACTUALLY DREW THIS, read from the record rather than asserted. Until
     WP-6.3 the paragraph under the sheet said flatly that "each edit re-scores on the fast
     search, which is a hill-climb and not an optimiser" and that "nothing it draws asserts
     that feasibility was proved" — true when the default was the hill-climb, and false the
     moment the default became `auto`. A caption that names the wrong engine is worse than
     one that names none: a reader cannot tell a proof from a search, which is the one
     distinction this surface exists to keep. `reason` is present when `auto` FELL BACK, and
     that is the case worth saying out loud.
     WP-13.2: THE VERDICT IS `sheet/engineClaim.js`'s NOW, AND IT IS NO LONGER THE ENGINE'S NAME.
     This line read `solver?.engine === 'cp-sat'`, so a CP-SAT solve that ran out of budget and
     returned FEASIBLE -- a placement found, optimality never established -- was captioned
     "proved feasible": the bench half of *a green PLACEMENT PROVED over a FEASIBLE truncation*.
     A proof is claimed only where the status begins with OPTIMAL; the leaf is the one spelling
     and is driven branch by branch under `node --test`. */
  const solver = placement?.geometry_report?.solver;
  const claim = engineClaim(solver);
  const proved = claim.proved;
  const cpNotProved = claim.cp && !claim.proved;
  /* WP-11.8 (`oq/a-proof-of-feasibility-is-not-a-proof-of-composition`, ruled 4 Sep 2026): a
     CP-SAT placement outranks a hill-climb placement on FEASIBILITY and on nothing else. Phase A
     proves the hard set; phase B carries every compositional term the corpus has, and when it
     times out `objective` is null and the drawn house is whatever the solver reached first — no
     term for the front, the axis, the mirror pair or the stack was evaluated on it. This
     paragraph said "proved, not searched" over exactly that placement, which is the bench half of
     the diagnosis's J2. `alternative` carries the search's placement with BOTH its numbers: its
     demerit score AND the count of declared facts it breaks, judged against the same downgrade
     list, because a lower score alone reads as a better house and on `spec-builder-colonial` is
     bought with sixteen broken facts. */
  const objectiveRan = claim.objectiveRan;
  const alternative = solver?.alternative;
  const fellBack = claim.fellBack;
  // OQ 54. The search may place a room below the floor of its own catalogue band, charging
  // itself 12 points and winning anyway — and the plan RECORD still declares the full size, so
  // the trade is invisible to every layer of the critic downstream. geometry.py reports it; this
  // is the surface that shows it. The CP engine refuses the trade outright, so proving a
  // placement is the fix as well as the diagnosis.
  const underBand = placement?.geometry_report?.under_band;
  /* WP-11.1 — WHAT THE PLACEMENT GAVE UP, computed in build/disclosures.py and rendered here
     rather than re-derived. The paragraph under the sheet used to tell a reader that where a
     set of the record's declared facts could not all hold, "the ones it had to give up are
     named above rather than dropped" — and nothing above named them. On the shipped Tidewater
     plan that is sixteen declared exterior walls, both ends of the centre passage among them,
     with the compositional objective never evaluated. The list is the server's; this surface
     may not compute its own, or the two spellings drift the way the citation grammar's three
     did. */
  const disclosures = placement?.disclosures || [];
  const gaveUp = disclosures.filter((d) => d.id !== 'engine' && d.id !== 'relaxations');
  /* REFUSED, NOT DRAWN (WP-13.4, ruled 15 Sep 2026). A placement that breaks a hard fact of the
     type produces no plate here: the conflict set stands where the plate would be, and the brief
     or the parti is what changes. That REVERSES the 25 Aug ruling pinned at
     `tests/test_solver.py` ("the partner hears the refusal and still sees a drawing") for every
     user-facing surface — the RECORD keeps the search's least-bad placement, because it is what
     the conflict set is an explanation of, and nothing draws it.

     THREE READS, ONE VERDICT, AND NONE OF THEM DERIVED HERE. `/api/plan/evaluate` answers 200
     with `placement_refused` and NO `placement`; a placed record carries the same verdict at
     `geometry_report.refused`; and the wall drag's own placement carries it under `sketch`.
     `sheet/refusal.js` reads all three and `build/typefacts.py::refusal` decided all three.
     This surface asks that leaf and counts nothing for itself — a second reader of
     `type_facts` would be a second answer to "may this be drawn", which is the defect this
     repository keeps meeting under four other names.

     THE SKETCH IS THE ONE EXCEPTION AND IT IS THE DRAG'S. `runEvaluate` asks for the hill-climb
     BY NAME behind a wall drag (the 26 Aug ruling: a gesture cannot wait for a proof, and a
     settle-timer re-proof kills the drag), so that one path still returns a placement. It is
     drawn under `Sheet`'s own WORKING banner, with the conflict set beside it, and it may not
     be exported. */
  const sketch = sketchOf(placement);
  const refusal = evaluateRefusal(lastEval) || placementRefusal(placement) || sketch?.refused || null;
  const drawable = !!placement && mayDraw(placement, { allowSketch: true });
  /* A record from a server that does not state a refusal verdict still carries WP-2.3's proven
     conflict set, and it is still worth showing. It is rendered ONLY where there is no refusal
     to render, so the two cannot both claim the plate, and `drawnBelow` decides whether that
     panel may go on saying a drawing is below it. */
  const infeasible = refusal ? null : placement?.geometry_report?.infeasible;
  // `--verd` names no token; the stylesheet's is `--verdigris`, so a green disclosure line drew in
  // the inherited ink (WP-14.33's audit).
  // and a green one is a DUTY, because these are words (Phase 17's audit: `--verdigris` is green-deep, which
  // read 3.52 : 1 on the instrument; a map reaches `color:` by a route no source scan reads)
  const TONE = { iron: 'var(--sev-fatal)', copper: 'var(--sepia)', verd: 'var(--sev-cleared)' };
  const levelIndices = (plan.levels || []).map((l) => l.index ?? 0);
  const declared = plan.adjacencies || [];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', minHeight: 0, flex: 1 }}>
      {/* The strip holds what you are LOOKING AT — the style, the level, the ghost. Two
          folds hold the rest: what is drawn over the plan, and what the solver is asked to
          do. It carried eight axes in one row before, which meant the three you steer by
          were the same size and weight as the five you touch once an hour.
          IT WRAPS (lead, at WP-14.30's merge): the strip needs about 1085 px and, with the
          assistant folded at 1280, the bench's `<main>` is 1018 -- so on one line `re-solve` sat
          behind the strip's own scrollbar, found by WP-14.30 and outside its scope to fix. */}
      <FilterStrip wrap right={
        <span style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <FilterGroup label="solver" active={strict ? 1 : 0} summary={strict ? 'strict' : ''}>
            <span style={{ display: 'inline-flex', alignItems: 'center', gap: 9 }}>
              <Chip on={strict} onClick={() => setStrict(!strict)}
                title={describeTerm(glossary, 'strict-completeness').title}>strict</Chip>
              <span style={{ font: 'var(--type-data-s)', color: 'var(--text-secondary)' }}>candidates {seeds}</span>
              <input type="range" min="40" max="800" step="40" value={seeds} aria-label="how many candidate placements the search tries"
                onChange={(e) => setSeeds(+e.target.value)} style={{ width: 84, accentColor: 'var(--gilt-deep)' }} />
              <ActionChip onClick={() => runEvaluate(plan, { engine: 'cp' })} affix="⊢"
                title={describeTerm(glossary, 'prove-placement').title}>
                prove placement (CP-SAT)</ActionChip>
              <ActionChip onClick={runCritique} affix="?" disabled={critiquing || !!revising}
                title={describeTerm(glossary, 'critique').title}>
                {critiquing ? 'critiquing…' : 'critique'}</ActionChip>
              <ActionChip onClick={() => runRevise({ engine: 'heuristic', rounds: 6, budget_s: 60 })}
                affix="≫" disabled={!!revising}
                title={describeTerm(glossary, 'revise-on-the-search').title}>
                {revising && live.length === 0 && revising !== 'running' ? 'revise (search)…' : 'revise (search)'}</ActionChip>
              <ActionChip onClick={() => runRevise({ engine: 'auto', rounds: 4, budget_s: 120 })}
                affix="≫" disabled={!!revising}
                title={describeTerm(glossary, 'revise-with-the-proof').title}>
                revise (proof)</ActionChip>
            </span>
          </FilterGroup>
          {/* Undo stays OUT of the disclosure. The density pass tidied it in beside the
              solver settings, which put the one act a reader reaches for immediately after a
              mistake behind a click — and the e2e walk, which drags a room and undoes it,
              could not find the button at all. A thing you need when something has just gone
              wrong is not a setting. */}
          {/* WP-12.4. Out here with undo and re-solve rather than in the solver fold above: the
              Round is a way of LOOKING at the record on the bench, which is a thing a reader
              reaches for immediately, and the fold is for acts that cost a solve. `ActionChip`'s
              default affix is already →, so the arrow is not typed. */}
          <ActionChip onClick={() => go && go('drawings')} title={describeTerm(glossary, 'in-the-round').title}>
            in the round
          </ActionChip>
          <ActionChip onClick={() => planDoc.undo()} affix="↩" title="undo the last record edit">undo</ActionChip>
          <ActionChip onClick={() => runEvaluate(plan, { revise: true })} affix="↻" disabled={busy}
            title={describeTerm(glossary, 're-solve').title}>
            {busy ? (revisingInline ? 'solving and revising…' : 're-solving…') : 're-solve'}
          </ActionChip>
        </span>
      }>
        <Eyebrow as="span">style</Eyebrow>
        <span style={{ font: 'var(--fw-reg) 15px/1.3 var(--body)', color: 'var(--text-secondary)', whiteSpace: 'nowrap' }}>
          <Term id="judge-this-plan-as" />
        </span>
        <StylePicker value={plan.style} onChange={(v) => planDoc.update(mutations.setStyle(v))}
          label="Judge this plan against a different style — findings appear and clear" width={190} />
        <span style={{ width: 1, height: 18, background: 'var(--border-hairline)' }} />
        <ChipGroup label="level">
          <Eyebrow as="span">level</Eyebrow>
          {levelIndices.map((i) => (
            <Chip key={i} radio on={level === i} onClick={() => setLevel(i)}>
              {(plan.levels.find((l) => (l.index ?? 0) === i) || {}).name || 'level ' + i}
            </Chip>
          ))}
        </ChipGroup>
        <Chip on={ghost} onClick={() => setGhost(!ghost)}>ghost below</Chip>
        <span style={{ width: 1, height: 18, background: 'var(--border-hairline)' }} />
        <FilterGroup label="overlays"
          active={(ov.daylight ? 1 : 0) + (ov.wet ? 1 : 0) + (ov.privacy ? 1 : 0)}
          summary={[ov.daylight && 'daylight', ov.wet && 'wet', ov.privacy && 'privacy']
            .filter(Boolean).join(' · ') || 'none'}>
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
            <Chip on={ov.daylight} tone="var(--green-deep)" onClick={() => setOv({ ...ov, daylight: !ov.daylight })}>daylight reach</Chip>
            <Chip on={ov.wet} tone="var(--blue-deep)" onClick={() => setOv({ ...ov, wet: !ov.wet })}>wet stacks</Chip>
            <Chip on={ov.privacy} tone="var(--sepia)" onClick={() => setOv({ ...ov, privacy: !ov.privacy })}>privacy gradient</Chip>
          </span>
        </FilterGroup>
      </FilterStrip>

      <div style={{ flex: 1, display: 'flex', minHeight: 0 }}>
        {/* the critique */}
        <PullPane pane="workbench" side="left"
          style={{ borderRight: '1px solid var(--border-hairline)', display: 'flex', flexDirection: 'column' }}>
          <div style={{ padding: '12px 12px 10px', borderBottom: '1px solid var(--border-hairline)' }}>
            <SeverityTally counts={counts} active={sev} onSelect={setSev} />
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 5, marginTop: 10 }}>
              <ChipGroup label="finding layer">
                {layers.map((l) => {
                  const n = findings.filter((f) => f.layer === l).length;
                  return (
                    <Chip key={l} radio on={layer === l}
                      onClick={() => setLayer(layer === l ? null : l)}>{l} {n}</Chip>
                  );
                })}
              </ChipGroup>
            </div>
            {(room || sev || layer) && (
              <div style={{ display: 'flex', alignItems: 'baseline', gap: 8, marginTop: 9 }}>
                <span style={{ font: 'var(--type-data-s)', color: 'var(--text-secondary)' }}>
                  {shown.length} of {findings.length} findings shown
                  {room ? ` · at ${room}` : ''}
                </span>
                <button type="button" onClick={() => { setRoom(null); setSev(null); setLayer(null); }}
                  className="tdl-link" style={{ font: 'var(--type-data-s)' }}>clear</button>
              </div>
            )}
            {newKeys > 0 && (
              <div style={{ font: 'var(--type-data-s)', color: 'var(--text-secondary)', marginTop: 7 }}>
                {newKeys} finding{newKeys === 1 ? '' : 's'} new since the last evaluation
              </div>
            )}
          </div>

          <div style={{ flex: 1, overflow: 'auto', minHeight: 0, opacity: busy ? 0.6 : 1,
            transition: 'opacity .2s' }}>
            {byLayer.map((g) => (
              <div key={g.layer}>
                <div style={{ position: 'sticky', top: 0, zIndex: 1, background: 'var(--surface-raised)',
                  borderBottom: '1px solid var(--border-hairline)', padding: '5px 10px', display: 'flex',
                  justifyContent: 'space-between' }}>
                  <Eyebrow tone="secondary" as="span">{g.layer}</Eyebrow>
                  <span style={{ font: 'var(--type-data-s)', color: 'var(--text-secondary)' }}>{g.rows.length}</span>
                </div>
                {g.rows.map((f) => (
                  <FindingRow key={f.id} finding={f} dense expanded={openId === f.id}
                    engineTag={f.layer === 'drawn' ? engineLabel(f.engine) : null}
                    classTag={(() => { const c = classOf(f.id); return c ? classTag(c.cls, c.item) : null; })()}
                    onToggle={() => setOpenId(openId === f.id ? null : f.id)}
                    onLocate={f.at ? () => setRoom(f.at) : undefined}
                    onCite={f.rule_ref ? () => onCite && onCite(f.rule_ref) : undefined}
                    onAssert={f.assertable && f.at ? () => {
                      // The statement names the other room by display NAME; the record
                      // wants its id. Resolve by matching names across the record's own
                      // rooms — and never assert at all if no room matches.
                      const m = /adjoins (.+?), which/.exec(f.statement);
                      const otherName = m && m[1].trim().toLowerCase();
                      let otherId = null;
                      for (const lv of plan.levels || []) {
                        for (const r of lv.rooms || []) {
                          if ((r.name || '').toLowerCase() === otherName) otherId = r.id;
                        }
                      }
                      if (!otherId || otherId === f.at) return;
                      planDoc.update(mutations.assertRelation(f.at, otherId, 'not-visible-from'));
                    } : undefined} />
                ))}
              </div>
            ))}

            {judgmentGroups.length > 0 && (
              <div data-judgment-panel="" style={{ borderTop: '2px solid var(--border-hairline)', padding: '12px 12px 16px' }}>
                {judgmentGroups.map((g) => {
                  const faultRows = g.faults.slice(0, FAULT_ROWS);
                  const more = g.faults.length - faultRows.length;
                  return (
                    <div key={g.mark} data-judgment-group={g.mark} data-count={g.n}
                      data-rows={g.constraints.length + faultRows.length} data-more={more}
                      data-constraints={g.constraints.length} data-faults={g.faults.length}
                      style={{ marginBottom: 12 }}>
                      <Eyebrow style={{ marginBottom: 6 }}>
                        <Term id={g.termId} /> · {g.n}
                      </Eyebrow>
                      {/* A group can hold two populations, the style's constraints and the corpus's
                          faults, and the masthead counts only the first: its unjudged figure is the
                          check's `constraint_summary.unjudged`. Each is named apart, so the masthead's
                          number is visibly one part of this one rather than a contradiction of it. */}
                      <div data-judgment-split="" style={{ display: 'flex', flexWrap: 'wrap', gap: 14,
                        font: 'var(--type-data-s)', color: 'var(--text-secondary)', marginBottom: 9 }}>
                        {g.constraints.length > 0 && <span><Term id="constraint" /> · {g.constraints.length}</span>}
                        {g.faults.length > 0 && <span><Term id="fault" /> · {g.faults.length}</span>}
                      </div>
                      {g.constraints.map(({ f: u, mark }) => (
                        <div key={u.id} data-judgment-row="" data-style-mark={mark} style={{ marginBottom: 10 }}>
                          <JudgmentMark state={mark} label={u.statement} reason={u.why || 'scope: judgment'} />
                        </div>
                      ))}
                      {faultRows.map((u) => (
                        <div key={u.fault} data-judgment-row="" style={{ marginBottom: 10 }}>
                          {g.mark === 'not-applicable'
                            ? <JudgmentMark state="not-applicable" label={u.name}
                                reason={'every test is preconditioned on ' + (u.because || []).join(', ')
                                        + ' (' + (u.required || []).join(', ') + '); none ran'} />
                            : <JudgmentMark state="unjudged" label={u.name} reason={unjudgedReason(u)} />}
                        </div>
                      ))}
                      {more > 0 && (
                        <div style={{ font: 'var(--type-data-s)', color: 'var(--text-secondary)', marginBottom: 8 }}>
                          and {more} more
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}

            {declared.length > 0 && (
              <div style={{ borderTop: '1px solid var(--border-hairline)', padding: '12px', background: 'var(--surface-well)' }}>
                <Eyebrow style={{ marginBottom: 8 }}>you asserted</Eyebrow>
                {declared.map((a, i) => (
                  <p key={i} style={{ fontFamily: 'var(--serif)', fontStyle: 'italic', fontSize: 15,
                    lineHeight: 1.5, color: 'var(--text-secondary)', margin: '0 0 6px', display: 'flex', gap: 8 }}>
                    <span style={{ flex: 1 }}>{a.a} — {a.relation} — {a.b}</span>
                    <button type="button" onClick={() => planDoc.update(mutations.revokeRelation(i))}
                      style={{ font: 'var(--type-data-s)', color: 'var(--text-accent)' }}>revoke</button>
                  </p>
                ))}
                <p style={{ font: 'var(--fw-reg) 14px/1.5 var(--body)', color: 'var(--text-secondary)', margin: 0 }}>
                  An assertion clears a finding only if the validator clears it.
                </p>
              </div>
            )}
          </div>
        </PullPane>

        {/* the sheet */}
        <div style={{ flex: 1, overflow: 'auto', minHeight: 0, padding: '20px 26px 30px',
          background: 'var(--surface-panel)' }}>
          <div style={{ display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between',
            gap: 20, marginBottom: 14 }}>
            <div>
              <Eyebrow>
                {(plan.levels.find((l) => (l.index ?? 0) === level) || {}).name || 'level ' + level}
                {' '}· both levels solved together
              </Eyebrow>
              <div style={{ font: 'var(--type-data-s)',
                color: evalError ? 'var(--sev-serious)' : 'var(--text-secondary)', marginTop: 6 }}>
                {evalError
                  ? `not evaluated: ${evalError} — what is shown below is the LAST successful evaluation`
                  : reviseError
                    ? `${reviseError} — the sheet below is the record as it stands`
                  /* WP-13.9's audit: THE LOOP'S OWN TWO FAILURE STATES REACHED THE RESPONSE AND
                     NOT THE SCREEN. `revision_error` and `revision_skipped` were produced by the
                     server and asserted by the server's tests, and no surface read either -- so a
                     reader who pressed re-solve, waited, and got a sheet with no panel saw exactly
                     the screen that caused this whole package: a plan surfaced with nothing said
                     about why it was not revised. Both are stated here, beside the key they
                     explain. */
                  : lastEval?.revision_error
                    ? `the corrective rounds could not run (${lastEval.revision_error}) — the placement below stands, unrevised`
                  : lastEval?.revision_skipped
                    ? `${lastEval.revision_skipped}`
                  : revising
                    ? (revising === 'submitting' ? 'revising: submitting…'
                      // 'submitted', not 'queued': the client cannot see the pool, only that the
                      // job exists and has not yet said `stage` -- which is what waiting behind
                      // another job looks like from here, and also what the first 50 ms look like
                      : revising === 'submitted' ? 'revising: submitted, waiting for the worker'
                        : `revising… round ${live.length ? live[live.length - 1].n : '—'}`)
                  /* FOUR STATES BELOW, AND THREE OF THEM USED TO READ "placing…" (WP-13.4).
                     A refusal is not a failure and neither is a placement nobody attempted:
                     until this, a refused placement (no `placement`, no `placement_error`) and
                     a 200 carrying neither both fell through to "placing…", so a reader
                     watched a spinner-sentence for a house the server had already judged. */
                  : refusal
                    ? 'placement refused — ' + (refusal.error || refusalHeadline(refusal))
                  : relax
                    ? `${relax.count} cut(s) off the bay line` +
                      (relax.count ? ` · worst ${relax.max_off_grid_ft} ft — each is a joist run that does not land on a bearing wall` : '')
                    : lastEval?.placement_error
                      ? 'placement failed: ' + lastEval.placement_error
                      : !lastEval
                        ? 'placing…'
                        : placement
                          ? 'placed'
                          : 'this response carried no placement, no refusal and no reason — unjudged'}
              </div>
            </div>
            {check && (
              <div style={{ font: 'var(--type-data-s)', color: 'var(--text-secondary)' }}>
                check {lastEval.timing_ms?.check} ms · place {lastEval.timing_ms?.place ?? '—'} ms
              </div>
            )}
          </div>

          {/* WHERE THE PLATE IS: either the conflict set or the sheet, and on the wall drag's
              working sketch both — the conflict set explaining what the sketch's placement
              could not hold, and the sketch itself under `Sheet`'s own WORKING banner. */}
          <ConflictSet refusal={refusal} infeasible={infeasible} drawnBelow={drawable}
            where="the sheet"
            note={sketch
              ? 'A working sketch is drawn below it because a wall drag asked for the fast search '
                + 'by name and a gesture cannot wait for a proof. It is a sketch, not a drawing, '
                + 'and it may not be exported.'
              : undefined} />
          {drawable && (
            <div style={{ maxWidth: 1120, opacity: busy ? 0.45 : 1, transition: 'opacity .3s' }}>
              <PlateViewer label="the sheet" height="clamp(420px, 74vh, 960px)"
                note="⌘/ctrl-scroll to zoom · drag to pan · a wall handle still drags the wall">
              <Sheet plan={plan} placement={placement} levelIndex={level}
                overlays={{ ...ov, meta: lastEval?.rooms_meta }}
                ghost={(() => {   // ghost the nearest level BELOW the one in view
                  if (!ghost) return null;
                  const below = levelIndices.filter((i) => i < level);
                  return below.length ? Math.max(...below) : null;
                })()}
                selectedRoom={room}
                // Phase 17: the findings in view, pinned on the rooms they name (`sheet/pins.js`);
                // a pin is the room's own filter, the same act as clicking the room
                pins={placement ? pinsOf(shown, levelRooms(plan, placement, level)) : []}
                onPickPin={(id) => { setRoom(room === id ? null : id); setLayer(null); }}
                onPickRoom={(r) => { setRoom(room === r.id ? null : r.id); setLayer(null); }}
                onResizeRoom={(r, axis, size) => {
                  // The record declares width_ft as the SHORT dimension; the placed rect
                  // may have either orientation. Map the dragged axis onto whichever
                  // declared field the solver used for that direction, then re-evaluate.
                  const rec = r.record;
                  const placedX = r.w, placedY = r.h;
                  const xIsWidth = Math.abs((rec.width_ft || 0) - placedX) <=
                                   Math.abs((rec.length_ft || 0) - placedX);
                  const field = axis === 'x'
                    ? (xIsWidth ? 'width_ft' : 'length_ft')
                    : (xIsWidth ? 'length_ft' : 'width_ft');
                  const lvIdx = plan.levels.findIndex((l) => (l.index ?? 0) === level);
                  // the next evaluate is behind a hand, so it takes the fast engine
                  draggingRef.current = true;
                  planDoc.update(mutations.resizeRoom(lvIdx, r.id, { [field]: size }));
                }}
                title={plan.name || plan.id}
                subtitle={((plan.levels.find((l) => (l.index ?? 0) === level) || {}).name
                    || `level ${level}`) + ' plan' + (placement.footprint
                  ? ` · ${placement.footprint.bays} bays of ${placement.footprint.bay_module_ft}′ · clear dimensions`
                  : '')}
                styleName={plan.style} />
              </PlateViewer>
            </div>
          )}

          {/* THE SHEET LEADS (WP-18.2, 27 Nov 2026). What the placement gave up, the critique, the
              revision and the solver's refinements stood ABOVE the drawing, and on a first visit at
              1440 x 900 the sheet began 880 px down the pane: a reader met four panels of
              disclosure before the house. They stand under the sheet now, in the order they had
              and as open as they were, and the caption after them still says "above" of them
              truthfully. The sheet's own margin schedule carries the same lines on the plate. */}
          {/* WP-2.3's named conflict set is `components/ConflictSet.jsx` now, and it is rendered
              WHERE THE PLATE IS rather than above a sheet that goes on drawing (WP-13.4).
              It used to sit here, over a drawing it called "the least-bad relaxation,
              labelled — not a solution": true of the 25 Aug ruling and false of the 15 Sep one,
              which is that no user-facing surface draws a refused placement at all. */}
          {gaveUp.length > 0 && (
            <div style={{ maxWidth: 1000, border: '1px solid var(--border-hairline)',
              borderLeft: '3px solid var(--sev-fatal)', padding: '10px 14px', margin: '0 0 14px' }}>
              <Eyebrow tone="secondary">what this placement gave up</Eyebrow>
              <ul style={{ font: 'var(--fw-reg) 14.5px/1.6 var(--body)', color: 'var(--text-secondary)',
                margin: '6px 0 0', paddingLeft: 18 }}>
                {gaveUp.map((d) => (
                  <li key={d.id} style={{ color: TONE[d.tone] || 'var(--text-secondary)' }}>{d.text}</li>
                ))}
              </ul>
              <p style={{ font: 'var(--type-data-s)', color: 'var(--text-secondary)', margin: '8px 0 0' }}>
                Each line is a count the placement record already carried and no surface read.
                A proof against a relaxed hard set is a proof of a different question.
              </p>
            </div>
          )}
          {underBand?.count > 0 && (
            <div style={{ maxWidth: 1000, border: '1px solid var(--border-hairline)',
              borderLeft: '3px solid var(--sepia)', padding: '10px 14px', margin: '0 0 14px' }}>
              <Eyebrow tone="secondary">
                {underBand.count} room{underBand.count === 1 ? '' : 's'} placed below
                {' '}its own band
              </Eyebrow>
              <ul style={{ font: 'var(--fw-reg) 14.5px/1.6 var(--body)', color: 'var(--text-secondary)',
                margin: '6px 0 0', paddingLeft: 18 }}>
                {underBand.rooms.map((r) => (
                  <li key={r.room}>
                    <strong>{r.name}</strong> drawn at {r.placed_sf} sf against the{' '}
                    {r.band_floor_sf} sf floor of the {r.type} band — {r.short_by_pct}% short.
                  </li>
                ))}
              </ul>
              <p style={{ font: 'var(--type-data-s)', color: 'var(--text-secondary)', margin: '8px 0 0' }}>
                The record still declares the full size; only the placement is short, and nothing
                downstream reads these coordinates — so without this panel the trade is invisible.
                A room below its band is a defect that survives the life of the building.
                {' '}<em>Prove placement</em> refuses the trade outright.
              </p>
            </div>
          )}
          {/* WP-9.3: the analyst's summary. DISPLAY ONLY -- a clickable class filter would be
              per-surface filter state, which lives in the URL or not at all. data-classified
              and data-findings are two routes' counts, for the walk; data-critique-of says whether
              the two routes judged one placement (critiqueOf.js), and only then may they agree. */}
          {assessment && (
            <div data-panel="critique" data-classified={classified} data-findings={nonInfo}
              data-critique-of={critiqueOf(assessment.rooms, placement?.rooms_digest)}
              data-critique-findings={assessment.own ?? ''}
              style={{ maxWidth: 1000, border: '1px solid var(--border-hairline)',
                borderLeft: `3px solid ${assessmentStale ? 'var(--border-hairline)' : 'var(--gilt-deep)'}`,
                padding: '10px 14px', margin: '0 0 14px', opacity: assessmentStale ? 0.7 : 1 }}>
              <Eyebrow tone="secondary">
                critique · by class{assessment.engine ? ` · ${engineLabel(assessment.engine)}` : ''}
                {assessment.key ? ` · key [${assessment.key.join(', ')}]` : ''}
              </Eyebrow>
              <div style={{ display: 'flex', gap: 14, flexWrap: 'wrap', marginTop: 6,
                font: 'var(--type-data-s)', color: 'var(--text-secondary)' }}>
                {CLASSES.map((c) => (
                  <span key={c} style={{ color: 'var(--text-secondary)' }}>
                    {CLASS_SHORT[c]} {assessment.counts[c] || 0}
                  </span>
                ))}
                <span style={{ color: 'var(--text-secondary)' }}>could not evaluate {assessment.couldNot}</span>
              </div>
              <p style={{ font: 'var(--type-data-s)', color: assessmentStale ? 'var(--sev-serious)' : 'var(--text-secondary)', margin: '8px 0 0' }}>
                {assessmentStale
                  ? 'this critique is of an earlier evaluation — the record has changed; run it again'
                  : OF_WORDS[critiqueOf(assessment.rooms, placement?.rooms_digest)]}
              </p>
            </div>
          )}
          <RevisionPanel report={plan.revision_report} live={live} statements={statements}
            onCiteFinding={(id) => { setOpenId(id); const f = findings.find((x) => x.id === id); if (f?.at) setRoom(f.at); }} />
          {placement?.geometry_report?.solver?.refinements?.length > 0 && (
            <p style={{ font: 'var(--type-data-s)', color: 'var(--text-secondary)', margin: '0 0 10px' }}>
              solver refinements ({placement.geometry_report.solver.refinements.length}):{' '}
              {placement.geometry_report.solver.refinements.slice(0, 2).join(' · ')}
              {placement.geometry_report.solver.refinements.length > 2 ? ' · …' : ''}
            </p>
          )}
          {/* `data-engine-claim` is the verdict the leaf returned, published beside the prose so
              the walk can hold BOTH -- the words a reader reads and the claim they encode -- to
              the API's own solver block. The two CP-SAT branches share the objective and the
              gave-up sentences below; only the headline differs, and the headline is the claim. */}
          <p data-engine-claim={claim.verdict} data-engine-name={claim.engine || ''}
            data-placement-refused={refusal ? refusal.kind : ''}
            data-working-sketch={sketch ? 'true' : ''}
            style={{ font: 'var(--fw-reg) 14.5px/1.6 var(--body)', color: 'var(--text-secondary)',
              margin: '16px 0 0', maxWidth: '76ch' }}>
            {/* A REFUSAL IS SAID BEFORE THE ENGINE IS NAMED. The sentences below are about a
                placement on a sheet, and on a refusal there is no sheet: without this the
                paragraph opened "No placement is on this sheet yet" over a house the prover had
                judged and turned down, which reads as a slow server rather than as a verdict. */}
            {refusal
              ? <>This placement was <strong>refused</strong>, not drawn: the conflict set above
                names what could not hold. The record still carries the search&rsquo;s least-bad
                arrangement — nothing here draws it and no export may take it.
                {sketch ? ' The sketch above is the wall drag’s, and is labelled as one. ' : ' '}</>
              : null}
            {proved
              ? <>This placement was <strong>proved feasible</strong> by CP-SAT, not searched: it held
                the record's own declared facts as hard constraints and returned{' '}
                {statusHead(claim.status) || 'a solution'}.{' '}</>
              : cpNotProved
                ? <>This placement was <strong>found feasible by CP-SAT, not proved</strong>: the solver
                  returned {statusHead(claim.status) || 'no status'} inside its budget — a placement
                  that holds the declared facts it kept, with optimality never established, so
                  nothing on this sheet is a proof.{' '}</>
                : null}
            {claim.cp
              ? <>{!objectiveRan
                  ? <><strong>Its composition was not evaluated.</strong> The solve ran out of
                    budget before the compositional objective, so no term for the front, the axis
                    or the stack was scored on this drawing — it is the first feasible placement,
                    not the best one.{alternative?.verdict === 'offered'
                      ? <> The fast search places the same house at <strong>{alternative.score}</strong> demerits
                        against this drawing's {alternative.drawn_score}, and breaks{' '}
                        <strong>{alternative.hard_fact_violations}</strong> declared fact(s) this
                        one holds ({alternative.drawn_hard_fact_violations}). A lower score is not
                        on its own a better house: choosing the search is choosing a better
                        composition over a feasibility CP-SAT found, and that is the choice. </>
                      : ' '}</>
                  : ' '}
                {gaveUp.length
                  ? <>Where a set of them could not all hold, the ones it had to give up are named
                    in <em>what this placement gave up</em> above. </>
                  : 'It gave nothing up. '}
                <em>Prove placement (CP-SAT)</em> above runs the same act on demand. </>
              : claim.verdict === 'carried'
                /* R11 (ruled 30 Oct 2026): a carried placement is the house the candidate's card
                   describes, drawn as composed, and the server withheld the solver claim it
                   arrived with -- so this caption names no engine and claims no proof. */
                ? <>This placement was <strong>carried from the compose</strong>, not solved here: it
                  is the house the candidate&rsquo;s card describes, with the type&rsquo;s facts
                  re-judged on this server. The solver claim it arrived with is withheld, so
                  nothing on this sheet is a proof. <em>Prove placement (CP-SAT)</em> above
                  re-proves it. </>
              : claim.verdict === 'unjudged'
                /* no solver block: nothing has been placed (or the placement errored), and the
                   caption used to fall into the fast-search sentence here -- an engine named over
                   nothing drawn. Unjudged is not searched. A REFUSAL IS NOT UNJUDGED EITHER: the
                   sentence above has already said the placement was judged and turned down, and
                   repeating "no placement yet" under it would take a verdict back. */
                ? (refusal
                  ? <>The refused placement carries its own engine and status in the conflict
                    set above; no engine is named for a sheet, because there is none. </>
                  : <>No placement is on this sheet yet, so no engine is named for it. </>)
              : <>This placement came from the <strong>fast search</strong>, which is a hill-climb and
                not an optimiser: seconds-cheap, not deterministic across runs, and nothing it draws
                asserts that feasibility was proved.{fellBack
                  ? <> The proof was attempted and did not answer — <em>{claim.reason}</em>. </>
                  : claim.chosenOverProof ? <> <em>{claim.reason}</em>. </> : ' '}<em>Prove placement (CP-SAT)</em> above is the act that proves it. </>}
            A wall drag deliberately re-scores on the fast search — a hill-climb, not an optimiser —
            because a gesture cannot wait for a proof; every other edit takes the proof where it can
            be had. Either engine trades a room's
            size away when it must, and says so under the drawing rather than silently. A plan
            with no fatal findings is still not therefore good.
          </p>
        </div>
      </div>
    </div>
  );
}
