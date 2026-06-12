"""Basic tests for ab_test_binary (Beta-Binomial)."""

import pytest

from experimentation.bayesian_ab import tools


def test_output_structure():
    comparison = tools.ab_test_binary(120, 1000, 150, 1000)
    assert comparison['model'] == 'beta_binomial'
    for expected_key in (
        'p_b_beats_a',
        'uplift_mean',
        'uplift_ci',
        'expected_loss_choosing_b',
        'expected_loss_choosing_a',
        'decision',
    ):
        assert expected_key in comparison
    assert 0.0 <= comparison['p_b_beats_a'] <= 1.0
    interval_lower, interval_upper = comparison['uplift_ci']
    assert interval_lower <= comparison['uplift_mean'] <= interval_upper


def test_b_better_is_detected():
    comparison = tools.ab_test_binary(120, 1000, 200, 1000)
    assert comparison['p_b_beats_a'] > 0.975
    assert comparison['decision']['winner'] == 'B'
    assert comparison['uplift_mean'] > 0


def test_symmetry_no_winner():
    comparison = tools.ab_test_binary(150, 1000, 150, 1000)
    assert comparison['p_b_beats_a'] == pytest.approx(0.5, abs=0.05)
    assert comparison['decision']['winner'] is None


def test_determinism():
    first_run = tools.ab_test_binary(120, 1000, 150, 1000)
    second_run = tools.ab_test_binary(120, 1000, 150, 1000)
    assert first_run['p_b_beats_a'] == second_run['p_b_beats_a']


def test_threshold_changes_decision():
    low_threshold = tools.ab_test_binary(120, 1000, 150, 1000, decision_threshold=0.90)
    high_threshold = tools.ab_test_binary(120, 1000, 150, 1000, decision_threshold=0.999)
    assert low_threshold['decision']['winner'] == 'B'
    assert high_threshold['decision']['winner'] is None


def test_rejects_invalid_input():
    with pytest.raises(ValueError):
        tools.ab_test_binary(-1, 1000, 150, 1000)  # negative successes
    with pytest.raises(ValueError):
        tools.ab_test_binary(2000, 1000, 150, 1000)  # successes > trials


def test_envelope_present_and_opens():
    from experimentation.envelope import open_envelope

    comparison = tools.ab_test_binary(120, 1000, 150, 1000)
    payload = open_envelope(comparison['envelope'])
    assert payload.tool == 'ab_test_binary'
    assert payload.inputs['trials_a'] == 1000
