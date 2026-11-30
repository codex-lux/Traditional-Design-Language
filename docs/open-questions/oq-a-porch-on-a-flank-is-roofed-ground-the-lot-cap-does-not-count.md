# oq/a-porch-on-a-flank-is-roofed-ground-the-lot-cap-does-not-count — the lot cap is measured without a porch

*Status: OPEN · Raised in: WP-19.1 (30 November 2026)*

**The question.** WP-19.1 draws an entry porch outside the block, on `plan.appendages`. The lot
cap is measured on the built extent, which WP-11.9 ruled is the massing elements, and that ruling
counted a hyphen because *"the hyphen is roofed ground; a building whose covered area overruns its
lot has overrun it"*. A porch is roofed ground too. Is a porch built extent?

**Where it matters.** A porch on the entrance front does not widen the house, so the width cap is
the same either way. A porch on a flank does. `good-04-rambling-porch-farmhouse` places a
`rear-porch` on its east face, 8 ft deep, and its `fits_lot` verdict is taken without those 8 ft.

**What is done today.** `geometry_report.lot_extent.porches` publishes the count and the width the
elements and the porches cover together, beside the cap, with `in_the_built_extent: false`. The cap
and `fits_lot` are unchanged. A terrace is published the same way under `at_grade`, and that one is
ruled: an at-grade unroofed appendage is not built extent.

**What a ruling would settle.** Whether a roofed porch enters `built_extent_width_ft`, and so
whether a house whose flank porch crosses its lot line reads `fits_lot: false`.
