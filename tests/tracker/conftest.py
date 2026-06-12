"""Shared fixture: every tracker test runs against a fresh temp database."""

import pytest


@pytest.fixture(autouse=True)
def fresh_database(tmp_path, monkeypatch):
    monkeypatch.setenv('EXPERIMENTATION_DB', str(tmp_path / 'experiments.db'))
