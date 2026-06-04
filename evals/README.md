# Evals (promptfoo)

Happy-case evals for the **AI layer**: given natural language, does the model pick the
right `ab_test_*` tool and reach the right conclusion? Complements pytest (which only
checks the deterministic computation).

## Requirements

- Node ≤ 24 + promptfoo: `npx promptfoo@latest` (no global install needed)
- MCP SDK: `npm install @modelcontextprotocol/sdk`
- Mistral API key: `MISTRAL_API_KEY` in `.env` ([console.mistral.ai](https://console.mistral.ai/))
- The `experimentation` conda env must exist (see `../environment.yml`); adjust the
  Python path in `promptfooconfig.yaml` if needed.

## Run

From the **project root** (so the server can import `experimentation`):

```
npx promptfoo@latest eval -c evals/promptfooconfig.yaml --env-file .env
npx promptfoo@latest view      # results in the browser
```

## What is tested

Three cases, same numbers as in `tests/tools/`, phrased as plain language:

- binary (conversion) -> expects `ab_test_binary`, winner B
- counts (page views, >1 per user) -> expects `ab_test_counts`, winner B
- continuous (revenue per user) -> expects `ab_test_continuous`, winner B

Checked via `llm-rubric`: correct winner **and** correct model class.

## Deliberately not here

Error/edge cases (e.g. successes > trials), ambiguity follow-up questions, and fallback
behavior. That is the next step once the happy cases are stable.
