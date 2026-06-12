"""MCP server for experiment evaluation.

Standard Model Context Protocol, no custom logic. The action functions are
registered directly — name, signature, type constraints, and docstring are read
from the action layer (the family packages), the single source of truth.

- analysis tools (pure computation, clean inputs): three randomized A/B tests
  (`bayesian_ab`) + one quasi-experimental Difference-in-Differences (`quasi`);
  every result includes a sealed `envelope` for the tracker
- experiment tracker tools (`tracker` — separate component, same server):
  create/record/get/list — storage only, no statistics

Start (stdio):  python -m experimentation.server
"""

from mcp.server.fastmcp import FastMCP

from .bayesian_ab import tools as bayesian_ab_tools
from .quasi import tools as quasi_tools
from .tracker import tools as tracker_tools

mcp = FastMCP('experimentation')

# ----------------------------------------------------------- Analysis tools
mcp.tool()(bayesian_ab_tools.ab_test_binary)
mcp.tool()(bayesian_ab_tools.ab_test_counts)
mcp.tool()(bayesian_ab_tools.ab_test_continuous)
mcp.tool()(quasi_tools.did_analysis)

# ----------------------------------------------------------- Tracker tools
mcp.tool()(tracker_tools.create_experiment)
mcp.tool()(tracker_tools.record_result)
mcp.tool()(tracker_tools.get_experiment)
mcp.tool()(tracker_tools.list_experiments)


if __name__ == '__main__':
    mcp.run()
