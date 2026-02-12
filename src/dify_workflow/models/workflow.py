"""Models for the workflow draft, graph, and execution types.

Mirrors the TypeScript types in ``web/types/workflow.ts`` and the API
contracts in ``web/service/workflow.ts`` from the Dify source.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Graph primitives
# ---------------------------------------------------------------------------


class NodePosition(BaseModel):
    """Canvas position of a node."""

    x: float = 0.0
    y: float = 0.0


class NodeData(BaseModel):
    """Common data payload attached to every workflow node."""

    type: str
    title: str = ""
    desc: str = ""
    variables: list[dict[str, Any]] = Field(default_factory=list)
    config: dict[str, Any] = Field(default_factory=dict)


class WorkflowNode(BaseModel):
    """A single node in the workflow DAG."""

    id: str
    type: str = "custom"
    position: NodePosition = Field(default_factory=NodePosition)
    data: NodeData
    width: int = 240
    height: int = 120


class WorkflowEdge(BaseModel):
    """A directed edge connecting two nodes."""

    id: str
    source: str
    target: str
    source_handle: str = "source"
    target_handle: str = "target"
    data: dict[str, Any] = Field(default_factory=dict)


class Viewport(BaseModel):
    """Canvas viewport state."""

    x: float = 0.0
    y: float = 0.0
    zoom: float = 1.0


class WorkflowGraph(BaseModel):
    """The complete DAG graph of a workflow.

    Contains all nodes, edges, and the current viewport.
    """

    nodes: list[WorkflowNode] = Field(default_factory=list)
    edges: list[WorkflowEdge] = Field(default_factory=list)
    viewport: Viewport = Field(default_factory=Viewport)

    def add_node(self, node: WorkflowNode) -> None:
        """Append a node to the graph."""
        self.nodes.append(node)

    def add_edge(self, edge: WorkflowEdge) -> None:
        """Append an edge to the graph."""
        self.edges.append(edge)

    def find_node(self, node_id: str) -> WorkflowNode | None:
        """Look up a node by ID."""
        for node in self.nodes:
            if node.id == node_id:
                return node
        return None


# ---------------------------------------------------------------------------
# Variable types
# ---------------------------------------------------------------------------


class InputVarType(str, Enum):
    """Supported input variable types for the Start node."""

    TEXT_INPUT = "text-input"
    PARAGRAPH = "paragraph"
    SELECT = "select"
    NUMBER = "number"
    URL = "url"
    FILES = "files"
    JSON = "json"
    FILE = "file"
    FILE_LIST = "file-list"
    CHECKBOX = "checkbox"


class VarType(str, Enum):
    """Runtime variable value types."""

    STRING = "string"
    NUMBER = "number"
    BOOLEAN = "boolean"
    OBJECT = "object"
    FILE = "file"
    ARRAY_STRING = "array[string]"
    ARRAY_NUMBER = "array[number]"
    ARRAY_OBJECT = "array[object]"
    ANY = "any"


class VarInInspect(BaseModel):
    """A variable visible in the draft variable inspector."""

    id: str = ""
    type: str = ""
    name: str = ""
    description: str = ""
    selector: list[str] = Field(default_factory=list)
    value_type: str = ""
    value: Any = None
    edited: bool = False
    visible: bool = True


class EnvironmentVariable(BaseModel):
    """An environment-scoped variable (secrets, config)."""

    id: str = ""
    name: str = ""
    value: Any = None
    value_type: str = "string"
    description: str = ""


class ConversationVariable(BaseModel):
    """A variable that persists across chatflow conversation turns."""

    id: str = ""
    name: str = ""
    value: Any = None
    value_type: str = "string"
    description: str = ""


# ---------------------------------------------------------------------------
# Draft API models
# ---------------------------------------------------------------------------


class FetchWorkflowDraftResponse(BaseModel):
    """Response from ``GET /apps/{id}/workflows/draft``."""

    id: str
    graph: WorkflowGraph = Field(default_factory=WorkflowGraph)
    features: dict[str, Any] = Field(default_factory=dict)
    created_at: int = 0
    updated_at: int = 0
    hash: str = ""
    environment_variables: list[EnvironmentVariable] = Field(default_factory=list)
    conversation_variables: list[ConversationVariable] = Field(default_factory=list)
    version: str = ""
    marked_name: str = ""
    marked_comment: str = ""


class WorkflowDraft(FetchWorkflowDraftResponse):
    """Alias used as the primary draft model throughout the SDK."""

    pass


class SyncWorkflowDraftRequest(BaseModel):
    """Payload for ``POST /apps/{id}/workflows/draft``."""

    graph: WorkflowGraph
    features: dict[str, Any] = Field(default_factory=dict)
    environment_variables: list[EnvironmentVariable] = Field(default_factory=list)
    conversation_variables: list[ConversationVariable] = Field(default_factory=list)


class SyncWorkflowDraftResponse(BaseModel):
    """Response after persisting draft changes."""

    result: str = "success"
    updated_at: int = 0
    hash: str = ""


class PublishWorkflowRequest(BaseModel):
    """Payload for ``POST /apps/{id}/workflows/publish``."""

    title: str = ""
    release_notes: str = ""


class PublishWorkflowResponse(BaseModel):
    """Response after publishing a workflow version."""

    result: str = "success"
    created_at: int = 0


# ---------------------------------------------------------------------------
# Execution event types
# ---------------------------------------------------------------------------


class WorkflowStartedEvent(BaseModel):
    """Fired when a workflow run begins."""

    task_id: str = ""
    workflow_run_id: str = ""
    event: str = "workflow_started"
    data: dict[str, Any] = Field(default_factory=dict)


class NodeStartedEvent(BaseModel):
    """Fired when an individual node begins execution."""

    task_id: str = ""
    workflow_run_id: str = ""
    event: str = "node_started"
    data: dict[str, Any] = Field(default_factory=dict)


class NodeFinishedEvent(BaseModel):
    """Fired when an individual node completes."""

    task_id: str = ""
    workflow_run_id: str = ""
    event: str = "node_finished"
    data: dict[str, Any] = Field(default_factory=dict)


class WorkflowFinishedEvent(BaseModel):
    """Fired when the entire workflow run completes."""

    task_id: str = ""
    workflow_run_id: str = ""
    event: str = "workflow_finished"
    data: dict[str, Any] = Field(default_factory=dict)


class TextChunkEvent(BaseModel):
    """Streaming text chunk from an LLM or Answer node."""

    task_id: str = ""
    workflow_run_id: str = ""
    event: str = "text_chunk"
    data: dict[str, Any] = Field(default_factory=dict)
