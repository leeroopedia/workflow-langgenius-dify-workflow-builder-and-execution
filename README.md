# Dify Workflow Builder and Execution

> Python SDK for building and executing DAG-based AI workflows on the Dify platform, from node composition through testing to production publishing.

## Overview

### What is this?

A Python client library that lets you programmatically create, compose, test, and run AI workflows on [Dify](https://github.com/langgenius/dify) -- an open-source platform for developing LLM applications. Instead of using the visual drag-and-drop editor in the browser, this SDK lets you define workflows as code and interact with every stage of the workflow lifecycle through Python.

### Why use this?

The Dify web editor is great for interactive design, but many scenarios benefit from programmatic access:

- **Automated pipeline creation** -- generate workflows from templates or configuration files
- **CI/CD integration** -- build, test, and publish workflows as part of deployment pipelines
- **Batch operations** -- create or modify multiple workflows programmatically
- **Testing** -- run individual nodes or complete workflows with controlled inputs
- **Version management** -- publish and track workflow versions through scripts

Without this SDK, all of these operations would require manual interaction with the Dify web UI or writing raw HTTP requests against undocumented internal APIs.

### When to use this?

Use this workflow when you need to:

- Build multi-step AI applications that go beyond simple prompt-response patterns
- Orchestrate complex processing pipelines with conditional logic and parallel execution
- Connect multiple LLM calls, external APIs, and knowledge retrieval in a single flow
- Automate the creation and deployment of Dify workflows

**Example use cases:**
- Programmatically generate customer-specific workflow variants from a base template
- Run regression tests against workflow outputs after model or prompt changes
- Publish workflow updates as part of a CI/CD release pipeline
- Build a workflow management layer on top of Dify for multi-tenant SaaS products

---

## Quick Start

### Prerequisites

- Python 3.10+
- A running Dify instance (local or cloud) with API access
- An API key from the Dify console (Settings > API Keys)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-langgenius-dify-workflow-builder-and-execution.git
cd workflow-langgenius-dify-workflow-builder-and-execution
pip install -r requirements.txt
```

For development (editable install):

```bash
pip install -e ".[dev]"
```

### Basic Usage

**Try the graph builder without a Dify instance (dry run):**

```bash
python scripts/build_and_run.py --dry-run
```

**Build and run a workflow against a live Dify instance:**

```bash
python scripts/build_and_run.py \
  --base-url http://localhost/v1 \
  --api-key your-api-key-here \
  --name "My First Workflow"
```

**Use the CLI for quick operations:**

```bash
# Create a new workflow app
dify-workflow --api-key KEY create "My Workflow"

# Fetch the draft graph
dify-workflow --api-key KEY draft APP_ID

# Run a workflow
dify-workflow --api-key KEY run APP_ID --inputs '{"query": "hello"}'

# Publish a version
dify-workflow --api-key KEY publish APP_ID --title "v1.0"
```

---

## Project Structure

```
workflow-langgenius-dify-workflow-builder-and-execution/
├── README.md
├── requirements.txt
├── setup.py
├── config/
│   └── default.yaml              # Default configuration template
├── src/
│   └── dify_workflow/
│       ├── __init__.py            # Package exports
│       ├── cli.py                 # CLI entry point (dify-workflow command)
│       ├── client/
│       │   ├── __init__.py
│       │   └── api_client.py      # HTTP client for all Dify API endpoints
│       ├── models/
│       │   ├── __init__.py
│       │   ├── app.py             # Application creation/detail models
│       │   └── workflow.py        # Graph, node, edge, variable, and event models
│       ├── nodes/
│       │   ├── __init__.py
│       │   └── definitions.py     # BlockType enum (31 types) and node factory
│       └── execution/
│           ├── __init__.py
│           ├── runner.py          # High-level workflow runner (blocking + streaming)
│           └── stream_handler.py  # SSE event dispatcher with callback registration
├── scripts/
│   ├── build_and_run.py           # Full 7-step workflow lifecycle demo
│   ├── run_workflow.py            # Run an existing workflow by ID
│   └── publish_version.py         # Publish versions and view history
├── examples/
│   ├── simple_workflow.py         # Minimal Start -> LLM -> End example
│   └── branching_workflow.py      # IF/ELSE conditional branching example
└── tests/
    ├── test_models.py             # Model serialization and graph operations
    ├── test_nodes.py              # Node factory and BlockType tests
    └── test_stream_handler.py     # SSE event processing tests
```

**Why this structure?**

This is organized as a Python SDK/client library because the workflow is fundamentally about API interaction -- creating apps, syncing graph state, running executions, and managing versions via Dify's REST API. The structure separates:

- **`client/`** -- HTTP transport layer (one place to change if the API evolves)
- **`models/`** -- Pydantic types matching the API's request/response contracts
- **`nodes/`** -- Domain catalogue of the 31 workflow node types
- **`execution/`** -- Runtime concerns: running workflows and handling SSE streams
- **`scripts/`** -- Ready-to-run entry points for common operations

---

## Configuration

Copy `config/default.yaml` and fill in your Dify connection details:

```yaml
api:
  base_url: "http://localhost/v1"
  api_key: "your-api-key-here"
  timeout: 60
```

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `api.base_url` | Root URL of the Dify API | `http://localhost/v1` |
| `api.api_key` | Bearer token from Dify console | (empty) |
| `api.timeout` | HTTP request timeout in seconds | `60` |
| `workflow.mode` | `workflow` (single-run) or `advanced-chat` (conversational) | `workflow` |
| `execution.response_mode` | `streaming` (SSE) or `blocking` | `streaming` |

You can also pass `--base-url` and `--api-key` directly to any script or CLI command.

---

## Detailed Usage

### The 7-Step Workflow Lifecycle

This SDK implements the complete Dify workflow lifecycle:

#### Step 1: Create Workflow Application

```python
from dify_workflow import DifyClient, AppMode

client = DifyClient(base_url="http://localhost/v1", api_key="your-key")
app = client.create_app(name="My Workflow", mode=AppMode.WORKFLOW)
print(f"App ID: {app.id}")
```

#### Step 2: Define Input Variables

```python
from dify_workflow.nodes import BlockType, create_node

start = create_node(
    BlockType.START,
    title="Start",
    config={
        "variables": [
            {"type": "text-input", "variable": "query", "label": "Query", "required": True},
            {"type": "number", "variable": "max_length", "label": "Max Length", "default": 500},
        ],
    },
)
```

#### Step 3: Compose Node Graph

```python
from dify_workflow.models.workflow import WorkflowGraph, WorkflowEdge

graph = WorkflowGraph()

llm = create_node(BlockType.LLM, title="Process", config={
    "model": {"provider": "openai", "name": "gpt-4o"},
    "prompt_template": "Respond to: {{query}}",
})
end = create_node(BlockType.END, title="End")

graph.add_node(start)
graph.add_node(llm)
graph.add_node(end)
```

#### Step 4: Wire Variables Between Nodes

```python
graph.add_edge(WorkflowEdge(id="e1", source=start.id, target=llm.id))
graph.add_edge(WorkflowEdge(id="e2", source=llm.id, target=end.id))

# Sync to Dify
from dify_workflow.models.workflow import SyncWorkflowDraftRequest
client.sync_workflow_draft(app.id, SyncWorkflowDraftRequest(graph=graph))

# Inspect available variables
variables = client.fetch_inspect_vars(app.id)
```

#### Step 5: Test Individual Nodes

```python
result = client.single_node_run(app.id, llm.id, inputs={"query": "test input"})
print(result)
```

#### Step 6: Run Complete Workflow

```python
from dify_workflow import WorkflowRunner, StreamHandler

runner = WorkflowRunner(client)

# Blocking mode
result = runner.run_blocking(app.id, inputs={"query": "Hello world"})

# Streaming mode with event handlers
handler = StreamHandler()
handler.on("text_chunk", lambda e: print(e["data"]["text"], end=""))
handler.on("node_finished", lambda e: print(f"\nNode done: {e['data']['title']}"))
runner.run_streaming(app.id, inputs={"query": "Hello"}, handler=handler)
```

#### Step 7: Publish and Version

```python
client.publish_workflow(app.id, title="v1.0", release_notes="Initial release")
history = client.fetch_version_history(app.id)
```

### Supported Node Types

The SDK supports all 31 Dify workflow node types via the `BlockType` enum:

| Category | Node Types |
|----------|-----------|
| **I/O** | `START`, `END`, `ANSWER` |
| **AI** | `LLM`, `KNOWLEDGE_RETRIEVAL`, `QUESTION_CLASSIFIER`, `PARAMETER_EXTRACTOR`, `AGENT` |
| **Logic** | `IF_ELSE`, `ITERATION`, `LOOP`, `PARALLEL` |
| **Transform** | `CODE`, `TEMPLATE_TRANSFORM`, `DOCUMENT_EXTRACTOR`, `LIST_FILTER` |
| **Integration** | `HTTP_REQUEST`, `TOOL`, `TRIGGER_PLUGIN`, `DATA_SOURCE_PLUGIN` |
| **Data** | `VARIABLE_AGGREGATOR`, `VARIABLE_ASSIGNER`, `ASSIGNER`, `DATA_PROCESSOR` |
| **Human** | `HUMAN_INPUT` |

### SSE Streaming Events

When running in streaming mode, the handler receives these events:

| Event | Description |
|-------|-------------|
| `workflow_started` | Workflow execution begins |
| `node_started` / `node_finished` | Individual node lifecycle |
| `text_chunk` | Incremental text from LLM/Answer nodes |
| `text_replace` | Full text replacement (e.g. after moderation) |
| `iteration_started/next/finished` | Iteration loop progress |
| `loop_started/next/finished` | Loop node progress |
| `workflow_finished` | Final result with outputs, tokens, timing |
| `human_input_required` | Workflow paused for human review |

---

## Development

### Running Tests

```bash
pip install -e ".[dev]"
pytest tests/ -v
```

### Code Style

```bash
ruff check src/ tests/
ruff format src/ tests/
```

---

## References

- [Dify GitHub Repository](https://github.com/langgenius/dify) -- source platform
- [Dify Documentation](https://docs.dify.ai) -- official docs
- Source files referenced:
  - `web/service/workflow.ts` -- Workflow editor API service
  - `web/service/use-workflow.ts` -- React Query hooks for workflow operations
  - `web/types/workflow.ts` -- TypeScript execution event types
  - `web/service/apps.ts` -- Application management API
  - `web/service/debug.ts` -- Node testing API

---

## License

MIT
