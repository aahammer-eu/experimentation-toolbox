"""Tests for get_experiment."""

import pytest

from experimentation import tools, tracker_tools
from experimentation.tracker_store import ExperimentNotFoundError


def test_full_history_in_recorded_order():
    tracker_tools.create_experiment('exp', 'h', 'ab_test_binary')
    tracker_tools.record_result('exp', tools.ab_test_binary(10, 100, 20, 100)['envelope'], note='first')
    tracker_tools.record_result('exp', tools.ab_test_binary(30, 300, 55, 300)['envelope'], note='second')
    experiment = tracker_tools.get_experiment('exp')
    assert experiment['name'] == 'exp'
    assert [look['note'] for look in experiment['looks']] == ['first', 'second']
    assert [look['look_number'] for look in experiment['looks']] == [1, 2]
    assert experiment['looks'][0]['inputs']['successes_a'] == 10
    assert experiment['looks'][1]['inputs']['trials_a'] == 300
    assert 'p_b_beats_a' in experiment['looks'][0]['result']
    assert 'numpy' in experiment['looks'][0]['environment']


def test_unknown_name_raises():
    with pytest.raises(ExperimentNotFoundError):
        tracker_tools.get_experiment('missing')


def test_experiment_without_looks():
    tracker_tools.create_experiment('fresh', 'h', 'ab_test_counts')
    assert tracker_tools.get_experiment('fresh')['looks'] == []
