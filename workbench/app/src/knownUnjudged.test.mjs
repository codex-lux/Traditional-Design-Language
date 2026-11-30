// The walk's five could-not-evaluate checks pinned by name (ruled 30 Nov 2026), held to the walk.
// A pin that names no check the walk pushes pins nothing, and a match that is too loose would let
// a NEW unjudged check through under an old name. The walk itself cannot be imported here (it runs
// a browser), so its source is read for the names it pushes.
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { KNOWN_UNJUDGED, splitUnjudged } from '../e2e/knownUnjudged.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const WALK = readFileSync(join(here, '..', 'e2e', 'walk.mjs'), 'utf8');

test('five checks are pinned, each once', () => {
  assert.equal(KNOWN_UNJUDGED.length, 5);
  assert.equal(new Set(KNOWN_UNJUDGED).size, 5);
});

test('every pinned name is a check the walk pushes as could-not-evaluate', () => {
  // the walk writes `unjudged.push(\`<name> — <reason>`; a template's `${id}` is the pack id
  const pushed = [...WALK.matchAll(/unjudged\.push\(\s*[`'"]([^`'"]*?) — /g)].map((m) => m[1]);
  assert.ok(pushed.length >= 5, `found ${pushed.length} pushes`);
  for (const name of KNOWN_UNJUDGED) {
    const ok = pushed.some((p) => p === name || (p.includes('${id}') && new RegExp(
      '^' + p.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace('\\$\\{id\\}', '[\\w-]+') + '$').test(name)));
    assert.ok(ok, `pinned "${name}" names no check the walk pushes`);
  }
});

test('a pinned name matches its own check and nothing it merely begins', () => {
  const { known, fresh } = splitUnjudged([
    'the entrance stoop is drawn from the record — good-03 places no flight',
    '⑩ palladio-doric: the capital stands clear of the shaft — no projection',
    '⑩ palladio-ionic: the capital stands clear of the shaft — no projection',
    'the entrance stoop is drawn from the record and lies on the plate — something new',
    "a fallback quotes the solver's own reason — two acts",
  ]);
  assert.equal(known.length, 2);
  assert.equal(fresh.length, 3);
});

test('the walk exits 3 only on an unpinned could-not-evaluate check, and still prints the pinned', () => {
  assert.match(WALK, /const \{ known: pinnedUnjudged, fresh: freshUnjudged \} = splitUnjudged\(unjudged\);/);
  const tail = WALK.slice(WALK.indexOf('splitUnjudged(unjudged)'));
  assert.match(tail, /if \(pinnedUnjudged\.length\) \{[\s\S]*?console\.log/);
  assert.match(tail, /if \(freshUnjudged\.length\) \{[\s\S]*?process\.exit\(3\);/);
  assert.doesNotMatch(tail.slice(0, tail.indexOf('E2E WALK GREEN')), /if \(unjudged\.length\)/);
});
