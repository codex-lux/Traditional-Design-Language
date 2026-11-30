/* Where the ∗ goes, on the bench sheet.

   The ∗ says a room is DRAWN at a size its own record does not declare. It sits BESIDE the
   fitted dimension string and never inside it, because a mark added to the string shrinks the
   fit until the dimension drops out of every narrow room (Sheet.jsx says why).

   Beside the dimension is not always inside the room. The fitter fits the NAME and the
   DIMENSION to the room and knows nothing of the mark, so where the dimension uses nearly the
   whole width the mark lands past the wall. e2e/walk.mjs measured it on an 8 ft porch, 30 Nov
   2026: "no room label leaves the room it names -- Porch". Shrinking the dimension to make room
   would be the defect the comment above forbids, so a mark that does not fit beside the
   dimension goes to the room's corner, which is where the sheet already puts it for a room too
   small to carry a dimension at all.

   A leaf, with no React and no measuring canvas: the decision is arithmetic on what the fitter
   already returned, so `node --test` can hold it. */

export const MARK_GAP_EM = 0.45;   // the space between the dimension and the mark
// The glyph's advance, generously. U+2217 is in neither face the sheet names (CLAUDE.md), so a
// browser draws it from a fallback face and its width is not known here. 0.6 em is wider than
// an asterisk operator in any common serif; erring wide sends a mark to the corner that might
// have fitted, and erring narrow draws one through the wall.
export const MARK_EM = 0.6;

/* The x of the mark beside the dimension, in the label's own frame, or null where it would
   leave the room. `lab` is Sheet.jsx's roomLabel(): cx is the room's centre and, for a turned
   label, the frame is rotated about that centre, so the label's axis runs along the room's
   height. `pad` is the same inset the fitter took from each wall. */
export function markBeside(lab, room, pad) {
  if (!lab || !lab.dim) return null;
  const along = lab.turned ? room.h : room.w;
  const x = lab.cx + lab.dim.width / 2 + lab.dim.size * MARK_GAP_EM;
  const right = x + lab.dim.size * MARK_EM;
  return right <= lab.cx + along / 2 - pad ? x : null;
}
