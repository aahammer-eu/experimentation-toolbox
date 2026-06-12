"""Promptfoo extension hook: fresh tracker DB around each eval run.

The tracker eval cases write real experiments through the MCP server. The DB
path comes from EXPERIMENTATION_DB (evals/.env for this process, mirrored in
the server launch env in promptfooconfig.yaml). Deleted beforeAll (a stale DB
would hit duplicate-experiment-name errors on re-runs) and afterAll (assertions
have run by then; leave nothing behind).
"""

import os
from pathlib import Path


def extension_hook(hook_name, context):
    if hook_name in ('beforeAll', 'afterAll'):
        configured_path = os.environ.get('EXPERIMENTATION_DB')
        if not configured_path:
            # Safety: never touch the fallback (the user's REAL tracker store).
            # EXPERIMENTATION_DB must be set explicitly in evals/.env.
            raise RuntimeError(
                'EXPERIMENTATION_DB is not set — refusing to delete anything. '
                'Set it in evals/.env to the throwaway eval DB path.'
            )
        Path(configured_path).expanduser().unlink(missing_ok=True)
    return context
