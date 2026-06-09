"""MCP server for experiment evaluation.

Standard Model Context Protocol, no custom logic:
- the actions exposed as tools (pure computation, clean inputs):
  three randomized A/B tests + one quasi-experimental Difference-in-Differences

Start (stdio):  python -m experimentation.server
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP
from pydantic import NonNegativeFloat, NonNegativeInt, PositiveFloat, PositiveInt

from . import tools
from .types import (
    DecisionThreshold,
    GroupList,
    ObservationList,
    OutcomeList,
    PostTreatmentList,
    SignificanceLevel,
)

mcp = FastMCP("experimentation")


# ----------------------------------------------------------------- Tools
@mcp.tool()
def ab_test_binary(successes_a: NonNegativeInt, trials_a: PositiveInt,
                   successes_b: NonNegativeInt, trials_b: PositiveInt,
                   prior_a_alpha: PositiveFloat = 1.0, prior_a_beta: PositiveFloat = 1.0,
                   prior_b_alpha: PositiveFloat = 1.0, prior_b_beta: PositiveFloat = 1.0,
                   decision_threshold: DecisionThreshold = 0.975) -> dict:
    """Bayesian A/B test for a BINARY measurement (happens / does not happen,
    e.g. conversion yes/no). Model: Beta-Binomial. Choose when the measurement
    per unit has only two outcomes (0/1). Do NOT choose when counting how often
    something happens."""
    return tools.ab_test_binary(successes_a, trials_a, successes_b, trials_b,
                                prior_a_alpha, prior_a_beta, prior_b_alpha, prior_b_beta,
                                decision_threshold)


@mcp.tool()
def ab_test_counts(count_a: NonNegativeFloat, exposure_a: PositiveFloat,
                   count_b: NonNegativeFloat, exposure_b: PositiveFloat,
                   prior_a_shape: PositiveFloat = 0.001, prior_a_rate: PositiveFloat = 0.001,
                   prior_b_shape: PositiveFloat = 0.001, prior_b_rate: PositiveFloat = 0.001,
                   decision_threshold: DecisionThreshold = 0.975) -> dict:
    """Bayesian A/B test for COUNT DATA / a RATE (how often something happens,
    e.g. events per user or per time period). Model: Gamma-Poisson. count = sum of
    events, exposure = number of units/time. Choose for non-negative integers
    per unit. Do NOT choose for pure yes/no."""
    return tools.ab_test_counts(count_a, exposure_a, count_b, exposure_b,
                                prior_a_shape, prior_a_rate, prior_b_shape, prior_b_rate,
                                decision_threshold)


@mcp.tool()
def ab_test_continuous(values_a: ObservationList, values_b: ObservationList,
                       decision_threshold: DecisionThreshold = 0.975) -> dict:
    """Bayesian A/B test for a CONTINUOUS measurement (what value / how much,
    e.g. revenue per user, time on page). Model: Normal with reference prior;
    result matches the frequentist Welch comparison. Choose for real-valued
    measurements per unit."""
    return tools.ab_test_continuous(values_a, values_b, decision_threshold)


@mcp.tool()
def did_analysis(outcome: OutcomeList, group: GroupList,
                 post_treatment: PostTreatmentList,
                 alpha: SignificanceLevel = 0.05) -> dict:
    """Difference-in-Differences for a QUASI-experiment (no randomization).
    Model: OLS DiD. Choose when a treatment group and a control group are each
    observed BEFORE and AFTER an intervention. Do NOT choose for a randomized A/B
    test — use the ab_test_* tools. Inputs are parallel rows of a two-group pre/post
    panel: outcome (measured value), group (0 = control, 1 = treated), post_treatment
    (false = before, true = after)."""
    return tools.did_analysis(outcome, group, post_treatment, alpha)


if __name__ == "__main__":
    mcp.run()
