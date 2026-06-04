"""MCP server for A/B test evaluation.

Standard Model Context Protocol, no custom logic:
- 3 tools -> the actions (pure computation, clean inputs)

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




if __name__ == "__main__":
    mcp.run()
