"""Tests for the SSE stream handler."""

import json

from dify_workflow.execution.stream_handler import StreamHandler


class TestStreamHandler:
    def test_processes_workflow_events(self) -> None:
        handler = StreamHandler()
        events_received: list[str] = []
        handler.on("workflow_started", lambda e: events_received.append("started"))
        handler.on("workflow_finished", lambda e: events_received.append("finished"))

        handler.process_line(json.dumps({"event": "workflow_started", "data": {}}))
        handler.process_line(json.dumps({"event": "workflow_finished", "data": {"status": "succeeded"}}))

        assert events_received == ["started", "finished"]
        assert handler.result is not None
        assert handler.result["data"]["status"] == "succeeded"

    def test_collects_text_chunks(self) -> None:
        handler = StreamHandler()

        handler.process_line(json.dumps({"event": "text_chunk", "data": {"text": "Hello "}}))
        handler.process_line(json.dumps({"event": "text_chunk", "data": {"text": "world!"}}))

        assert handler.collected_text == "Hello world!"

    def test_handles_data_prefix(self) -> None:
        handler = StreamHandler()
        events: list[str] = []
        handler.on("node_started", lambda e: events.append(e["data"].get("title", "")))

        handler.process_line(f"data: {json.dumps({'event': 'node_started', 'data': {'title': 'LLM'}})}")

        assert events == ["LLM"]

    def test_ignores_empty_and_non_json_lines(self) -> None:
        handler = StreamHandler()
        handler.process_line("")
        handler.process_line("   ")
        handler.process_line("not json at all")
        assert handler.result is None
        assert handler.collected_text == ""

    def test_catch_all_handler(self) -> None:
        handler = StreamHandler()
        all_events: list[str] = []
        handler.on("*", lambda e: all_events.append(e.get("event", "")))

        handler.process_line(json.dumps({"event": "workflow_started", "data": {}}))
        handler.process_line(json.dumps({"event": "node_finished", "data": {}}))

        assert all_events == ["workflow_started", "node_finished"]

    def test_handler_chaining(self) -> None:
        handler = (
            StreamHandler()
            .on("workflow_started", lambda e: None)
            .on("node_started", lambda e: None)
        )
        assert "workflow_started" in handler._handlers
        assert "node_started" in handler._handlers
