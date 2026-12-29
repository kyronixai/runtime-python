"""Main Kyronix Runtime SDK client."""

import json
import uuid
from typing import Any, Callable, Dict, List, Optional

from .errors import KyronixError
from .types import CloseChatResponse, CustomAgentRecord, PendingApproval, RunResponse, ToolFormat
from .http_client import DEFAULT_BASE_URL, HttpClient
from .session import Session


def _to_run_response(data: Dict[str, Any], fallback_session_id: Optional[str] = None) -> RunResponse:
    approval_raw = data.get("approvalRequired")
    approval = None
    if isinstance(approval_raw, dict) and approval_raw.get("id"):
        approval = PendingApproval(
            id=str(approval_raw["id"]),
            tool_name=str(approval_raw.get("toolName") or ""),
            tool_args=dict(approval_raw.get("toolArgs") or {}),
            tool_call_id=approval_raw.get("toolCallId"),
            status=str(approval_raw.get("status") or "pending"),
        )
    return RunResponse(
        response=str(data.get("response") or data.get("output") or ""),
        session_id=data.get("sessionId") or fallback_session_id,
        tokens=data.get("tokens"),
        latency_ms=data.get("latencyMs") or data.get("latency_ms"),
        provider=data.get("provider"),
        model=data.get("model"),
        fallback_used=bool(data.get("fallbackUsed")),
        tool_format=data.get("toolFormat"),
        tool_calls=list(data.get("toolCalls") or []),
        approval_required=approval,
        routed=bool(data.get("routed")),
        raw=data,
    )


class Kyronix:
    """Server-side client for Kyronix Core orchestration and session lifecycle."""

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = DEFAULT_BASE_URL,
        project_id: Optional[str] = None,
        timeout: float = 60.0,
        headers: Optional[Dict[str, str]] = None,
        ws: Any = None,
    ) -> None:
        self.project_id = project_id
        self._ws = ws
        self._http = HttpClient(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            headers=headers,
        )

    def get_http_client(self) -> HttpClient:
        return self._http

    def set_websocket(self, ws: Any) -> None:
        """Attach a connected WebSocket object supporting send() and recv()."""
        self._ws = ws

    def init_chat(
        self,
        *,
        agent: Optional[str] = None,
        custom_agent_id: Optional[str] = None,
        project_id: Optional[str] = None,
    ) -> Session:
        data = self._http.post(
            "/api/init-chat",
            {
                "agent": agent,
                "customAgentId": custom_agent_id,
                "projectId": project_id or self.project_id,
            },
        )
        return Session(self, str(data["sessionId"]))

    def create_session(
        self,
        *,
        agent: Optional[str] = None,
        custom_agent_id: Optional[str] = None,
        project_id: Optional[str] = None,
    ) -> Session:
        return self.init_chat(
            agent=agent,
            custom_agent_id=custom_agent_id,
            project_id=project_id,
        )

    def load_chat(self, session_id: str) -> Session:
        data = self._http.post(
            "/api/chat-init",
            {
                "sessionId": session_id,
                "projectId": self.project_id,
            },
        )
        return Session(self, str(data.get("sessionId") or session_id))

    def chat_init(self, session_id: str) -> Session:
        return self.load_chat(session_id)

    def close_chat(self, session_id: str) -> CloseChatResponse:
        data = self._http.post("/api/close-chat", {"sessionId": session_id})
        return CloseChatResponse(
            success=bool(data.get("success", True)),
            session_id=str(data.get("sessionId") or session_id),
            raw=data,
        )

    def session(self, session_id: str) -> Session:
        return Session(self, session_id)

    def run(
        self,
        *,
        input: str,
        agent: Optional[str] = None,
        custom_agent_id: Optional[str] = None,
        project_id: Optional[str] = None,
        session_id: Optional[str] = None,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        response_type: Optional[ToolFormat] = None,
        tool_format: Optional[ToolFormat] = None,
        system_prompt_override: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> RunResponse:
        if custom_agent_id:
            return self.run_custom_agent(
                agent_id=custom_agent_id,
                input=input,
                project_id=project_id,
                session_id=session_id,
                provider=provider,
                model=model,
                response_type=response_type,
                tool_format=tool_format,
                system_prompt_override=system_prompt_override,
                timeout=timeout,
            )

        slug = agent or "coding"
        payload: Dict[str, Any] = {
            "input": input,
            "projectId": project_id or self.project_id,
            "sessionId": session_id,
            "provider": provider,
            "model": model,
        }
        if response_type:
            payload["responseType"] = response_type
        if tool_format:
            payload["toolFormat"] = tool_format
        if system_prompt_override:
            payload["systemPromptOverride"] = system_prompt_override
        data = self._http.post(
            f"/api/agents/{slug}",
            payload,
            timeout=timeout,
        )
        return _to_run_response(data, fallback_session_id=session_id)

    def run_custom_agent(
        self,
        *,
        agent_id: str,
        input: str,
        project_id: Optional[str] = None,
        session_id: Optional[str] = None,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        response_type: Optional[ToolFormat] = None,
        tool_format: Optional[ToolFormat] = None,
        system_prompt_override: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> RunResponse:
        payload: Dict[str, Any] = {
            "agentId": agent_id,
            "input": input,
            "projectId": project_id or self.project_id,
            "sessionId": session_id,
            "provider": provider,
            "model": model,
        }
        if response_type:
            payload["responseType"] = response_type
        if tool_format:
            payload["toolFormat"] = tool_format
        if system_prompt_override:
            payload["systemPromptOverride"] = system_prompt_override
        data = self._http.post(
            "/api/customagents/run",
            payload,
            timeout=timeout,
        )
        return _to_run_response(data, fallback_session_id=session_id)

    def stream(
        self,
        *,
        input: str,
        on_chunk: Optional[Callable[[str], None]] = None,
        on_complete: Optional[Callable[[RunResponse], None]] = None,
        on_error: Optional[Callable[[Exception], None]] = None,
        agent: Optional[str] = None,
        project_id: Optional[str] = None,
        session_id: Optional[str] = None,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> RunResponse:
        slug = agent or "coding"
        try:
            data = self._http.stream(
                f"/api/agents/{slug}",
                {
                    "input": input,
                    "projectId": project_id or self.project_id,
                    "sessionId": session_id,
                    "provider": provider,
                    "model": model,
                    "stream": True,
                },
                on_chunk=on_chunk,
                timeout=timeout,
            )
            res = _to_run_response(data, fallback_session_id=session_id)
            if on_complete:
                on_complete(res)
            return res
        except Exception as err:
            if on_error:
                on_error(err)
            raise

    def stream_custom_agent(
        self,
        *,
        agent_id: str,
        input: str,
        on_chunk: Optional[Callable[[str], None]] = None,
        on_complete: Optional[Callable[[RunResponse], None]] = None,
        on_error: Optional[Callable[[Exception], None]] = None,
        project_id: Optional[str] = None,
        session_id: Optional[str] = None,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> RunResponse:
        try:
            data = self._http.stream(
                "/api/customagents/run",
                {
                    "agentId": agent_id,
                    "input": input,
                    "projectId": project_id or self.project_id,
                    "sessionId": session_id,
                    "provider": provider,
                    "model": model,
                    "stream": True,
                },
                on_chunk=on_chunk,
                timeout=timeout,
            )
            res = _to_run_response(data, fallback_session_id=session_id)
            if on_complete:
                on_complete(res)
            return res
        except Exception as err:
            if on_error:
                on_error(err)
            raise

    def list_custom_agents(self) -> List[CustomAgentRecord]:
        data = self._http.get("/api/customagents")
        items = data if isinstance(data, list) else data.get("agents", [])
        return [
            CustomAgentRecord(
                id=str(item.get("id") or item.get("_id") or ""),
                name=str(item.get("name") or ""),
                description=item.get("description"),
                tool_format=item.get("toolFormat") or "kml",
                prompt_version=int(item.get("promptVersion") or 1),
                raw=item,
            )
            for item in items
            if isinstance(item, dict)
        ]

    def execute_kml_over_ws(self, kml_response: str) -> List[Dict[str, Any]]:
        """Dispatch KML tool calls over the attached synchronous WebSocket tunnel."""
        if not self._ws:
            raise KyronixError(
                "WebSocket instance is not configured on Kyronix runtime."
            )
        execution_id = f"exec_{uuid.uuid4().hex[:8]}"
        self._ws.send(
            json.dumps(
                {
                    "type": "kml_request",
                    "executionId": execution_id,
                    "kmlResponse": kml_response,
                }
            )
        )
        while True:
            raw = self._ws.recv()
            parsed = json.loads(raw) if isinstance(raw, str) else raw
            if (
                isinstance(parsed, dict)
                and parsed.get("type") == "kml_result"
                and parsed.get("executionId") == execution_id
            ):
                return list(parsed.get("results") or [])

    def close(self) -> None:
        if self._ws and hasattr(self._ws, "close"):
            try:
                self._ws.close()
            except Exception:
                pass
