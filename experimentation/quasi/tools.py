"""Quasi-experimental actions — one function per scenario, one full signature.

Each function maps 1:1 to an MCP tool. Input constraints are Annotated types
validated at runtime by Pydantic; FastMCP picks them up for the JSON schema.
Cross-field invariants are checked in the function body.
"""

from dataclasses import asdict

from pydantic import validate_call

from ..envelope import attach_envelope
from ..types import (
    GroupList,
    OutcomeList,
    PostTreatmentList,
    SignificanceLevel,
)
from .models import difference_in_differences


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
    return attach_envelope(
        'did_analysis',
        {
            'outcome': outcome,
            'group': group,
            'post_treatment': post_treatment,
            'alpha': alpha,
        },
        _decide_quasi(effect, alpha),
    )
