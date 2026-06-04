# Working rules for this project

Coding conventions for this codebase. Append freely.
(This file is about coding support — not about how the MCP server's AI should behave.)

**Project language is English** — all code, comments, docstrings, docs, and config.

## Naming

- Use **domain-specific names**, never generic ones. `bayesian_ab_models` not `engine`,
  `VariantComparison` not `Result`, `comparison` not `data`/`tmp`/`res`.
- Use **long, descriptive variable names**. No 1–2 letter names (`posterior_draws_a`,
  not `da`). Spell out parameters (`standard_deviation`, not `std`).
- Keep every name at the **smallest sensible scope**. Import the specific symbols you
  use, not a whole module namespace.

## Types & outputs

- Prefer **typed, structured outputs** (dataclasses) over loose dicts.
- Keep the **output shape uniform** across cases/tools (e.g. same `VariantSummary`
  fields for every model; absent ones are `None`).
- Put **input constraints in the signature** via `Annotated` + Pydantic `Field`
  (positivity, ranges, min length). Define reusable constrained types once and share
  them between the action layer and the MCP server.
- **Cross-field invariants** that a single `Field` can't express (e.g. `successes <= trials`)
  go in the function body as an explicit check.

## Architecture

- **Tools are the public access layer.** Mirroring effort in the server is accepted;
  less strict signatures and documentation toward the tool implementations is OK.
- **Deterministic core.** The math is fixed, tested, and decides nothing on its own.
  Keep parsing, formatting, and dispatch out of the core.
- **Deterministic helpers return facts + violations; they don't make the decision.**
  Use them only where they are easy and testable.
- **One function per scenario, one full signature per function.** No generic dispatcher,
  no `model` string + loose `data` dict.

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
- Include a **verification step** for non-trivial work (run the suite, check numerically).
- Keep eval/LLM-behavior tests (promptfoo) separate from deterministic pytest.

## Scope & process

- **Keep it minimal. Cut scope ruthlessly.** Maintain an explicit "not in v1" list.
- Prefer the **standard tools of a framework** over custom mechanics (e.g. plain MCP
  primitives; `server.py`, no `mcp_` prefixes).
- **Comments explain the non-obvious** (why a value, why a formula). No leftover
  `#Q` scratch notes.

## Communication style

- Be concise and direct; cut filler. Point out weaknesses, blind spots, and trade-offs
  neutrally. Don't over-format.
