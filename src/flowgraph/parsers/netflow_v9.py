"""Parser for NetFlow v9 / IPFIX CSV exports."""

from __future__ import annotations

import logging
from pathlib import Path

from flowgraph.flow import FlowCollection
from flowgraph.parsers.csv_parser import CSVFlowParser

logger = logging.getLogger(__name__)

# NetFlow v9/IPFIX standard field names
NETFLOW_V9_COLUMN_MAP: dict[str, str] = {
    "src_ip": "sourceIPv4Address",
    "dst_ip": "destinationIPv4Address",
    "src_port": "sourceTransportPort",
    "dst_port": "destinationTransportPort",
    "protocol": "protocolIdentifier",
    "bytes": "octetDeltaCount",
    "packets": "packetDeltaCount",
    "timestamp": "flowStartMilliseconds",
    "duration": "flowDurationMilliseconds",
}

# Alternative nfdump-style column names for v9
NETFLOW_V9_ALT_MAP: dict[str, str] = {
    "src_ip": "src_addr",
    "dst_ip": "dst_addr",
    "src_port": "src_port",
    "dst_port": "dst_port",
    "protocol": "protocol",
    "bytes": "in_bytes",
    "packets": "in_packets",
    "timestamp": "first_switched",
    "duration": "duration",
}


class NetflowV9Parser(CSVFlowParser):
    """Extended CSV parser for NetFlow v9/IPFIX with duration unit conversion.

    NetFlow v9/IPFIX may report duration in milliseconds. This parser
    converts to seconds automatically when using the standard IPFIX column map.
    """

    def __init__(
        self,
        column_map: dict[str, str] | None = None,
        timestamp_format: str | None = None,
        delimiter: str = ",",
        duration_in_ms: bool = False,
    ) -> None:
        super().__init__(
            column_map=column_map,
            timestamp_format=timestamp_format,
            delimiter=delimiter,
        )
        self.duration_in_ms = duration_in_ms

    def parse_row(self, row: dict[str, str]) -> FlowRecord:  # noqa: F821
        """Parse row with optional millisecond-to-second duration conversion."""
        from flowgraph.flow import FlowRecord

        record = super().parse_row(row)
        if self.duration_in_ms:
            return FlowRecord(
                src_ip=record.src_ip,
                dst_ip=record.dst_ip,
                src_port=record.src_port,
                dst_port=record.dst_port,
                protocol=record.protocol,
                bytes=record.bytes,
                packets=record.packets,
                timestamp=record.timestamp,
                duration=record.duration / 1000.0,
            )
        return record


def parse_netflow_v9(
    source: str | Path,
    column_map: dict[str, str] | None = None,
    timestamp_format: str | None = None,
    from_string: bool = False,
    duration_in_ms: bool = False,
) -> FlowCollection:
    """Parse NetFlow v9/IPFIX CSV export data into a FlowCollection.

    Args:
        source: Path to the CSV file, or CSV string if from_string=True.
        column_map: Custom column mapping. If None, tries standard v9/IPFIX mappings.
        timestamp_format: strptime format for timestamps.
        from_string: If True, treat source as CSV string data.
        duration_in_ms: If True, convert duration values from milliseconds to seconds.

    Returns:
        FlowCollection with parsed flow records.
    """
    logger.info("Parsing NetFlow v9/IPFIX data (from_string=%s)", from_string)

    if column_map:
        parser = NetflowV9Parser(
            column_map=column_map,
            timestamp_format=timestamp_format,
            duration_in_ms=duration_in_ms,
        )
    else:
        parser = NetflowV9Parser(
            column_map=NETFLOW_V9_COLUMN_MAP,
            timestamp_format=timestamp_format,
            duration_in_ms=duration_in_ms,
        )

    if from_string:
        source_str = str(source)
        collection = parser.parse_string(source_str)
        if len(collection) == 0 and not column_map:
            logger.debug("Retrying with alternative NetFlow v9 column names")
            alt_parser = NetflowV9Parser(
                column_map=NETFLOW_V9_ALT_MAP,
                timestamp_format=timestamp_format,
                duration_in_ms=duration_in_ms,
            )
            collection = alt_parser.parse_string(source_str)
        return collection
    else:
        path = Path(source) if not isinstance(source, Path) else source
        collection = parser.parse_file(path)
        if len(collection) == 0 and not column_map:
            logger.debug("Retrying with alternative NetFlow v9 column names")
            alt_parser = NetflowV9Parser(
                column_map=NETFLOW_V9_ALT_MAP,
                timestamp_format=timestamp_format,
                duration_in_ms=duration_in_ms,
            )
            collection = alt_parser.parse_file(path)
        return collection
