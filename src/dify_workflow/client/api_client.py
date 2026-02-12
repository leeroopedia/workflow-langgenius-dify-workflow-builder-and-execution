"""Core HTTP client for communicating with the Dify REST API.

Wraps httpx to provide typed helpers for every workflow-related endpoint
(app creation, draft sync, node runs, publishing, etc.).
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from dify_workflow.models.app import AppCreateRequest, AppDetailResponse, AppMode
from dify_workflow.models.workflow import (
    FetchWorkflowDraftResponse,
    PublishWorkflowRequest,
    PublishWorkflowResponse,
    SyncWorkflowDraftRequest,
    SyncWorkflowDraftResponse,
    VarInInspect,
)

logger = logging.getLogger(__name__)


class DifyClient:
    """Synchronous client for the Dify console/internal API.

    Args:
        base_url: Root URL of the Dify API (e.g. ``http://localhost/v1``).
        api_key: Bearer token obtained from the Dify console.
        timeout: Request timeout in seconds.
    """

    def __init__(self, base_url: str, api_key: str, timeout: int = 60) -> None:
        self.base_url = base_url.rstrip("/")
        self._http = httpx.Client(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=timeout,
        )

    def __repr__(self) -> str:
        return f"DifyClient(base_url={self.base_url!r})"

    # ------------------------------------------------------------------
    # Step 1: Create workflow application
    # ------------------------------------------------------------------

    def create_app(
        self,
        name: str,
        mode: AppMode = AppMode.WORKFLOW,
        description: str = "",
        icon: str = "",
        icon_background: str = "#FFEAD5",
    ) -> AppDetailResponse:
        """Create a new Dify application in the specified mode.

        Args:
            name: Human-readable application name.
            mode: One of ``workflow`` or ``advanced-chat``.
            description: Optional description of the application.
            icon: Emoji or image URL for the app icon.
            icon_background: Background colour for the icon.

        Returns:
            Full application detail including the generated ``id``.
        """
        payload = AppCreateRequest(
            name=name,
            mode=mode,
            description=description,
            icon=icon,
            icon_background=icon_background,
        )
        resp = self._http.post("/apps", json=payload.model_dump(exclude_none=True))
        resp.raise_for_status()
        data = resp.json()
        logger.info("Created app %s (id=%s)", name, data.get("id"))
        return AppDetailResponse(**data)

    # ------------------------------------------------------------------
    # Step 2-4: Fetch & sync workflow draft (graph, variables, features)
    # ------------------------------------------------------------------

    def fetch_workflow_draft(self, app_id: str) -> FetchWorkflowDraftResponse:
        """Retrieve the current draft of a workflow application.

        Args:
            app_id: Application ID.

        Returns:
            The full draft including graph nodes, edges, and variables.
        """
        resp = self._http.get(f"/apps/{app_id}/workflows/draft")
        resp.raise_for_status()
        return FetchWorkflowDraftResponse(**resp.json())

    def sync_workflow_draft(
        self,
        app_id: str,
        request: SyncWorkflowDraftRequest,
    ) -> SyncWorkflowDraftResponse:
        """Persist changes to the workflow draft.

        Args:
            app_id: Application ID.
            request: Updated graph, features, and variables.

        Returns:
            Confirmation with ``updated_at`` timestamp and content ``hash``.
        """
        resp = self._http.post(
            f"/apps/{app_id}/workflows/draft",
            json=request.model_dump(exclude_none=True),
        )
        resp.raise_for_status()
        return SyncWorkflowDraftResponse(**resp.json())

    def fetch_inspect_vars(
        self,
        app_id: str,
        page: int = 1,
        limit: int = 100,
    ) -> list[VarInInspect]:
        """Fetch variables available in the workflow draft.

        Automatically paginates to collect all variables when the total
        exceeds a single page.

        Args:
            app_id: Application ID.
            page: Starting page (1-indexed).
            limit: Items per page.

        Returns:
            List of all inspectable variables across the graph.
        """
        all_items: list[VarInInspect] = []
        current_page = page

        while True:
            resp = self._http.get(
                f"/apps/{app_id}/workflows/draft/variables",
                params={"page": current_page, "limit": limit},
            )
            resp.raise_for_status()
            data = resp.json()
            items = [VarInInspect(**item) for item in data.get("items", [])]
            all_items.extend(items)
            total = data.get("total", 0)
            if len(all_items) >= total:
                break
            current_page += 1

        logger.debug("Fetched %d inspect vars for app %s", len(all_items), app_id)
        return all_items

    # ------------------------------------------------------------------
    # Step 5: Test individual nodes
    # ------------------------------------------------------------------

    def single_node_run(
        self,
        app_id: str,
        node_id: str,
        inputs: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute a single node in isolation for testing.

        Args:
            app_id: Application ID.
            node_id: Target node within the draft graph.
            inputs: Mock input values the node expects.

        Returns:
            Raw node execution result dictionary.
        """
        resp = self._http.post(
            f"/apps/{app_id}/workflows/draft/nodes/{node_id}/run",
            json=inputs or {},
        )
        resp.raise_for_status()
        result = resp.json()
        logger.info("Node %s completed (status=%s)", node_id, result.get("status"))
        return result

    # ------------------------------------------------------------------
    # Step 6: Run complete workflow (blocking mode)
    # ------------------------------------------------------------------

    def run_workflow_blocking(
        self,
        app_id: str,
        inputs: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute the complete workflow draft in blocking mode.

        Args:
            app_id: Application ID.
            inputs: Values for the Start node's input variables.

        Returns:
            Final execution result with outputs, token usage, and timing.
        """
        resp = self._http.post(
            f"/apps/{app_id}/workflows/draft/run",
            json={"inputs": inputs or {}, "response_mode": "blocking"},
        )
        resp.raise_for_status()
        return resp.json()

    def stop_workflow_run(self, app_id: str, task_id: str) -> dict[str, Any]:
        """Stop a running workflow execution.

        Args:
            app_id: Application ID.
            task_id: Task ID from the workflow-started event.

        Returns:
            Confirmation response.
        """
        resp = self._http.post(f"/apps/{app_id}/workflows/tasks/{task_id}/stop")
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Step 6: Streaming run URL helper
    # ------------------------------------------------------------------

    def get_workflow_run_stream_url(self, app_id: str) -> str:
        """Return the SSE endpoint URL for streaming workflow execution.

        Args:
            app_id: Application ID.

        Returns:
            Full URL suitable for an SSE client connection.
        """
        return f"{self.base_url}/apps/{app_id}/workflows/draft/run"

    # ------------------------------------------------------------------
    # Step 7: Publish and version management
    # ------------------------------------------------------------------

    def publish_workflow(
        self,
        app_id: str,
        title: str = "",
        release_notes: str = "",
    ) -> PublishWorkflowResponse:
        """Publish the current draft as a versioned workflow.

        Args:
            app_id: Application ID.
            title: Human-readable version title.
            release_notes: Description of changes in this version.

        Returns:
            Confirmation with ``created_at`` timestamp.
        """
        payload = PublishWorkflowRequest(
            title=title,
            release_notes=release_notes,
        )
        resp = self._http.post(
            f"/apps/{app_id}/workflows/publish",
            json=payload.model_dump(),
        )
        resp.raise_for_status()
        data = resp.json()
        logger.info("Published workflow for app %s (title=%s)", app_id, title)
        return PublishWorkflowResponse(**data)

    def fetch_version_history(
        self,
        app_id: str,
        page: int = 1,
        limit: int = 20,
    ) -> dict[str, Any]:
        """Retrieve paginated version history for a workflow.

        Args:
            app_id: Application ID.
            page: Page number (1-indexed).
            limit: Items per page.

        Returns:
            Dict with ``items``, ``has_more``, and ``page`` fields.
        """
        resp = self._http.get(
            f"/apps/{app_id}/workflows/publish",
            params={"page": page, "limit": limit},
        )
        resp.raise_for_status()
        return resp.json()

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def close(self) -> None:
        """Close the underlying HTTP connection pool."""
        self._http.close()

    def __enter__(self) -> DifyClient:
        return self

    def __exit__(self, *args: object) -> None:
        self.close()
