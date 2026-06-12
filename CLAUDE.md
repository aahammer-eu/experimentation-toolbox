# Working rules for this project

Coding conventions for this codebase. Append freely.
(This file is about coding support — not about how the MCP server's AI should behave.)

**Project language is English** — all code, comments, docstrings, docs, config, and
file names. No exceptions; translate, don't append.

## What this project is

Decision support for **product analysts** (not statisticians, not engineers) running
and interpreting experiments. The analyst describes a situation in plain language; the
AI agent resolves the assumptions, picks and parametrises a model, and returns an
interpreted answer. The statistical core is pure and decides nothing.

The project is **evolving past its MVP**, along four expansion axes. Keep the
core discipline — pure, no AI, no state, decides nothing — as the surface widens:

- **Probabilistic** — PyMC backend for non-conjugate models (beyond the conjugate MVP).
- **Quasi-experimentation** — causal estimators (DiD via CausalPy) for non-randomized data.
- **Statefulness** — a separate experiment tracker (own API + storage). *v1 shipped.*
- **Agent guidance** — signature resolution, assumption tracing, guided flow.

Status (shipped vs next vs roadmap) is tracked in `README.md` and `docs/`. When you
change what is built, update the status there in the same change — stale status is the
contradiction we most want to avoid.

## Architecture (layers)

Each layer has one responsibility; do not let them bleed.

1. **Statistical core** — pure math, one or more backends. Knows no AI, no state. Data +
   model config in → posterior / effect out. Decides nothing. Deterministic where it can
   be (conjugate, closed-form); reproducible under a fixed seed where it samples (PyMC) or
   estimates causally. Determinism is a property of a backend, not of the layer.
2. **Tools / action layer** — one function per scenario, one full typed signature. The
   public access surface.
3. **Transport** — the MCP server.
4. **Agent guidance** *(roadmap)* — signature resolution, assumption trace, confirm-loop,
   output modes, fallback.
5. **State** *(roadmap)* — the experiment tracker, a separate component/deployable.

## Naming

- Use **domain-specific names**, never generic ones. `bayesian_ab_models` not `engine`,
  `VariantComparison` not `Result`, `comparison` not `data`/`tmp`/`res`.
- Use **long, descriptive variable names**. No 1–2 letter names (`posterior_draws_a`,
  not `da`). Spell out parameters (`standard_deviation`, not `std`).
- Keep every name at the **smallest sensible scope**. Import the specific symbols you
  use, not a whole module namespace.

## Types & outputs

- Prefer **typed, structured outputs** (dataclasses) over loose dicts.
- Keep the **output shape uniform _within an estimator family_** (e.g. same
  `VariantComparison`/`VariantSummary` fields for every A/B model; absent ones are `None`).
  A different family with a different estimand (causal effects, non-conjugate posteriors)
  gets its **own** uniform shape — do not contort `VariantComparison` to fit it.
- Put **input constraints in the signature** via `Annotated` + Pydantic `Field`
  (positivity, ranges, min length). Define reusable constrained types once and share
  them between the action layer and the MCP server.
- **Cross-field invariants** that a single `Field` can't express (e.g. `successes <= trials`,
  required columns present in a panel) go in the function body as an explicit check.

## Architecture rules

- **Tools are the public access layer; the server registers them directly.**
  `server.py` is pure registration (`mcp.tool()(tools.x)`) — no wrapper functions,
  no mirrored signatures or docstrings. Name, signature, type constraints, and the
  agent-facing docstring are read from the action layer, the single source of truth.
- **Statistical core (manifold).** The math is tested and decides nothing on its own.
  Keep parsing, formatting, and dispatch out of the core. The conjugate models are
  deterministic/closed-form; PyMC and causal backends are reproducible under a fixed seed,
  not closed-form — they still belong in the core (pure, stateless, decide nothing), and
  their tests assert within tolerance / under a seed rather than exact equality.
- **Docstrings live in one layer; the core stays slim.** Core/model functions get a
  one-or-two-line docstring on the model/math only (like `beta_binomial`). The
  agent-facing usage documentation ("use when / do NOT use when", input semantics)
  lives on the action-layer functions — it becomes the MCP tool description via
  direct registration — and is not duplicated down into the core or up into the
  server. Non-obvious implementation notes in the core go in inline comments, not
  the docstring.
- **Deterministic helpers return facts + violations; they don't make the decision.**
  Use them only where they are easy and testable.
- **One function per scenario, one full signature per function.** No generic dispatcher,
  no `model` string + loose `data` dict, no `dataset`-name-or-`data`-dict dual input.
- **New estimator families get their own subpackage**, mirroring the core/action split
  (e.g. `quasi/models.py` + `quasi/tools.py`, like `bayesian_ab/` and `tracker/`), not
  new functions bolted into existing files. Shared, family-neutral modules
  (`envelope.py`, `types.py`, `server.py`) stay top-level. `tests/` mirrors the same
  family layout.

## Dependencies

- **Base install stays light**: `mcp scipy numpy pydantic`. The conjugate core never
  imports a sampler framework.
- **Heavy backends are optional extras, lazy-imported.** PyMC (probabilistic) and
  CausalPy (quasi-experimentation) go in `[project.optional-dependencies]` and are
  imported inside the tool, so launching the base server and running the base test
  suite never require them.

## State (tracker — v1 shipped)

- The experiment tracker is a **separate component** with its own API + storage
  (`tracker/store.py` storage layer + `tracker/tools.py` actions, SQLite via stdlib).
  It never lives in the pure core. It is mounted into the **same MCP server** for now;
  the separate deployable stays on the roadmap.
- **The tracker never computes statistics and never aggregates.** Analysis happens in
  the analysis tools; each recorded look is a self-contained snapshot of
  cumulative-to-date inputs supplied by the agent.
- **Results enter storage only via sealed envelopes** (`envelope.py`): canonical JSON +
  SHA-256 + base64, emitted by every analysis tool, verified on intake. The agent
  forwards the envelope as one opaque string — transcription errors fail detectably.
- **Store inputs, not just outputs.** Persist data + model choice + priors + library
  versions so any result can be re-derived; treat stored results as auditable cache.
- **DB path is explicit** (`EXPERIMENTATION_DB`, default
  `~/.experimentation-toolbox/experiments.db`) — stdio servers have no reliable cwd.
  Tracker tests override it via `monkeypatch` + `tmp_path` (autouse fixture).

## Agent guidance (roadmap)

- Guidance is **markdown / instructions**, never statistics. Keep all math in tools.
- **One source of truth.** Serve the same guidance cross-model as MCP prompts/resources
  and as Claude skills; do not let the two copies drift.

## Statistics defaults

- **Bayes-first.** Frequentist is additive/later, not the core.
- **Uninformative/weak priors by default** for pure randomized experiments — an
  experiment should measure unbiased. Informative priors only on the control, only at
  low power, and made transparent.

## Tests

- Use pytest. **One test file per tool/unit.**
- Cover **success, error, and edge cases**. Edge = statistical boundaries
  (0 or all successes, zero events, identical variants, p exactly at the threshold,
  zero-variance continuous input).
- `pytest.raises(...)` IS the assertion for error cases; no extra `assert` needed.
- Tools that depend on an **optional backend** guard their test module with
  `pytest.importorskip(...)`, so the base suite stays green without the heavy deps.
- Include a **verification step** for non-trivial work (run the suite, check numerically).
- Keep eval/LLM-behavior tests (promptfoo) separate from deterministic pytest.

## Scope & process

- **Keep it minimal. Cut scope ruthlessly.** Maintain an explicit **"not yet" list per
  layer** (in `docs/`), not a single frozen "v1" list — the project moves, the list moves
  with it.
- Prefer the **standard tools of a framework** over custom mechanics (e.g. plain MCP
  primitives; `server.py`, no `mcp_` prefixes).
- **Comments explain the non-obvious** (why a value, why a formula). No leftover
  `#Q` scratch notes.

## README & docs discipline

- **The README describes what the project IS right now** — the current shipped product —
  and stays small. It is not a roadmap and not a wishlist. When the build changes, update
  the README to the new current state; the project grows by evolution, so the README is
  rewritten to match reality, never accreted.
- **Vision, architecture, and roadmap live in `docs/`**, not the README. The README may
  point to `docs/` for direction in one line, no more.
- Describe the current solution plainly (today: closed-form, deterministic A/B models)
  without making any one property the headline — it will change as backends are added.

## Communication style

- Be concise and direct; cut filler. Point out weaknesses, blind spots, and trade-offs
  neutrally. Don't over-format.
