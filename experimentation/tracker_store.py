"""Experiment tracker — storage layer.

SQLite (stdlib) persistence for experiments and their analysis looks. Knows no
statistics and never opens envelopes; it stores and retrieves verified content
handed down from the action layer (`tracker_tools`).

DB path resolution: env var EXPERIMENTATION_DB, else
~/.experimentation-toolbox/experiments.db (directory created on first use) —
explicit because stdio MCP servers launch with an unpredictable cwd.
"""

import os
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

SCHEMA_VERSION = 1

ANALYSIS_TOOLS = (
    'ab_test_binary',
    'ab_test_counts',
    'ab_test_continuous',
    'did_analysis',
)


class ExperimentNotFoundError(KeyError):
    """No experiment stored under the given name."""


class DuplicateExperimentError(ValueError):
    """An experiment with this name already exists."""


@dataclass(frozen=True)
class ExperimentRecord:
    name: str
    hypothesis: str
    analysis_tool: str
    created_at: str  # ISO 8601 UTC


@dataclass(frozen=True)
class AnalysisRunRecord:
    experiment_name: str
    look_number: int
    inputs_json: str
    result_json: str
    environment_json: str
    note: str | None
    recorded_at: str  # ISO 8601 UTC


def resolve_database_path() -> Path:
    configured_path = os.environ.get('EXPERIMENTATION_DB')
    if configured_path:
        return Path(configured_path).expanduser()
    return Path.home() / '.experimentation-toolbox' / 'experiments.db'


def _connect() -> sqlite3.Connection:
    database_path = resolve_database_path()
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute('PRAGMA foreign_keys = ON')
    if connection.execute('PRAGMA user_version').fetchone()[0] < SCHEMA_VERSION:
        _create_schema(connection)
    return connection


def _create_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(f"""
        CREATE TABLE IF NOT EXISTS experiment (
            experiment_id  INTEGER PRIMARY KEY,
            name           TEXT NOT NULL UNIQUE,
            hypothesis     TEXT NOT NULL,
            analysis_tool  TEXT NOT NULL,
            created_at     TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS analysis_run (
            run_id            INTEGER PRIMARY KEY,
            experiment_id     INTEGER NOT NULL REFERENCES experiment(experiment_id),
            inputs_json       TEXT NOT NULL,
            result_json       TEXT NOT NULL,
            environment_json  TEXT NOT NULL,
            note              TEXT,
            recorded_at       TEXT NOT NULL
        );
        PRAGMA user_version = {SCHEMA_VERSION};
    """)
    connection.commit()


def _utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec='seconds')


def _experiment_row(connection: sqlite3.Connection, name: str) -> sqlite3.Row:
    experiment_row = connection.execute('SELECT * FROM experiment WHERE name = ?', (name,)).fetchone()
    if experiment_row is None:
        raise ExperimentNotFoundError(
            f"No experiment named '{name}'. Create it with create_experiment, "
            'or check list_experiments for the exact name.'
        )
    return experiment_row


def insert_experiment(name: str, hypothesis: str, analysis_tool: str) -> ExperimentRecord:
    with _connect() as connection:
        created_at = _utc_now()
        try:
            connection.execute(
                'INSERT INTO experiment (name, hypothesis, analysis_tool, created_at) VALUES (?, ?, ?, ?)',
                (name, hypothesis, analysis_tool, created_at),
            )
        except sqlite3.IntegrityError as integrity_error:
            raise DuplicateExperimentError(f"An experiment named '{name}' already exists.") from integrity_error
        return ExperimentRecord(name, hypothesis, analysis_tool, created_at)


def get_experiment_tool(name: str) -> str:
    with _connect() as connection:
        return _experiment_row(connection, name)['analysis_tool']


def insert_analysis_run(
    experiment_name: str,
    inputs_json: str,
    result_json: str,
    environment_json: str,
    note: str | None,
) -> AnalysisRunRecord:
    with _connect() as connection:
        experiment_id = _experiment_row(connection, experiment_name)['experiment_id']
        recorded_at = _utc_now()
        connection.execute(
            'INSERT INTO analysis_run (experiment_id, inputs_json, result_json, '
            'environment_json, note, recorded_at) VALUES (?, ?, ?, ?, ?, ?)',
            (
                experiment_id,
                inputs_json,
                result_json,
                environment_json,
                note,
                recorded_at,
            ),
        )
        look_number = connection.execute(
            'SELECT COUNT(*) FROM analysis_run WHERE experiment_id = ?',
            (experiment_id,),
        ).fetchone()[0]
        return AnalysisRunRecord(
            experiment_name,
            look_number,
            inputs_json,
            result_json,
            environment_json,
            note,
            recorded_at,
        )


def select_experiment(name: str) -> tuple[ExperimentRecord, list[AnalysisRunRecord]]:
    with _connect() as connection:
        experiment_row = _experiment_row(connection, name)
        experiment = ExperimentRecord(
            name=experiment_row['name'],
            hypothesis=experiment_row['hypothesis'],
            analysis_tool=experiment_row['analysis_tool'],
            created_at=experiment_row['created_at'],
        )
        run_rows = connection.execute(
            'SELECT * FROM analysis_run WHERE experiment_id = ? ORDER BY run_id',
            (experiment_row['experiment_id'],),
        ).fetchall()
        runs = [
            AnalysisRunRecord(
                experiment_name=name,
                look_number=row_index + 1,
                inputs_json=run_row['inputs_json'],
                result_json=run_row['result_json'],
                environment_json=run_row['environment_json'],
                note=run_row['note'],
                recorded_at=run_row['recorded_at'],
            )
            for row_index, run_row in enumerate(run_rows)
        ]
        return experiment, runs


def select_all_experiments() -> list[tuple[ExperimentRecord, int]]:
    with _connect() as connection:
        rows = connection.execute(
            'SELECT e.*, COUNT(r.run_id) AS look_count '
            'FROM experiment e LEFT JOIN analysis_run r USING (experiment_id) '
            'GROUP BY e.experiment_id ORDER BY e.experiment_id'
        ).fetchall()
        return [
            (
                ExperimentRecord(
                    row['name'],
                    row['hypothesis'],
                    row['analysis_tool'],
                    row['created_at'],
                ),
                row['look_count'],
            )
            for row in rows
        ]
