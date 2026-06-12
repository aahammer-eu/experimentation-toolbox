# Experimentation Toolbox

Bayesian experiment evaluation as a standard MCP server. Data in, statistics +
interpreted result out. Works with any MCP-capable model. Built as decision
support for **product analysts**, not statisticians.

Today it evaluates A/B tests with three closed-form (deterministic) Bayesian
models, runs Difference-in-Differences on non-randomized data (optional
backend), and tracks experiments over time in a local store. It is evolving
toward broader experiment support — see [`docs/`](docs/) for the architecture
and roadmap.

## Analysis tools

- `ab_test_binary` — binary (conversion yes/no) → Beta-Binomial
- `ab_test_counts` — count data / rate → Gamma-Poisson
- `ab_test_continuous` — continuous → Normal (reference prior)
- `did_analysis` — quasi-experiment, two-group pre/post → DiD (requires the
  optional `quasi` extra)

Output, same shape per family: P(B > A), expected uplift + credible interval,
expected loss (A/B); treatment effect + CI + p-value (DiD). Every result also
carries a sealed `envelope` — an integrity-checked string the tracker accepts.

## Experiment tracker

Store experiments and peek at them over time. SQLite (stdlib), path via
`EXPERIMENTATION_DB` (default `~/.experimentation-toolbox/experiments.db`).

- `create_experiment` — register a name + hypothesis, pinned to one analysis tool
- `record_result` — forward an analysis `envelope`; verified on intake, stored
  as the next numbered look (inputs + result + library versions)
- `get_experiment` / `list_experiments` — history and overview

The tracker stores and retrieves; it never computes statistics. Results stay
auditable: stored inputs re-run through the analysis tool reproduce the stored
result.

## Structure

- `experimentation/` — one subpackage per family, each with `models.py` (core) +
  `tools.py` (actions): `bayesian_ab/`, `quasi/`, `tracker/` (`store.py` + `tools.py`).
  Shared top-level: `envelope.py` (sealed results), `types.py`, `server.py` (MCP server)
- `evals/` — promptfoo-based evaluation suite
- `docs/` — architecture, signature model, roadmap

## Start

```
pip install mcp scipy numpy pydantic
python -m experimentation.server      # stdio
```

## Evals (dev)

End-to-end evals check that an LLM picks the right tool and reaches the right
conclusion, complementing `pytest` (which checks the computation). Powered by
[promptfoo](https://promptfoo.dev/) with Mistral as tool-caller and grader.

```
npx promptfoo@latest eval -c evals/promptfooconfig.yaml --env-file .env
npx promptfoo@latest view
```

Requires Node ≤ 24 and a `MISTRAL_API_KEY` in `.env`.

## License

MIT
