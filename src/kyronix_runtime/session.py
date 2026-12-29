"""Session handle for Kyronix Runtime."""

from typing import TYPE_CHECKING, Callable, List, Optional

from .types import ChatMessage, CloseChatResponse, RunResponse, SessionData

if TYPE_CHECKING:
    from .client import Kyronix


class Session:
    """Represents a stateful Kyronix chat session."""

    def __init__(self, client: "Kyronix", session_id: str) -> None:
        self._client = client
        self.id = session_id

    def get_id(self) -> str:
        return self.id

    def get_history(self) -> SessionData:
        raw = self._client.get_http_client().get(f"/api/sessions/{self.id}")
        messages = [
            ChatMessage(
                role=str(m.get("role", "")),
                content=str(m.get("content", "")),
                timestamp=m.get("timestamp"),
                metadata={
                    k: v
                    for k, v in m.items()
                    if k not in ("role", "content", "timestamp")
                },
            )
            for m in (raw.get("chat") or [])
            if isinstance(m, dict)
        ]
        return SessionData(
            session_id=str(raw.get("sessionId") or self.id),
            chat=messages,
            metadata=raw,
        )

    def get_messages(self) -> List[ChatMessage]:
        return self.get_history().chat

    def load(self) -> "Session":
        return self._client.load_chat(self.id)

    def close(self) -> CloseChatResponse:
        return self._client.close_chat(self.id)

    def run(
        self,
        input: str,
        *,
        agent: Optional[str] = None,
        custom_agent_id: Optional[str] = None,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> RunResponse:
        return self._client.run(
            input=input,
            session_id=self.id,
            agent=agent,
            custom_agent_id=custom_agent_id,
            provider=provider,
            model=model,
            timeout=timeout,
        )

    def stream(
        self,
        input: str,
        *,
        on_chunk: Optional[Callable[[str], None]] = None,
        on_complete: Optional[Callable[[RunResponse], None]] = None,
        on_error: Optional[Callable[[Exception], None]] = None,
        agent: Optional[str] = None,
        custom_agent_id: Optional[str] = None,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> RunResponse:
        if custom_agent_id:
            return self._client.stream_custom_agent(
                agent_id=custom_agent_id,
                input=input,
                session_id=self.id,
                on_chunk=on_chunk,
                on_complete=on_complete,
                on_error=on_error,
                provider=provider,
                model=model,
                timeout=timeout,
            )
        return self._client.stream(
            input=input,
            session_id=self.id,
            on_chunk=on_chunk,
            on_complete=on_complete,
            on_error=on_error,
            agent=agent,
            provider=provider,
            model=model,
            timeout=timeout,
        )

    def send(
        self,
        input: str,
        *,
        agent: Optional[str] = None,
        custom_agent_id: Optional[str] = None,
        provider: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> RunResponse:
        return self.run(
            input=input,
            agent=agent,
            custom_agent_id=custom_agent_id,
            provider=provider,
            model=model,
            timeout=timeout,
        )
