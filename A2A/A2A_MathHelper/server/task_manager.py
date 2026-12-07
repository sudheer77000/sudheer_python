# =============================================================================
# server/task_manager.py
# =============================================================================
# Generic task storage. Works for ANY agent.
#
#   TaskManager          = the "contract": every manager must handle
#                          tasks/send and tasks/get
#   InMemoryTaskManager  = keeps tasks in a Python dict (lost on restart)
# =============================================================================

import asyncio
from abc import ABC, abstractmethod
from typing import Dict

from models.json_rpc import TaskNotFoundError
from models.request import (
    GetTaskRequest, GetTaskResponse,
    SendTaskRequest, SendTaskResponse,
)
from models.task import Task, TaskSendParams, TaskState, TaskStatus


class TaskManager(ABC):
    @abstractmethod
    async def on_send_task(self, request: SendTaskRequest) -> SendTaskResponse: ...

    @abstractmethod
    async def on_get_task(self, request: GetTaskRequest) -> GetTaskResponse: ...


class InMemoryTaskManager(TaskManager):
    def __init__(self):
        self.tasks: Dict[str, Task] = {}    # task_id -> Task
        self.lock = asyncio.Lock()          # stops two requests editing at once

    async def upsert_task(self, params: TaskSendParams) -> Task:
        """Create the task (status = submitted) or add a message to it."""
        async with self.lock:
            task = self.tasks.get(params.id)
            if task is None:
                first_status = TaskStatus(state=TaskState.SUBMITTED)
                task = Task(
                    id=params.id,
                    sessionId=params.sessionId,
                    status=first_status,
                    history=[params.message],
                    statusHistory=[first_status],    # timeline starts here
                )
                self.tasks[params.id] = task
            else:
                task.history.append(params.message)
            return task

    async def update_status(self, task: Task, state: TaskState, message=None) -> None:
        """Move the task to a new state, optionally adding an agent message."""
        async with self.lock:
            new_status = TaskStatus(state=state)
            task.status = new_status                 # current state (replaced)
            task.statusHistory.append(new_status)    # timeline (kept!)
            if message is not None:
                task.history.append(message)

    async def on_get_task(self, request: GetTaskRequest) -> GetTaskResponse:
        """ACTION 2: tasks/get -> return a stored task by id."""
        async with self.lock:
            task = self.tasks.get(request.params.id)
            if task is None:
                return GetTaskResponse(id=request.id, error=TaskNotFoundError())

            task_copy = task.model_copy(deep=True)
            n = request.params.historyLength
            if n is not None:
                task_copy.history = task_copy.history[-n:] if n > 0 else []
            return GetTaskResponse(id=request.id, result=task_copy)
