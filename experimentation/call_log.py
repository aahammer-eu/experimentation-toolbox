"""Optional tool-call logging — at the action/transport boundary.

If ``EXPERIMENTATION_LOG_DB`` is set, every wrapped tool call is appended to a
single SQLite table (inputs + output, or the error if the call raised). Unset →
the decorator is a transparent no-op: no file, no overhead. The pure core and the
action layer never import this; it is applied at server registration only.

No statistics, no aggregation. An "experiment" view (grouping, look counting) is a
query over this log, not a schema.
"""

import functools
import inspect
import json
import math
import os
import sqlite3
import sys
from datetime import datetime, timezone

LOG_DB_ENV_VAR = 'EXPERIMENTATION_LOG_DB'

_SCHEMA = """
CREATE TABLE IF NOT EXISTS tool_call (
    id      INTEGER PRIMARY KEY,
    ts      TEXT NOT NULL,   -- ISO 8601 UTC
    tool    TEXT NOT NULL,
    inputs  TEXT NOT NULL,   -- JSON {param: value}
    output  TEXT,            -- JSON result dict; NULL if the call raised
    error   TEXT             -- exception repr; NULL on success
)
"""


def _sanitize(value):
    """Replace non-finite floats (NaN/Inf — possible from degenerate posteriors)
    with None so the stored JSON is always valid; tuples become lists."""
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {key: _sanitize(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_sanitize(item) for item in value]
    return value


def _to_json(value) -> str:
    # default=str is a last resort for any stray non-JSON type; values here are
    # already plain (the tools cast numpy scalars to float before returning).
    return json.dumps(_sanitize(value), default=str)


def _bind_inputs(signature: inspect.Signature, args: tuple, kwargs: dict) -> dict:
    """{param_name: value} for the call, defaults filled in. Falls back to raw
    args/kwargs if binding fails (e.g. a malformed call)."""
    try:
        bound_arguments = signature.bind(*args, **kwargs)
        bound_arguments.apply_defaults()
        return dict(bound_arguments.arguments)
    except TypeError:
        return {'args': list(args), 'kwargs': dict(kwargs)}


def _store(tool: str, inputs: dict, output, error: str | None) -> None:
    """Append one row when logging is enabled. Never raises — a logging failure
    must not affect the tool call."""
    db_path = os.environ.get(LOG_DB_ENV_VAR)
    if not db_path:
        return  # logging disabled → true no-op
    try:
        resolved_path = os.path.abspath(os.path.expanduser(db_path))
        os.makedirs(os.path.dirname(resolved_path), exist_ok=True)
        with sqlite3.connect(resolved_path) as connection:
            connection.execute(_SCHEMA)
            connection.execute(
                'INSERT INTO tool_call (ts, tool, inputs, output, error) VALUES (?, ?, ?, ?, ?)',
                (
                    datetime.now(timezone.utc).isoformat(),
                    tool,
                    _to_json(inputs),
                    None if output is None else _to_json(output),
                    error,
                ),
            )
    except Exception as store_error:  # logging must never break the tool
        print(f'[call_log] failed to record {tool} call: {store_error!r}', file=sys.stderr)


def logged(tool_function):
    """Wrap a tool function so each call is appended to the log DB when
    EXPERIMENTATION_LOG_DB is set. Records failed calls too (with the error) and
    re-raises the tool's own exception unchanged. Behaviour is otherwise identical
    to the wrapped function."""
    signature = inspect.signature(tool_function)

    @functools.wraps(tool_function)
    def wrapper(*args, **kwargs):
        inputs = _bind_inputs(signature, args, kwargs)
        try:
            output = tool_function(*args, **kwargs)
        except Exception as call_error:
            _store(tool_function.__name__, inputs, output=None, error=repr(call_error))
            raise
        _store(tool_function.__name__, inputs, output=output, error=None)
        return output

    return wrapper
