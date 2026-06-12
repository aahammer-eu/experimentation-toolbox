"""Tests for list_experiments."""

from experimentation import tools, tracker_tools


def test_empty_store_returns_empty_list():
    assert tracker_tools.list_experiments() == []


def test_look_counts_correct():
    tracker_tools.create_experiment('tracked', 'h', 'ab_test_binary')
    tracker_tools.create_experiment('untouched', 'h', 'ab_test_continuous')
    tracker_tools.record_result('tracked', tools.ab_test_binary(10, 100, 20, 100)['envelope'])
    tracker_tools.record_result('tracked', tools.ab_test_binary(30, 300, 55, 300)['envelope'])
    experiments = {entry['name']: entry for entry in tracker_tools.list_experiments()}
    assert experiments['tracked']['look_count'] == 2
    assert experiments['untouched']['look_count'] == 0
