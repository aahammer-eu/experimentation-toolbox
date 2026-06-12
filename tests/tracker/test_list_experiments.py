"""Tests for list_experiments."""

from experimentation.bayesian_ab import tools
from experimentation.tracker import tools as tracker_tools


def test_empty_store_returns_empty_list():
    assert tracker_tools.list_experiments() == []


def test_look_counts_correct():
    tracker_tools.create_experiment('tracked-exp', 'h', 'ab_test_binary')
    tracker_tools.create_experiment('untouched-exp', 'h', 'ab_test_continuous')
    tracker_tools.record_result('tracked-exp', tools.ab_test_binary(10, 100, 20, 100)['envelope'])
    tracker_tools.record_result('tracked-exp', tools.ab_test_binary(30, 300, 55, 300)['envelope'])
    experiments = {entry['name']: entry for entry in tracker_tools.list_experiments()}
    assert experiments['tracked-exp']['look_count'] == 2
    assert experiments['untouched-exp']['look_count'] == 0
