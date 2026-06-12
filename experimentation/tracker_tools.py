"""Experiment tracker — action layer.

One function per scenario, full typed signatures, 1:1 with MCP tools. The
tracker stores and retrieves; it never computes statistics — analysis happens
in the analysis tools, whose sealed envelope is forwarded here for recording.
"""

import json
from dataclasses import asdict
from typing import Literal

from pydantic import validate_call

from .envelope import open_envelope
from .tracker_store import (
    get_experiment_tool,
    insert_analysis_run,
    insert_experiment,
    select_all_experiments,
    select_experiment,
)
from .types import ExperimentName

AnalysisToolName = Literal['ab_test_binary', 'ab_test_counts', 'ab_test_continuous', 'did_analysis']


@validate_call
def create_experiment(
    name: ExperimentName,
    hypothesis: str,
    analysis_tool: AnalysisToolName,
) -> dict:
    """Register an experiment for tracking over time under a unique name, pinned
    to ONE analysis tool. Use when the user wants to store results, accumulate
    data, or peek at an experiment repeatedly. Then record each look with
    record_result."""
    return asdict(insert_experiment(name, hypothesis, analysis_tool))


@validate_call
def record_result(
    experiment_name: ExperimentName,
    envelope: str,
    note: str | None = None,
) -> dict:
    """Store one analysis look for a tracked experiment. Forward the `envelope`
    string from the analysis tool's output UNCHANGED — it is verified on intake
    and rejected if altered. Always pass cumulative-to-date data to the analysis
    tool; each look is a self-contained snapshot. Returns the look number."""
    payload = open_envelope(envelope)
    expected_tool = get_experiment_tool(experiment_name)
    if payload.tool != expected_tool:
        raise ValueError(
            f"Experiment '{experiment_name}' is pinned to {expected_tool}, but the "
            f'envelope was produced by {payload.tool}. Analyse with {expected_tool} '
            'or create a separate experiment.'
        )
    run = insert_analysis_run(
        experiment_name=experiment_name,
        inputs_json=json.dumps(payload.inputs),
        result_json=json.dumps(payload.result),
        environment_json=json.dumps(payload.library_versions),
        note=note,
    )
    return {
        'experiment': experiment_name,
        'look_number': run.look_number,
        'recorded_at': run.recorded_at,
    }


@validate_call
def get_experiment(name: ExperimentName) -> dict:
    """Retrieve a tracked experiment with its full look history: inputs, results,
    notes, and timestamps for every recorded analysis."""
    experiment, runs = select_experiment(name)
    return {
        **asdict(experiment),
        'looks': [
            {
                'look_number': run.look_number,
                'inputs': json.loads(run.inputs_json),
                'result': json.loads(run.result_json),
                'environment': json.loads(run.environment_json),
                'note': run.note,
                'recorded_at': run.recorded_at,
            }
            for run in runs
        ],
    }


def list_experiments() -> list[dict]:
    """List all tracked experiments with hypothesis, analysis tool, creation
    date, and look count."""
    return [{**asdict(experiment), 'look_count': look_count} for experiment, look_count in select_all_experiments()]
