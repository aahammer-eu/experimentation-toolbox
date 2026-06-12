"""Explicit actions - one function per scenario, one full signature per function.

Each function maps 1:1 to an MCP tool. Input constraints are Annotated types
validated at runtime by Pydantic; FastMCP picks them up for the JSON schema.
Cross-field invariants (e.g. successes <= trials) are checked in the function body.

Data in -> statistics + decision out.

Bayesian A/B test functions and Quasi-experimental actions combined in one module.
"""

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
from .envelope import seal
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
        winning_variant = 'B'
    elif comparison.p_b_beats_a <= 1 - decision_threshold:
        winning_variant = 'A'
    else:
        winning_variant = None  # no decision at this threshold
    comparison_dict['decision'] = {
        'winner': winning_variant,
        'threshold': decision_threshold,
        'p_b_beats_a': comparison.p_b_beats_a,
    }
    return comparison_dict


def _with_envelope(tool_name: str, tool_inputs: dict, result: dict) -> dict:
    # Seal BEFORE attaching: the envelope's result must not contain the envelope.
    result['envelope'] = seal(tool_name, tool_inputs, result)
    return result


@validate_call
def ab_test_binary(
    successes_a: NonNegativeInt,
    trials_a: PositiveInt,
    successes_b: NonNegativeInt,
    trials_b: PositiveInt,
    prior_a_alpha: PositiveFloat = 1.0,
    prior_a_beta: PositiveFloat = 1.0,
    prior_b_alpha: PositiveFloat = 1.0,
    prior_b_beta: PositiveFloat = 1.0,
    decision_threshold: DecisionThreshold = 0.975,
) -> dict:
    """Bayesian A/B test for a BINARY measurement (happens / does not happen,
    e.g. conversion yes/no). Model: Beta-Binomial. Choose when the measurement
    per unit has only two outcomes (0/1). Do NOT choose when counting how often
    something happens. Prior = Beta(alpha, beta); default (1,1) = uniform."""
    if successes_a > trials_a or successes_b > trials_b:
        raise ValueError('successes must not exceed trials.')
    comparison = beta_binomial(
        successes_a,
        trials_a,
        successes_b,
        trials_b,
        prior_a=(prior_a_alpha, prior_a_beta),
        prior_b=(prior_b_alpha, prior_b_beta),
    )
    return _with_envelope(
        'ab_test_binary',
        {
            'successes_a': successes_a,
            'trials_a': trials_a,
            'successes_b': successes_b,
            'trials_b': trials_b,
            'prior_a_alpha': prior_a_alpha,
            'prior_a_beta': prior_a_beta,
            'prior_b_alpha': prior_b_alpha,
            'prior_b_beta': prior_b_beta,
            'decision_threshold': decision_threshold,
        },
        _decide(comparison, decision_threshold),
    )


@validate_call
def ab_test_counts(
    count_a: NonNegativeFloat,
    exposure_a: PositiveFloat,
    count_b: NonNegativeFloat,
    exposure_b: PositiveFloat,
    prior_a_shape: PositiveFloat = 0.001,
    prior_a_rate: PositiveFloat = 0.001,
    prior_b_shape: PositiveFloat = 0.001,
    prior_b_rate: PositiveFloat = 0.001,
    decision_threshold: DecisionThreshold = 0.975,
) -> dict:
    """Bayesian A/B test for COUNT DATA / a RATE (how often something happens,
    e.g. events per user or per time period). Model: Gamma-Poisson. count = sum
    of events, exposure = number of units/time. Choose for non-negative integers
    per unit. Do NOT choose for pure yes/no.
    Prior = Gamma(shape, rate); default ~ uninformative."""
    comparison = gamma_poisson(
        count_a,
        exposure_a,
        count_b,
        exposure_b,
        prior_a=(prior_a_shape, prior_a_rate),
        prior_b=(prior_b_shape, prior_b_rate),
    )
    return _with_envelope(
        'ab_test_counts',
        {
            'count_a': count_a,
            'exposure_a': exposure_a,
            'count_b': count_b,
            'exposure_b': exposure_b,
            'prior_a_shape': prior_a_shape,
            'prior_a_rate': prior_a_rate,
            'prior_b_shape': prior_b_shape,
            'prior_b_rate': prior_b_rate,
            'decision_threshold': decision_threshold,
        },
        _decide(comparison, decision_threshold),
    )


@validate_call
def ab_test_continuous(
    values_a: ObservationList,
    values_b: ObservationList,
    decision_threshold: DecisionThreshold = 0.975,
) -> dict:
    """Bayesian A/B test for a CONTINUOUS measurement (what value / how much,
    e.g. revenue per user, time on page). Model: Normal with reference prior;
    result matches the frequentist Welch comparison. Choose for real-valued
    measurements per unit."""
    comparison = normal(values_a, values_b)
    return _with_envelope(
        'ab_test_continuous',
        {
            'values_a': values_a,
            'values_b': values_b,
            'decision_threshold': decision_threshold,
        },
        _decide(comparison, decision_threshold),
    )


def _decide_quasi(effect, alpha: float) -> dict:
    lower, upper = effect.ci
    significant = lower > 0.0 or upper < 0.0  # the (1 - alpha) CI excludes zero
    if not significant:
        direction = None
    elif effect.att > 0.0:
        direction = 'increase'
    else:
        direction = 'decrease'
    result = asdict(effect)
    result['ci'] = [lower, upper]
    result['decision'] = {
        'significant': significant,
        'direction': direction,
        'alpha': alpha,
    }
    return result


@validate_call
def did_analysis(
    outcome: OutcomeList,
    group: GroupList,
    post_treatment: PostTreatmentList,
    alpha: SignificanceLevel = 0.05,
) -> dict:
    """Difference-in-Differences for a QUASI-experiment (no randomization, OLS).

    Choose when a treatment group and a control group are each observed BEFORE and
    AFTER an intervention. Do NOT choose for a randomized A/B test — use the
    ab_test_* tools. Two-group pre/post panel as parallel rows: `outcome` (measured
    value), `group` (0 = control, 1 = treated), `post_treatment` (False = before,
    True = after). Returns the treatment effect, its (1 - alpha) confidence
    interval, the p-value, and a decision (significant if the interval excludes
    zero)."""

    if not (len(outcome) == len(group) == len(post_treatment)):
        raise ValueError('outcome, group and post_treatment must have equal length.')
    if set(group) != {0, 1}:
        raise ValueError('group must be dummy coded with both 0 (control) and 1 (treated) present.')
    if set(post_treatment) != {False, True}:
        raise ValueError('post_treatment must contain both pre (False) and post (True) observations.')
    populated_cells = {(g, p) for g, p in zip(group, post_treatment, strict=True)}
    if len(populated_cells) != 4:
        raise ValueError(
            'Each (group, period) cell must have at least one observation '
            '(a complete 2x2 design); otherwise the DiD effect is unidentified.'
        )

    effect = difference_in_differences(outcome, group, post_treatment, alpha=alpha)
    return _with_envelope(
        'did_analysis',
        {
            'outcome': outcome,
            'group': group,
            'post_treatment': post_treatment,
            'alpha': alpha,
        },
        _decide_quasi(effect, alpha),
    )
