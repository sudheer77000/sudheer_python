# =============================================================================
# agents/math_helper/agent.py
# =============================================================================
# The "brain": a Gemini agent (built with Google ADK) that has TWO tools.
# For each question, Gemini decides which tool to call:
#
#   "What is 12 times 8?"        -> calculate(12, 8, "multiply")
#   "Convert 10 km to miles"     -> convert_units(10, "km", "miles")
#   "Hello"                      -> no tool, just a friendly reply
# =============================================================================

from dotenv import load_dotenv
from google.adk.agents.llm_agent import LlmAgent
from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agents.math_helper.tools import calculate, convert_units

load_dotenv()  # reads GOOGLE_API_KEY from the .env file


class MathHelperAgent:
    SUPPORTED_CONTENT_TYPES = ["text", "text/plain"]

    def __init__(self):
        self._agent = LlmAgent(
            model="gemini-2.5-flash",
            name="math_helper_agent",
            description="Does arithmetic and converts units.",
            instruction=(
                "You are a helpful math assistant with two tools:\n"
                "- calculate: for arithmetic (add, subtract, multiply, divide, power).\n"
                "- convert_units: for km/miles, m/ft, kg/lb and Celsius/Fahrenheit.\n"
                "Always use a tool for any number work; never calculate in your head. "
                "If a tool returns an error, explain it simply. "
                "Answer in one short sentence."
            ),
            tools=[calculate, convert_units],   # <-- the 2 skills' real code
        )
        self._user_id = "math_helper_user"
        self._runner = Runner(
            app_name=self._agent.name,
            agent=self._agent,
            session_service=InMemorySessionService(),  # remembers each conversation
        )

    async def _get_session(self, session_id: str):
        """Reuse the conversation if it exists, otherwise start a new one."""
        session = await self._runner.session_service.get_session(
            app_name=self._agent.name, user_id=self._user_id, session_id=session_id)
        if session is None:
            session = await self._runner.session_service.create_session(
                app_name=self._agent.name, user_id=self._user_id, session_id=session_id)
        return session

    # -------------------------------------------------------------------------
    # NON-STREAMING: used by tasks/send -> returns ONE final string
    # -------------------------------------------------------------------------
    async def invoke(self, query: str, session_id: str) -> str:
        """Send one question to Gemini and return its final text answer."""
        session = await self._get_session(session_id)
        content = types.Content(role="user", parts=[types.Part.from_text(text=query)])

        final_text = ""
        async for event in self._runner.run_async(
            user_id=self._user_id, session_id=session.id, new_message=content
        ):
            # Show which tool Gemini chose (great for learning!)
            for call in event.get_function_calls() or []:
                print(f"🔧 Gemini called tool: {call.name}({dict(call.args or {})})")

            if event.is_final_response() and event.content and event.content.parts:
                final_text = "\n".join(p.text for p in event.content.parts if p.text)

        return final_text

    # -------------------------------------------------------------------------
    # STREAMING: used by tasks/sendSubscribe -> YIELDS small updates as they happen
    # -------------------------------------------------------------------------
    async def stream(self, query: str, session_id: str):
        """Yield dicts describing each step while Gemini works:

            {"type": "tool_call",   "name": ..., "args": {...}}
            {"type": "tool_result", "name": ..., "result": {...}}
            {"type": "text_chunk",  "text": "..."}      # a piece of the answer
            {"type": "done",        "text": "full answer"}
        """
        session = await self._get_session(session_id)
        content = types.Content(role="user", parts=[types.Part.from_text(text=query)])

        # StreamingMode.SSE asks Gemini to send the answer text in small chunks
        run_config = RunConfig(streaming_mode=StreamingMode.SSE)

        streamed_text = ""
        async for event in self._runner.run_async(
            user_id=self._user_id, session_id=session.id,
            new_message=content, run_config=run_config,
        ):
            texts = [p.text for p in (event.content.parts if event.content else []) or [] if p.text]

            if event.partial:
                # A partial event = one chunk of the answer while it is being written
                for t in texts:
                    streamed_text += t
                    yield {"type": "text_chunk", "text": t}
                continue

            # Complete (non-partial) events: tool calls, tool results, final text
            for call in event.get_function_calls() or []:
                print(f"🔧 Gemini called tool: {call.name}({dict(call.args or {})})")
                yield {"type": "tool_call", "name": call.name, "args": dict(call.args or {})}

            for resp in event.get_function_responses() or []:
                yield {"type": "tool_result", "name": resp.name, "result": resp.response}

            if event.is_final_response():
                full_text = "".join(texts)
                if full_text and not streamed_text:
                    # Gemini sent the whole answer at once (no chunks) -> send it now
                    yield {"type": "text_chunk", "text": full_text}
                yield {"type": "done", "text": full_text or streamed_text}
