"""Example: Build a workflow with conditional branching.

Demonstrates using an IF/ELSE node to route execution based on
input values.  The workflow:

    Start -> IF/ELSE -> LLM (short) -> End
                     -> LLM (long)  -> End
"""

from __future__ import annotations

import json

from dify_workflow.models.workflow import WorkflowEdge, WorkflowGraph
from dify_workflow.nodes.definitions import BlockType, create_node


def build_branching_workflow() -> WorkflowGraph:
    """Build a workflow with conditional branching."""
    graph = WorkflowGraph()

    start = create_node(
        BlockType.START,
        title="Start",
        position_x=0,
        position_y=250,
        config={
            "variables": [
                {"type": "text-input", "variable": "query", "label": "Query", "required": True},
                {"type": "select", "variable": "length", "label": "Length", "options": ["short", "long"]},
            ],
        },
        node_id="start",
    )

    condition = create_node(
        BlockType.IF_ELSE,
        title="Check Length",
        position_x=300,
        position_y=250,
        config={
            "conditions": [
                {
                    "variable_selector": ["start", "length"],
                    "comparison_operator": "is",
                    "value": "short",
                },
            ],
        },
        node_id="condition",
    )

    llm_short = create_node(
        BlockType.LLM,
        title="Short Response",
        position_x=600,
        position_y=100,
        config={
            "model": {"provider": "openai", "name": "gpt-4o-mini"},
            "prompt_template": "Answer briefly in 1-2 sentences: {{query}}",
            "completion_params": {"max_tokens": 100},
        },
        node_id="llm-short",
    )

    llm_long = create_node(
        BlockType.LLM,
        title="Detailed Response",
        position_x=600,
        position_y=400,
        config={
            "model": {"provider": "openai", "name": "gpt-4o-mini"},
            "prompt_template": "Provide a detailed, comprehensive answer: {{query}}",
            "completion_params": {"max_tokens": 2000},
        },
        node_id="llm-long",
    )

    end = create_node(
        BlockType.END,
        title="End",
        position_x=900,
        position_y=250,
        config={
            "outputs": [
                {"variable": "answer", "value_selector": ["variable-agg", "text"]},
            ],
        },
        node_id="end",
    )

    aggregator = create_node(
        BlockType.VARIABLE_AGGREGATOR,
        title="Merge Outputs",
        position_x=750,
        position_y=250,
        config={
            "variables": [
                {"value_selector": ["llm-short", "text"]},
                {"value_selector": ["llm-long", "text"]},
            ],
        },
        node_id="variable-agg",
    )

    for node in [start, condition, llm_short, llm_long, aggregator, end]:
        graph.add_node(node)

    edges = [
        ("e1", "start", "condition"),
        ("e2", "condition", "llm-short"),       # IF true
        ("e3", "condition", "llm-long"),         # ELSE
        ("e4", "llm-short", "variable-agg"),
        ("e5", "llm-long", "variable-agg"),
        ("e6", "variable-agg", "end"),
    ]
    for eid, src, tgt in edges:
        graph.add_edge(WorkflowEdge(id=eid, source=src, target=tgt))

    return graph


def main() -> None:
    graph = build_branching_workflow()
    print("Branching Workflow Graph")
    print("=" * 50)
    print(f"Nodes: {len(graph.nodes)}")
    for node in graph.nodes:
        print(f"  - {node.data.title} ({node.data.type})")
    print(f"Edges: {len(graph.edges)}")
    for edge in graph.edges:
        print(f"  - {edge.source} -> {edge.target}")
    print()
    print(json.dumps(graph.model_dump(), indent=2, default=str))


if __name__ == "__main__":
    main()
