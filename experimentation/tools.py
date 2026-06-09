"""Explicit actions – one function per scenario, one full signature per function.

Each function maps 1:1 to an MCP tool. Input constraints are Annotated types
validated at runtime by Pydantic; FastMCP picks them up for the JSON schema.
Cross-field invariants (e.g. successes <= trials) are checked in the function body.

Data in -> statistics + decision out.

Bayesian A/B test functions and Quasi-experimental actions combined in one module.
"""
from __future__ import annotations

from dataclasses import asdict

from pydantic import (
    NonNegativeFloat,
    NonNegativeInt,
    PositiveFloat,
    PositiveInt,
    validate_call,
)

from .bayesian_ab_models import (
    VariantComparison,
    beta_binomial,
    gamma_poisson,
    normal,
)
from .quasi_models import difference_in_differences
from .types import (
    DecisionThreshold,
    GroupList,
    ObservationList,
    OutcomeList,
    PostTreatmentList,
    SignificanceLevel,
)


def _decide(comparison: VariantComparison, decision_threshold: float) -> dict:
    comparison_dict = asdict(comparison)
    if comparison.p_b_beats_a >= decision_threshold:
        winning_variant = "B"
    elif comparison.p_b_beats_a <= 1 - decision_threshold:
        winning_variant = "A"
    else:
        winning_variant = None  # no decision at this threshold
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
    """Binary measurement (conversion yes/no). Model: Beta-Binomial.
    Prior = Beta(alpha, beta); default (1,1) = uniform/uninformative."""
    if successes_a > trials_a or successes_b > trials_b:
        raise ValueError("successes must not exceed trials.")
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
    """Count data / rate (how often it happens). Model: Gamma-Poisson.
    count = sum of events, exposure = number of units/time.
    Prior = Gamma(shape, rate); default ~ uninformative."""
    comparison = gamma_poisson(count_a, exposure_a, count_b, exposure_b,
                               prior_a=(prior_a_shape, prior_a_rate),
                               prior_b=(prior_b_shape, prior_b_rate))
    return _decide(comparison, decision_threshold)


@validate_call
def ab_test_continuous(
    values_a: ObservationList, values_b: ObservationList,
    decision_threshold: DecisionThreshold = 0.975,
) -> dict:
    """Continuous measurement (what value). Model: Normal with reference prior.
    Result matches the frequentist Welch comparison."""
    comparison = normal(values_a, values_b)
    return _decide(comparison, decision_threshold)


def _decide_quasi(effect, alpha: float) -> dict:
    lower, upper = effect.ci
    significant = lower > 0.0 or upper < 0.0  # the (1 - alpha) CI excludes zero
    if not significant:
        direction = None
    elif effect.att > 0.0:
        direction = "increase"
    else:
        direction = "decrease"
    result = asdict(effect)
    result["ci"] = [lower, upper]
    result["decision"] = {
        "significant": significant,
        "direction": direction,
        "alpha": alpha,
    }
    return result


@validate_call
def did_analysis(
    outcome: OutcomeList,
    group: GroupList,
    post_treatment: PostTreatmentList,
    alpha: SignificanceLevel = 0.05,
) -> dict:
    """Difference-in-Differences (quasi-experiment, OLS).

    Two-group pre/post panel as parallel rows: `outcome` (measured value), `group`
    (0 = control, 1 = treated), `post_treatment` (False = before, True = after).
    Returns the treatment effect, its (1 - alpha) confidence interval, the p-value,
    and a decision (significant if the interval excludes zero)."""
    
    if not (len(outcome) == len(group) == len(post_treatment)):
        raise ValueError("outcome, group and post_treatment must have equal length.")
    if set(group) != {0, 1}:
        raise ValueError(
            "group must be dummy coded with both 0 (control) and 1 (treated) present."
        )
    if set(post_treatment) != {False, True}:
        raise ValueError(
            "post_treatment must contain both pre (False) and post (True) observations."
        )
    populated_cells = {(g, p) for g, p in zip(group, post_treatment)}
    if len(populated_cells) != 4:
        raise ValueError(
            "Each (group, period) cell must have at least one observation "
            "(a complete 2x2 design); otherwise the DiD effect is unidentified."
        )

    effect = difference_in_differences(outcome, group, post_treatment, alpha=alpha)
    return _decide_quasi(effect, alpha)
