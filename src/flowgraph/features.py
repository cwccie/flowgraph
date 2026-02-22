"""Compute graph-level features from FlowGraphs."""

from __future__ import annotations

import logging
from typing import Any

import networkx as nx

from flowgraph.graph import FlowGraph

logger = logging.getLogger(__name__)


def compute_features(flow_graph: FlowGraph) -> dict[str, Any]:
    """Compute graph-level structural features for a FlowGraph.

    Features computed:
        - node_count: Number of nodes.
        - edge_count: Number of edges.
        - density: Graph density (0 to 1).
        - avg_degree: Average node degree (in + out for directed).
        - avg_in_degree: Average in-degree.
        - avg_out_degree: Average out-degree.
        - clustering_coefficient: Average clustering coefficient
          (computed on the undirected projection).
        - largest_component_ratio: Fraction of nodes in the largest
          weakly connected component.
        - reciprocity: Fraction of edges that are reciprocated.
        - total_flow_bytes: Sum of edge total_bytes attributes.
        - total_flow_packets: Sum of edge total_packets attributes.

    Args:
        flow_graph: The FlowGraph to analyze.

    Returns:
        Dictionary of feature name to value.
    """
    graph = flow_graph.graph
    n = graph.number_of_nodes()
    m = graph.number_of_edges()

    logger.debug("Computing features for graph with %d nodes, %d edges", n, m)

    features: dict[str, Any] = {
        "node_count": n,
        "edge_count": m,
        "flow_count": flow_graph.flow_count,
    }

    # Density
    features["density"] = nx.density(graph)

    # Degree statistics
    if n > 0:
        in_degrees = [d for _, d in graph.in_degree()]
        out_degrees = [d for _, d in graph.out_degree()]
        features["avg_in_degree"] = sum(in_degrees) / n
        features["avg_out_degree"] = sum(out_degrees) / n
        features["avg_degree"] = (sum(in_degrees) + sum(out_degrees)) / n
        features["max_in_degree"] = max(in_degrees)
        features["max_out_degree"] = max(out_degrees)
    else:
        features["avg_in_degree"] = 0.0
        features["avg_out_degree"] = 0.0
        features["avg_degree"] = 0.0
        features["max_in_degree"] = 0
        features["max_out_degree"] = 0

    # Clustering coefficient (on undirected projection)
    if n > 0:
        undirected = graph.to_undirected()
        features["clustering_coefficient"] = nx.average_clustering(undirected)
    else:
        features["clustering_coefficient"] = 0.0

    # Largest weakly connected component ratio
    if n > 0:
        largest_wcc = max(nx.weakly_connected_components(graph), key=len)
        features["largest_component_ratio"] = len(largest_wcc) / n
    else:
        features["largest_component_ratio"] = 0.0

    # Reciprocity
    if m > 0:
        features["reciprocity"] = nx.reciprocity(graph)
    else:
        features["reciprocity"] = 0.0

    # Traffic volume features
    total_bytes = sum(
        attrs.get("total_bytes", 0) for _, _, attrs in graph.edges(data=True)
    )
    total_packets = sum(
        attrs.get("total_packets", 0) for _, _, attrs in graph.edges(data=True)
    )
    features["total_flow_bytes"] = total_bytes
    features["total_flow_packets"] = total_packets

    logger.debug("Features computed: %s", features)
    return features
