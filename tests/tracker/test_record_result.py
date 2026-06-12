"""Tests for record_result (envelope intake)."""

import pytest

from experimentation.bayesian_ab import tools
from experimentation.envelope import EnvelopeError
from experimentation.tracker import tools as tracker_tools
from experimentation.tracker.store import ExperimentNotFoundError


@pytest.fixture
def binary_experiment():
    tracker_tools.create_experiment('checkout-cta', 'New CTA lifts conversion', 'ab_test_binary')
    return 'checkout-cta'


def test_record_increments_look_number(binary_experiment):
    first_analysis = tools.ab_test_binary(120, 1000, 150, 1000)
    second_analysis = tools.ab_test_binary(260, 2000, 310, 2000)
    first_look = tracker_tools.record_result(binary_experiment, first_analysis['envelope'], note='week 1')
    second_look = tracker_tools.record_result(binary_experiment, second_analysis['envelope'])
    assert first_look['look_number'] == 1
    assert second_look['look_number'] == 2
    assert second_look['experiment'] == binary_experiment


def test_unknown_experiment_raises():
    analysis = tools.ab_test_binary(120, 1000, 150, 1000)
    with pytest.raises(ExperimentNotFoundError):
        tracker_tools.record_result('never-created-exp', analysis['envelope'])


def test_corrupted_envelope_raises(binary_experiment):
    analysis = tools.ab_test_binary(120, 1000, 150, 1000)
    corrupted_envelope = analysis['envelope'][:-8] + 'AAAAAAA='
    with pytest.raises(EnvelopeError):
        tracker_tools.record_result(binary_experiment, corrupted_envelope)


def test_tool_mismatch_raises(binary_experiment):
    continuous_analysis = tools.ab_test_continuous([1.0, 2.0, 3.0], [2.0, 3.0, 4.0])
    with pytest.raises(ValueError):
        tracker_tools.record_result(binary_experiment, continuous_analysis['envelope'])


def test_audit_stored_inputs_reproduce_stored_result(binary_experiment):
    import json

    analysis = tools.ab_test_binary(120, 1000, 150, 1000)
    tracker_tools.record_result(binary_experiment, analysis['envelope'])
    stored_look = tracker_tools.get_experiment(binary_experiment)['looks'][0]
    rerun = tools.ab_test_binary(**stored_look['inputs'])
    rerun.pop('envelope')  # envelopes differ by timestamp; the result must not
    # Compare in the JSON domain (storage is JSON: tuples become lists).
    assert json.loads(json.dumps(rerun)) == stored_look['result']
