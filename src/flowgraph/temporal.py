"""Temporal windowing for flow graph analysis."""

from __future__ import annotations

import logging
import re
from collections.abc import Iterable
from datetime import datetime, timedelta

from flowgraph.flow import FlowRecord
from flowgraph.graph import FlowGraph

logger = logging.getLogger(__name__)


def _parse_window_size(window_size: str) -> timedelta:
    """Parse a human-readable window size string into a timedelta.

    Supported formats: "5min", "1h", "30s", "1d", "2h30min", "300s".

    Args:
        window_size: Human-readable duration string.

    Returns:
        timedelta representing the window size.

    Raises:
        ValueError: If the string cannot be parsed.
    """
    pattern = re.compile(
        r"(?:(\d+)\s*d(?:ays?)?)?\s*"
        r"(?:(\d+)\s*h(?:ours?)?)?\s*"
        r"(?:(\d+)\s*min(?:utes?)?)?\s*"
        r"(?:(\d+)\s*s(?:ec(?:onds?)?)?)?",
        re.IGNORECASE,
    )
    match = pattern.fullmatch(window_size.strip())
    if not match or not any(match.groups()):
        raise ValueError(
            f"Cannot parse window size: {window_size!r}. "
            "Use formats like '5min', '1h', '30s', '1d', '2h30min'."
        )

    days = int(match.group(1) or 0)
    hours = int(match.group(2) or 0)
    minutes = int(match.group(3) or 0)
    seconds = int(match.group(4) or 0)

    td = timedelta(days=days, hours=hours, minutes=minutes, seconds=seconds)
    if td.total_seconds() <= 0:
        raise ValueError("Window size must be positive")
    return td


class TemporalFlowGraph:
    """Splits flow records into temporal windows and builds per-window graphs.

    This enables temporal analysis of network traffic patterns, such as
    detecting burst traffic, scanning sweeps, or evolving communication patterns.
    """

    def __init__(
        self,
        window_size: str = "5min",
        aggregate_by: str = "ip",
        subnet_prefix: int = 24,
    ) -> None:
        """Initialize the temporal flow graph builder.

        Args:
            window_size: Duration string for each time window (e.g., "5min", "1h").
            aggregate_by: Node aggregation method ("ip" or "subnet").
            subnet_prefix: Subnet prefix length when aggregate_by="subnet".
        """
        self.window_size = window_size
        self.window_delta = _parse_window_size(window_size)
        self.aggregate_by = aggregate_by
        self.subnet_prefix = subnet_prefix

    def windows(
        self,
        flows: Iterable[FlowRecord],
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[FlowGraph]:
        """Split flows into time windows and build a graph per window.

        Args:
            flows: Iterable of FlowRecord objects.
            start: Optional start time. If None, uses the earliest flow timestamp.
            end: Optional end time. If None, uses the latest flow timestamp.

        Returns:
            List of FlowGraph objects, one per time window. Empty windows
            are included as empty graphs to maintain temporal continuity.
        """
        flow_list = list(flows)
        if not flow_list:
            logger.warning("No flows provided for temporal windowing")
            return []

        # Sort by timestamp
        flow_list.sort(key=lambda f: f.timestamp)

        if start is None:
            start = flow_list[0].timestamp
        if end is None:
            end = flow_list[-1].timestamp

        logger.info(
            "Temporal windowing: %s to %s, window=%s (%d flows)",
            start.isoformat(),
            end.isoformat(),
            self.window_size,
            len(flow_list),
        )

        graphs: list[FlowGraph] = []
        window_start = start
        flow_idx = 0

        while window_start <= end:
            window_end = window_start + self.window_delta
            window_flows: list[FlowRecord] = []

            # Collect flows in this window
            while flow_idx < len(flow_list) and flow_list[flow_idx].timestamp < window_end:
                if flow_list[flow_idx].timestamp >= window_start:
                    window_flows.append(flow_list[flow_idx])
                flow_idx += 1

            # Build graph for this window
            fg = FlowGraph()
            if window_flows:
                fg.build(
                    window_flows,
                    aggregate_by=self.aggregate_by,
                    subnet_prefix=self.subnet_prefix,
                )

            graphs.append(fg)
            window_start = window_end

        logger.info("Created %d temporal windows", len(graphs))
        return graphs

    def window_boundaries(
        self,
        flows: Iterable[FlowRecord],
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> list[tuple[datetime, datetime]]:
        """Return the (start, end) boundaries for each time window.

        Useful for labeling or indexing windows without building graphs.
        """
        flow_list = list(flows)
        if not flow_list:
            return []

        flow_list.sort(key=lambda f: f.timestamp)
        if start is None:
            start = flow_list[0].timestamp
        if end is None:
            end = flow_list[-1].timestamp

        boundaries: list[tuple[datetime, datetime]] = []
        window_start = start
        while window_start <= end:
            window_end = window_start + self.window_delta
            boundaries.append((window_start, window_end))
            window_start = window_end

        return boundaries
