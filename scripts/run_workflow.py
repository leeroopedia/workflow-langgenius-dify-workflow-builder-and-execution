#!/usr/bin/env python3
"""
Run an existing Dify workflow by application ID.

Supports both blocking and streaming execution modes.

Usage:
    python scripts/run_workflow.py APP_ID --inputs '{"query": "hello"}'
    python scripts/run_workflow.py APP_ID --mode streaming --api-key YOUR_KEY
    python scripts/run_workflow.py --help
"""

from __future__ import annotations

import argparse
import json
import logging
import sys

from dify_workflow.client.api_client import DifyClient
from dify_workflow.execution.runner import WorkflowRunner
from dify_workflow.execution.stream_handler import StreamHandler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("app_id", help="Dify application ID")
    parser.add_argument("--base-url", default="http://localhost/v1", help="Dify API base URL")
    parser.add_argument("--api-key", required=True, help="Dify API key")
    parser.add_argument("--inputs", "-i", default="{}", help="JSON string of input values")
    parser.add_argument("--mode", choices=["blocking", "streaming"], default="blocking", help="Execution mode")
    args = parser.parse_args()

    inputs = json.loads(args.inputs)

    client = DifyClient(base_url=args.base_url, api_key=args.api_key)
    runner = WorkflowRunner(client)

    if args.mode == "blocking":
        logger.info("Running workflow %s in blocking mode", args.app_id)
        result = runner.run_blocking(args.app_id, inputs)
        print(json.dumps(result, indent=2, default=str))
    else:
        logger.info("Running workflow %s in streaming mode", args.app_id)
        handler = StreamHandler()
        handler.on("text_chunk", lambda e: print(e["data"].get("text", ""), end="", flush=True))
        handler.on("workflow_finished", lambda e: print())
        handler.on("node_started", lambda e: logger.info("Node: %s", e["data"].get("title", "")))

        runner.run_streaming(args.app_id, inputs, handler=handler)

        if handler.result:
            data = handler.result.get("data", {})
            logger.info(
                "Done: status=%s, tokens=%s, time=%.2fs",
                data.get("status"),
                data.get("total_tokens"),
                data.get("elapsed_time", 0),
            )

    client.close()


if __name__ == "__main__":
    main()
