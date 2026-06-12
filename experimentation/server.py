"""MCP server for experiment evaluation.

Standard Model Context Protocol, no custom logic. The action functions are
registered directly — name, signature, type constraints, and docstring are read
from the action layer (`tools`, `tracker_tools`), the single source of truth.

- analysis tools (pure computation, clean inputs): three randomized A/B tests +
  one quasi-experimental Difference-in-Differences; every result includes a
  sealed `envelope` for the tracker
- experiment tracker tools (separate component, same server):
  create/record/get/list — storage only, no statistics

Start (stdio):  python -m experimentation.server
"""

from mcp.server.fastmcp import FastMCP

from . import tools, tracker_tools

mcp = FastMCP("experimentation")

# ----------------------------------------------------------- Analysis tools
mcp.tool()(tools.ab_test_binary)
mcp.tool()(tools.ab_test_counts)
mcp.tool()(tools.ab_test_continuous)
mcp.tool()(tools.did_analysis)

# ----------------------------------------------------------- Tracker tools
mcp.tool()(tracker_tools.create_experiment)
mcp.tool()(tracker_tools.record_result)
mcp.tool()(tracker_tools.get_experiment)
mcp.tool()(tracker_tools.list_experiments)


if __name__ == "__main__":
    mcp.run()
