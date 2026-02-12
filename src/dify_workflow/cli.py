"""Minimal CLI entry point for quick workflow operations.

Provides sub-commands for common tasks without writing Python code.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import yaml

from dify_workflow.client.api_client import DifyClient

logger = logging.getLogger("dify_workflow")


def _load_config(path: str | None) -> dict:
    """Load YAML config, falling back to defaults."""
    defaults = {
        "api": {"base_url": "http://localhost/v1", "api_key": "", "timeout": 60},
    }
    if path and Path(path).exists():
        with open(path) as f:
            return {**defaults, **yaml.safe_load(f)}
    return defaults


def _make_client(args: argparse.Namespace) -> DifyClient:
    cfg = _load_config(args.config)
    api_cfg = cfg["api"]
    return DifyClient(
        base_url=args.base_url or api_cfg["base_url"],
        api_key=args.api_key or api_cfg["api_key"],
        timeout=api_cfg.get("timeout", 60),
    )


def cmd_create(args: argparse.Namespace) -> None:
    """Create a new workflow application."""
    with _make_client(args) as client:
        app = client.create_app(name=args.name, description=args.description or "")
        print(json.dumps({"id": app.id, "name": app.name, "mode": app.mode}, indent=2))


def cmd_draft(args: argparse.Namespace) -> None:
    """Fetch and display the current workflow draft."""
    with _make_client(args) as client:
        draft = client.fetch_workflow_draft(args.app_id)
        print(json.dumps(draft.model_dump(), indent=2, default=str))


def cmd_run(args: argparse.Namespace) -> None:
    """Run a workflow in blocking mode."""
    inputs = json.loads(args.inputs) if args.inputs else {}
    with _make_client(args) as client:
        result = client.run_workflow_blocking(args.app_id, inputs)
        print(json.dumps(result, indent=2, default=str))


def cmd_publish(args: argparse.Namespace) -> None:
    """Publish the current draft."""
    with _make_client(args) as client:
        resp = client.publish_workflow(
            app_id=args.app_id,
            title=args.title or "",
            release_notes=args.notes or "",
        )
        print(json.dumps(resp.model_dump(), indent=2, default=str))


def cmd_node_run(args: argparse.Namespace) -> None:
    """Test a single node in isolation."""
    inputs = json.loads(args.inputs) if args.inputs else {}
    with _make_client(args) as client:
        result = client.single_node_run(args.app_id, args.node_id, inputs)
        print(json.dumps(result, indent=2, default=str))


def main() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="dify-workflow",
        description="Dify Workflow Builder and Execution CLI",
    )
    parser.add_argument("--config", "-c", help="Path to YAML config file")
    parser.add_argument("--base-url", help="Dify API base URL")
    parser.add_argument("--api-key", help="Dify API key")
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level",
    )

    subs = parser.add_subparsers(dest="command", required=True)

    # create
    p_create = subs.add_parser("create", help="Create a new workflow app")
    p_create.add_argument("name", help="Application name")
    p_create.add_argument("--description", "-d", help="App description")

    # draft
    p_draft = subs.add_parser("draft", help="Fetch workflow draft")
    p_draft.add_argument("app_id", help="Application ID")

    # run
    p_run = subs.add_parser("run", help="Run workflow (blocking)")
    p_run.add_argument("app_id", help="Application ID")
    p_run.add_argument("--inputs", "-i", help="JSON string of input values")

    # publish
    p_pub = subs.add_parser("publish", help="Publish workflow version")
    p_pub.add_argument("app_id", help="Application ID")
    p_pub.add_argument("--title", "-t", help="Version title")
    p_pub.add_argument("--notes", "-n", help="Release notes")

    # node-run
    p_node = subs.add_parser("node-run", help="Test a single node")
    p_node.add_argument("app_id", help="Application ID")
    p_node.add_argument("node_id", help="Node ID to test")
    p_node.add_argument("--inputs", "-i", help="JSON string of mock inputs")

    args = parser.parse_args()

    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    commands = {
        "create": cmd_create,
        "draft": cmd_draft,
        "run": cmd_run,
        "publish": cmd_publish,
        "node-run": cmd_node_run,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
