"""MCP server for experiment evaluation.

Standard Model Context Protocol, no custom logic. The action functions are
registered directly — name, signature, type constraints, and docstring are read
from the action layer (the family packages), the single source of truth.

- analysis tools (pure computation, clean inputs): three randomized A/B tests
  (`bayesian_ab`) + one quasi-experimental Difference-in-Differences (`quasi`)

Start (stdio):  python -m experimentation.server
"""

from mcp.server.fastmcp import FastMCP

from .bayesian_ab import tools as bayesian_ab_tools
from .quasi import tools as quasi_tools

mcp = FastMCP('experimentation')

# ----------------------------------------------------------- Analysis tools
mcp.tool()(bayesian_ab_tools.ab_test_binary)
mcp.tool()(bayesian_ab_tools.ab_test_counts)
mcp.tool()(bayesian_ab_tools.ab_test_continuous)
mcp.tool()(quasi_tools.did_analysis)


if __name__ == '__main__':
    mcp.run()
