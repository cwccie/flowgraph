"""Export FlowGraph to PyTorch Geometric format."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from flowgraph.graph import FlowGraph

logger = logging.getLogger(__name__)


def to_pyg(flow_graph: FlowGraph) -> Any:
    """Export a FlowGraph as a PyTorch Geometric Data object.

    Node features (per node):
        [total_out_bytes, total_out_packets, total_in_bytes, total_in_packets, unique_peers]

    Edge features (per edge):
        [total_bytes, total_packets, flow_count]

    Edge index: COO format tensor of shape [2, num_edges].

    Args:
        flow_graph: The FlowGraph to export.

    Returns:
        torch_geometric.data.Data object with node features (x),
        edge features (edge_attr), and edge index (edge_index).

    Raises:
        ImportError: If torch or torch-geometric is not installed.
    """
    try:
        import torch
        from torch_geometric.data import Data
    except ImportError as e:
        raise ImportError(
            "PyTorch Geometric is required for to_pyg(). "
            "Install with: pip install torch torch-geometric"
        ) from e

    graph = flow_graph.graph
    nodes = list(graph.nodes())
    node_to_idx = {node: idx for idx, node in enumerate(nodes)}

    logger.debug(
        "Exporting FlowGraph to PyG (%d nodes, %d edges)",
        len(nodes),
        graph.number_of_edges(),
    )

    # Build node feature matrix
    node_features = []
    for node in nodes:
        attrs = graph.nodes[node]
        node_features.append([
            float(attrs.get("total_out_bytes", 0)),
            float(attrs.get("total_out_packets", 0)),
            float(attrs.get("total_in_bytes", 0)),
            float(attrs.get("total_in_packets", 0)),
            float(attrs.get("unique_peers", 0)),
        ])

    # Build edge index and edge features
    src_indices = []
    dst_indices = []
    edge_features = []

    for src, dst, attrs in graph.edges(data=True):
        src_indices.append(node_to_idx[src])
        dst_indices.append(node_to_idx[dst])
        edge_features.append([
            float(attrs.get("total_bytes", 0)),
            float(attrs.get("total_packets", 0)),
            float(attrs.get("flow_count", 0)),
        ])

    x = torch.tensor(node_features, dtype=torch.float32)
    edge_index = torch.tensor([src_indices, dst_indices], dtype=torch.long)
    if edge_features:
        edge_attr = torch.tensor(edge_features, dtype=torch.float32)
    else:
        edge_attr = torch.zeros((0, 3), dtype=torch.float32)

    data = Data(x=x, edge_index=edge_index, edge_attr=edge_attr)
    data.node_names = nodes

    return data
