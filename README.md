# Experimentation Toolbox

Bayesian A/B test evaluation as a standard MCP server. Data in, statistics +
interpreted result out. Works with any MCP-capable model.

## Structure

- `experimentation/`
  - `bayesian_ab_models.py` — three conjugate Bayesian models (closed-form, deterministic)
  - `tools.py` — three explicit actions (one function = one scenario = one tool)
  - `server.py` — MCP server exposing 3 tools
- `evals/` — promptfoo-based evaluation suite

## Models

- `ab_test_binary` — binary (conversion yes/no) → Beta-Binomial
- `ab_test_counts` — count data / rate → Gamma-Poisson
- `ab_test_continuous` — continuous → Normal (reference prior)

## Start

```
pip install mcp scipy numpy
python -m experimentation.server      # stdio
```

## Evals (dev)

End-to-end evals verify that an LLM picks the right tool and reaches the right
conclusion. Powered by [promptfoo](https://promptfoo.dev/) with
[Mistral](https://mistral.ai/) (`mistral-small-latest`) as both the tool-calling
model and the grader — fast, multilingual, great tool-use support, and easy on
the wallet for iterative eval runs.

```
npx promptfoo@latest eval -c evals/promptfooconfig.yaml --env-file .env
npx promptfoo@latest view
```

Requires Node ≤ 24 and a `MISTRAL_API_KEY` in `.env`
([console.mistral.ai](https://console.mistral.ai/)).

## License

MIT
