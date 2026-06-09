"""Quasi-experimental models — Difference-in-Differences (OLS).

Its own estimator family, separate from the conjugate A/B models. The output shape
(`TreatmentEffect`) is uniform *within this family* and deliberately not
`VariantComparison`: the estimand is a single treatment effect, not a two-variant
comparison.

Closed-form OLS DiD: the treatment effect is the `group * post_treatment`
interaction coefficient; the confidence interval and p-value are analytic (t-based,
from the residual standard error), so the result is deterministic.

The causalpy backend (and its pandas/pymc stack) is imported lazily inside the
function — importing this module never requires the optional dependency.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence


@dataclass
class TreatmentEffect:
    """Causal effect estimate — uniform shape across the quasi-experimental family.

    `att` is the average treatment effect on the treated (the DiD interaction
    coefficient under the parallel-trends assumption). `ci` is the (1 - alpha)
    confidence interval on that effect.
    """
    model: str
    att: float
    ci: tuple[float, float]
    alpha: float
    p_value: float
    n_observations: int
    n_groups: int


def difference_in_differences(
    outcome: Sequence[float],
    group: Sequence[int],
    post_treatment: Sequence[bool],
    alpha: float = 0.05,
) -> TreatmentEffect:
    """OLS Difference-in-Differences. The treatment effect is the group*post_treatment
    interaction coefficient; CI and p-value are analytic (t-based, residual SE)."""
    import causalpy
    import numpy as np
    import pandas as pd
    from causalpy.skl_models import create_causalpy_compatible_class
    from scipy.stats import t as student_t
    from sklearn.linear_model import LinearRegression

    panel = pd.DataFrame(
        {
            "outcome": list(outcome),
            "group": list(group),
            "post_treatment": list(post_treatment),
            # two-period DiD: time == post/pre period
            "time": [1 if is_post else 0 for is_post in post_treatment],
            # required by causalpy for plotting only; not in the formula
            "unit": range(len(outcome)),
        }
    )

    # OLS backend (scikit-learn LinearRegression wrapped for causalpy) -> deterministic.
    ols_model = create_causalpy_compatible_class(LinearRegression)()
    experiment = causalpy.DifferenceInDifferences(
        panel,
        formula="outcome ~ 1 + group * post_treatment",
        time_variable_name="time",
        group_variable_name="group",
        post_treatment_variable_name="post_treatment",
        model=ols_model,
    )

    # Inference is ours, not causalpy's: analytic t-based CI + p-value for the
    # interaction coefficient, from the OLS residual standard error. This keeps the
    # tool deterministic and independent of any particular causalpy reporting API.
    treatment_effect = float(experiment.causal_impact)

    design_matrix = np.asarray(experiment.X)
    response = np.asarray(experiment.y).ravel()
    predicted = np.asarray(experiment.model.predict(experiment.X)).ravel()
    residuals = response - predicted
    n_observations, n_parameters = design_matrix.shape
    degrees_of_freedom = n_observations - n_parameters
    mean_squared_error = float(np.mean(residuals ** 2))

    interaction_index = next(
        index for index, label in enumerate(experiment.labels)
        if "group" in label and "post_treatment" in label and ":" in label
    )
    xtx_inverse = np.linalg.inv(design_matrix.T @ design_matrix)
    standard_error = float(
        np.sqrt(mean_squared_error * xtx_inverse[interaction_index, interaction_index])
    )

    t_critical = float(student_t.ppf(1 - alpha / 2, df=degrees_of_freedom))
    confidence_interval = (
        treatment_effect - t_critical * standard_error,
        treatment_effect + t_critical * standard_error,
    )
    t_statistic = treatment_effect / standard_error if standard_error > 0 else 0.0
    p_value = float(2 * (1 - student_t.cdf(abs(t_statistic), df=degrees_of_freedom)))

    return TreatmentEffect(
        model="did_ols",
        att=treatment_effect,
        ci=confidence_interval,
        alpha=alpha,
        p_value=p_value,
        n_observations=int(n_observations),
        n_groups=len(set(group)),
    )
