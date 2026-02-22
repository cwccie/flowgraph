"""Tests for flow data parsers."""

from __future__ import annotations

from pathlib import Path

from flowgraph.parsers.csv_parser import CSVFlowParser
from flowgraph.parsers.netflow_v5 import parse_netflow_v5
from flowgraph.parsers.netflow_v9 import parse_netflow_v9
from flowgraph.parsers.sflow import parse_sflow


class TestCSVFlowParser:
    """Tests for the generic CSV parser."""

    def test_parse_string(self, csv_generic_data: str) -> None:
        parser = CSVFlowParser()
        collection = parser.parse_string(csv_generic_data)
        assert len(collection) == 3

    def test_parse_file(self, csv_generic_data: str, tmp_path: Path) -> None:
        csv_file = tmp_path / "test.csv"
        csv_file.write_text(csv_generic_data, encoding="utf-8")
        parser = CSVFlowParser()
        collection = parser.parse_file(csv_file)
        assert len(collection) == 3

    def test_parse_with_custom_delimiter(self) -> None:
        data = (
            "src_ip;dst_ip;src_port;dst_port;protocol;bytes;packets;timestamp;duration\n"
            "1.1.1.1;2.2.2.2;80;443;6;100;1;2026-01-15T10:00:00;0.5\n"
        )
        parser = CSVFlowParser(delimiter=";")
        collection = parser.parse_string(data)
        assert len(collection) == 1
        assert collection[0].src_ip == "1.1.1.1"

    def test_parse_custom_column_map(self) -> None:
        data = (
            "source,dest,sport,dport,proto,octets,pkts,time,dur\n"
            "1.1.1.1,2.2.2.2,80,443,6,100,1,2026-01-15T10:00:00,0.5\n"
        )
        col_map = {
            "src_ip": "source",
            "dst_ip": "dest",
            "src_port": "sport",
            "dst_port": "dport",
            "protocol": "proto",
            "bytes": "octets",
            "packets": "pkts",
            "timestamp": "time",
            "duration": "dur",
        }
        parser = CSVFlowParser(column_map=col_map)
        collection = parser.parse_string(data)
        assert len(collection) == 1

    def test_parse_custom_timestamp_format(self) -> None:
        data = (
            "src_ip,dst_ip,src_port,dst_port,protocol,bytes,packets,timestamp,duration\n"
            "1.1.1.1,2.2.2.2,80,443,6,100,1,01/15/2026 10:00:00,0.5\n"
        )
        parser = CSVFlowParser(timestamp_format="%m/%d/%Y %H:%M:%S")
        collection = parser.parse_string(data)
        assert len(collection) == 1

    def test_parse_skips_bad_rows(self) -> None:
        data = (
            "src_ip,dst_ip,src_port,dst_port,protocol,bytes,packets,timestamp,duration\n"
            "1.1.1.1,2.2.2.2,80,443,6,100,1,2026-01-15T10:00:00,0.5\n"
            "bad,row,not,a,number,here,nope,invalid,data\n"
            "3.3.3.3,4.4.4.4,8080,443,6,200,2,2026-01-15T10:00:05,1.0\n"
        )
        parser = CSVFlowParser()
        collection = parser.parse_string(data)
        assert len(collection) == 2

    def test_parse_empty_string(self) -> None:
        parser = CSVFlowParser()
        collection = parser.parse_string("")
        assert len(collection) == 0

    def test_parse_missing_duration_uses_default(self) -> None:
        data = (
            "src_ip,dst_ip,src_port,dst_port,protocol,bytes,packets,timestamp\n"
            "1.1.1.1,2.2.2.2,80,443,6,100,1,2026-01-15T10:00:00\n"
        )
        parser = CSVFlowParser()
        collection = parser.parse_string(data)
        assert len(collection) == 1
        assert collection[0].duration == 0.0


class TestNetflowV5Parser:
    """Tests for NetFlow v5 parser."""

    def test_parse_string(self, csv_netflow_v5_data: str) -> None:
        collection = parse_netflow_v5(csv_netflow_v5_data, from_string=True)
        assert len(collection) == 5

    def test_parse_file(self, csv_netflow_v5_data: str, tmp_path: Path) -> None:
        csv_file = tmp_path / "netflow_v5.csv"
        csv_file.write_text(csv_netflow_v5_data, encoding="utf-8")
        collection = parse_netflow_v5(csv_file)
        assert len(collection) == 5

    def test_parse_record_values(self, csv_netflow_v5_data: str) -> None:
        collection = parse_netflow_v5(csv_netflow_v5_data, from_string=True)
        first = collection[0]
        assert first.src_ip == "192.168.1.10"
        assert first.dst_ip == "10.0.0.1"
        assert first.src_port == 54321
        assert first.dst_port == 443
        assert first.protocol == 6
        assert first.bytes == 1500
        assert first.packets == 10

    def test_parse_alt_column_names(self) -> None:
        data = (
            "sa,da,sp,dp,pr,ibyt,ipkt,ts,td\n"
            "1.1.1.1,2.2.2.2,80,443,6,100,1,2026-01-15T10:00:00,0.5\n"
        )
        collection = parse_netflow_v5(data, from_string=True)
        assert len(collection) == 1

    def test_parse_with_custom_map(self) -> None:
        data = (
            "SRC,DST,SP,DP,PR,BYT,PKT,TS,DUR\n"
            "1.1.1.1,2.2.2.2,80,443,6,100,1,2026-01-15T10:00:00,0.5\n"
        )
        col_map = {
            "src_ip": "SRC", "dst_ip": "DST", "src_port": "SP", "dst_port": "DP",
            "protocol": "PR", "bytes": "BYT", "packets": "PKT", "timestamp": "TS",
            "duration": "DUR",
        }
        collection = parse_netflow_v5(data, column_map=col_map, from_string=True)
        assert len(collection) == 1


class TestNetflowV9Parser:
    """Tests for NetFlow v9/IPFIX parser."""

    def test_parse_string(self, csv_netflow_v9_data: str) -> None:
        collection = parse_netflow_v9(csv_netflow_v9_data, from_string=True)
        assert len(collection) == 3

    def test_parse_file(self, csv_netflow_v9_data: str, tmp_path: Path) -> None:
        csv_file = tmp_path / "netflow_v9.csv"
        csv_file.write_text(csv_netflow_v9_data, encoding="utf-8")
        collection = parse_netflow_v9(csv_file)
        assert len(collection) == 3

    def test_duration_in_ms(self, csv_netflow_v9_data: str) -> None:
        collection = parse_netflow_v9(
            csv_netflow_v9_data, from_string=True, duration_in_ms=True
        )
        assert len(collection) == 3
        assert collection[0].duration == 1.5  # 1500ms -> 1.5s

    def test_parse_alt_column_names(self) -> None:
        data = (
            "src_addr,dst_addr,src_port,dst_port,protocol,in_bytes,in_packets,"
            "first_switched,duration\n"
            "1.1.1.1,2.2.2.2,80,443,6,100,1,2026-01-15T10:00:00,0.5\n"
        )
        collection = parse_netflow_v9(data, from_string=True)
        assert len(collection) == 1


class TestSFlowParser:
    """Tests for sFlow parser."""

    def test_parse_string(self, csv_sflow_data: str) -> None:
        collection = parse_sflow(csv_sflow_data, from_string=True)
        assert len(collection) == 4

    def test_parse_file(self, csv_sflow_data: str, tmp_path: Path) -> None:
        csv_file = tmp_path / "sflow.csv"
        csv_file.write_text(csv_sflow_data, encoding="utf-8")
        collection = parse_sflow(csv_file)
        assert len(collection) == 4

    def test_parse_record_values(self, csv_sflow_data: str) -> None:
        collection = parse_sflow(csv_sflow_data, from_string=True)
        first = collection[0]
        assert first.src_ip == "192.168.1.10"
        assert first.dst_ip == "10.0.0.1"
        assert first.protocol == 6

    def test_parse_alt_column_names(self) -> None:
        data = (
            "src_ip,dst_ip,src_port,dst_port,protocol,bytes,frames,timestamp,duration\n"
            "1.1.1.1,2.2.2.2,80,443,6,100,1,2026-01-15T10:00:00,0.5\n"
        )
        collection = parse_sflow(data, from_string=True)
        assert len(collection) == 1
