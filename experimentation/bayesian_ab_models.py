"""Bayesianische A/B-Modelle – v1.

Drei konjugierte Modelle, closed-form Posteriors. Defaults = schwache /
uninformierte Priors (Ergebnis liegt nah am frequentistischen).

Daten rein -> Statistiken raus. Kein Sampler-Framework, nur scipy/numpy.
Posterior-Vergleiche (P(B>A), expected loss) via reproduzierbares Sampling
aus den closed-form Posteriors (fester Seed -> deterministisch).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np
from scipy import stats

POSTERIOR_SAMPLE_SIZE = 200_000   # Sample-Größe für Posterior-Vergleiche
RANDOM_SEED = 0                   # fester Seed -> deterministisch


@dataclass
class VariantSummary:
    """Zusammenfassung einer einzelnen Variante – einheitliche Felder über alle Modelle."""
    point_estimate: float                     # Rate (binär/counts) oder Mittelwert (normal)
    sample_size: int | None = None            # Anzahl Beobachtungen, falls vorhanden
    exposure: float | None = None             # Expositionsmaß (nur Rate-Modell)
    dispersion: float | None = None           # Streuung / SD (nur kontinuierlich)


@dataclass
class VariantComparison:
    """Vollständiges Vergleichsergebnis zweier Varianten."""
    model: str
    p_b_beats_a: float                        # P(B > A)
    uplift_mean: float                        # E[B - A] (absolut)
    uplift_ci: tuple[float, float]            # 95% credible interval auf B - A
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
    """Rechnet die Vergleichs-Metriken aus den Posterior-Draws und baut das
    VariantComparison-Objekt zusammen."""
    difference = posterior_draws_b - posterior_draws_a
    # erwarteter Verlust, wenn man B waehlt, A aber besser ist (und umgekehrt)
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
    """Binäre Messung (Konversion). Prior Beta(1,1) = uniform."""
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
    # Gamma(0,0) waere der echte uninformative Grenzfall, ist aber improper und
    # nicht sampelbar (shape muss > 0 sein). 0.001 approximiert ihn und bleibt
    # gueltig. Hinweis: hier sind Epsilon und schwacher Prior dasselbe – die
    # Regularisierung IST der Prior, nicht davon trennbar.
    prior_a: tuple[float, float] = (0.001, 0.001),
    prior_b: tuple[float, float] = (0.001, 0.001),
) -> VariantComparison:
    """Zähldaten / Rate. count = Summe Events, exposure = Anzahl Einheiten/Zeit.
    Prior Gamma(shape, rate) ~ (frühere Events, frühere Exposure); Default ~ uninformiert."""
    random_generator = np.random.default_rng(RANDOM_SEED)
    # Konjugierter Posterior in (shape, rate): shape += Events, rate += Exposure.
    # Voll analytisch bestimmt – das ist bereits der Posterior, auch ohne Sampling.
    posterior_a = (prior_a[0] + count_a, prior_a[1] + exposure_a)
    posterior_b = (prior_b[0] + count_b, prior_b[1] + exposure_b)

    # scipy nutzt scale = 1/rate; dann gilt mean = shape * scale = shape/rate
    # = Events/Exposure (die Rate). scale = shape/rate waere FALSCH.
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
    """Kontinuierliche Messung. Referenz-Prior auf (mu, sigma^2):
    Posterior auf den Mittelwert ist Student-t (mu=mean, scale=s/sqrt(n), df=n-1).
    Ergebnis entspricht dem frequentistischen Welch-Vergleich.

    Anmerkung: KEIN expliziter informativer Prior. Nutze stattdessen Daten um den Prior zu setzen """
    observations_a = np.asarray(values_a, float)
    observations_b = np.asarray(values_b, float)

    for observations, variant_label in ((observations_a, "A"), (observations_b, "B")):
        if observations.size < 2:
            raise ValueError(f"Variante {variant_label} braucht >= 2 Werte.")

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
