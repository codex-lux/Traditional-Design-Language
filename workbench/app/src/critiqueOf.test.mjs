import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { critiqueOf, ownFindings, OF_WORDS, SAME, OTHER, UNKNOWN } from './critiqueOf.js';

test('one placement, another, or no way to tell -- and the third is never the first', () => {
  assert.equal(critiqueOf('abc', 'abc'), SAME);
  assert.equal(critiqueOf('abc', 'abd'), OTHER);
  assert.equal(critiqueOf(null, 'abc'), UNKNOWN);
  assert.equal(critiqueOf('abc', undefined), UNKNOWN);
  assert.equal(critiqueOf(null, null), UNKNOWN);     // two absences are not one placement
});

test('each answer has its own sentence, and only SAME says the rows carry their class', () => {
  assert.equal(new Set([OF_WORDS[SAME], OF_WORDS[OTHER], OF_WORDS[UNKNOWN]]).size, 3);
  assert.match(OF_WORDS[SAME], /each finding row carries its class/);
  assert.doesNotMatch(OF_WORDS[OTHER], /each finding row carries its class/);
  assert.match(OF_WORDS[OTHER], /not the one the sheet draws/);
  assert.match(OF_WORDS[UNKNOWN], /cannot be told/);
});

test('the critique counts what it classes: every severity but info', () => {
  assert.equal(ownFindings({ fatal: 2, serious: 30, minor: 49, info: 12 }), 81);
  assert.equal(ownFindings({ info: 4 }), 0);
  assert.equal(ownFindings(null), null);
  assert.equal(ownFindings(undefined), null);
});

test('the panel reads both answers from the leaf and publishes them for the walk', () => {
  const src = readFileSync(new URL('./surfaces/PlanWorkbench.jsx', import.meta.url), 'utf8');
  assert.match(src, /rooms: res\.rooms_digest \|\| null,/);
  assert.match(src, /own: ownFindings\(res\.check_summary\?\.counts\),/);
  assert.match(src, /data-critique-of=\{critiqueOf\(assessment\.rooms, placement\?\.rooms_digest\)\}/);
  assert.match(src, /OF_WORDS\[critiqueOf\(assessment\.rooms, placement\?\.rooms_digest\)\]/);
  assert.doesNotMatch(src, /the solve cache makes the critique's placement the\s+sheet's/);
});
