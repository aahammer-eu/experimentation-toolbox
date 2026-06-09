# Experimentation Toolbox

Bayesian experiment evaluation as a standard MCP server. Data in, statistics +
interpreted result out. Works with any MCP-capable model. Built as decision
support for **product analysts**, not statisticians.

Today it evaluates A/B tests with three closed-form (deterministic) Bayesian
models. It is evolving toward broader experiment support — see [`docs/`](docs/)
for the architecture and roadmap.

## Models

- `ab_test_binary` — binary (conversion yes/no) → Beta-Binomial
- `ab_test_counts` — count data / rate → Gamma-Poisson
- `ab_test_continuous` — continuous → Normal (reference prior)

Output, same for all three: P(B > A), expected uplift + credible interval,
expected loss.

## Structure

- `experimentation/` — `bayesian_ab_models.py` (core), `tools.py` (actions),
  `server.py` (MCP server)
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
