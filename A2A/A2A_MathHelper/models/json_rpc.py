# =============================================================================
# models/json_rpc.py
# =============================================================================
# JSON-RPC 2.0 = the "envelope" every A2A message travels in.
#
#   Request : {"jsonrpc": "2.0", "id": ..., "method": "tasks/send", "params": {...}}
#   Response: {"jsonrpc": "2.0", "id": ..., "result": {...}}      <- success
#             {"jsonrpc": "2.0", "id": ..., "error":  {...}}      <- failure
# =============================================================================

from typing import Any, Literal
from uuid import uuid4
from pydantic import BaseModel, Field


class JSONRPCMessage(BaseModel):
    jsonrpc: Literal["2.0"] = "2.0"
    # The id links a response back to its request
    id: int | str | None = Field(default_factory=lambda: uuid4().hex)


class JSONRPCRequest(JSONRPCMessage):
    method: str                             # which action, e.g. "tasks/send"
    params: dict[str, Any] | None = None    # the data for that action


class JSONRPCError(BaseModel):
    code: int
    message: str
    data: Any | None = None


class JSONRPCResponse(JSONRPCMessage):
    result: Any | None = None               # filled on success
    error: JSONRPCError | None = None       # filled on failure


# ---- Standard JSON-RPC error codes -------------------------------------------
class InvalidRequestError(JSONRPCError):
    code: int = -32600
    message: str = "Invalid request"


class MethodNotFoundError(JSONRPCError):
    code: int = -32601
    message: str = "Method not found"


class InternalError(JSONRPCError):
    code: int = -32603
    message: str = "Internal error"


# ---- A2A-specific error code -------------------------------------------------
class TaskNotFoundError(JSONRPCError):
    code: int = -32001
    message: str = "Task not found"


class UnsupportedOperationError(JSONRPCError):
    code: int = -32004
    message: str = "This operation is not supported"
