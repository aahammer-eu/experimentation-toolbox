"""MCP server for experiment evaluation.

Standard Model Context Protocol, no custom logic. The action functions are
registered directly — name, signature, type constraints, and docstring are read
from the action layer (the family packages), the single source of truth.

- analysis tools (pure computation, clean inputs): three randomized A/B tests
  (`bayesian_ab`) + one quasi-experimental Difference-in-Differences (`quasi`)

Every tool is wrapped in the optional call log (`call_log.logged`): when
EXPERIMENTATION_LOG_DB is set, each call's inputs + output are appended to a
SQLite table; unset, it is a transparent no-op.

Start (stdio):  python -m experimentation.server
"""

from mcp.server.fastmcp import FastMCP

from .bayesian_ab import tools as bayesian_ab_tools
from .call_log import logged
from .quasi import tools as quasi_tools

mcp = FastMCP('experimentation')


def _register(tool_function) -> None:
    """Register a tool at the transport boundary, wrapped in the call log."""
    mcp.tool()(logged(tool_function))


# ----------------------------------------------------------- Analysis tools
_register(bayesian_ab_tools.ab_test_binary)
_register(bayesian_ab_tools.ab_test_counts)
_register(bayesian_ab_tools.ab_test_continuous)
_register(quasi_tools.did_analysis)


if __name__ == '__main__':
    mcp.run()
