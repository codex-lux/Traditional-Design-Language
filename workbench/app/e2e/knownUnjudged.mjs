/* FIVE COULD-NOT-EVALUATE CHECKS ARE PINNED BY NAME (ruled by Lucas, 30 Nov 2026). Asked whether
   the walk should stay red (exit 3) on these until each gap is closed -- the 16 Oct ruling -- or
   print them and pass, with any NEW unjudged check or any failure still turning it red, he chose
   to pin. This reverses the 16 Oct ruling for these five only. Each is matched on the check's own
   name, the text before its reason, so a reworded reason still matches and a different check
   does not. They are still PRINTED: a pin is not a pass. */
export const KNOWN_UNJUDGED = [
  // the walk's drawable record (good-03) places no stack and no stoop, so neither can be drawn
  'the gable-end stacks are drawn and lie on the plate',
  'the entrance stoop is drawn from the record',
  // the two capitals' records publish no projection; the plates that would supply it are unreachable here
  '⑩ palladio-doric: the capital stands clear of the shaft',
  '⑩ palladio-tuscan: the capital stands clear of the shaft',
  // good-03 states no date of representation, and the caption line is gated on it
  'drawing set: the caption names the face drawn',
];
export function splitUnjudged(list, known = KNOWN_UNJUDGED) {
  const isKnown = (u) => known.some((k) => u === k || u.startsWith(k + ' — ') || u.startsWith(k + ' -- '));
  return { known: list.filter(isKnown), fresh: list.filter((u) => !isKnown(u)) };
}
