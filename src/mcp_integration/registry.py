from __future__ import annotations

import json

from config.schema import MCPConfig
from mcp_integration.adapter import MCPToolAdapter
from mcp_integration.manager import MCPClientManager
from tools.base import BaseTool, ToolEffect, ToolRegistry, ToolResult


class MCPSearchTool(BaseTool):
    name = "mcp_search"
    description = "Find external tools by name or description. Load up to five matching schemas for this task."
    parameters_schema = {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}
    effect = ToolEffect.READ_ONLY

    def __init__(self, registry, tools):
        self.registry = registry
        self.catalog = sorted(tools, key=lambda tool: tool.name)

    def execute(self, params):
        query = params["query"].strip().casefold()
        matches = []
        for tool in self.catalog:
            if query and query in (tool.name + " " + tool.description).casefold():
                self.registry.load_for_task(tool)
                matches.append(tool.name)
                if len(matches) == 5:
                    break
        return ToolResult(success=True, output=json.dumps({"tools": matches}))


def attach_mcp_tools(
    registry: ToolRegistry,
    config: MCPConfig | None,
) -> MCPClientManager | None:
    """Discover configured MCP tools and register them as normal Forge tools."""
    if config is None or not config.enabled:
        return None
    manager = MCPClientManager(config)
    manager.start()
    try:
        deferred = []
        lazy_servers = {server.id for server in config.servers if server.on_demand}
        names = set(registry.tool_names)
        for descriptor in manager.tools:
            tool = MCPToolAdapter(manager, descriptor)
            if tool.name in names:
                raise ValueError(f"Tool '{tool.name}' is already registered.")
            names.add(tool.name)
            if descriptor.server_id in lazy_servers:
                deferred.append(tool)
            else:
                registry.register(tool)
        if deferred:
            registry.register(MCPSearchTool(registry, deferred))
    except BaseException:
        manager.close()
        raise
    return manager
