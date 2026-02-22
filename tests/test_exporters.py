"""Tests for graph exporters (NetworkX, JSON, PyG)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from flowgraph.exporters.json_export import from_json, to_json
from flowgraph.exporters.networkx_export import to_networkx
from flowgraph.flow import FlowCollection
from flowgraph.graph import FlowGraph


class TestNetworkXExport:
    """Tests for to_networkx() exporter."""

    def test_export_basic(self, normal_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(normal_traffic)
        nx_graph = to_networkx(fg)
        assert nx_graph.number_of_nodes() == fg.node_count
        assert nx_graph.number_of_edges() == fg.edge_count

    def test_export_is_copy(self, normal_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(normal_traffic)
        nx_graph = to_networkx(fg)
        nx_graph.clear()
        assert fg.node_count > 0

    def test_export_preserves_node_attrs(self, scan_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(scan_traffic)
        nx_graph = to_networkx(fg)
        for _, attrs in nx_graph.nodes(data=True):
            assert "total_out_bytes" in attrs
            assert "total_in_bytes" in attrs

    def test_export_preserves_edge_attrs(self, scan_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(scan_traffic)
        nx_graph = to_networkx(fg)
        for _, _, attrs in nx_graph.edges(data=True):
            assert "total_bytes" in attrs
            assert "flow_count" in attrs


class TestJSONExport:
    """Tests for JSON export/import."""

    def test_to_json_string(self, normal_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(normal_traffic)
        json_str = to_json(fg)
        data = json.loads(json_str)
        assert data["node_count"] == 6
        assert data["edge_count"] > 0
        assert len(data["nodes"]) == 6

    def test_to_json_file(self, normal_traffic: FlowCollection, tmp_path: Path) -> None:
        fg = FlowGraph().build(normal_traffic)
        out_path = tmp_path / "graph.json"
        to_json(fg, path=out_path)
        assert out_path.exists()
        data = json.loads(out_path.read_text())
        assert data["node_count"] == 6

    def test_roundtrip(self, normal_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(normal_traffic)
        json_str = to_json(fg)
        fg2 = from_json(json_str)
        assert fg2.node_count == fg.node_count
        assert fg2.edge_count == fg.edge_count
        assert fg2.flow_count == fg.flow_count

    def test_roundtrip_file(self, normal_traffic: FlowCollection, tmp_path: Path) -> None:
        fg = FlowGraph().build(normal_traffic)
        out_path = tmp_path / "graph.json"
        to_json(fg, path=out_path)
        fg2 = from_json(out_path)
        assert fg2.node_count == fg.node_count
        assert fg2.edge_count == fg.edge_count

    def test_roundtrip_preserves_attrs(self, scan_traffic: FlowCollection) -> None:
        fg = FlowGraph().build(scan_traffic)
        json_str = to_json(fg)
        fg2 = from_json(json_str)
        orig_attrs = fg.get_node_attrs("192.168.1.100")
        new_attrs = fg2.get_node_attrs("192.168.1.100")
        assert orig_attrs["total_out_bytes"] == new_attrs["total_out_bytes"]

    def test_empty_graph_roundtrip(self) -> None:
        fg = FlowGraph().build([])
        json_str = to_json(fg)
        fg2 = from_json(json_str)
        assert fg2.node_count == 0
        assert fg2.edge_count == 0


class TestPyGExport:
    """Tests for PyTorch Geometric export."""

    def test_pyg_import_error(self, normal_traffic: FlowCollection) -> None:
        """Test that missing torch-geometric raises ImportError."""
        # This test will pass if torch-geometric is not installed
        # and fail gracefully if it is
        import importlib.util
        if importlib.util.find_spec("torch_geometric") is not None:
            pytest.skip("torch-geometric is installed, skipping import error test")
        else:
            from flowgraph.exporters.pyg_export import to_pyg
            fg = FlowGraph().build(normal_traffic)
            with pytest.raises(ImportError, match="PyTorch Geometric"):
                to_pyg(fg)
