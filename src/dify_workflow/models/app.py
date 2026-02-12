"""Application-level models matching the Dify ``apps`` API surface.

Based on ``web/service/apps.ts`` and ``web/types/app.ts`` from the Dify
source repository.
"""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class AppMode(str, Enum):
    """Application mode selector.

    ``workflow`` creates a standard single-run DAG workflow.
    ``advanced-chat`` creates a conversational chatflow with workflow logic.
    """

    WORKFLOW = "workflow"
    ADVANCED_CHAT = "advanced-chat"
    CHAT = "chat"
    COMPLETION = "completion"
    AGENT_CHAT = "agent-chat"


class AppCreateRequest(BaseModel):
    """Payload for creating a new Dify application."""

    name: str
    mode: AppMode
    description: str = ""
    icon: str = ""
    icon_type: str = "emoji"
    icon_background: str = "#FFEAD5"


class AppDetailResponse(BaseModel):
    """Response returned after creating or fetching an application."""

    id: str
    name: str
    mode: str
    description: str = ""
    icon: str = ""
    icon_type: str = ""
    icon_background: str = ""
    model_config_dict: dict[str, Any] = Field(default_factory=dict, alias="model_config")

    class Config:
        populate_by_name = True
