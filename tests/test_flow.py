"""Tests for FlowRecord and FlowCollection."""

from datetime import datetime, timedelta

import pytest

from flowgraph.flow import FlowCollection, FlowRecord


class TestFlowRecord:
    """Tests for FlowRecord dataclass."""

    def test_create_basic(self, single_flow: FlowRecord) -> None:
        assert single_flow.src_ip == "192.168.1.10"
        assert single_flow.dst_ip == "10.0.0.1"
        assert single_flow.src_port == 54321
        assert single_flow.dst_port == 443
        assert single_flow.protocol == 6
        assert single_flow.bytes == 1500
        assert single_flow.packets == 10
        assert single_flow.duration == 1.5

    def test_immutable(self, single_flow: FlowRecord) -> None:
        with pytest.raises(AttributeError):
            single_flow.src_ip = "1.2.3.4"  # type: ignore[misc]

    def test_default_duration(self, base_timestamp: datetime) -> None:
        flow = FlowRecord(
            src_ip="1.1.1.1",
            dst_ip="2.2.2.2",
            src_port=80,
            dst_port=443,
            protocol=6,
            bytes=100,
            packets=1,
            timestamp=base_timestamp,
        )
        assert flow.duration == 0.0

    def test_negative_bytes_raises(self, base_timestamp: datetime) -> None:
        with pytest.raises(ValueError, match="bytes must be non-negative"):
            FlowRecord(
                src_ip="1.1.1.1",
                dst_ip="2.2.2.2",
                src_port=80,
                dst_port=443,
                protocol=6,
                bytes=-1,
                packets=1,
                timestamp=base_timestamp,
            )

    def test_negative_packets_raises(self, base_timestamp: datetime) -> None:
        with pytest.raises(ValueError, match="packets must be non-negative"):
            FlowRecord(
                src_ip="1.1.1.1",
                dst_ip="2.2.2.2",
                src_port=80,
                dst_port=443,
                protocol=6,
                bytes=100,
                packets=-1,
                timestamp=base_timestamp,
            )

    def test_negative_duration_raises(self, base_timestamp: datetime) -> None:
        with pytest.raises(ValueError, match="duration must be non-negative"):
            FlowRecord(
                src_ip="1.1.1.1",
                dst_ip="2.2.2.2",
                src_port=80,
                dst_port=443,
                protocol=6,
                bytes=100,
                packets=1,
                timestamp=base_timestamp,
                duration=-1.0,
            )

    def test_equality(self, base_timestamp: datetime) -> None:
        flow1 = FlowRecord(
            src_ip="1.1.1.1", dst_ip="2.2.2.2", src_port=80, dst_port=443,
            protocol=6, bytes=100, packets=1, timestamp=base_timestamp,
        )
        flow2 = FlowRecord(
            src_ip="1.1.1.1", dst_ip="2.2.2.2", src_port=80, dst_port=443,
            protocol=6, bytes=100, packets=1, timestamp=base_timestamp,
        )
        assert flow1 == flow2

    def test_hash(self, base_timestamp: datetime) -> None:
        flow1 = FlowRecord(
            src_ip="1.1.1.1", dst_ip="2.2.2.2", src_port=80, dst_port=443,
            protocol=6, bytes=100, packets=1, timestamp=base_timestamp,
        )
        flow2 = FlowRecord(
            src_ip="1.1.1.1", dst_ip="2.2.2.2", src_port=80, dst_port=443,
            protocol=6, bytes=100, packets=1, timestamp=base_timestamp,
        )
        assert hash(flow1) == hash(flow2)
        assert len({flow1, flow2}) == 1


class TestFlowCollection:
    """Tests for FlowCollection."""

    def test_create_empty(self) -> None:
        fc = FlowCollection()
        assert len(fc) == 0

    def test_create_with_records(self, normal_traffic: FlowCollection) -> None:
        assert len(normal_traffic) == 20

    def test_add(self, single_flow: FlowRecord) -> None:
        fc = FlowCollection()
        fc.add(single_flow)
        assert len(fc) == 1
        assert fc[0] == single_flow

    def test_extend(self, normal_traffic: FlowCollection) -> None:
        fc = FlowCollection()
        fc.extend(normal_traffic.records)
        assert len(fc) == 20

    def test_iteration(self, normal_traffic: FlowCollection) -> None:
        count = sum(1 for _ in normal_traffic)
        assert count == 20

    def test_filter_by_ip(self, normal_traffic: FlowCollection) -> None:
        filtered = normal_traffic.filter_by_ip("192.168.1.10")
        assert len(filtered) > 0
        for flow in filtered:
            assert flow.src_ip == "192.168.1.10" or flow.dst_ip == "192.168.1.10"

    def test_filter_by_port(self, normal_traffic: FlowCollection) -> None:
        filtered = normal_traffic.filter_by_port(443)
        assert len(filtered) > 0
        for flow in filtered:
            assert flow.src_port == 443 or flow.dst_port == 443

    def test_filter_by_protocol(self, normal_traffic: FlowCollection) -> None:
        filtered = normal_traffic.filter_by_protocol(6)
        assert len(filtered) == 20  # All normal traffic is TCP

    def test_filter_by_protocol_no_match(self, normal_traffic: FlowCollection) -> None:
        filtered = normal_traffic.filter_by_protocol(17)  # UDP
        assert len(filtered) == 0

    def test_filter_by_time_range(
        self, normal_traffic: FlowCollection, base_timestamp: datetime
    ) -> None:
        start = base_timestamp
        end = base_timestamp + timedelta(seconds=60)
        filtered = normal_traffic.filter_by_time_range(start, end)
        assert len(filtered) > 0
        for flow in filtered:
            assert start <= flow.timestamp <= end

    def test_filter_by_min_bytes(self, normal_traffic: FlowCollection) -> None:
        filtered = normal_traffic.filter_by_min_bytes(2000)
        assert len(filtered) > 0
        for flow in filtered:
            assert flow.bytes >= 2000

    def test_filter_custom_predicate(self, normal_traffic: FlowCollection) -> None:
        filtered = normal_traffic.filter(lambda r: r.dst_port == 80)
        assert len(filtered) > 0
        for flow in filtered:
            assert flow.dst_port == 80

    def test_unique_ips(self, normal_traffic: FlowCollection) -> None:
        ips = normal_traffic.unique_ips()
        assert "192.168.1.10" in ips
        assert "10.0.0.1" in ips
        assert len(ips) == 6  # 3 src + 3 dst

    def test_total_bytes(self, normal_traffic: FlowCollection) -> None:
        total = normal_traffic.total_bytes()
        assert total > 0
        assert total == sum(r.bytes for r in normal_traffic)

    def test_total_packets(self, normal_traffic: FlowCollection) -> None:
        total = normal_traffic.total_packets()
        assert total > 0
        assert total == sum(r.packets for r in normal_traffic)

    def test_records_property_returns_copy(self, normal_traffic: FlowCollection) -> None:
        records = normal_traffic.records
        records.clear()
        assert len(normal_traffic) == 20  # Original unchanged
