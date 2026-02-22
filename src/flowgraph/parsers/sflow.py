"""Parser for sFlow CSV exports."""

from __future__ import annotations

import logging
from pathlib import Path

from flowgraph.flow import FlowCollection
from flowgraph.parsers.csv_parser import CSVFlowParser

logger = logging.getLogger(__name__)

# Standard sFlow CSV column names (sflowtool, InMon, etc.)
SFLOW_COLUMN_MAP: dict[str, str] = {
    "src_ip": "srcIP",
    "dst_ip": "dstIP",
    "src_port": "srcPort",
    "dst_port": "dstPort",
    "protocol": "IPProtocol",
    "bytes": "sampledPacketSize",
    "packets": "samplePool",
    "timestamp": "datagramTimestamp",
    "duration": "duration",
}

# Alternative column names (sFlow-RT, pmacct, etc.)
SFLOW_ALT_MAP: dict[str, str] = {
    "src_ip": "src_ip",
    "dst_ip": "dst_ip",
    "src_port": "src_port",
    "dst_port": "dst_port",
    "protocol": "protocol",
    "bytes": "bytes",
    "packets": "frames",
    "timestamp": "timestamp",
    "duration": "duration",
}


def parse_sflow(
    source: str | Path,
    column_map: dict[str, str] | None = None,
    timestamp_format: str | None = None,
    from_string: bool = False,
) -> FlowCollection:
    """Parse sFlow CSV export data into a FlowCollection.

    Supports standard sflowtool and sFlow-RT CSV output formats.

    Args:
        source: Path to the CSV file, or CSV string if from_string=True.
        column_map: Custom column mapping. If None, tries standard sFlow mappings.
        timestamp_format: strptime format for timestamps.
        from_string: If True, treat source as CSV string data.

    Returns:
        FlowCollection with parsed flow records.
    """
    logger.info("Parsing sFlow data (from_string=%s)", from_string)

    if column_map:
        parser = CSVFlowParser(column_map=column_map, timestamp_format=timestamp_format)
    else:
        parser = CSVFlowParser(column_map=SFLOW_COLUMN_MAP, timestamp_format=timestamp_format)

    if from_string:
        source_str = str(source)
        collection = parser.parse_string(source_str)
        if len(collection) == 0 and not column_map:
            logger.debug("Retrying with alternative sFlow column names")
            alt_parser = CSVFlowParser(
                column_map=SFLOW_ALT_MAP, timestamp_format=timestamp_format
            )
            collection = alt_parser.parse_string(source_str)
        return collection
    else:
        path = Path(source) if not isinstance(source, Path) else source
        collection = parser.parse_file(path)
        if len(collection) == 0 and not column_map:
            logger.debug("Retrying with alternative sFlow column names")
            alt_parser = CSVFlowParser(
                column_map=SFLOW_ALT_MAP, timestamp_format=timestamp_format
            )
            collection = alt_parser.parse_file(path)
        return collection
