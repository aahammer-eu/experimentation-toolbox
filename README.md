# Experimentation Toolbox

Bayesian A/B test evaluation as a standard MCP server. Data in, statistics +
interpreted result out.

## Structure

- `experimentation/`
  - `bayesian_ab_models.py` — three conjugate Bayesian models (closed-form, deterministic)
  - `tools.py` — three explicit actions (one function = one scenario = one tool)
  - `server.py` — MCP server exposing 3 tools

## Models

- `ab_test_binary` — binary (conversion yes/no) → Beta-Binomial
- `ab_test_counts` — count data / rate → Gamma-Poisson
- `ab_test_continuous` — continuous → Normal (reference prior)

## Start

```
pip install mcp scipy numpy
python -m experimentation.server      # stdio
```
