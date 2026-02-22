"""Export FlowGraph to NetworkX format."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import networkx as nx

if TYPE_CHECKING:
    from flowgraph.graph import FlowGraph

logger = logging.getLogger(__name__)


def to_networkx(flow_graph: FlowGraph) -> nx.DiGraph:
    """Export a FlowGraph as a NetworkX DiGraph.

    Returns a deep copy of the underlying graph so modifications
    do not affect the original FlowGraph.

    Args:
        flow_graph: The FlowGraph to export.

    Returns:
        A networkx.DiGraph with all node and edge attributes preserved.
    """
    logger.debug(
        "Exporting FlowGraph to NetworkX (%d nodes, %d edges)",
        flow_graph.node_count,
        flow_graph.edge_count,
    )
    return flow_graph.graph.copy()
