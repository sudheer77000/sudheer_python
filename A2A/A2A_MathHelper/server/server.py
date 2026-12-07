# =============================================================================
# server/server.py
# =============================================================================
# A tiny A2A web server with two endpoints:
#
#   GET  /.well-known/agent.json  -> returns the Agent Card   (DISCOVERY)
#   POST /                        -> receives JSON-RPC tasks  (WORK)
#
# Supported JSON-RPC methods:
#   tasks/send           -> normal JSON response
#   tasks/get            -> normal JSON response
#   tasks/sendSubscribe  -> SSE stream (text/event-stream), many events
# =============================================================================

import json
import logging

from pydantic import ValidationError
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, StreamingResponse

from models.agent import AgentCard
from models.json_rpc import (
    InternalError, InvalidRequestError, JSONRPCResponse, MethodNotFoundError,
    UnsupportedOperationError,
)
from models.request import (
    A2ARequest, GetTaskRequest, SendTaskRequest, SendTaskStreamingRequest,
    SUPPORTED_METHODS,
)
from server.task_manager import TaskManager

logger = logging.getLogger(__name__)


class A2AServer:
    def __init__(self, agent_card: AgentCard, task_manager: TaskManager,
                 host: str = "localhost", port: int = 10003,
                 certfile: str | None = None, keyfile: str | None = None):
        self.host = host
        self.port = port
        self.agent_card = agent_card
        self.task_manager = task_manager
        self.certfile = certfile        # HTTPS certificate (needed for HTTP/2)
        self.keyfile = keyfile          # HTTPS private key

        self.app = Starlette()
        self.app.add_route("/", self._handle_request, methods=["POST"])
        self.app.add_route("/.well-known/agent.json", self._get_agent_card, methods=["GET"])

    def start(self):
        """Run with Hypercorn (an ASGI server that supports HTTP/2).

        With certfile + keyfile -> HTTPS. During the TLS handshake the client and
        server agree on a protocol using ALPN: "h2" (HTTP/2) if the client
        supports it, otherwise "http/1.1". Uvicorn can NOT do HTTP/2.
        """
        import asyncio
        from hypercorn.asyncio import serve
        from hypercorn.config import Config

        config = Config()
        config.bind = [f"{self.host}:{self.port}"]
        if self.certfile and self.keyfile:
            config.certfile = self.certfile
            config.keyfile = self.keyfile
            config.alpn_protocols = ["h2", "http/1.1"]   # prefer HTTP/2
        config.loglevel = "INFO"
        config.errorlog = "-"

        asyncio.run(serve(self.app, config))

    @staticmethod
    def _log_request(request: Request) -> None:
        """Print which HTTP version this request used: 1.1 or 2."""
        version = request.scope.get("http_version", "?")
        scheme = request.url.scheme.upper()
        print(f"🌐 {request.method} {request.url.path}  HTTP/{version}  ({scheme})")

    # ---- DISCOVERY -----------------------------------------------------------
    async def _get_agent_card(self, request: Request) -> JSONResponse:
        self._log_request(request)
        return JSONResponse(self.agent_card.model_dump(exclude_none=True))

    # ---- WORK ----------------------------------------------------------------
    async def _handle_request(self, request: Request) -> JSONResponse:
        request_id = None
        self._log_request(request)
        try:
            body = await request.json()
            request_id = body.get("id") if isinstance(body, dict) else None
            print("\n📥 Incoming JSON-RPC:", json.dumps(body, indent=2))

            # Unknown method? -> standard "Method not found" error
            method = body.get("method") if isinstance(body, dict) else None
            if method not in SUPPORTED_METHODS:
                return self._error(request_id, MethodNotFoundError(
                    data=f"'{method}' is not supported. Use one of {SUPPORTED_METHODS}"))

            # Parse into SendTaskRequest or GetTaskRequest (based on "method")
            rpc = A2ARequest.validate_python(body)

            if isinstance(rpc, SendTaskRequest):              # ACTION 1
                response = await self.task_manager.on_send_task(rpc)
            elif isinstance(rpc, GetTaskRequest):             # ACTION 2
                response = await self.task_manager.on_get_task(rpc)
            elif isinstance(rpc, SendTaskStreamingRequest):   # ACTION 3 (streaming)
                if not self.agent_card.capabilities.streaming:
                    return self._error(request_id, UnsupportedOperationError(
                        data="This agent does not support streaming"))
                events = self.task_manager.on_send_task_subscribe(rpc)
                return StreamingResponse(self._to_sse(events), media_type="text/event-stream")
            else:
                return self._error(request_id, MethodNotFoundError())

            return JSONResponse(response.model_dump(mode="json", exclude_none=True))

        except (ValidationError, json.JSONDecodeError) as e:
            return self._error(request_id, InvalidRequestError(data=str(e)))
        except Exception as e:
            logger.exception("Unexpected server error")
            return self._error(request_id, InternalError(data=str(e)))

    @staticmethod
    async def _to_sse(events):
        """Turn each event object into SSE text:  'data: {json}\\n\\n'

        The HTTP response stays OPEN and every event is sent the moment it is
        ready. The client reads them one by one until an event has final=true.
        """
        async for event in events:
            payload = event.model_dump(mode="json", exclude_none=True)
            yield f"data: {json.dumps(payload)}\n\n"

    @staticmethod
    def _error(request_id, error) -> JSONResponse:
        body = JSONRPCResponse(id=request_id, error=error)
        return JSONResponse(body.model_dump(mode="json", exclude_none=True), status_code=200)
