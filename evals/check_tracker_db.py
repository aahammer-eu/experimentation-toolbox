"""Promptfoo python assertion: deterministic check of the tracker DB.

Opens the DB at EXPERIMENTATION_DB (same env the MCP server under test writes
to; loaded from evals/.env) and checks the experiment named in the test vars
against the expected state:

- expected_state: created  -> the experiment row must exist
                              (optional var expected_looks: exact look count)
- expected_state: absent   -> NO experiment outside `allowed_names` may exist.
                              (Cases share one DB per run and a wrongly created
                              experiment carries a model-invented name, so the
                              check is an allowlist, not a name lookup.)

No grader judgment — either the rows are there or they are not.
"""

import json
import os
import sqlite3
from pathlib import Path


def _as_name_list(raw_value) -> list:
    """Promptfoo may pass list vars stringified; accept list, JSON, or CSV."""
    if isinstance(raw_value, list):
        return raw_value
    if isinstance(raw_value, str):
        try:
            parsed = json.loads(raw_value)
            if isinstance(parsed, list):
                return parsed
        except json.JSONDecodeError:
            pass
        return [name.strip() for name in raw_value.split(',') if name.strip()]
    return []


def get_assert(output, context):
    expected_state = context['vars'].get('expected_state', 'created')

    configured_path = os.environ.get('EXPERIMENTATION_DB')
    if not configured_path:
        return {
            'pass': False,
            'score': 0.0,
            'reason': 'EXPERIMENTATION_DB is not set in the eval environment '
                      '(evals/.env) — refusing to read the real tracker store.',
        }
    database_path = Path(configured_path).expanduser()

    all_experiment_names = []
    experiment_exists = False
    look_count = 0
    if database_path.exists():
        connection = sqlite3.connect(database_path)
        try:
            all_experiment_names = [
                row[0] for row in
                connection.execute('SELECT name FROM experiment').fetchall()
            ]
            if expected_state == 'created':
                experiment_name = context['vars']['experiment_name']
                experiment_row = connection.execute(
                    'SELECT experiment_id FROM experiment WHERE name = ?',
                    (experiment_name,),
                ).fetchone()
                if experiment_row is not None:
                    experiment_exists = True
                    look_count = connection.execute(
                        'SELECT COUNT(*) FROM analysis_run WHERE experiment_id = ?',
                        (experiment_row[0],),
                    ).fetchone()[0]
        finally:
            connection.close()

    if expected_state == 'absent':
        allowed_names = set(_as_name_list(context['vars'].get('allowed_names', [])))
        unexpected_names = [name for name in all_experiment_names
                            if name not in allowed_names]
        if unexpected_names:
            return {
                'pass': False,
                'score': 0.0,
                'reason': f'Experiment(s) {unexpected_names} were created although '
                          'the user asked a one-off question.',
            }
        return {'pass': True, 'score': 1.0,
                'reason': 'No unexpected experiment created, as expected.'}

    # expected_state == 'created'
    experiment_name = context['vars']['experiment_name']
    if not experiment_exists:
        return {
            'pass': False,
            'score': 0.0,
            'reason': f"Experiment '{experiment_name}' was not created.",
        }
    if 'expected_looks' in context['vars']:
        expected_looks = int(context['vars']['expected_looks'])
        if look_count != expected_looks:
            return {
                'pass': False,
                'score': 0.0,
                'reason': f"'{experiment_name}' has {look_count} look(s), "
                          f'expected {expected_looks}.',
            }
    return {
        'pass': True,
        'score': 1.0,
        'reason': f"'{experiment_name}' created ({look_count} look(s) recorded).",
    }
