# Experimentation Toolbox

Bayesianische A/B-Auswertung als Standard-MCP-Server. Daten rein, Statistik +
interpretierte Aussage raus.

## Struktur

- `experimentation/` — der Code
  - `bayesian_ab_models.py` — die drei konjugierten Bayes-Modelle (closed-form, deterministisch)
  - `tools.py` — die drei expliziten Aktionen (eine Funktion = ein Szenario = ein Tool)
  - `server.py` — MCP-Server: 3 Tools, 2 Resources, 1 Prompt (Bordmittel, keine Sonderlogik)
- `docs/` — interne Notizen / Denk-Historie (nicht Teil des MCP-Servers)

## Modelle

- `ab_test_binary` — binär (Konversion ja/nein) → Beta-Binomial
- `ab_test_counts` — Zähldaten / Rate → Gamma-Poisson
- `ab_test_continuous` — kontinuierlich → Normal (Referenz-Prior)

## Start

```
pip install mcp scipy numpy
python -m experimentation.server      # stdio
```
