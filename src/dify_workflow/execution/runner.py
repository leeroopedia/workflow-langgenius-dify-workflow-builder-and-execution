"""High-level workflow runner that orchestrates the full execution lifecycle.

Combines the :class:`~dify_workflow.client.api_client.DifyClient` with the
:class:`~dify_workflow.execution.stream_handler.StreamHandler` to provide
a single entry point for running workflows in both blocking and streaming
modes.
"""

from __future__ import annotations

import json
import logging
from typing import Any

import httpx

from dify_workflow.client.api_client import DifyClient
from dify_workflow.execution.stream_handler import StreamHandler

logger = logging.getLogger(__name__)


class WorkflowRunner:
    """Executes a Dify workflow and collects results.

    Args:
        client: An authenticated :class:`DifyClient` instance.
    """

    def __init__(self, client: DifyClient) -> None:
        self.client = client

    def run_blocking(
        self,
        app_id: str,
        inputs: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute the workflow draft in blocking mode.

        Waits for the full execution to complete and returns the final
        result in a single response.

        Args:
            app_id: Application ID.
            inputs: Values for the Start node's input variables.

        Returns:
            Full execution result dict.
        """
        logger.info("Starting blocking run for app %s", app_id)
        result = self.client.run_workflow_blocking(app_id, inputs)
        logger.info(
            "Blocking run completed (status=%s, tokens=%s)",
            result.get("data", {}).get("status"),
            result.get("data", {}).get("total_tokens"),
        )
        return result

    def run_streaming(
        self,
        app_id: str,
        inputs: dict[str, Any] | None = None,
        handler: StreamHandler | None = None,
    ) -> StreamHandler:
        """Execute the workflow draft in streaming mode via SSE.

        Each node's progress, text chunks, and the final result are
        delivered as Server-Sent Events and dispatched through the
        provided :class:`StreamHandler`.

        Args:
            app_id: Application ID.
            inputs: Values for the Start node's input variables.
            handler: Optional pre-configured handler.  A default handler
                is created if ``None``.

        Returns:
            The :class:`StreamHandler` containing collected results.
        """
        if handler is None:
            handler = StreamHandler()

        url = self.client.get_workflow_run_stream_url(app_id)
        payload = {"inputs": inputs or {}, "response_mode": "streaming"}

        logger.info("Starting streaming run for app %s", app_id)

        with httpx.Client(
            headers=self.client._http.headers,
            timeout=self.client._http.timeout,
        ) as http:
            with http.stream("POST", url, json=payload) as response:
                response.raise_for_status()
                for line in response.iter_lines():
                    handler.process_line(line)

        if handler.result:
            data = handler.result.get("data", {})
            logger.info(
                "Streaming run completed (status=%s, tokens=%s, steps=%s)",
                data.get("status"),
                data.get("total_tokens"),
                data.get("total_steps"),
            )
        return handler
