# oq/four-styles-inherit-a-recessed-loggia-as-their-porch — a Georgian Revival kit says its porch is carved out of the block

*Status: OPEN · Raised in: WP-19.1 (30 November 2026)*

## What was found

Four styles resolve their `porch_type` slot from `shingle-style`'s kit and do not bind the slot
themselves: `colonial-revival`, `dutch-colonial-revival`, `garrison-revival` and
`georgian-revival`. The resolved record makes `recessed-loggia` and `engaged-under-roof` canonical,
under `shingle-style`'s rule: *"Porches and loggias read as voids carved out of the volume, not as
attached structures."*

`georgian-revival`'s own style record says something else:

- `defining_characteristics`: *"A documented doorcase - pilasters or engaged columns with a full
  entablature and a triangular, segmental, or swan's-neck pediment - scaled to a single door leaf"*
- `distinguished_from`: *"Georgian Revival keeps its entrance emphasis to a doorcase and, at most,
  a one-storey portico."*
- constraint c02: *"Double doors and two-storey porticos are forbidden in this variant."*

So the kit tells a reader that a Georgian Revival house carves its porch out of the block, and
the style says its entrance is a doorcase with at most a one-storey portico in front of it.

Re-derive the four with `build/threshold.py::resolved_slots` over every node: count the nodes
whose canonical `porch_type` set is exactly those two variants and whose slot was written by
`shingle-style`, less `shingle-style` itself.

## Why it is not fixed here

This is OQ 51's delivery through a slot record: a child inherits an ancestor's whole binding. The
template for correcting one is WP-16.2's. Each receiving style binds the slot in its own kit, every
row quotes the style's own record or is marked a judgment, and a dated note names the binding it
replaces. For `georgian-revival` the record supports `entry-portico` as permitted and the two
two-storey variants as forbidden. It does not say which variant is canonical. A doorcase with no
porch at all is `stoop-only`, and choosing that is a judgment nobody has made.

## What it does not affect

WP-19.1 does not read `porch_type` to decide whether a porch stands inside or outside the block.
The room record decides: `rooms/entry-porch.json` puts the porch in front of the door, and a porch
cut into the block is a `loggia`. The kit is read for one thing only, the size of a stoop where
`stoop-only` is a style's one canonical porch type. Six styles are in that state.

## What a ruling would settle

1. Whether each of the four binds `porch_type` itself, on WP-16.2's template.
2. For `georgian-revival`, which variant is canonical: `stoop-only` or `entry-portico`.
