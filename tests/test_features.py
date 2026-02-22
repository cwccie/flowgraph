"""Tests for graph-level feature computation."""

from __future__ import annotations

from flowgraph.features import compute_features
from flowgraph.flow import FlowCollection
from flowgraph.graph import FlowGraph


class TestComputeFeatures:
    """Tests for compute_features()."""

    def test_basic_features(self, normal_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(normal_traffic)
        feats = compute_features(fg)
        assert feats["node_count"] == 6
        assert feats["edge_count"] > 0
        assert feats["flow_count"] == 20
        assert 0 <= feats["density"] <= 1
        assert feats["avg_degree"] > 0

    def test_scan_features(self, scan_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(scan_traffic)
        feats = compute_features(fg)
        assert feats["node_count"] == 2
        assert feats["edge_count"] == 1
        # Scanner has out-degree 1, target has in-degree 1
        assert feats["max_out_degree"] == 1
        assert feats["max_in_degree"] == 1

    def test_ddos_features(self, ddos_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(ddos_traffic)
        feats = compute_features(fg)
        assert feats["node_count"] == 31
        assert feats["edge_count"] == 30
        # DDoS target should have max in-degree
        assert feats["max_in_degree"] == 30
        # Low density (star topology)
        assert feats["density"] < 0.1
        # Single connected component
        assert feats["largest_component_ratio"] == 1.0

    def test_empty_graph(self) -> None:
        fg = FlowGraph().build([])
        feats = compute_features(fg)
        assert feats["node_count"] == 0
        assert feats["edge_count"] == 0
        assert feats["density"] == 0
        assert feats["avg_degree"] == 0.0
        assert feats["clustering_coefficient"] == 0.0
        assert feats["largest_component_ratio"] == 0.0

    def test_clustering_coefficient(self, normal_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(normal_traffic)
        feats = compute_features(fg)
        assert 0 <= feats["clustering_coefficient"] <= 1

    def test_reciprocity(self, csv_netflow_v5_data: str) -> None:
        from flowgraph.parsers.netflow_v5 import parse_netflow_v5
        flows = parse_netflow_v5(csv_netflow_v5_data, from_string=True)
        fg = FlowGraph().build(flows)
        feats = compute_features(fg)
        # There is bidirectional traffic between 192.168.1.10 and 10.0.0.1
        assert feats["reciprocity"] > 0

    def test_traffic_volume_features(self, normal_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(normal_traffic)
        feats = compute_features(fg)
        assert feats["total_flow_bytes"] > 0
        assert feats["total_flow_packets"] > 0
        # Total bytes should match what we know from the flows
        assert feats["total_flow_bytes"] == normal_traffic.total_bytes()
        assert feats["total_flow_packets"] == normal_traffic.total_packets()

    def test_feature_keys(self, normal_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(normal_traffic)
        feats = compute_features(fg)
        expected_keys = {
            "node_count", "edge_count", "flow_count", "density",
            "avg_in_degree", "avg_out_degree", "avg_degree",
            "max_in_degree", "max_out_degree",
            "clustering_coefficient", "largest_component_ratio",
            "reciprocity", "total_flow_bytes", "total_flow_packets",
        }
        assert set(feats.keys()) == expected_keys

    def test_mixed_protocols(self, mixed_protocol_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(mixed_protocol_traffic)
        feats = compute_features(fg)
        assert feats["node_count"] == 2
        assert feats["edge_count"] == 1  # all same direction
