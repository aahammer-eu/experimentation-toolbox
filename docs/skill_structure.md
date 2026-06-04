# Skill Structure (meta)

How we describe a skill. Think of it like a function: clear edges, a process in
the middle. Short on purpose.

## Sections

- **Trigger** — when the skill runs. For now: explicit call only.
- **Input** — what it consumes. Format-free; the AI maps it.
- **Output** — what it returns. Stable shape, independent of the path taken.
- **Process** — three implicit jobs (separable to describe, mixable to run):
  1. *Input resolution* — figure out / complete the inputs needed.
  2. *Feedback / question interaction* — confirm the ambiguous-and-consequential bits.
  3. *Action / decision* — run the deterministic core, decide, render.
- **Invariants / behavior** — rules that always hold (e.g. call the core once;
  on failure return the reason, don't retry-hack; never decide inside the deterministic core).
- **Examples** — a few worked cases, including at least one fallback.

## Scenarios

A skill covers several use cases. Inputs are not one fixed contract:

- Some inputs are **fixed** — required in every scenario.
- Inputs split into **scenarios** — some need special sauce, some share inputs.
- Some parameters are **optional** (defaults, overridable).

Each scenario is its own *mapping contract*: the set of inputs that scenario
needs to be executable.

## The core job

Whatever the scenario, the main job is the same: **identify which input is
already here, and which is still needed to fulfill any of the downstream mapping
contracts.** Resolution is contract-matching — find the scenario whose input
contract the available data can satisfy (after questions/assumptions), or fall
back honestly if none matches.

## The handover line

The function signature is the freeze point: left of it = the fuzzy assumption
process (non-deterministic, the AI's judgment); right of it = the deterministic
core that decides nothing. Only resolved *values* cross the line; the *why*
(mode, basis, confidence) stays in context. Keep the signature the narrowest
set the core actually needs.
