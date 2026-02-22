"""Smoke tests for the CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from click.testing import CliRunner

from flowgraph.cli import cli


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture
def sample_csv(tmp_path: Path) -> Path:
    """Create a sample NetFlow v5 CSV file for CLI testing."""
    csv_path = tmp_path / "flows.csv"
    csv_path.write_text(
        "src_addr,dst_addr,src_port,dst_port,protocol,bytes,packets,first_switched,duration\n"
        "192.168.1.10,10.0.0.1,54321,443,6,1500,10,2026-01-15T10:00:00,1.5\n"
        "192.168.1.11,10.0.0.2,54322,80,6,2000,15,2026-01-15T10:00:05,2.0\n"
        "10.0.0.1,192.168.1.10,443,54321,6,5000,20,2026-01-15T10:00:01,1.5\n"
        "192.168.1.12,172.16.0.1,54323,53,17,100,1,2026-01-15T10:00:10,0.1\n"
        "192.168.1.10,10.0.0.1,54324,443,6,3000,25,2026-01-15T10:00:15,3.0\n",
        encoding="utf-8",
    )
    return csv_path


@pytest.fixture
def sample_json(tmp_path: Path, sample_csv: Path) -> Path:
    """Create a sample JSON graph file from CSV."""
    from flowgraph.exporters.json_export import to_json
    from flowgraph.graph import FlowGraph
    from flowgraph.parsers.netflow_v5 import parse_netflow_v5

    flows = parse_netflow_v5(sample_csv)
    fg = FlowGraph().build(flows)
    json_path = tmp_path / "graph.json"
    to_json(fg, path=json_path)
    return json_path


class TestCLIHelp:
    """Test CLI help messages."""

    def test_main_help(self, runner: CliRunner) -> None:
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "flowgraph" in result.output

    def test_parse_help(self, runner: CliRunner) -> None:
        result = runner.invoke(cli, ["parse", "--help"])
        assert result.exit_code == 0
        assert "--format" in result.output

    def test_build_help(self, runner: CliRunner) -> None:
        result = runner.invoke(cli, ["build", "--help"])
        assert result.exit_code == 0
        assert "--window" in result.output

    def test_features_help(self, runner: CliRunner) -> None:
        result = runner.invoke(cli, ["features", "--help"])
        assert result.exit_code == 0


class TestCLIParse:
    """Test CLI parse command."""

    def test_parse_netflow_v5(self, runner: CliRunner, sample_csv: Path) -> None:
        result = runner.invoke(cli, ["parse", str(sample_csv), "--format", "netflow-v5"])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert data["total_records"] == 5
        assert data["unique_ips"] > 0

    def test_parse_with_output(
        self, runner: CliRunner, sample_csv: Path, tmp_path: Path
    ) -> None:
        out_path = tmp_path / "output.json"
        result = runner.invoke(
            cli, ["parse", str(sample_csv), "--format", "netflow-v5", "-o", str(out_path)]
        )
        assert result.exit_code == 0
        assert out_path.exists()


class TestCLIBuild:
    """Test CLI build command."""

    def test_build_basic(self, runner: CliRunner, sample_csv: Path) -> None:
        result = runner.invoke(
            cli, ["build", str(sample_csv), "--format", "netflow-v5"]
        )
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "node_count" in data
        assert "density" in data

    def test_build_with_window(self, runner: CliRunner, sample_csv: Path) -> None:
        result = runner.invoke(
            cli, ["build", str(sample_csv), "--format", "netflow-v5", "--window", "5min"]
        )
        assert result.exit_code == 0
        assert "temporal" in result.output.lower() or "window" in result.output.lower()

    def test_build_with_output(
        self, runner: CliRunner, sample_csv: Path, tmp_path: Path
    ) -> None:
        out_path = tmp_path / "graph.json"
        result = runner.invoke(
            cli, ["build", str(sample_csv), "--format", "netflow-v5", "-o", str(out_path)]
        )
        assert result.exit_code == 0
        assert out_path.exists()

    def test_build_subnet_aggregate(self, runner: CliRunner, sample_csv: Path) -> None:
        result = runner.invoke(
            cli, ["build", str(sample_csv), "--format", "netflow-v5", "-a", "subnet"]
        )
        assert result.exit_code == 0


class TestCLIFeatures:
    """Test CLI features command."""

    def test_features(self, runner: CliRunner, sample_json: Path) -> None:
        result = runner.invoke(cli, ["features", str(sample_json)])
        assert result.exit_code == 0
        data = json.loads(result.output)
        assert "density" in data
        assert "clustering_coefficient" in data
        assert "largest_component_ratio" in data
