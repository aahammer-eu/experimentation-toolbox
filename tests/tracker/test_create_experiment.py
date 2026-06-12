"""Tests for create_experiment."""

import pytest

from experimentation.tracker import tools as tracker_tools
from experimentation.tracker.store import DuplicateExperimentError


def test_create_returns_record():
    record = tracker_tools.create_experiment('checkout-cta', 'New CTA lifts conversion', 'ab_test_binary')
    assert record['name'] == 'checkout-cta'
    assert record['analysis_tool'] == 'ab_test_binary'
    assert record['created_at']


def test_duplicate_name_raises():
    tracker_tools.create_experiment('duplicate-name', 'h', 'ab_test_binary')
    with pytest.raises(DuplicateExperimentError):
        tracker_tools.create_experiment('duplicate-name', 'other', 'ab_test_counts')


def test_empty_name_raises():
    with pytest.raises(ValueError):
        tracker_tools.create_experiment('', 'h', 'ab_test_binary')


def test_unknown_tool_raises():
    with pytest.raises(ValueError):
        tracker_tools.create_experiment('unknown-tool-exp', 'h', 'linear_regression')
