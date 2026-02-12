#!/usr/bin/env python3
"""
Build and run a complete Dify workflow end-to-end.

This script demonstrates the full 7-step lifecycle:
  1. Create a workflow application
  2. Define input variables on the Start node
  3. Compose a node graph (Start -> LLM -> End)
  4. Wire variables between nodes
  5. Test an individual node
  6. Run the complete workflow
  7. Publish the workflow

Usage:
    python scripts/build_and_run.py --base-url http://localhost/v1 --api-key YOUR_KEY
    python scripts/build_and_run.py --config config/default.yaml
    python scripts/build_and_run.py --help
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import yaml

from dify_workflow.client.api_client import DifyClient
from dify_workflow.execution.runner import WorkflowRunner
from dify_workflow.execution.stream_handler import StreamHandler
from dify_workflow.models.workflow import (
    NodeData,
    NodePosition,
    SyncWorkflowDraftRequest,
    WorkflowEdge,
    WorkflowGraph,
    WorkflowNode,
)
from dify_workflow.nodes.definitions import BlockType, create_node

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def load_config(path: str | None) -> dict:
    """Load YAML configuration."""
    if path and Path(path).exists():
        with open(path) as f:
            return yaml.safe_load(f)
    return {"api": {"base_url": "http://localhost/v1", "api_key": "", "timeout": 60}}


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--config", "-c", help="Path to YAML config file")
    parser.add_argument("--base-url", help="Dify API base URL")
    parser.add_argument("--api-key", help="Dify API key")
    parser.add_argument("--name", default="My Workflow", help="Workflow app name")
    parser.add_argument("--dry-run", action="store_true", help="Build graph locally without API calls")
    args = parser.parse_args()

    cfg = load_config(args.config)
    api_cfg = cfg.get("api", {})
    base_url = args.base_url or api_cfg.get("base_url", "http://localhost/v1")
    api_key = args.api_key or api_cfg.get("api_key", "")

    # ---- Step 1: Create workflow application ----
    logger.info("Step 1: Creating workflow application '%s'", args.name)

    if args.dry_run:
        logger.info("[dry-run] Skipping API calls, building graph locally")
        app_id = "dry-run-app-id"
    else:
        if not api_key:
            logger.error("API key is required. Use --api-key or set it in config.")
            return
        client = DifyClient(base_url=base_url, api_key=api_key)
        app = client.create_app(name=args.name)
        app_id = app.id
        logger.info("Created app: %s (id=%s)", app.name, app.id)

    # ---- Step 2: Define input variables ----
    logger.info("Step 2: Defining input variables on the Start node")

    start_node = create_node(
        BlockType.START,
        title="Start",
        position_x=0,
        position_y=200,
        config={
            "variables": [
                {
                    "type": "text-input",
                    "variable": "user_query",
                    "label": "User Query",
                    "required": True,
                    "max_length": 2000,
                },
                {
                    "type": "select",
                    "variable": "output_format",
                    "label": "Output Format",
                    "options": ["summary", "bullet_points", "detailed"],
                    "default": "summary",
                },
            ],
        },
        node_id="start-node",
    )

    # ---- Step 3: Compose node graph ----
    logger.info("Step 3: Composing node graph")

    llm_node = create_node(
        BlockType.LLM,
        title="Generate Response",
        position_x=350,
        position_y=200,
        config={
            "model": {"provider": "openai", "name": "gpt-4o-mini"},
            "prompt_template": (
                "You are a helpful assistant. "
                "Respond to the following query in {{output_format}} format:\n\n"
                "{{user_query}}"
            ),
            "completion_params": {
                "max_tokens": 1024,
                "temperature": 0.7,
            },
        },
        node_id="llm-node",
    )

    end_node = create_node(
        BlockType.END,
        title="End",
        position_x=700,
        position_y=200,
        config={
            "outputs": [
                {
                    "variable": "result",
                    "value_selector": ["llm-node", "text"],
                },
            ],
        },
        node_id="end-node",
    )

    # ---- Step 4: Wire variables between nodes ----
    logger.info("Step 4: Wiring variables between nodes")

    graph = WorkflowGraph()
    graph.add_node(start_node)
    graph.add_node(llm_node)
    graph.add_node(end_node)

    graph.add_edge(WorkflowEdge(
        id="edge-start-llm",
        source="start-node",
        target="llm-node",
    ))
    graph.add_edge(WorkflowEdge(
        id="edge-llm-end",
        source="llm-node",
        target="end-node",
    ))

    logger.info(
        "Graph: %d nodes, %d edges",
        len(graph.nodes),
        len(graph.edges),
    )

    if args.dry_run:
        logger.info("[dry-run] Graph built successfully:")
        print(json.dumps(graph.model_dump(), indent=2, default=str))
        logger.info("Step 5-7: Skipped in dry-run mode")
        return

    # Sync the graph to the draft
    sync_request = SyncWorkflowDraftRequest(graph=graph)
    sync_resp = client.sync_workflow_draft(app_id, sync_request)
    logger.info("Draft synced (hash=%s)", sync_resp.hash)

    # ---- Step 5: Test individual nodes ----
    logger.info("Step 5: Testing the LLM node in isolation")
    node_result = client.single_node_run(
        app_id,
        "llm-node",
        inputs={
            "user_query": "What are the benefits of workflow automation?",
            "output_format": "bullet_points",
        },
    )
    logger.info("Node test result: %s", json.dumps(node_result, indent=2, default=str)[:500])

    # ---- Step 6: Run complete workflow ----
    logger.info("Step 6: Running the complete workflow (streaming)")
    runner = WorkflowRunner(client)

    handler = StreamHandler()
    handler.on("node_started", lambda e: logger.info("  Node started: %s", e["data"].get("title", "")))
    handler.on("node_finished", lambda e: logger.info("  Node finished: %s", e["data"].get("title", "")))
    handler.on("text_chunk", lambda e: print(e["data"].get("text", ""), end="", flush=True))

    handler = runner.run_streaming(
        app_id,
        inputs={
            "user_query": "Explain the benefits of DAG-based AI workflows",
            "output_format": "summary",
        },
        handler=handler,
    )

    print()  # newline after streamed text
    logger.info("Workflow output text length: %d chars", len(handler.collected_text))

    # ---- Step 7: Publish and version ----
    logger.info("Step 7: Publishing workflow")
    pub_resp = client.publish_workflow(
        app_id,
        title="v1.0.0",
        release_notes="Initial release with Start -> LLM -> End pipeline",
    )
    logger.info("Published! (created_at=%s)", pub_resp.created_at)

    client.close()
    logger.info("All 7 steps completed successfully.")


if __name__ == "__main__":
    main()
