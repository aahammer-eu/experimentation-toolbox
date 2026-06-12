"""Basic tests for did_analysis (Difference-in-Differences, OLS).

Guarded with importorskip: the DiD tool depends on the optional `quasi` backend
(causalpy), so this module is skipped when it is not installed, keeping the base
suite green without the heavy dependency.
"""

import pytest

pytest.importorskip('causalpy')

from experimentation.quasi import tools

# A clean 2x2 panel with a known DiD effect of +5:
# control trend +2 (10 -> 12), treated change +7 (10 -> 17) -> effect = 7 - 2 = 5.
_OUTCOME_EFFECT = [
    9,
    10,
    11,
    10,  # control, pre   (mean 10)
    11,
    12,
    13,
    12,  # control, post  (mean 12)
    9,
    10,
    11,
    10,  # treated, pre   (mean 10)
    16,
    17,
    18,
    17,
]  # treated, post  (mean 17)
_GROUP = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 1, 1]
_POST = [False, False, False, False, True, True, True, True, False, False, False, False, True, True, True, True]


def test_output_structure():
    effect = tools.did_analysis(_OUTCOME_EFFECT, _GROUP, _POST)
    assert effect['model'] == 'did_ols'
    for expected_key in ('att', 'ci', 'alpha', 'p_value', 'n_observations', 'n_groups', 'decision'):
        assert expected_key in effect
    interval_lower, interval_upper = effect['ci']
    assert interval_lower <= effect['att'] <= interval_upper
    assert effect['n_observations'] == 16
    assert effect['n_groups'] == 2


def test_known_effect_is_detected():
    effect = tools.did_analysis(_OUTCOME_EFFECT, _GROUP, _POST)
    assert effect['att'] == pytest.approx(5.0, abs=0.5)
    assert effect['decision']['significant'] is True
    assert effect['decision']['direction'] == 'increase'
    assert effect['p_value'] < 0.05
    assert effect['ci'][0] > 0.0  # interval excludes zero


def test_no_effect_is_not_significant():
    # treated post mean 12 -> same change as control -> DiD effect ~ 0.
    outcome_no_effect = [9, 10, 11, 10, 11, 12, 13, 12, 9, 10, 11, 10, 11, 12, 13, 12]
    effect = tools.did_analysis(outcome_no_effect, _GROUP, _POST)
    assert effect['att'] == pytest.approx(0.0, abs=0.5)
    assert effect['decision']['significant'] is False
    assert effect['decision']['direction'] is None


def test_determinism():
    first_run = tools.did_analysis(_OUTCOME_EFFECT, _GROUP, _POST)
    second_run = tools.did_analysis(_OUTCOME_EFFECT, _GROUP, _POST)
    assert first_run['att'] == second_run['att']
    assert first_run['ci'] == second_run['ci']


def test_rejects_unequal_lengths():
    with pytest.raises(ValueError):
        tools.did_analysis(
            [1.0, 2.0, 3.0, 4.0],
            [0, 0, 1, 1, 0],  # one extra
            [False, False, True, True],
        )


def test_rejects_non_dummy_group():
    with pytest.raises(ValueError):
        tools.did_analysis(
            [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
            [0, 1, 2, 0, 1, 2],  # not 0/1 only
            [False, True, False, True, False, True],
        )


def test_rejects_single_period():
    with pytest.raises(ValueError):
        tools.did_analysis([1.0, 2.0, 3.0, 4.0], [0, 1, 0, 1], [False, False, False, False])  # no post period


def test_rejects_incomplete_2x2():
    with pytest.raises(ValueError):
        # control only observed pre, treated only observed post -> two cells empty
        tools.did_analysis([1.0, 2.0, 3.0, 4.0], [0, 0, 1, 1], [False, False, True, True])


def test_envelope_present_and_opens():
    from experimentation.envelope import open_envelope

    effect = tools.did_analysis(_OUTCOME_EFFECT, _GROUP, _POST)
    payload = open_envelope(effect['envelope'])
    assert payload.tool == 'did_analysis'
    assert payload.inputs['outcome'] == list(_OUTCOME_EFFECT)
