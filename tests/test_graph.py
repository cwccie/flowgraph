"""Tests for FlowGraph construction and attributes."""

from __future__ import annotations

import pytest

from flowgraph.flow import FlowCollection
from flowgraph.graph import FlowGraph


class TestFlowGraphBuild:
    """Tests for FlowGraph.build()."""

    def test_build_normal_traffic(self, normal_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(normal_traffic)
        assert fg.node_count == 6  # 3 src + 3 dst IPs
        assert fg.edge_count > 0
        assert fg.flow_count == 20

    def test_build_scan_traffic(self, scan_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(scan_traffic)
        assert fg.node_count == 2  # scanner + target
        assert fg.edge_count == 1  # one direction
        assert fg.flow_count == 25

    def test_build_ddos_traffic(self, ddos_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(ddos_traffic)
        assert fg.node_count == 31  # 30 attackers + 1 target
        assert fg.edge_count == 30  # each attacker -> target
        assert fg.flow_count == 30

    def test_build_empty(self) -> None:
        fg = FlowGraph().build([])
        assert fg.node_count == 0
        assert fg.edge_count == 0
        assert fg.flow_count == 0

    def test_build_returns_self(self, normal_traffic: FlowCollection) -> None:
        fg = FlowGraph()
        result = fg.build(normal_traffic)
        assert result is fg

    def test_invalid_aggregate_by(self, normal_traffic: FlowCollection) -> None:
        with pytest.raises(ValueError, match="aggregate_by"):
            FlowGraph().build(normal_traffic, aggregate_by="invalid")


class TestFlowGraphAggregation:
    """Tests for subnet aggregation."""

    def test_subnet_aggregation(self, normal_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(normal_traffic, aggregate_by="subnet", subnet_prefix=24)
        # 192.168.1.0, 10.0.0.0, 172.16.0.0
        assert fg.node_count == 3
        assert fg.flow_count == 20

    def test_subnet_aggregation_wider(self, normal_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(normal_traffic, aggregate_by="subnet", subnet_prefix=16)
        # 192.168.0.0, 10.0.0.0, 172.16.0.0
        assert fg.node_count == 3

    def test_ip_vs_subnet(self, normal_traffic: FlowCollection) -> None:
        fg_ip = FlowGraph().build(normal_traffic, aggregate_by="ip")
        fg_sub = FlowGraph().build(normal_traffic, aggregate_by="subnet")
        assert fg_ip.node_count >= fg_sub.node_count


class TestFlowGraphAttributes:
    """Tests for node and edge attributes."""

    def test_edge_attributes(self, scan_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(scan_traffic)
        attrs = fg.get_edge_attrs("192.168.1.100", "10.0.0.50")
        assert attrs["total_bytes"] == 60 * 25
        assert attrs["total_packets"] == 25
        assert attrs["flow_count"] == 25
        assert 6 in attrs["protocols"]
        assert len(attrs["ports"]) > 0

    def test_node_attributes_out(self, scan_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(scan_traffic)
        attrs = fg.get_node_attrs("192.168.1.100")
        assert attrs["total_out_bytes"] == 60 * 25
        assert attrs["total_out_packets"] == 25
        assert attrs["unique_peers"] == 1

    def test_node_attributes_in(self, scan_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(scan_traffic)
        attrs = fg.get_node_attrs("10.0.0.50")
        assert attrs["total_in_bytes"] == 60 * 25
        assert attrs["total_in_packets"] == 25
        assert attrs["unique_peers"] == 1

    def test_ddos_target_attributes(self, ddos_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(ddos_traffic)
        attrs = fg.get_node_attrs("192.168.1.1")
        assert attrs["total_in_bytes"] == 1400 * 30
        assert attrs["unique_peers"] == 30

    def test_bidirectional_traffic(self, csv_netflow_v5_data: str) -> None:
        from flowgraph.parsers.netflow_v5 import parse_netflow_v5
        flows = parse_netflow_v5(csv_netflow_v5_data, from_string=True)
        fg = FlowGraph().build(flows)
        # 192.168.1.10 -> 10.0.0.1 and 10.0.0.1 -> 192.168.1.10
        node_attrs = fg.get_node_attrs("192.168.1.10")
        assert node_attrs["total_out_bytes"] > 0
        assert node_attrs["total_in_bytes"] > 0


class TestFlowGraphTopTalkers:
    """Tests for top_talkers()."""

    def test_top_talkers_default(self, normal_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(normal_traffic)
        top = fg.top_talkers(n=3)
        assert len(top) == 3
        # Should be sorted descending
        assert top[0][1] >= top[1][1] >= top[2][1]

    def test_top_talkers_by_in_bytes(self, ddos_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(ddos_traffic)
        top = fg.top_talkers(n=1, by="total_in_bytes")
        assert top[0][0] == "192.168.1.1"  # DDoS target

    def test_top_talkers_by_peers(self, ddos_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(ddos_traffic)
        top = fg.top_talkers(n=1, by="unique_peers")
        assert top[0][0] == "192.168.1.1"
        assert top[0][1] == 30


class TestFlowGraphNetworkX:
    """Tests for to_networkx() export."""

    def test_to_networkx_returns_copy(self, normal_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(normal_traffic)
        nx_graph = fg.to_networkx()
        nx_graph.remove_node(list(nx_graph.nodes())[0])
        assert fg.node_count > nx_graph.number_of_nodes()

    def test_to_networkx_preserves_attrs(self, scan_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(scan_traffic)
        nx_graph = fg.to_networkx()
        for node, attrs in nx_graph.nodes(data=True):
            assert "total_out_bytes" in attrs
            assert "unique_peers" in attrs
