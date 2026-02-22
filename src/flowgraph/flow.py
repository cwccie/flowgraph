"""Flow record data structures and collection management."""

from __future__ import annotations

import logging
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Callable

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class FlowRecord:
    """Represents a single network flow record.

    Attributes:
        src_ip: Source IP address.
        dst_ip: Destination IP address.
        src_port: Source port number.
        dst_port: Destination port number.
        protocol: IP protocol number (e.g., 6=TCP, 17=UDP).
        bytes: Total bytes transferred.
        packets: Total packets transferred.
        timestamp: Flow start time as a datetime object.
        duration: Flow duration in seconds.
    """

    src_ip: str
    dst_ip: str
    src_port: int
    dst_port: int
    protocol: int
    bytes: int
    packets: int
    timestamp: datetime
    duration: float = 0.0

    def __post_init__(self) -> None:
        if self.bytes < 0:
            raise ValueError(f"bytes must be non-negative, got {self.bytes}")
        if self.packets < 0:
            raise ValueError(f"packets must be non-negative, got {self.packets}")
        if self.duration < 0:
            raise ValueError(f"duration must be non-negative, got {self.duration}")


class FlowCollection:
    """A filterable collection of FlowRecord objects.

    Provides methods to filter flows by various criteria and iterate
    over the contained records.
    """

    def __init__(self, records: Sequence[FlowRecord] | None = None) -> None:
        self._records: list[FlowRecord] = list(records) if records else []
        logger.debug("FlowCollection created with %d records", len(self._records))

    @property
    def records(self) -> list[FlowRecord]:
        """Return the list of flow records."""
        return list(self._records)

    def __len__(self) -> int:
        return len(self._records)

    def __iter__(self) -> Iterator[FlowRecord]:
        return iter(self._records)

    def __getitem__(self, index: int) -> FlowRecord:
        return self._records[index]

    def add(self, record: FlowRecord) -> None:
        """Add a single flow record to the collection."""
        self._records.append(record)

    def extend(self, records: Sequence[FlowRecord]) -> None:
        """Add multiple flow records to the collection."""
        self._records.extend(records)

    def filter(self, predicate: Callable[[FlowRecord], bool]) -> FlowCollection:
        """Return a new FlowCollection containing only records matching the predicate."""
        filtered = [r for r in self._records if predicate(r)]
        logger.debug("Filtered %d -> %d records", len(self._records), len(filtered))
        return FlowCollection(filtered)

    def filter_by_ip(self, ip: str) -> FlowCollection:
        """Return flows where src_ip or dst_ip matches the given IP."""
        return self.filter(lambda r: r.src_ip == ip or r.dst_ip == ip)

    def filter_by_port(self, port: int) -> FlowCollection:
        """Return flows where src_port or dst_port matches the given port."""
        return self.filter(lambda r: r.src_port == port or r.dst_port == port)

    def filter_by_protocol(self, protocol: int) -> FlowCollection:
        """Return flows matching the given protocol number."""
        return self.filter(lambda r: r.protocol == protocol)

    def filter_by_time_range(
        self, start: datetime, end: datetime
    ) -> FlowCollection:
        """Return flows within the given time range (inclusive)."""
        return self.filter(lambda r: start <= r.timestamp <= end)

    def filter_by_min_bytes(self, min_bytes: int) -> FlowCollection:
        """Return flows with at least min_bytes transferred."""
        return self.filter(lambda r: r.bytes >= min_bytes)

    def unique_ips(self) -> set[str]:
        """Return the set of all unique IP addresses (source and destination)."""
        ips: set[str] = set()
        for r in self._records:
            ips.add(r.src_ip)
            ips.add(r.dst_ip)
        return ips

    def total_bytes(self) -> int:
        """Return the total bytes across all flow records."""
        return sum(r.bytes for r in self._records)

    def total_packets(self) -> int:
        """Return the total packets across all flow records."""
        return sum(r.packets for r in self._records)
