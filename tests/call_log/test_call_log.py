"""Tests for the optional tool-call logging layer."""

import json
import sqlite3

import pytest

from experimentation.bayesian_ab import tools
from experimentation.call_log import LOG_DB_ENV_VAR, logged


def _rows(db_path):
    with sqlite3.connect(db_path) as connection:
        return connection.execute(
            'SELECT ts, tool, inputs, output, error FROM tool_call ORDER BY id'
        ).fetchall()


def test_disabled_when_env_unset(monkeypatch, tmp_path):
    monkeypatch.delenv(LOG_DB_ENV_VAR, raising=False)
    result = logged(tools.ab_test_binary)(120, 1000, 150, 1000)
    assert result['model'] == 'beta_binomial'
    assert list(tmp_path.iterdir()) == []  # no DB created


def test_records_successful_call(monkeypatch, tmp_path):
    db_path = tmp_path / 'log.db'
    monkeypatch.setenv(LOG_DB_ENV_VAR, str(db_path))
    result = logged(tools.ab_test_binary)(120, 1000, 150, 1000)

    rows = _rows(str(db_path))
    assert len(rows) == 1
    _, tool, inputs, output, error = rows[0]
    assert tool == 'ab_test_binary'
    assert error is None
    assert json.loads(inputs)['successes_a'] == 120
    stored_output = json.loads(output)
    assert stored_output['model'] == 'beta_binomial'
    assert stored_output['p_b_beats_a'] == result['p_b_beats_a']


def test_captures_defaulted_arguments(monkeypatch, tmp_path):
    db_path = tmp_path / 'log.db'
    monkeypatch.setenv(LOG_DB_ENV_VAR, str(db_path))
    logged(tools.ab_test_binary)(120, 1000, 150, 1000)  # threshold/priors omitted

    inputs = json.loads(_rows(str(db_path))[0][2])
    assert inputs['decision_threshold'] == 0.975  # default filled in via signature
    assert inputs['prior_a_alpha'] == 1.0


def test_failed_call_is_logged_and_reraises(monkeypatch, tmp_path):
    db_path = tmp_path / 'log.db'
    monkeypatch.setenv(LOG_DB_ENV_VAR, str(db_path))
    with pytest.raises(ValueError):
        logged(tools.ab_test_binary)(2000, 1000, 150, 1000)  # successes > trials

    rows = _rows(str(db_path))
    assert len(rows) == 1
    _, tool, inputs, output, error = rows[0]
    assert tool == 'ab_test_binary'
    assert output is None
    assert error is not None
    assert json.loads(inputs)['successes_a'] == 2000  # what the agent sent


def test_storage_failure_does_not_break_tool(monkeypatch, tmp_path):
    blocker = tmp_path / 'not_a_dir'
    blocker.write_text('x')  # a file where a directory is needed
    monkeypatch.setenv(LOG_DB_ENV_VAR, str(blocker / 'log.db'))
    result = logged(tools.ab_test_binary)(120, 1000, 150, 1000)
    assert result['model'] == 'beta_binomial'  # tool still returns


def test_non_finite_output_sanitized_to_valid_json(monkeypatch, tmp_path):
    db_path = tmp_path / 'log.db'
    monkeypatch.setenv(LOG_DB_ENV_VAR, str(db_path))

    @logged
    def edge_tool(value: float) -> dict:
        return {'value': float('inf'), 'ok': 1.0}

    edge_tool(1.0)
    parsed = json.loads(_rows(str(db_path))[0][3])  # raises if NaN/Inf token written
    assert parsed['value'] is None
    assert parsed['ok'] == 1.0
