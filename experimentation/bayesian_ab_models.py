"""Bayesian A/B models – v1.

Three conjugate models with closed-form posteriors. Defaults = weak /
uninformative priors (results close to frequentist).

Data in -> statistics out. No sampler framework, only scipy/numpy.
Posterior comparisons (P(B>A), expected loss) via reproducible sampling
from the closed-form posteriors (fixed seed -> deterministic).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np
from scipy import stats

POSTERIOR_SAMPLE_SIZE = 200_000   # sample size for posterior comparisons
RANDOM_SEED = 0                   # fixed seed -> deterministic


@dataclass
class VariantSummary:
    """Summary of a single variant – uniform fields across all models."""
    point_estimate: float                     # rate (binary/counts) or mean (normal)
    sample_size: int | None = None            # number of observations, if available
    exposure: float | None = None             # exposure measure (rate model only)
    dispersion: float | None = None           # spread / SD (continuous only)


@dataclass
class VariantComparison:
    """Full comparison result of two variants."""
    model: str
    p_b_beats_a: float                        # P(B > A)
    uplift_mean: float                        # E[B - A] (absolute)
    uplift_ci: tuple[float, float]            # 95% credible interval on B - A
    expected_loss_choosing_b: float
    expected_loss_choosing_a: float
    summary_a: VariantSummary
    summary_b: VariantSummary


def build_variant_comparison(
    posterior_draws_a: np.ndarray,
    posterior_draws_b: np.ndarray,
    model: str,
    summary_a: VariantSummary,
    summary_b: VariantSummary,
) -> VariantComparison:
    """Compute comparison metrics from posterior draws and build the
    VariantComparison object."""
    difference = posterior_draws_b - posterior_draws_a
    # expected loss when choosing B but A is better (and vice versa)
    expected_loss_choosing_b = np.maximum(posterior_draws_a - posterior_draws_b, 0.0).mean()
    expected_loss_choosing_a = np.maximum(posterior_draws_b - posterior_draws_a, 0.0).mean()
    return VariantComparison(
        model=model,
        p_b_beats_a=float((posterior_draws_b > posterior_draws_a).mean()),
        uplift_mean=float(difference.mean()),
        uplift_ci=(float(np.percentile(difference, 2.5)),
                   float(np.percentile(difference, 97.5))),
        expected_loss_choosing_b=float(expected_loss_choosing_b),
        expected_loss_choosing_a=float(expected_loss_choosing_a),
        summary_a=summary_a,
        summary_b=summary_b,
    )


# ---------------------------------------------------------------- Beta-Binomial
def beta_binomial(
    successes_a: int, trials_a: int,
    successes_b: int, trials_b: int,
    prior_a: tuple[float, float] = (1.0, 1.0),
    prior_b: tuple[float, float] = (1.0, 1.0),
) -> VariantComparison:
    """Binary measurement (conversion). Prior Beta(1,1) = uniform."""
    random_generator = np.random.default_rng(RANDOM_SEED)
    posterior_a = (prior_a[0] + successes_a, prior_a[1] + trials_a - successes_a)
    posterior_b = (prior_b[0] + successes_b, prior_b[1] + trials_b - successes_b)

    posterior_draws_a = stats.beta(*posterior_a).rvs(POSTERIOR_SAMPLE_SIZE,
                                                     random_state=random_generator)
    posterior_draws_b = stats.beta(*posterior_b).rvs(POSTERIOR_SAMPLE_SIZE,
                                                     random_state=random_generator)

    summary_a = VariantSummary(point_estimate=posterior_a[0] / sum(posterior_a),
                               sample_size=trials_a)
    summary_b = VariantSummary(point_estimate=posterior_b[0] / sum(posterior_b),
                               sample_size=trials_b)
    return build_variant_comparison(posterior_draws_a, posterior_draws_b,
                                    "beta_binomial", summary_a, summary_b)


# ---------------------------------------------------------------- Gamma-Poisson
def gamma_poisson(
    count_a: float, exposure_a: float,
    count_b: float, exposure_b: float,
    # Gamma(0,0) would be the true uninformative limit but is improper and
    # not sampleable (shape must be > 0). 0.001 approximates it and stays
    # valid. Note: epsilon and weak prior are the same here – the
    # regularisation IS the prior, not separable from it.
    prior_a: tuple[float, float] = (0.001, 0.001),
    prior_b: tuple[float, float] = (0.001, 0.001),
) -> VariantComparison:
    """Count data / rate. count = sum of events, exposure = number of units/time.
    Prior Gamma(shape, rate) ~ (prior events, prior exposure); default ~ uninformative."""
    random_generator = np.random.default_rng(RANDOM_SEED)
    # Conjugate posterior in (shape, rate): shape += events, rate += exposure.
    # Fully analytical – this is already the posterior, even without sampling.
    posterior_a = (prior_a[0] + count_a, prior_a[1] + exposure_a)
    posterior_b = (prior_b[0] + count_b, prior_b[1] + exposure_b)

    # scipy uses scale = 1/rate; then mean = shape * scale = shape/rate
    # = events/exposure (the rate). scale = shape/rate would be WRONG.
    posterior_draws_a = stats.gamma(a=posterior_a[0], scale=1.0 / posterior_a[1]).rvs(
        POSTERIOR_SAMPLE_SIZE, random_state=random_generator)
    posterior_draws_b = stats.gamma(a=posterior_b[0], scale=1.0 / posterior_b[1]).rvs(
        POSTERIOR_SAMPLE_SIZE, random_state=random_generator)

    summary_a = VariantSummary(point_estimate=posterior_a[0] / posterior_a[1],
                               exposure=exposure_a)
    summary_b = VariantSummary(point_estimate=posterior_b[0] / posterior_b[1],
                               exposure=exposure_b)
    return build_variant_comparison(posterior_draws_a, posterior_draws_b,
                                    "gamma_poisson", summary_a, summary_b)


# ---------------------------------------------------------------- Normal-Normal
def normal(values_a: Sequence[float], values_b: Sequence[float]) -> VariantComparison:
    """Continuous measurement. Reference prior on (mu, sigma^2):
    Posterior on the mean is Student-t (mu=mean, scale=s/sqrt(n), df=n-1).
    Result matches the frequentist Welch comparison.

    Note: NO explicit informative prior. Use data to set the prior instead."""
    observations_a = np.asarray(values_a, float)
    observations_b = np.asarray(values_b, float)

    for observations, variant_label in ((observations_a, "A"), (observations_b, "B")):
        if observations.size < 2:
            raise ValueError(f"Variant {variant_label} needs >= 2 values.")

    random_generator = np.random.default_rng(RANDOM_SEED)

    def draw_mean_posterior(observations: np.ndarray) -> np.ndarray:
        sample_size = observations.size
        sample_mean = observations.mean()
        standard_error = observations.std(ddof=1) / np.sqrt(sample_size)
        return stats.t(df=sample_size - 1, loc=sample_mean, scale=standard_error).rvs(
            POSTERIOR_SAMPLE_SIZE, random_state=random_generator)

    posterior_draws_a = draw_mean_posterior(observations_a)
    posterior_draws_b = draw_mean_posterior(observations_b)

    summary_a = VariantSummary(point_estimate=float(observations_a.mean()),
                               sample_size=int(observations_a.size),
                               dispersion=float(observations_a.std(ddof=1)))
    summary_b = VariantSummary(point_estimate=float(observations_b.mean()),
                               sample_size=int(observations_b.size),
                               dispersion=float(observations_b.std(ddof=1)))
    return build_variant_comparison(posterior_draws_a, posterior_draws_b,
                                    "normal", summary_a, summary_b)
