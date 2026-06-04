"""Standard-MCP-Server für die A/B-Auswertung.

Nur Bordmittel des Model Context Protocol, keine Sonderlogik:
- 3 Tools -> die Aktionen (reine Berechnung, saubere Inputs)

(Resources + Prompt vorerst entfernt – siehe Hinweis unten.)
Der Server rechnet nur.

Start (stdio):  python -m experimentation.server
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from . import tools
from .tools import (
    DecisionThreshold,
    NonNegativeFloat,
    NonNegativeInt,
    ObservationList,
    PositiveFloat,
    PositiveInt,
)

mcp = FastMCP("ab-test")


# ----------------------------------------------------------------- Tools
@mcp.tool()
def ab_test_binary(successes_a: NonNegativeInt, trials_a: PositiveInt,
                   successes_b: NonNegativeInt, trials_b: PositiveInt,
                   prior_a_alpha: PositiveFloat = 1.0, prior_a_beta: PositiveFloat = 1.0,
                   prior_b_alpha: PositiveFloat = 1.0, prior_b_beta: PositiveFloat = 1.0,
                   decision_threshold: DecisionThreshold = 0.975) -> dict:
    """Bayesianischer A/B-Test für eine BINÄRE Messung (passiert es / passiert es
    nicht, z. B. Konversion ja/nein). Modell: Beta-Binomial. Wählen, wenn die
    Messung pro Einheit nur zwei Auspägungen (0/1) hat. NICHT wählen, wenn gezählt
    wird, wie oft etwas passiert."""
    return tools.ab_test_binary(successes_a, trials_a, successes_b, trials_b,
                                prior_a_alpha, prior_a_beta, prior_b_alpha, prior_b_beta,
                                decision_threshold)


@mcp.tool()
def ab_test_counts(count_a: NonNegativeFloat, exposure_a: PositiveFloat,
                   count_b: NonNegativeFloat, exposure_b: PositiveFloat,
                   prior_a_shape: PositiveFloat = 0.001, prior_a_rate: PositiveFloat = 0.001,
                   prior_b_shape: PositiveFloat = 0.001, prior_b_rate: PositiveFloat = 0.001,
                   decision_threshold: DecisionThreshold = 0.975) -> dict:
    """Bayesianischer A/B-Test für ZÄHLDATEN / eine RATE (wie oft etwas passiert,
    z. B. Events pro Nutzer oder pro Zeit). Modell: Gamma-Poisson. count = Summe
    Events, exposure = Anzahl Einheiten/Zeit. Wählen bei nicht-negativen Ganzzahlen
    pro Einheit. NICHT wählen bei reinem ja/nein."""
    return tools.ab_test_counts(count_a, exposure_a, count_b, exposure_b,
                                prior_a_shape, prior_a_rate, prior_b_shape, prior_b_rate,
                                decision_threshold)


@mcp.tool()
def ab_test_continuous(values_a: ObservationList, values_b: ObservationList,
                       decision_threshold: DecisionThreshold = 0.975) -> dict:
    """Bayesianischer A/B-Test für eine KONTINUIERLICHE Messung (welcher Wert /
    wie viel, z. B. Umsatz pro Nutzer, Verweildauer). Modell: Normal mit
    Referenz-Prior; Ergebnis entspricht dem frequentistischen Welch-Vergleich.
    Wählen bei reellen Messwerten pro Einheit."""
    return tools.ab_test_continuous(values_a, values_b, decision_threshold)


# Hinweis: Resources und Prompt bewusst vorerst entfernt – erst verstehen, wie
# ein Client/Modell sie tatsächlich nutzt, bevor wir sie wieder aufnehmen.
# v1 exponiert nur die drei Tools.


if __name__ == "__main__":
    mcp.run()
