"""Server-Sent Events (SSE) stream handler for workflow execution.

Mirrors the streaming event system described in
``web/service/base.ts:handleStream`` and the event types in
``web/types/workflow.ts``.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)


class StreamHandler:
    """Dispatches SSE events from a workflow run to registered callbacks.

    Register handlers for specific event types, then call
    :meth:`process_line` for each SSE ``data:`` line received from the
    server.

    Supported events (matching the Dify SSE protocol):
    - ``workflow_started``
    - ``node_started``
    - ``node_finished``
    - ``iteration_started`` / ``iteration_next`` / ``iteration_finished``
    - ``loop_started`` / ``loop_next`` / ``loop_finished``
    - ``text_chunk``
    - ``text_replace``
    - ``workflow_finished``
    - ``human_input_required``
    - ``error``

    Example::

        handler = StreamHandler()
        handler.on("node_finished", lambda e: print(e["data"]["title"]))
        handler.on("text_chunk", lambda e: print(e["data"]["text"], end=""))

        for line in sse_response.iter_lines():
            handler.process_line(line)
    """

    def __init__(self) -> None:
        self._handlers: dict[str, list[Callable[[dict[str, Any]], None]]] = {}
        self._collected_text: list[str] = []
        self.result: dict[str, Any] | None = None

    def on(self, event_type: str, callback: Callable[[dict[str, Any]], None]) -> StreamHandler:
        """Register a callback for an SSE event type.

        Args:
            event_type: The event name (e.g. ``node_finished``).
            callback: Function receiving the parsed event dict.

        Returns:
            Self, for method chaining.
        """
        self._handlers.setdefault(event_type, []).append(callback)
        return self

    def process_line(self, line: str) -> None:
        """Parse and dispatch a single SSE ``data:`` line.

        Args:
            line: Raw line from the SSE stream (may include ``data:`` prefix).
        """
        line = line.strip()
        if not line:
            return
        if line.startswith("data:"):
            line = line[5:].strip()

        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            logger.debug("Non-JSON SSE line: %s", line[:100])
            return

        event_type = event.get("event", "")
        self._dispatch(event_type, event)

        if event_type == "text_chunk":
            text = event.get("data", {}).get("text", "")
            self._collected_text.append(text)
        elif event_type == "workflow_finished":
            self.result = event

    @property
    def collected_text(self) -> str:
        """All text chunks concatenated into a single string."""
        return "".join(self._collected_text)

    def _dispatch(self, event_type: str, event: dict[str, Any]) -> None:
        for cb in self._handlers.get(event_type, []):
            try:
                cb(event)
            except Exception:
                logger.exception("Error in handler for event '%s'", event_type)

        # Also fire catch-all handlers registered under "*"
        for cb in self._handlers.get("*", []):
            try:
                cb(event)
            except Exception:
                logger.exception("Error in catch-all handler for event '%s'", event_type)
