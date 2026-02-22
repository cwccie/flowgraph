"""Shared test fixtures with synthetic flow data."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from flowgraph.flow import FlowCollection, FlowRecord


@pytest.fixture
def base_timestamp() -> datetime:
    """A fixed base timestamp for test data."""
    return datetime(2026, 1, 15, 10, 0, 0)


@pytest.fixture
def single_flow(base_timestamp: datetime) -> FlowRecord:
    """A single flow record for basic tests."""
    return FlowRecord(
        src_ip="192.168.1.10",
        dst_ip="10.0.0.1",
        src_port=54321,
        dst_port=443,
        protocol=6,
        bytes=1500,
        packets=10,
        timestamp=base_timestamp,
        duration=1.5,
    )


@pytest.fixture
def normal_traffic(base_timestamp: datetime) -> FlowCollection:
    """Normal web browsing traffic pattern — 20 flows across 5 IPs."""
    records = []
    src_ips = ["192.168.1.10", "192.168.1.11", "192.168.1.12"]
    dst_ips = ["10.0.0.1", "10.0.0.2", "172.16.0.1"]

    for i in range(20):
        src = src_ips[i % len(src_ips)]
        dst = dst_ips[i % len(dst_ips)]
        records.append(FlowRecord(
            src_ip=src,
            dst_ip=dst,
            src_port=50000 + i,
            dst_port=443 if i % 2 == 0 else 80,
            protocol=6,
            bytes=1000 + i * 100,
            packets=5 + i,
            timestamp=base_timestamp + timedelta(seconds=i * 15),
            duration=0.5 + i * 0.1,
        ))

    return FlowCollection(records)


@pytest.fixture
def scan_traffic(base_timestamp: datetime) -> FlowCollection:
    """Port scan pattern — one source scanning many ports on one target."""
    records = []
    for port in range(1, 26):
        records.append(FlowRecord(
            src_ip="192.168.1.100",
            dst_ip="10.0.0.50",
            src_port=60000,
            dst_port=port,
            protocol=6,
            bytes=60,
            packets=1,
            timestamp=base_timestamp + timedelta(milliseconds=port * 50),
            duration=0.01,
        ))
    return FlowCollection(records)


@pytest.fixture
def ddos_traffic(base_timestamp: datetime) -> FlowCollection:
    """DDoS pattern — many sources flooding one target."""
    records = []
    for i in range(30):
        records.append(FlowRecord(
            src_ip=f"10.{i // 256}.{i % 256}.{(i * 7) % 256}",
            dst_ip="192.168.1.1",
            src_port=12345,
            dst_port=80,
            protocol=17,
            bytes=1400,
            packets=1,
            timestamp=base_timestamp + timedelta(milliseconds=i * 10),
            duration=0.001,
        ))
    return FlowCollection(records)


@pytest.fixture
def temporal_traffic(base_timestamp: datetime) -> FlowCollection:
    """Traffic spanning 30 minutes for temporal windowing tests."""
    records = []
    for i in range(60):
        records.append(FlowRecord(
            src_ip="192.168.1.10",
            dst_ip="10.0.0.1",
            src_port=50000 + i,
            dst_port=443,
            protocol=6,
            bytes=1000 + i * 50,
            packets=5,
            timestamp=base_timestamp + timedelta(seconds=i * 30),
            duration=0.5,
        ))
    return FlowCollection(records)


@pytest.fixture
def mixed_protocol_traffic(base_timestamp: datetime) -> FlowCollection:
    """Mixed protocol traffic (TCP, UDP, ICMP)."""
    records = []
    protocols = [(6, 443), (6, 80), (17, 53), (17, 123), (1, 0)]
    for i in range(15):
        proto, port = protocols[i % len(protocols)]
        records.append(FlowRecord(
            src_ip="192.168.1.10",
            dst_ip="10.0.0.1",
            src_port=50000 + i if proto != 1 else 0,
            dst_port=port,
            protocol=proto,
            bytes=500 + i * 100,
            packets=3 + i,
            timestamp=base_timestamp + timedelta(seconds=i * 10),
            duration=0.3,
        ))
    return FlowCollection(records)


@pytest.fixture
def csv_netflow_v5_data() -> str:
    """Sample NetFlow v5 CSV data with standard column names."""
    return (
        "src_addr,dst_addr,src_port,dst_port,protocol,bytes,packets,first_switched,duration\n"
        "192.168.1.10,10.0.0.1,54321,443,6,1500,10,2026-01-15T10:00:00,1.5\n"
        "192.168.1.11,10.0.0.2,54322,80,6,2000,15,2026-01-15T10:00:05,2.0\n"
        "10.0.0.1,192.168.1.10,443,54321,6,5000,20,2026-01-15T10:00:01,1.5\n"
        "192.168.1.12,172.16.0.1,54323,53,17,100,1,2026-01-15T10:00:10,0.1\n"
        "192.168.1.10,10.0.0.1,54324,443,6,3000,25,2026-01-15T10:00:15,3.0\n"
    )


@pytest.fixture
def csv_netflow_v9_data() -> str:
    """Sample NetFlow v9/IPFIX CSV data."""
    return (
        "sourceIPv4Address,destinationIPv4Address,sourceTransportPort,destinationTransportPort,"
        "protocolIdentifier,octetDeltaCount,packetDeltaCount,flowStartMilliseconds,"
        "flowDurationMilliseconds\n"
        "192.168.1.10,10.0.0.1,54321,443,6,1500,10,2026-01-15T10:00:00,1500\n"
        "192.168.1.11,10.0.0.2,54322,80,6,2000,15,2026-01-15T10:00:05,2000\n"
        "10.0.0.1,192.168.1.10,443,54321,6,5000,20,2026-01-15T10:00:01,1500\n"
    )


@pytest.fixture
def csv_sflow_data() -> str:
    """Sample sFlow CSV data."""
    return (
        "srcIP,dstIP,srcPort,dstPort,IPProtocol,sampledPacketSize,samplePool,"
        "datagramTimestamp,duration\n"
        "192.168.1.10,10.0.0.1,54321,443,6,1500,10,2026-01-15T10:00:00,1.5\n"
        "192.168.1.11,10.0.0.2,54322,80,6,2000,15,2026-01-15T10:00:05,2.0\n"
        "10.0.0.1,192.168.1.10,443,54321,6,5000,20,2026-01-15T10:00:01,1.5\n"
        "192.168.1.12,172.16.0.1,54323,53,17,100,1,2026-01-15T10:00:10,0.1\n"
    )


@pytest.fixture
def csv_generic_data() -> str:
    """Sample CSV with generic/default column names."""
    return (
        "src_ip,dst_ip,src_port,dst_port,protocol,bytes,packets,timestamp,duration\n"
        "192.168.1.10,10.0.0.1,54321,443,6,1500,10,2026-01-15T10:00:00,1.5\n"
        "192.168.1.11,10.0.0.2,54322,80,6,2000,15,2026-01-15T10:00:05,2.0\n"
        "10.0.0.1,192.168.1.10,443,54321,6,5000,20,2026-01-15T10:00:01,1.5\n"
    )
