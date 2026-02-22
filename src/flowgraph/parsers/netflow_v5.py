"""Parser for NetFlow v5 CSV/text exports."""

from __future__ import annotations

import logging
from pathlib import Path

from flowgraph.flow import FlowCollection
from flowgraph.parsers.csv_parser import CSVFlowParser

logger = logging.getLogger(__name__)

# Standard NetFlow v5 export column names from common tools (nfdump, flow-tools, etc.)
NETFLOW_V5_COLUMN_MAP: dict[str, str] = {
    "src_ip": "src_addr",
    "dst_ip": "dst_addr",
    "src_port": "src_port",
    "dst_port": "dst_port",
    "protocol": "protocol",
    "bytes": "bytes",
    "packets": "packets",
    "timestamp": "first_switched",
    "duration": "duration",
}

# Alternative column names from nfdump CSV output
NETFLOW_V5_ALT_MAP: dict[str, str] = {
    "src_ip": "sa",
    "dst_ip": "da",
    "src_port": "sp",
    "dst_port": "dp",
    "protocol": "pr",
    "bytes": "ibyt",
    "packets": "ipkt",
    "timestamp": "ts",
    "duration": "td",
}


def parse_netflow_v5(
    source: str | Path,
    column_map: dict[str, str] | None = None,
    timestamp_format: str | None = None,
    from_string: bool = False,
) -> FlowCollection:
    """Parse NetFlow v5 CSV export data into a FlowCollection.

    Supports standard nfdump and flow-tools CSV export formats. If the default
    column mapping does not match your export, provide a custom column_map.

    Args:
        source: Path to the CSV file, or a CSV string if from_string=True.
        column_map: Custom column name mapping. If None, tries standard v5 mappings.
        timestamp_format: strptime format for timestamps.
        from_string: If True, treat source as CSV string data.

    Returns:
        FlowCollection with parsed flow records.
    """
    logger.info("Parsing NetFlow v5 data (from_string=%s)", from_string)

    if column_map:
        parser = CSVFlowParser(column_map=column_map, timestamp_format=timestamp_format)
    else:
        parser = CSVFlowParser(
            column_map=NETFLOW_V5_COLUMN_MAP, timestamp_format=timestamp_format
        )

    if from_string:
        source_str = str(source)
        collection = parser.parse_string(source_str)
        # If no records parsed, try alternative column names
        if len(collection) == 0 and not column_map:
            logger.debug("Retrying with alternative NetFlow v5 column names")
            alt_parser = CSVFlowParser(
                column_map=NETFLOW_V5_ALT_MAP, timestamp_format=timestamp_format
            )
            collection = alt_parser.parse_string(source_str)
        return collection
    else:
        path = Path(source) if not isinstance(source, Path) else source
        collection = parser.parse_file(path)
        if len(collection) == 0 and not column_map:
            logger.debug("Retrying with alternative NetFlow v5 column names")
            alt_parser = CSVFlowParser(
                column_map=NETFLOW_V5_ALT_MAP, timestamp_format=timestamp_format
            )
            collection = alt_parser.parse_file(path)
        return collection
