"""Tests for node definitions and factory."""

from dify_workflow.nodes.definitions import BlockType, create_node


class TestBlockType:
    def test_core_types_exist(self) -> None:
        assert BlockType.START.value == "start"
        assert BlockType.END.value == "end"
        assert BlockType.LLM.value == "llm"
        assert BlockType.CODE.value == "code"
        assert BlockType.IF_ELSE.value == "if-else"
        assert BlockType.ITERATION.value == "iteration"

    def test_all_types_are_strings(self) -> None:
        for bt in BlockType:
            assert isinstance(bt.value, str)


class TestCreateNode:
    def test_creates_node_with_defaults(self) -> None:
        node = create_node(BlockType.LLM)
        assert node.data.type == "llm"
        assert node.data.title == "Llm"
        assert len(node.id) == 16

    def test_creates_node_with_custom_params(self) -> None:
        node = create_node(
            BlockType.CODE,
            title="My Code",
            position_x=100,
            position_y=200,
            config={"language": "python"},
            node_id="custom-id",
        )
        assert node.id == "custom-id"
        assert node.data.title == "My Code"
        assert node.position.x == 100
        assert node.position.y == 200
        assert node.data.config["language"] == "python"

    def test_auto_generates_unique_ids(self) -> None:
        ids = {create_node(BlockType.LLM).id for _ in range(50)}
        assert len(ids) == 50
