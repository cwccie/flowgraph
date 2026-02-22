"""Tests for temporal windowing."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from flowgraph.flow import FlowCollection
from flowgraph.temporal import TemporalFlowGraph, _parse_window_size


class TestParseWindowSize:
    """Tests for window size parsing."""

    def test_minutes(self) -> None:
        assert _parse_window_size("5min") == timedelta(minutes=5)

    def test_hours(self) -> None:
        assert _parse_window_size("1h") == timedelta(hours=1)

    def test_seconds(self) -> None:
        assert _parse_window_size("30s") == timedelta(seconds=30)

    def test_days(self) -> None:
        assert _parse_window_size("1d") == timedelta(days=1)

    def test_combined(self) -> None:
        assert _parse_window_size("2h30min") == timedelta(hours=2, minutes=30)

    def test_with_spaces(self) -> None:
        assert _parse_window_size(" 5 min ") == timedelta(minutes=5)

    def test_invalid_raises(self) -> None:
        with pytest.raises(ValueError):
            _parse_window_size("invalid")

    def test_empty_raises(self) -> None:
        with pytest.raises(ValueError):
            _parse_window_size("")


class TestTemporalFlowGraph:
    """Tests for TemporalFlowGraph windowing."""

    def test_basic_windowing(self, temporal_traffic: FlowCollection) -> None:
        tfg = TemporalFlowGraph(window_size="5min")
        graphs = tfg.windows(temporal_traffic)
        assert len(graphs) >= 2
        # Each graph should have some flows
        total_flows = sum(g.flow_count for g in graphs)
        assert total_flows == 60

    def test_small_windows(self, temporal_traffic: FlowCollection) -> None:
        tfg = TemporalFlowGraph(window_size="1min")
        graphs = tfg.windows(temporal_traffic)
        assert len(graphs) >= 10
        total_flows = sum(g.flow_count for g in graphs)
        assert total_flows == 60

    def test_large_window(self, temporal_traffic: FlowCollection) -> None:
        tfg = TemporalFlowGraph(window_size="1h")
        graphs = tfg.windows(temporal_traffic)
        assert len(graphs) == 1
        assert graphs[0].flow_count == 60

    def test_empty_flows(self) -> None:
        tfg = TemporalFlowGraph(window_size="5min")
        graphs = tfg.windows([])
        assert len(graphs) == 0

    def test_window_boundaries(
        self, temporal_traffic: FlowCollection, base_timestamp: datetime
    ) -> None:
        tfg = TemporalFlowGraph(window_size="10min")
        boundaries = tfg.window_boundaries(temporal_traffic)
        assert len(boundaries) >= 1
        assert boundaries[0][0] == base_timestamp
        for start, end in boundaries:
            assert end - start == timedelta(minutes=10)

    def test_custom_start_end(
        self, temporal_traffic: FlowCollection, base_timestamp: datetime
    ) -> None:
        tfg = TemporalFlowGraph(window_size="5min")
        start = base_timestamp + timedelta(minutes=5)
        end = base_timestamp + timedelta(minutes=15)
        graphs = tfg.windows(temporal_traffic, start=start, end=end)
        assert len(graphs) >= 2

    def test_subnet_aggregation_in_windows(
        self, temporal_traffic: FlowCollection
    ) -> None:
        tfg = TemporalFlowGraph(window_size="5min", aggregate_by="subnet")
        graphs = tfg.windows(temporal_traffic)
        for g in graphs:
            if g.node_count > 0:
                # Subnet aggregation should reduce node count
                assert g.node_count <= 2  # At most 2 subnets

    def test_scan_pattern_windowing(self, scan_traffic: FlowCollection) -> None:
        tfg = TemporalFlowGraph(window_size="1s")
        graphs = tfg.windows(scan_traffic)
        # Scan happens in ~1.25 seconds
        assert len(graphs) >= 1
        total_flows = sum(g.flow_count for g in graphs)
        assert total_flows == 25

    def test_ddos_pattern_windowing(self, ddos_traffic: FlowCollection) -> None:
        tfg = TemporalFlowGraph(window_size="1s")
        graphs = tfg.windows(ddos_traffic)
        total_flows = sum(g.flow_count for g in graphs)
        assert total_flows == 30
