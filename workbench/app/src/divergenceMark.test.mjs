import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { markBeside, MARK_GAP_EM, MARK_EM } from './sheet/divergenceMark.js';

// A flat label centred in a room; `dimW` is the fitted dimension's width in feet.
const lab = (room, dimW, size = 0.5, turned = false) => ({
  cx: room.x + room.w / 2, turned, dim: { width: dimW, size } });

test('a mark that fits beside the dimension stands beside it', () => {
  const room = { x: 0, y: 0, w: 16, h: 20 };
  const L = lab(room, 6);
  assert.equal(markBeside(L, room, 0.5), 8 + 3 + 0.5 * MARK_GAP_EM);
});

test('a mark that would cross the wall goes to the corner (the 8 ft porch)', () => {
  // the dimension uses nearly the whole width, as it did on the porch the walk convicted
  const room = { x: 0, y: 0, w: 8, h: 35 };
  const L = lab(room, 6.6);
  assert.equal(markBeside(L, room, 0.4), null);
});

test('the test is the mark\'s far edge against the padded wall, exactly', () => {
  const room = { x: 0, y: 0, w: 10, h: 10 }, pad = 0.5, size = 0.5;
  // far edge = cx + dimW/2 + size*(gap+em); wall less pad = cx + 5 - 0.5
  const fits = 2 * (4.5 - size * (MARK_GAP_EM + MARK_EM));
  assert.notEqual(markBeside(lab(room, fits, size), room, pad), null);
  assert.equal(markBeside(lab(room, fits + 0.01, size), room, pad), null);
});

test('a turned label is held to the room\'s height, which its axis runs along', () => {
  const room = { x: 0, y: 0, w: 4, h: 25 };
  const L = lab(room, 6, 0.5, true);
  assert.notEqual(markBeside(L, room, 0.4), null);
  assert.equal(markBeside({ ...L, turned: false }, room, 0.4), null);
});

test('no label or no dimension: no beside position, so the sheet uses the corner', () => {
  assert.equal(markBeside(null, { w: 9, h: 9 }, 0.4), null);
  assert.equal(markBeside({ cx: 4, turned: false, dim: null }, { w: 9, h: 9 }, 0.4), null);
});

test('the sheet draws the mark through this leaf and the corner wherever it returns null', () => {
  const src = readFileSync(new URL('./sheet/Sheet.jsx', import.meta.url), 'utf8');
  assert.match(src, /const besideX = off \? markBeside\(lab, r, labelPad\(wall\)\) : null;/);
  assert.match(src, /\{besideX != null && \(\s*<text x=\{besideX\}/);
  assert.match(src, /\{off && besideX == null && \(/);
  assert.doesNotMatch(src, /lab\.dim\.width \/ 2 \+ lab\.dim\.size \* 0\.45/);
});
