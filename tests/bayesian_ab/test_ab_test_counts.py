"""Basic tests for ab_test_counts (Gamma-Poisson)."""

import pytest

from experimentation.bayesian_ab import tools


def test_output_structure():
    comparison = tools.ab_test_counts(300, 1000, 350, 1000)
    assert comparison['model'] == 'gamma_poisson'
    assert 0.0 <= comparison['p_b_beats_a'] <= 1.0
    assert 'decision' in comparison
    interval_lower, interval_upper = comparison['uplift_ci']
    assert interval_lower <= comparison['uplift_mean'] <= interval_upper


def test_higher_rate_b_detected():
    # B has a clearly higher rate (0.5 vs 0.3)
    comparison = tools.ab_test_counts(300, 1000, 500, 1000)
    assert comparison['p_b_beats_a'] > 0.975
    assert comparison['decision']['winner'] == 'B'
    assert comparison['uplift_mean'] > 0


def test_exposure_normalisation():
    # same rate despite different exposure -> no winner
    comparison = tools.ab_test_counts(300, 1000, 600, 2000)
    assert comparison['p_b_beats_a'] == pytest.approx(0.5, abs=0.05)
    assert comparison['decision']['winner'] is None


def test_determinism():
    first_run = tools.ab_test_counts(300, 1000, 350, 1000)
    second_run = tools.ab_test_counts(300, 1000, 350, 1000)
    assert first_run['p_b_beats_a'] == second_run['p_b_beats_a']


def test_rejects_invalid_input():
    with pytest.raises(ValueError):
        tools.ab_test_counts(300, 0, 350, 1000)  # exposure must be > 0
    with pytest.raises(ValueError):
        tools.ab_test_counts(-5, 1000, 350, 1000)  # negative counts


def test_envelope_present_and_opens():
    from experimentation.envelope import open_envelope

    comparison = tools.ab_test_counts(50, 100.0, 70, 100.0)
    payload = open_envelope(comparison['envelope'])
    assert payload.tool == 'ab_test_counts'
    assert payload.inputs['exposure_a'] == 100.0
