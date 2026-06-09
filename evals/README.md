# Evals (promptfoo)

Happy-case evals for the **AI layer**: given natural language, does the model pick the
right tool (an `ab_test_*` model, or `did_analysis` for a quasi-experiment) and reach
the right conclusion? Complements pytest (which only checks the computation).

Test cases are split by topic, mirroring `tests/`:

- `tests/bayesian_ab.yaml` — randomized A/B cases
- `tests/quasi.yaml` — quasi-experimental Difference-in-Differences cases

`promptfooconfig.yaml` (provider + MCP server) references both via `file://`.

## Requirements

- Node ≤ 24 + promptfoo: `npx promptfoo@latest` (no global install needed)
- MCP SDK: `npm install @modelcontextprotocol/sdk`
- Mistral API key: `MISTRAL_API_KEY` in `.env` ([console.mistral.ai](https://console.mistral.ai/))
- The `experimentation` conda env must exist (see `../environment.yml`); adjust the
  Python path in `promptfooconfig.yaml` if needed. The DiD cases call `did_analysis`,
  which needs `causalpy` in that env (it is in `environment.yml`).

## Run

From the **project root** (so the server can import `experimentation`):

```
npx promptfoo@latest eval -c evals/promptfooconfig.yaml --env-file .env
npx promptfoo@latest view      # results in the browser
```

## What is tested

A/B (`tests/bayesian_ab.yaml`), same numbers as in `tests/bayesian_ab/`:

- binary (conversion) -> expects `ab_test_binary`, winner B
- counts (page views, >1 per user) -> expects `ab_test_counts`, winner B
- continuous (revenue per user) -> expects `ab_test_continuous`, winner B

Quasi-experimental DiD (`tests/quasi.yaml`):

- non-randomized pre/post panel with a real treatment effect -> expects `did_analysis`,
  positive significant causal effect
- parallel pre/post change (shared trend only) -> expects `did_analysis`, no significant
  effect

Checked via `llm-rubric`: correct tool/method class **and** correct conclusion. The DiD
cases also probe the selection boundary — the model must NOT route a non-randomized
pre/post case to an `ab_test_*` tool.

## Deliberately not here

Error/edge cases (e.g. successes > trials), ambiguity follow-up questions, and fallback
behavior. That is the next step once the happy cases are stable.
