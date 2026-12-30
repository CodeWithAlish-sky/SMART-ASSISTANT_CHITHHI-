"""Share the tools with any MCP-compatible app (Model Context Protocol)."""
from mcp.server import MCPServer

from assistant.tools import TOOLS

server = MCPServer("smart-assistant")
for tool in TOOLS.values():
    server.tool()(tool)

if __name__ == "__main__":
    server.run()  # talks over stdio
