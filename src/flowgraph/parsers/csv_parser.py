"""Generic CSV parser with configurable column mapping."""

from __future__ import annotations

import csv
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from flowgraph.flow import FlowCollection, FlowRecord

logger = logging.getLogger(__name__)

# Default column mapping for generic flow CSV exports
DEFAULT_COLUMN_MAP: dict[str, str] = {
    "src_ip": "src_ip",
    "dst_ip": "dst_ip",
    "src_port": "src_port",
    "dst_port": "dst_port",
    "protocol": "protocol",
    "bytes": "bytes",
    "packets": "packets",
    "timestamp": "timestamp",
    "duration": "duration",
}


class CSVFlowParser:
    """A configurable CSV parser for flow data.

    Supports column name mapping and custom timestamp formats.

    Args:
        column_map: Maps FlowRecord field names to CSV column names.
        timestamp_format: strptime format string for parsing timestamps.
            If None, tries ISO 8601 and common formats.
        delimiter: CSV delimiter character.
    """

    TIMESTAMP_FORMATS = [
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M:%S.%f",
        "%m/%d/%Y %H:%M:%S",
        "%Y/%m/%d %H:%M:%S",
    ]

    def __init__(
        self,
        column_map: dict[str, str] | None = None,
        timestamp_format: str | None = None,
        delimiter: str = ",",
    ) -> None:
        self.column_map = column_map or dict(DEFAULT_COLUMN_MAP)
        self.timestamp_format = timestamp_format
        self.delimiter = delimiter

    def _parse_timestamp(self, value: str) -> datetime:
        """Parse a timestamp string, trying multiple formats if needed."""
        value = value.strip()
        if self.timestamp_format:
            return datetime.strptime(value, self.timestamp_format)
        for fmt in self.TIMESTAMP_FORMATS:
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue
        raise ValueError(f"Unable to parse timestamp: {value!r}")

    def _get_field(self, row: dict[str, str], field: str, default: Any = None) -> str:
        """Get a field value from a CSV row using the column mapping."""
        col_name = self.column_map.get(field, field)
        value = row.get(col_name)
        if value is None and default is not None:
            return str(default)
        if value is None:
            raise KeyError(f"Column {col_name!r} (for field {field!r}) not found in row")
        return value.strip()

    def parse_row(self, row: dict[str, str]) -> FlowRecord:
        """Parse a single CSV row into a FlowRecord."""
        return FlowRecord(
            src_ip=self._get_field(row, "src_ip"),
            dst_ip=self._get_field(row, "dst_ip"),
            src_port=int(self._get_field(row, "src_port")),
            dst_port=int(self._get_field(row, "dst_port")),
            protocol=int(self._get_field(row, "protocol")),
            bytes=int(self._get_field(row, "bytes")),
            packets=int(self._get_field(row, "packets")),
            timestamp=self._parse_timestamp(self._get_field(row, "timestamp")),
            duration=float(self._get_field(row, "duration", "0.0")),
        )

    def parse_file(self, path: str | Path) -> FlowCollection:
        """Parse a CSV file into a FlowCollection.

        Args:
            path: Path to the CSV file.

        Returns:
            FlowCollection containing all successfully parsed records.
        """
        path = Path(path)
        records: list[FlowRecord] = []
        errors = 0

        logger.info("Parsing CSV file: %s", path)
        with open(path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f, delimiter=self.delimiter)
            for line_num, row in enumerate(reader, start=2):
                try:
                    records.append(self.parse_row(row))
                except (KeyError, ValueError) as e:
                    errors += 1
                    logger.warning("Line %d: skipping row: %s", line_num, e)

        logger.info("Parsed %d records (%d errors) from %s", len(records), errors, path)
        return FlowCollection(records)

    def parse_string(self, data: str) -> FlowCollection:
        """Parse CSV data from a string into a FlowCollection."""
        records: list[FlowRecord] = []
        errors = 0
        lines = data.strip().split("\n")
        if not lines:
            return FlowCollection()

        reader = csv.DictReader(lines, delimiter=self.delimiter)
        for line_num, row in enumerate(reader, start=2):
            try:
                records.append(self.parse_row(row))
            except (KeyError, ValueError) as e:
                errors += 1
                logger.warning("Line %d: skipping row: %s", line_num, e)

        logger.info("Parsed %d records (%d errors) from string", len(records), errors)
        return FlowCollection(records)
