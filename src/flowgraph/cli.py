"""Command-line interface for flowgraph."""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

import click

from flowgraph.exporters.json_export import from_json, to_json
from flowgraph.features import compute_features
from flowgraph.graph import FlowGraph
from flowgraph.parsers.netflow_v5 import parse_netflow_v5
from flowgraph.parsers.netflow_v9 import parse_netflow_v9
from flowgraph.parsers.sflow import parse_sflow
from flowgraph.temporal import TemporalFlowGraph

logger = logging.getLogger(__name__)

FORMATS = {
    "netflow-v5": parse_netflow_v5,
    "netflow-v9": parse_netflow_v9,
    "sflow": parse_sflow,
}


@click.group()
@click.option("-v", "--verbose", is_flag=True, help="Enable debug logging.")
def cli(verbose: bool) -> None:
    """flowgraph — Convert NetFlow/sFlow data into graph representations."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        stream=sys.stderr,
    )


@cli.command()
@click.argument("csv_file", type=click.Path(exists=True))
@click.option(
    "--format",
    "fmt",
    type=click.Choice(list(FORMATS.keys())),
    required=True,
    help="Flow data format.",
)
@click.option("--output", "-o", type=click.Path(), default=None, help="Output JSON file.")
def parse(csv_file: str, fmt: str, output: str | None) -> None:
    """Parse a flow CSV file and display summary information."""
    parser_fn = FORMATS[fmt]
    collection = parser_fn(csv_file)

    summary = {
        "file": csv_file,
        "format": fmt,
        "total_records": len(collection),
        "total_bytes": collection.total_bytes(),
        "total_packets": collection.total_packets(),
        "unique_ips": len(collection.unique_ips()),
    }

    click.echo(json.dumps(summary, indent=2))

    if output:
        # Also build a graph and export
        fg = FlowGraph().build(collection)
        to_json(fg, path=output)
        click.echo(f"Graph written to {output}")


@cli.command()
@click.argument("csv_file", type=click.Path(exists=True))
@click.option(
    "--format",
    "fmt",
    type=click.Choice(list(FORMATS.keys())),
    default="netflow-v5",
    help="Flow data format.",
)
@click.option("--window", "-w", default=None, help="Temporal window size (e.g., '5min', '1h').")
@click.option(
    "--aggregate",
    "-a",
    type=click.Choice(["ip", "subnet"]),
    default="ip",
    help="Aggregation level.",
)
@click.option("--output", "-o", type=click.Path(), default=None, help="Output JSON file.")
def build(csv_file: str, fmt: str, window: str | None, aggregate: str, output: str | None) -> None:
    """Build a flow graph from a CSV file."""
    parser_fn = FORMATS[fmt]
    collection = parser_fn(csv_file)

    if window:
        temporal = TemporalFlowGraph(window_size=window, aggregate_by=aggregate)
        graphs = temporal.windows(collection)
        click.echo(f"Built {len(graphs)} temporal graph windows ({window})")

        if output:
            results = []
            for i, fg in enumerate(graphs):
                results.append(json.loads(to_json(fg)))
            out_path = Path(output)
            out_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
            click.echo(f"Temporal graphs written to {output}")
        else:
            for i, fg in enumerate(graphs):
                feats = compute_features(fg)
                click.echo(f"Window {i}: {feats['node_count']} nodes, {feats['edge_count']} edges")
    else:
        fg = FlowGraph().build(collection, aggregate_by=aggregate)
        feats = compute_features(fg)
        click.echo(json.dumps(feats, indent=2))

        if output:
            to_json(fg, path=output)
            click.echo(f"Graph written to {output}")


@cli.command()
@click.argument("json_file", type=click.Path(exists=True))
def features(json_file: str) -> None:
    """Compute graph-level features from a JSON graph file."""
    fg = from_json(Path(json_file))
    feats = compute_features(fg)
    click.echo(json.dumps(feats, indent=2))
