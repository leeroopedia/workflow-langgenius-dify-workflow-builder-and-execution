"""Example: Build a simple Start -> LLM -> End workflow programmatically.

This example demonstrates the SDK's graph-building API without making
any API calls (dry-run mode).  It is a good starting point for
understanding how nodes and edges are composed.
"""

from __future__ import annotations

import json

from dify_workflow.models.workflow import WorkflowEdge, WorkflowGraph
from dify_workflow.nodes.definitions import BlockType, create_node


def build_simple_workflow() -> WorkflowGraph:
    """Build a minimal workflow: Start -> LLM -> End."""
    graph = WorkflowGraph()

    # Start node with one text input
    start = create_node(
        BlockType.START,
        title="Start",
        position_x=0,
        position_y=200,
        config={
            "variables": [
                {"type": "text-input", "variable": "topic", "label": "Topic", "required": True},
            ],
        },
        node_id="start",
    )

    # LLM node that processes the input
    llm = create_node(
        BlockType.LLM,
        title="Write Essay",
        position_x=350,
        position_y=200,
        config={
            "model": {"provider": "openai", "name": "gpt-4o-mini"},
            "prompt_template": "Write a short essay about: {{topic}}",
        },
        node_id="llm",
    )

    # End node that captures the output
    end = create_node(
        BlockType.END,
        title="End",
        position_x=700,
        position_y=200,
        config={
            "outputs": [
                {"variable": "essay", "value_selector": ["llm", "text"]},
            ],
        },
        node_id="end",
    )

    graph.add_node(start)
    graph.add_node(llm)
    graph.add_node(end)

    graph.add_edge(WorkflowEdge(id="e1", source="start", target="llm"))
    graph.add_edge(WorkflowEdge(id="e2", source="llm", target="end"))

    return graph


def main() -> None:
    graph = build_simple_workflow()
    print("Simple Workflow Graph")
    print("=" * 50)
    print(f"Nodes: {len(graph.nodes)}")
    for node in graph.nodes:
        print(f"  - {node.data.title} ({node.data.type}) @ ({node.position.x}, {node.position.y})")
    print(f"Edges: {len(graph.edges)}")
    for edge in graph.edges:
        print(f"  - {edge.source} -> {edge.target}")
    print()
    print("JSON representation:")
    print(json.dumps(graph.model_dump(), indent=2, default=str))


if __name__ == "__main__":
    main()
