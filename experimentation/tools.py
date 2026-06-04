"""Explizite Aktionen – je Szenario eine Funktion, je Funktion eine volle Signatur.

Regel: alles, was die AI entscheiden kann, steht offen in der Signatur. Kein
generischer Dispatcher, kein `model`-String, kein loses data-Dict. Die Wahl der
AI = welche Funktion. Jede Funktion ist 1:1 ein künftiges MCP-Tool.

Eingabe-Constraints stehen als Annotated-Typen direkt in der Signatur (Quelle) –
Pydantic validiert sie zur Laufzeit, FastMCP übernimmt sie ins JSON-Schema.
Feldübergreifende Invarianten (z. B. successes <= trials), die ein Field nicht
ausdrücken kann, werden im Funktionsrumpf geprüft.

Daten rein -> Statistik + Entscheidung raus.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Annotated

from pydantic import Field, validate_call

from .bayesian_ab_models import (
    VariantComparison,
    beta_binomial,
    gamma_poisson,
    normal,
)

# --- wiederverwendbare, eingeschränkte Typen (Quelle für tools UND server) ---
NonNegativeInt = Annotated[int, Field(ge=0)]
PositiveInt = Annotated[int, Field(ge=1)]
NonNegativeFloat = Annotated[float, Field(ge=0)]
PositiveFloat = Annotated[float, Field(gt=0)]
DecisionThreshold = Annotated[float, Field(ge=0.5, le=1.0)]
ObservationList = Annotated[list[float], Field(min_length=2)]


def _decide(comparison: VariantComparison, decision_threshold: float) -> dict:
    comparison_dict = asdict(comparison)
    if comparison.p_b_beats_a >= decision_threshold:
        winning_variant = "B"
    elif comparison.p_b_beats_a <= 1 - decision_threshold:
        winning_variant = "A"
    else:
        winning_variant = None  # noch keine Entscheidung bei dieser Schwelle
    comparison_dict["decision"] = {"winner": winning_variant,
                                   "threshold": decision_threshold,
                                   "p_b_beats_a": comparison.p_b_beats_a}
    return comparison_dict


@validate_call
def ab_test_binary(
    successes_a: NonNegativeInt, trials_a: PositiveInt,
    successes_b: NonNegativeInt, trials_b: PositiveInt,
    prior_a_alpha: PositiveFloat = 1.0, prior_a_beta: PositiveFloat = 1.0,
    prior_b_alpha: PositiveFloat = 1.0, prior_b_beta: PositiveFloat = 1.0,
    decision_threshold: DecisionThreshold = 0.975,
) -> dict:
    """Binäre Messung (Konversion ja/nein). Modell: Beta-Binomial.
    Prior = Beta(alpha, beta); Default (1,1) = uniform/uninformiert."""
    if successes_a > trials_a or successes_b > trials_b:
        raise ValueError("successes darf trials nicht übersteigen.")
    comparison = beta_binomial(successes_a, trials_a, successes_b, trials_b,
                               prior_a=(prior_a_alpha, prior_a_beta),
                               prior_b=(prior_b_alpha, prior_b_beta))
    return _decide(comparison, decision_threshold)


@validate_call
def ab_test_counts(
    count_a: NonNegativeFloat, exposure_a: PositiveFloat,
    count_b: NonNegativeFloat, exposure_b: PositiveFloat,
    prior_a_shape: PositiveFloat = 0.001, prior_a_rate: PositiveFloat = 0.001,
    prior_b_shape: PositiveFloat = 0.001, prior_b_rate: PositiveFloat = 0.001,
    decision_threshold: DecisionThreshold = 0.975,
) -> dict:
    """Zähldaten / Rate (wie oft passiert es). Modell: Gamma-Poisson.
    count = Summe Events, exposure = Anzahl Einheiten/Zeit.
    Prior = Gamma(shape, rate); Default ~ uninformiert."""
    comparison = gamma_poisson(count_a, exposure_a, count_b, exposure_b,
                               prior_a=(prior_a_shape, prior_a_rate),
                               prior_b=(prior_b_shape, prior_b_rate))
    return _decide(comparison, decision_threshold)


@validate_call
def ab_test_continuous(
    values_a: ObservationList, values_b: ObservationList,
    decision_threshold: DecisionThreshold = 0.975,
) -> dict:
    """Kontinuierliche Messung (welcher Wert). Modell: Normal mit Referenz-Prior.
    Ergebnis entspricht dem frequentistischen Welch-Vergleich."""
    comparison = normal(values_a, values_b)
    return _decide(comparison, decision_threshold)
