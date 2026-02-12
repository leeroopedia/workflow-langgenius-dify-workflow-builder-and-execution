"""Tests for Pydantic models."""

from dify_workflow.models.app import AppCreateRequest, AppDetailResponse, AppMode
from dify_workflow.models.workflow import (
    FetchWorkflowDraftResponse,
    SyncWorkflowDraftRequest,
    VarInInspect,
    WorkflowEdge,
    WorkflowGraph,
    WorkflowNode,
    NodeData,
    NodePosition,
)


class TestAppModels:
    def test_app_create_request_serialization(self) -> None:
        req = AppCreateRequest(name="Test App", mode=AppMode.WORKFLOW)
        data = req.model_dump()
        assert data["name"] == "Test App"
        assert data["mode"] == "workflow"

    def test_app_detail_response_parsing(self) -> None:
        resp = AppDetailResponse(id="abc123", name="My App", mode="workflow")
        assert resp.id == "abc123"
        assert resp.name == "My App"

    def test_app_mode_enum_values(self) -> None:
        assert AppMode.WORKFLOW.value == "workflow"
        assert AppMode.ADVANCED_CHAT.value == "advanced-chat"


class TestWorkflowModels:
    def test_graph_add_node(self) -> None:
        graph = WorkflowGraph()
        node = WorkflowNode(
            id="n1",
            data=NodeData(type="start", title="Start"),
        )
        graph.add_node(node)
        assert len(graph.nodes) == 1
        assert graph.nodes[0].id == "n1"

    def test_graph_add_edge(self) -> None:
        graph = WorkflowGraph()
        edge = WorkflowEdge(id="e1", source="n1", target="n2")
        graph.add_edge(edge)
        assert len(graph.edges) == 1
        assert graph.edges[0].source == "n1"

    def test_graph_find_node(self) -> None:
        graph = WorkflowGraph()
        graph.add_node(WorkflowNode(id="n1", data=NodeData(type="start")))
        graph.add_node(WorkflowNode(id="n2", data=NodeData(type="end")))
        found = graph.find_node("n2")
        assert found is not None
        assert found.data.type == "end"
        assert graph.find_node("n99") is None

    def test_fetch_draft_response_defaults(self) -> None:
        resp = FetchWorkflowDraftResponse(id="draft-1")
        assert resp.id == "draft-1"
        assert len(resp.graph.nodes) == 0
        assert resp.hash == ""

    def test_sync_draft_request_serialization(self) -> None:
        graph = WorkflowGraph()
        graph.add_node(WorkflowNode(id="n1", data=NodeData(type="start")))
        req = SyncWorkflowDraftRequest(graph=graph)
        data = req.model_dump()
        assert len(data["graph"]["nodes"]) == 1

    def test_var_in_inspect(self) -> None:
        var = VarInInspect(
            id="v1",
            name="query",
            value_type="string",
            selector=["start", "query"],
        )
        assert var.name == "query"
        assert var.selector == ["start", "query"]
