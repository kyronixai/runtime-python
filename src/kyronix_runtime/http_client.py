"""Zero-dependency HTTP and SSE client for Kyronix Core."""

import json
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, Optional

from .errors import AuthenticationError, KyronixError, RateLimitError

DEFAULT_BASE_URL = "https://api.kyronix.tech"


class HttpClient:
    """Lightweight HTTP and SSE client using Python's standard library."""

    def __init__(
        self,
        api_key: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 60.0,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        if not api_key or not api_key.strip():
            raise AuthenticationError("Kyronix API key is required.")
        self.api_key = api_key.strip()
        self.base_url = (base_url or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = timeout
        self.extra_headers = dict(headers or {})

    def _build_headers(self, accept: str = "application/json") -> Dict[str, str]:
        merged = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": accept,
        }
        merged.update(self.extra_headers)
        return merged

    def _raise_for_http_error(self, err: urllib.error.HTTPError) -> None:
        raw_body = ""
        try:
            raw_body = err.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        message = raw_body or err.reason or f"HTTP {err.code}"
        try:
            parsed = json.loads(raw_body)
            if isinstance(parsed, dict):
                message = parsed.get("error") or parsed.get("message") or message
        except Exception:
            pass

        if err.code in (401, 403):
            raise AuthenticationError(message, status_code=err.code) from err
        if err.code == 429:
            raise RateLimitError(message, status_code=err.code) from err
        raise KyronixError(message, status_code=err.code) from err

    def get(self, path: str, timeout: Optional[float] = None) -> Any:
        url = f"{self.base_url}{path}"
        req = urllib.request.Request(
            url,
            headers=self._build_headers(),
            method="GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as err:
            self._raise_for_http_error(err)
        except urllib.error.URLError as err:
            raise KyronixError(f"Network error calling {url}: {err.reason}") from err

    def post(
        self,
        path: str,
        body: Optional[Dict[str, Any]] = None,
        timeout: Optional[float] = None,
    ) -> Any:
        url = f"{self.base_url}{path}"
        payload = json.dumps({k: v for k, v in (body or {}).items() if v is not None}).encode(
            "utf-8"
        )
        req = urllib.request.Request(
            url,
            data=payload,
            headers=self._build_headers(),
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as err:
            self._raise_for_http_error(err)
        except urllib.error.URLError as err:
            raise KyronixError(f"Network error calling {url}: {err.reason}") from err

    def stream(
        self,
        path: str,
        body: Dict[str, Any],
        on_chunk: Optional[Callable[[str], None]] = None,
        timeout: Optional[float] = None,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        payload = json.dumps({k: v for k, v in body.items() if v is not None}).encode(
            "utf-8"
        )
        req = urllib.request.Request(
            url,
            data=payload,
            headers=self._build_headers(accept="text/event-stream"),
            method="POST",
        )
        collected: list[str] = []
        last_meta: Dict[str, Any] = {}

        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as resp:
                for raw_line in resp:
                    line = raw_line.decode("utf-8", errors="replace").rstrip("\r\n")
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if not data_str or data_str == "[DONE]":
                        continue
                    try:
                        parsed = json.loads(data_str)
                    except json.JSONDecodeError:
                        collected.append(data_str)
                        if on_chunk:
                            on_chunk(data_str)
                        continue

                    if isinstance(parsed, dict):
                        last_meta.update(parsed)
                        token = (
                            parsed.get("token")
                            or parsed.get("chunk")
                            or parsed.get("delta")
                            or ""
                        )
                        if token:
                            collected.append(token)
                            if on_chunk:
                                on_chunk(token)
        except urllib.error.HTTPError as err:
            self._raise_for_http_error(err)
        except urllib.error.URLError as err:
            raise KyronixError(f"Network error streaming {url}: {err.reason}") from err

        if not last_meta.get("response"):
            last_meta["response"] = "".join(collected)
        return last_meta
