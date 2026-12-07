# =============================================================================
# models/request.py
# =============================================================================
# The three A2A actions this agent supports:
#
#   1. tasks/send           -> "Please do this task" (one final answer)
#   2. tasks/get            -> "What happened to task X?"
#   3. tasks/sendSubscribe  -> "Do this task and STREAM me live updates" (SSE)
#
# A2ARequest reads the "method" field and picks the right class automatically.
# =============================================================================

from typing import Annotated, Literal, Union
from pydantic import Field, TypeAdapter

from models.json_rpc import JSONRPCRequest, JSONRPCResponse
from models.task import (
    Task, TaskArtifactUpdateEvent, TaskQueryParams, TaskSendParams,
    TaskStatusUpdateEvent,
)


class SendTaskRequest(JSONRPCRequest):
    method: Literal["tasks/send"] = "tasks/send"
    params: TaskSendParams


class GetTaskRequest(JSONRPCRequest):
    method: Literal["tasks/get"] = "tasks/get"
    params: TaskQueryParams


class SendTaskStreamingRequest(JSONRPCRequest):
    method: Literal["tasks/sendSubscribe"] = "tasks/sendSubscribe"
    params: TaskSendParams              # same params as tasks/send


class SendTaskResponse(JSONRPCResponse):
    result: Task | None = None


class GetTaskResponse(JSONRPCResponse):
    result: Task | None = None


class SendTaskStreamingResponse(JSONRPCResponse):
    """ONE event in the stream. Many of these are sent for one request."""
    result: TaskStatusUpdateEvent | TaskArtifactUpdateEvent | None = None


# "method" decides which class is used to parse the incoming JSON
A2ARequest = TypeAdapter(
    Annotated[
        Union[SendTaskRequest, GetTaskRequest, SendTaskStreamingRequest],
        Field(discriminator="method"),
    ]
)

SUPPORTED_METHODS = ["tasks/send", "tasks/get", "tasks/sendSubscribe"]
