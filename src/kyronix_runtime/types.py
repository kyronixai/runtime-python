"""Shared data models for Kyronix Runtime and Executor."""

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Literal, Optional, Union

PermissionDecision = Literal["allow_once", "allow_session", "allow_always", "deny"]
ToolFormat = Literal["kml", "json"]


@dataclass
class PendingApproval:
    id: str
    tool_name: str
    tool_args: Dict[str, Any] = field(default_factory=dict)
    tool_call_id: Optional[str] = None
    status: str = "pending"


@dataclass
class ChatMessage:
    role: str
    content: str
    timestamp: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SessionData:
    session_id: str
    chat: List[ChatMessage] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RunResponse:
    response: str
    session_id: Optional[str] = None
    tokens: Optional[int] = None
    latency_ms: Optional[int] = None
    provider: Optional[str] = None
    model: Optional[str] = None
    fallback_used: bool = False
    tool_format: Optional[ToolFormat] = None
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    approval_required: Optional[PendingApproval] = None
    routed: bool = False
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CloseChatResponse:
    success: bool
    session_id: str
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class CustomAgentRecord:
    id: str
    name: str
    description: Optional[str] = None
    tool_format: ToolFormat = "kml"
    prompt_version: int = 1
    raw: Dict[str, Any] = field(default_factory=dict)


@dataclass
class KMLNode:
    tag: str
    attributes: Dict[str, str] = field(default_factory=dict)
    children: List[Union["KMLNode", str]] = field(default_factory=list)


@dataclass
class KMLStep:
    index: int
    type: Literal["plan", "tool", "summary", "status"]
    status: Literal["pending", "running", "completed", "failed"] = "pending"
    content: Optional[str] = None
    plan_items: List[str] = field(default_factory=list)
    tool: Optional[str] = None
    args: Dict[str, str] = field(default_factory=dict)
    result: Optional[Any] = None


@dataclass
class PermissionRequest:
    request_id: str
    tool: str
    args: Dict[str, str]
    question: str
    command: Optional[str] = None


@dataclass
class ToolExecutionResult:
    tool: str
    success: bool
    output: str = ""
    error: str = ""
    args: Dict[str, str] = field(default_factory=dict)


ToolHandler = Callable[[Dict[str, str]], Any]
PermissionHandler = Callable[[PermissionRequest], PermissionDecision]
