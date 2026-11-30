/* Is the critique on the bench a critique of the house the sheet draws?

   The panel used to assume so: its comment said the solve cache made the critique's placement the
   sheet's. It does not have to be. The bench posts the DECLARED record to /api/plan/critique, which
   places it again; an undecided CP answer is not cached (Phase 17), and an explicit solve runs
   corrective rounds the critique does not (WP-13.9). CI's walk read a critique counting 81
   findings beside a sheet showing 79, on 30 Nov 2026.

   Both routes now publish `rooms_digest`, the server's one fingerprint of where the rooms are
   (mcp_server/core.py). Three answers, never two: the same placement, another one, or no way to
   tell -- and the third is never read as the first. A leaf, so `node --test` holds it. */

export const SAME = 'same';
export const OTHER = 'other';
export const UNKNOWN = 'unknown';

export function critiqueOf(critiqueDigest, sheetDigest) {
  if (!critiqueDigest || !sheetDigest) return UNKNOWN;
  return critiqueDigest === sheetDigest ? SAME : OTHER;
}

/* What the panel says beside its counts, for each answer. A stale critique (the record changed
   since it ran) is said by the panel first and is not this function's business. */
export const OF_WORDS = {
  [SAME]: 'each finding row carries its class; a move answers it, or it is the engine\'s, the critic\'s own, or the architect\'s. Nothing here calls the plan good.',
  [OTHER]: 'this critique judged a fresh placement of the record, not the one the sheet draws: its counts are of that placement, and a row\'s class is matched by the finding\'s id. Nothing here calls the plan good.',
  [UNKNOWN]: 'whether this critique judged the placement the sheet draws cannot be told here: one of the two routes named no placement. Its counts are its own. Nothing here calls the plan good.',
};

/* The critique's own count of the findings it classes: every finding of its check but `info`,
   read off the route's `check_summary.counts`. This is what its class counts must sum to on ANY
   run, whichever placement it judged -- the cross-route comparison with the sheet is only
   available where `critiqueOf` answers SAME. Null where the route sent no counts. */
export function ownFindings(counts) {
  if (!counts || typeof counts !== 'object') return null;
  return Object.entries(counts).filter(([k]) => k !== 'info')
    .reduce((n, [, v]) => n + (Number(v) || 0), 0);
}
