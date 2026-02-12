#!/usr/bin/env python3
"""
Publish a workflow version and list version history.

Usage:
    python scripts/publish_version.py APP_ID --title "v1.0" --api-key YOUR_KEY
    python scripts/publish_version.py APP_ID --list --api-key YOUR_KEY
    python scripts/publish_version.py --help
"""

from __future__ import annotations

import argparse
import json
import logging

from dify_workflow.client.api_client import DifyClient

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
    parser.add_argument("--title", "-t", default="", help="Version title")
    parser.add_argument("--notes", "-n", default="", help="Release notes")
    parser.add_argument("--list", action="store_true", help="List version history instead of publishing")
    args = parser.parse_args()

    client = DifyClient(base_url=args.base_url, api_key=args.api_key)

    if args.list:
        logger.info("Fetching version history for app %s", args.app_id)
        history = client.fetch_version_history(args.app_id)
        print(json.dumps(history, indent=2, default=str))
    else:
        logger.info("Publishing workflow version for app %s", args.app_id)
        resp = client.publish_workflow(
            app_id=args.app_id,
            title=args.title,
            release_notes=args.notes,
        )
        print(json.dumps(resp.model_dump(), indent=2, default=str))

    client.close()


if __name__ == "__main__":
    main()
