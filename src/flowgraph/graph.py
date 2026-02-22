"""Flow graph construction from flow records."""

from __future__ import annotations

import ipaddress
import logging
from collections import defaultdict
from collections.abc import Iterable
from typing import Any

import networkx as nx

from flowgraph.flow import FlowRecord

logger = logging.getLogger(__name__)


def _subnet_key(ip: str, prefix_len: int) -> str:
    """Convert an IP address to its subnet representation."""
    try:
        ipaddress.ip_address(ip)
        network = ipaddress.ip_network(f"{ip}/{prefix_len}", strict=False)
        return str(network.network_address)
    except ValueError:
        return ip


class FlowGraph:
    """A communication graph built from network flow records.

    Nodes represent IP addresses (or subnets). Edges represent traffic
    between node pairs. Both nodes and edges carry aggregate traffic attributes.

    Attributes:
        graph: The underlying networkx.DiGraph.
    """

    def __init__(self) -> None:
        self.graph: nx.DiGraph = nx.DiGraph()
        self._flow_count: int = 0

    @property
    def flow_count(self) -> int:
        """Number of flow records used to build this graph."""
        return self._flow_count

    @property
    def node_count(self) -> int:
        """Number of nodes in the graph."""
        return self.graph.number_of_nodes()

    @property
    def edge_count(self) -> int:
        """Number of edges in the graph."""
        return self.graph.number_of_edges()

    def build(
        self,
        flows: Iterable[FlowRecord],
        aggregate_by: str = "ip",
        subnet_prefix: int = 24,
    ) -> FlowGraph:
        """Build the communication graph from flow records.

        Args:
            flows: Iterable of FlowRecord objects.
            aggregate_by: Aggregation method — "ip" for per-IP nodes,
                "subnet" for subnet-level aggregation.
            subnet_prefix: Subnet prefix length when aggregate_by="subnet".

        Returns:
            Self, for method chaining.
        """
        if aggregate_by not in ("ip", "subnet"):
            raise ValueError(f"aggregate_by must be 'ip' or 'subnet', got {aggregate_by!r}")

        logger.info("Building flow graph (aggregate_by=%s)", aggregate_by)

        # Edge accumulator: (src, dst) -> {bytes, packets, flow_count, protocols, ports}
        edge_data: dict[tuple[str, str], dict[str, Any]] = defaultdict(
            lambda: {
                "total_bytes": 0,
                "total_packets": 0,
                "flow_count": 0,
                "protocols": set(),
                "ports": set(),
            }
        )

        # Node accumulator
        node_out_bytes: dict[str, int] = defaultdict(int)
        node_out_packets: dict[str, int] = defaultdict(int)
        node_in_bytes: dict[str, int] = defaultdict(int)
        node_in_packets: dict[str, int] = defaultdict(int)
        node_peers: dict[str, set[str]] = defaultdict(set)

        count = 0
        for flow in flows:
            if aggregate_by == "subnet":
                src = _subnet_key(flow.src_ip, subnet_prefix)
                dst = _subnet_key(flow.dst_ip, subnet_prefix)
            else:
                src = flow.src_ip
                dst = flow.dst_ip

            key = (src, dst)
            edge_data[key]["total_bytes"] += flow.bytes
            edge_data[key]["total_packets"] += flow.packets
            edge_data[key]["flow_count"] += 1
            edge_data[key]["protocols"].add(flow.protocol)
            edge_data[key]["ports"].add(flow.src_port)
            edge_data[key]["ports"].add(flow.dst_port)

            node_out_bytes[src] += flow.bytes
            node_out_packets[src] += flow.packets
            node_in_bytes[dst] += flow.bytes
            node_in_packets[dst] += flow.packets
            node_peers[src].add(dst)
            node_peers[dst].add(src)

            count += 1

        self._flow_count = count

        # Build the networkx graph
        all_nodes = set(node_out_bytes.keys()) | set(node_in_bytes.keys())
        for node in all_nodes:
            self.graph.add_node(
                node,
                total_out_bytes=node_out_bytes[node],
                total_out_packets=node_out_packets[node],
                total_in_bytes=node_in_bytes[node],
                total_in_packets=node_in_packets[node],
                unique_peers=len(node_peers[node]),
            )

        for (src, dst), data in edge_data.items():
            self.graph.add_edge(
                src,
                dst,
                total_bytes=data["total_bytes"],
                total_packets=data["total_packets"],
                flow_count=data["flow_count"],
                protocols=sorted(data["protocols"]),
                ports=sorted(data["ports"]),
            )

        logger.info(
            "Graph built: %d nodes, %d edges from %d flows",
            self.node_count,
            self.edge_count,
            count,
        )
        return self

    def get_node_attrs(self, node: str) -> dict[str, Any]:
        """Return attributes for a given node."""
        return dict(self.graph.nodes[node])

    def get_edge_attrs(self, src: str, dst: str) -> dict[str, Any]:
        """Return attributes for a given edge."""
        return dict(self.graph.edges[src, dst])

    def top_talkers(self, n: int = 10, by: str = "total_out_bytes") -> list[tuple[str, int]]:
        """Return the top N nodes by the given attribute.

        Args:
            n: Number of top nodes to return.
            by: Node attribute to sort by.

        Returns:
            List of (node, value) tuples sorted descending.
        """
        nodes_with_attr = [
            (node, attrs.get(by, 0)) for node, attrs in self.graph.nodes(data=True)
        ]
        nodes_with_attr.sort(key=lambda x: x[1], reverse=True)
        return nodes_with_attr[:n]

    def to_networkx(self) -> nx.DiGraph:
        """Return a copy of the underlying networkx DiGraph."""
        return self.graph.copy()
