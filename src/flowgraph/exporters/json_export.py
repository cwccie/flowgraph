"""Export and import FlowGraph to/from JSON format."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from flowgraph.graph import FlowGraph

logger = logging.getLogger(__name__)


def _graph_to_dict(flow_graph: FlowGraph) -> dict[str, Any]:
    """Convert a FlowGraph to a JSON-serializable dictionary."""
    graph = flow_graph.graph

    nodes = []
    for node, attrs in graph.nodes(data=True):
        node_data = {"id": node}
        node_data.update(attrs)
        nodes.append(node_data)

    edges = []
    for src, dst, attrs in graph.edges(data=True):
        edge_data = {"source": src, "target": dst}
        edge_data.update(attrs)
        edges.append(edge_data)

    return {
        "flow_count": flow_graph.flow_count,
        "node_count": flow_graph.node_count,
        "edge_count": flow_graph.edge_count,
        "nodes": nodes,
        "edges": edges,
    }


def to_json(
    flow_graph: FlowGraph,
    path: str | Path | None = None,
    indent: int = 2,
) -> str:
    """Export a FlowGraph to JSON format.

    Args:
        flow_graph: The FlowGraph to export.
        path: Optional file path to write JSON to. If None, returns string only.
        indent: JSON indentation level.

    Returns:
        JSON string representation of the graph.
    """
    logger.debug("Exporting FlowGraph to JSON")
    data = _graph_to_dict(flow_graph)
    json_str = json.dumps(data, indent=indent, default=str)

    if path is not None:
        path = Path(path)
        path.write_text(json_str, encoding="utf-8")
        logger.info("Wrote JSON to %s", path)

    return json_str


def from_json(
    source: str | Path,
) -> FlowGraph:
    """Import a FlowGraph from JSON format.

    Args:
        source: Path to a JSON file, or a JSON string.

    Returns:
        Reconstructed FlowGraph.
    """
    # Determine if source is a file path or JSON string
    source_path = Path(source) if not str(source).strip().startswith("{") else None
    if source_path is not None and source_path.exists():
        logger.info("Loading FlowGraph from JSON file: %s", source_path)
        text = source_path.read_text(encoding="utf-8")
    else:
        text = str(source)

    data = json.loads(text)

    fg = FlowGraph()
    fg._flow_count = data.get("flow_count", 0)

    for node_data in data.get("nodes", []):
        node_id = node_data.pop("id")
        fg.graph.add_node(node_id, **node_data)

    for edge_data in data.get("edges", []):
        src = edge_data.pop("source")
        dst = edge_data.pop("target")
        fg.graph.add_edge(src, dst, **edge_data)

    logger.info(
        "Loaded FlowGraph: %d nodes, %d edges",
        fg.node_count,
        fg.edge_count,
    )
    return fg
