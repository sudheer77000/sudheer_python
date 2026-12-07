# =============================================================================
# client/client.py
# =============================================================================
# A reusable A2A client. It can:
#   - get_agent_card()       -> DISCOVERY (GET /.well-known/agent.json)
#   - send_task()            -> ACTION 1 (tasks/send)
#   - get_task()             -> ACTION 2 (tasks/get)
#   - send_task_streaming()  -> ACTION 3 (tasks/sendSubscribe, SSE stream)
#
# HTTP/2: with an https:// URL and http2=True, httpx offers "h2" during the TLS
# handshake (ALPN). If the server agrees, every request uses HTTP/2.
# self.http_version remembers what the LAST request actually used.
# =============================================================================

import json
import ssl
from typing import Any, AsyncIterator

import httpx
from httpx_sse import aconnect_sse          # reads Server-Sent Events (streaming)

from models.agent import AgentCard
from models.json_rpc import JSONRPCRequest
from models.request import GetTaskRequest, SendTaskRequest, SendTaskStreamingRequest
from models.task import Task, TaskQueryParams, TaskSendParams


class A2AClientError(Exception):
    """Raised when the server returns a JSON-RPC error."""


class A2AClient:
    def __init__(self, base_url: str, verbose: bool = False,
                 cafile: str | None = None, http2: bool = True):
        self.base_url = base_url.rstrip("/")
        self.verbose = verbose          # True = print raw JSON-RPC traffic
        self.http2 = http2              # offer HTTP/2 to the server
        self.http_version = None        # e.g. "HTTP/2" or "HTTP/1.1" (last request)

        # Which certificates to trust for https://
        #   cafile given -> trust OUR local CA (certs/ca.pem)
        #   otherwise    -> normal public CAs
        self._verify = ssl.create_default_context(cafile=cafile) if cafile else True

    def _http(self, timeout) -> httpx.AsyncClient:
        """One place that creates the HTTP client (HTTP/2 + TLS settings)."""
        return httpx.AsyncClient(http2=self.http2, verify=self._verify, timeout=timeout)

    async def get_agent_card(self) -> AgentCard:
        async with self._http(timeout=10) as http:
            r = await http.get(f"{self.base_url}/.well-known/agent.json")
            r.raise_for_status()
            self.http_version = r.http_version
            return AgentCard(**r.json())

    async def send_task(self, payload: dict[str, Any]) -> Task:
        request = SendTaskRequest(params=TaskSendParams(**payload))
        response = await self._send(request)
        return Task(**response["result"])

    async def send_task_streaming(self, payload: dict[str, Any]) -> AsyncIterator[dict]:
        """ACTION 3: tasks/sendSubscribe. Yields each event as it ARRIVES.

        The HTTP connection stays open; the server pushes 'data: {...}' lines
        (SSE) and we hand each one to the caller immediately.
        Over HTTP/2 each event travels in an HTTP/2 DATA frame.
        """
        request = SendTaskStreamingRequest(params=TaskSendParams(**payload))
        body = request.model_dump(mode="json", exclude_none=True)
        if self.verbose:
            print("\n📤 Streaming request:", json.dumps(body, indent=2))

        async with self._http(timeout=None) as http:
            async with aconnect_sse(http, "POST", self.base_url + "/", json=body) as source:
                self.http_version = source.response.http_version

                # A JSON-RPC error comes back as plain JSON, not as a stream
                if "text/event-stream" not in source.response.headers.get("content-type", ""):
                    await source.response.aread()
                    err = source.response.json().get("error", {})
                    raise A2AClientError(f"[{err.get('code')}] {err.get('message')} "
                                         f"{err.get('data') or ''}".strip())

                async for sse in source.aiter_sse():
                    data = json.loads(sse.data)
                    if self.verbose:
                        print("📥 Event:", sse.data)
                    if data.get("error"):
                        raise A2AClientError(str(data["error"]))
                    yield data["result"]
                    if data["result"].get("final"):
                        break

    async def get_task(self, task_id: str, history_length: int | None = None) -> Task:
        request = GetTaskRequest(params=TaskQueryParams(id=task_id, historyLength=history_length))
        response = await self._send(request)
        return Task(**response["result"])

    async def _send(self, request: JSONRPCRequest) -> dict[str, Any]:
        body = request.model_dump(mode="json", exclude_none=True)
        if self.verbose:
            print("\n📤 Request:", json.dumps(body, indent=2))

        async with self._http(timeout=60) as http:
            r = await http.post(self.base_url + "/", json=body)
            r.raise_for_status()
            self.http_version = r.http_version
            data = r.json()

        if self.verbose:
            print("📥 Response:", json.dumps(data, indent=2))

        if data.get("error"):
            err = data["error"]
            raise A2AClientError(f"[{err.get('code')}] {err.get('message')} {err.get('data') or ''}".strip())
        return data
