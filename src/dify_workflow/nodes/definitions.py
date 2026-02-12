"""Node type catalogue and factory function.

The ``BlockType`` enum mirrors ``BlockEnum`` from
``web/app/components/workflow/types.ts`` in the Dify source.  The
``create_node`` helper constructs pre-configured ``WorkflowNode``
instances for common node types.
"""

from __future__ import annotations

import uuid
from enum import Enum
from typing import Any

from dify_workflow.models.workflow import NodeData, NodePosition, WorkflowNode


class BlockType(str, Enum):
    """All supported workflow node types (31 types in the Dify editor)."""

    START = "start"
    END = "end"
    ANSWER = "answer"
    LLM = "llm"
    KNOWLEDGE_RETRIEVAL = "knowledge-retrieval"
    CODE = "code"
    TEMPLATE_TRANSFORM = "template-transform"
    QUESTION_CLASSIFIER = "question-classifier"
    IF_ELSE = "if-else"
    HTTP_REQUEST = "http-request"
    TOOL = "tool"
    VARIABLE_AGGREGATOR = "variable-aggregator"
    VARIABLE_ASSIGNER = "variable-assigner"
    ITERATION = "iteration"
    LOOP = "loop"
    PARALLEL = "parallel"
    HUMAN_INPUT = "human-input"
    PARAMETER_EXTRACTOR = "parameter-extractor"
    DOCUMENT_EXTRACTOR = "document-extractor"
    LIST_FILTER = "list-filter"
    TRIGGER_PLUGIN = "trigger-plugin"
    DATA_SOURCE_PLUGIN = "data-source-plugin"
    DATA_PROCESSOR = "data-processor"
    ASSIGNER = "assigner"
    AGENT = "agent"


def create_node(
    block_type: BlockType,
    title: str = "",
    position_x: float = 0.0,
    position_y: float = 0.0,
    config: dict[str, Any] | None = None,
    node_id: str | None = None,
) -> WorkflowNode:
    """Create a new workflow node of the given type.

    Args:
        block_type: The node type from ``BlockType``.
        title: Display title shown on the canvas.
        position_x: Horizontal canvas position.
        position_y: Vertical canvas position.
        config: Node-specific configuration dictionary.
        node_id: Optional explicit ID; auto-generated if omitted.

    Returns:
        A fully initialised ``WorkflowNode`` ready to add to a graph.

    Example::

        llm = create_node(
            BlockType.LLM,
            title="Summarise",
            position_x=400,
            position_y=200,
            config={
                "model": {"provider": "openai", "name": "gpt-4o"},
                "prompt_template": "Summarise: {{input}}",
            },
        )
    """
    return WorkflowNode(
        id=node_id or uuid.uuid4().hex[:16],
        position=NodePosition(x=position_x, y=position_y),
        data=NodeData(
            type=block_type.value,
            title=title or block_type.value.replace("-", " ").title(),
            config=config or {},
        ),
    )
