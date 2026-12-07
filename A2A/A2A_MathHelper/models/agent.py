# =============================================================================
# models/agent.py
# =============================================================================
# The "business card" of the agent.
#
#   AgentCard   = describes the WHOLE agent (who, where, how to talk to it)
#   AgentSkill  = describes ONE job the agent can do
#
# One AgentCard contains a LIST of AgentSkills.
# =============================================================================

from typing import List
from pydantic import BaseModel


class AgentCapabilities(BaseModel):
    """Optional protocol features. This simple agent supports none of them."""
    streaming: bool = False
    pushNotifications: bool = False
    stateTransitionHistory: bool = False


class AgentSkill(BaseModel):
    """ONE thing the agent can do (e.g. 'Calculator')."""
    id: str                                 # machine id, e.g. "calculator"
    name: str                               # human name, e.g. "Calculator"
    description: str | None = None
    tags: List[str] | None = None           # helps other agents search for it
    examples: List[str] | None = None       # sample questions for this skill
    inputModes: List[str] | None = None
    outputModes: List[str] | None = None


class AgentCard(BaseModel):
    """The WHOLE agent. Served at GET /.well-known/agent.json"""
    name: str
    description: str
    url: str                                # where to POST tasks
    version: str
    defaultInputModes: List[str] = ["text"]
    defaultOutputModes: List[str] = ["text"]
    capabilities: AgentCapabilities
    skills: List[AgentSkill]                # <-- the card CONTAINS the skills
