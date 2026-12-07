# =============================================================================
# models/task.py
# =============================================================================
# A Task = one unit of work you hand to the agent.
#
#   Task
#    ├── id        unique task id
#    ├── status         current state: submitted -> working -> completed (or failed)
#    ├── history        list of Messages (user question, agent answer)
#    └── statusHistory  timeline of EVERY state change (stateTransitionHistory)
# =============================================================================

from datetime import datetime
from enum import Enum
from typing import Any, List, Literal
from uuid import uuid4
from pydantic import BaseModel, Field


class TaskState(str, Enum):
    SUBMITTED = "submitted"      # received, not started
    WORKING = "working"          # agent is thinking
    INPUT_REQUIRED = "input-required"
    COMPLETED = "completed"      # done, answer is in history
    CANCELED = "canceled"
    FAILED = "failed"            # something went wrong


class TextPart(BaseModel):
    type: Literal["text"] = "text"
    text: str


class Message(BaseModel):
    role: Literal["user", "agent"]   # who is speaking
    parts: List[TextPart]


class TaskStatus(BaseModel):
    state: TaskState
    message: Message | None = None    # optional note, e.g. "Calling calculator..."
    timestamp: datetime = Field(default_factory=datetime.now)


class Task(BaseModel):
    id: str
    sessionId: str | None = None
    status: TaskStatus                       # the CURRENT state only
    history: List[Message] = []              # WHAT was said (user/agent messages)

    # stateTransitionHistory: every state the task passed through, with times.
    # It is NOT sent step by step - it is stored here and returned whenever
    # the Task is returned (tasks/send response, tasks/get).
    statusHistory: List[TaskStatus] = []


# ---- Streaming events (sent one by one over SSE by tasks/sendSubscribe) ------

class Artifact(BaseModel):
    """A piece of the RESULT. With streaming, the answer arrives in chunks."""
    parts: List[TextPart]
    index: int = 0              # which artifact (we only produce one: index 0)
    append: bool = False        # True = add this chunk to the previous ones
    lastChunk: bool = False     # True = this artifact is complete


class TaskStatusUpdateEvent(BaseModel):
    """Streaming event 1: 'my STATE changed' (or a progress note)."""
    id: str                     # task id
    status: TaskStatus
    final: bool = False         # True = last event, the stream ends now


class TaskArtifactUpdateEvent(BaseModel):
    """Streaming event 2: 'here is a piece of the RESULT'."""
    id: str                     # task id
    artifact: Artifact


# ---- Parameters for the A2A actions ------------------------------------------

class TaskSendParams(BaseModel):
    """params for 'tasks/send' (do some work)"""
    id: str = Field(default_factory=lambda: uuid4().hex)        # task id
    sessionId: str = Field(default_factory=lambda: uuid4().hex)  # conversation id
    message: Message
    metadata: dict[str, Any] | None = None


class TaskQueryParams(BaseModel):
    """params for 'tasks/get' (look up a task)"""
    id: str                                  # task id to look up
    historyLength: int | None = None         # only return the last N messages
