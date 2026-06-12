"""Basic tests for ab_test_continuous (Normal, reference prior)."""

import numpy as np
import pytest

from experimentation.bayesian_ab import tools


def draw_normal_values(mean, standard_deviation=3.0, sample_size=200, seed=1):
    return np.random.default_rng(seed).normal(mean, standard_deviation, sample_size).tolist()


def test_output_structure():
    comparison = tools.ab_test_continuous(draw_normal_values(10), draw_normal_values(10))
    assert comparison['model'] == 'normal'
    assert 0.0 <= comparison['p_b_beats_a'] <= 1.0
    assert 'decision' in comparison
    interval_lower, interval_upper = comparison['uplift_ci']
    assert interval_lower <= comparison['uplift_mean'] <= interval_upper


def test_higher_mean_b_detected():
    comparison = tools.ab_test_continuous(draw_normal_values(10, seed=1), draw_normal_values(12, seed=2))
    assert comparison['p_b_beats_a'] > 0.975
    assert comparison['decision']['winner'] == 'B'
    assert comparison['uplift_mean'] > 0


def test_equal_means_no_winner():
    comparison = tools.ab_test_continuous(draw_normal_values(10, seed=1), draw_normal_values(10, seed=2))
    assert comparison['decision']['winner'] is None


def test_determinism():
    values_a = draw_normal_values(10, seed=1)
    values_b = draw_normal_values(11, seed=2)
    first_run = tools.ab_test_continuous(values_a, values_b)
    second_run = tools.ab_test_continuous(values_a, values_b)
    assert first_run['p_b_beats_a'] == second_run['p_b_beats_a']


def test_too_few_values_raises():
    with pytest.raises(ValueError):
        tools.ab_test_continuous([1.0], [1.0, 2.0])


def test_envelope_present_and_opens():
    from experimentation.envelope import open_envelope

    comparison = tools.ab_test_continuous([1.0, 2.0, 3.0], [2.0, 3.0, 4.0])
    payload = open_envelope(comparison['envelope'])
    assert payload.tool == 'ab_test_continuous'
    assert payload.inputs['values_a'] == [1.0, 2.0, 3.0]
