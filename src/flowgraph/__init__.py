"""flowgraph: NetFlow/sFlow to graph representations for GNN analysis."""

__version__ = "0.1.0"

from flowgraph.flow import FlowCollection, FlowRecord
from flowgraph.graph import FlowGraph
from flowgraph.temporal import TemporalFlowGraph

__all__ = [
    "FlowRecord",
    "FlowCollection",
    "FlowGraph",
    "TemporalFlowGraph",
]
