# =============================================================================
# agents/math_helper/task_manager.py
# =============================================================================
# The bridge between the A2A protocol and the Gemini agent.
#
#   on_send_task()            -> ACTION 1: tasks/send          (one final answer)
#   on_send_task_subscribe()  -> ACTION 3: tasks/sendSubscribe (stream of events)
#   on_get_task()             -> ACTION 2: tasks/get (inherited from InMemoryTaskManager)
#
# Both send methods walk the task through its states:
#   submitted  ->  working  ->  completed     (or  failed  on error)
# =============================================================================

import logging
import traceback
from typing import AsyncIterator

from agents.math_helper.agent import MathHelperAgent
from models.request import (
    SendTaskRequest, SendTaskResponse,
    SendTaskStreamingRequest, SendTaskStreamingResponse,
)
from models.task import (
    Artifact, Message, TaskArtifactUpdateEvent, TaskState, TaskStatus,
    TaskStatusUpdateEvent, TextPart,
)
from server.task_manager import InMemoryTaskManager

logger = logging.getLogger(__name__)


def _text_message(text: str) -> Message:
    return Message(role="agent", parts=[TextPart(text=text)])


class AgentTaskManager(InMemoryTaskManager):
    def __init__(self, agent: MathHelperAgent):
        super().__init__()
        self.agent = agent

    # =========================================================================
    # ACTION 1: tasks/send  ->  wait, then return ONE response
    # =========================================================================
    async def on_send_task(self, request: SendTaskRequest) -> SendTaskResponse:
        params = request.params
        logger.info(f"New task {params.id} (session {params.sessionId})")

        task = await self.upsert_task(params)                 # submitted
        await self.update_status(task, TaskState.WORKING)     # working
        query = " ".join(p.text for p in params.message.parts)

        try:
            answer = await self.agent.invoke(query, params.sessionId)
            await self.update_status(task, TaskState.COMPLETED,
                                     _text_message(answer or "(no answer)"))
        except Exception as e:
            traceback.print_exc()
            await self.update_status(task, TaskState.FAILED,
                                     _text_message(f"Sorry, something went wrong: {e}"))

        return SendTaskResponse(id=request.id, result=task)

    # =========================================================================
    # ACTION 3: tasks/sendSubscribe  ->  YIELD many small events (streaming)
    # =========================================================================
    async def on_send_task_subscribe(
        self, request: SendTaskStreamingRequest
    ) -> AsyncIterator[SendTaskStreamingResponse]:
        params = request.params
        task_id = params.id
        logger.info(f"New STREAMING task {task_id} (session {params.sessionId})")

        # Small helpers that wrap an event in the JSON-RPC envelope
        def status_event(state, note=None, final=False):
            status = TaskStatus(state=state, message=_text_message(note) if note else None)
            return SendTaskStreamingResponse(
                id=request.id,
                result=TaskStatusUpdateEvent(id=task_id, status=status, final=final))

        def artifact_event(text, append, last=False):
            return SendTaskStreamingResponse(
                id=request.id,
                result=TaskArtifactUpdateEvent(id=task_id, artifact=Artifact(
                    parts=[TextPart(text=text)], append=append, lastChunk=last)))

        # 1. submitted
        task = await self.upsert_task(params)
        yield status_event(TaskState.SUBMITTED)

        # 2. working
        await self.update_status(task, TaskState.WORKING)
        yield status_event(TaskState.WORKING, "Thinking...")

        query = " ".join(p.text for p in params.message.parts)
        first_chunk = True
        try:
            # 3. live progress from Gemini
            async for step in self.agent.stream(query, params.sessionId):
                if step["type"] == "tool_call":
                    args = ", ".join(f"{k}={v}" for k, v in step["args"].items())
                    # progress note: still "working", NOT a new state -> not added
                    # to statusHistory (that only records real state changes)
                    yield status_event(TaskState.WORKING, f"🔧 Calling {step['name']}({args})")

                elif step["type"] == "tool_result":
                    yield status_event(TaskState.WORKING,
                                       f"✅ {step['name']} returned {step['result']}")

                elif step["type"] == "text_chunk":
                    yield artifact_event(step["text"], append=not first_chunk)
                    first_chunk = False

                elif step["type"] == "done":
                    answer = step["text"] or "(no answer)"
                    yield artifact_event("", append=True, last=True)   # artifact complete
                    # 4. completed (saved in history + statusHistory)
                    await self.update_status(task, TaskState.COMPLETED, _text_message(answer))
                    yield status_event(TaskState.COMPLETED, final=True)
                    return

            # Stream ended without a final answer
            await self.update_status(task, TaskState.FAILED, _text_message("(no answer)"))
            yield status_event(TaskState.FAILED, "Agent gave no answer", final=True)

        except Exception as e:
            traceback.print_exc()
            await self.update_status(task, TaskState.FAILED,
                                     _text_message(f"Sorry, something went wrong: {e}"))
            yield status_event(TaskState.FAILED, f"Error: {e}", final=True)
