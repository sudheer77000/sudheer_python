# =============================================================================
# agents/math_helper/__main__.py
# =============================================================================
# Starts the MathHelperAgent server.
#   Run:  python -m agents.math_helper            -> HTTPS + HTTP/2 (needs certs/)
#         python -m agents.math_helper --no-tls   -> plain HTTP/1.1
#
# Here we build the Agent Card with TWO skills, then start the A2A server.
# =============================================================================

import logging
from pathlib import Path

import click

from agents.math_helper.agent import MathHelperAgent
from agents.math_helper.task_manager import AgentTaskManager
from models.agent import AgentCapabilities, AgentCard, AgentSkill
from server.server import A2AServer

logging.basicConfig(level=logging.INFO)

PROJECT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_CERT = PROJECT_DIR / "certs" / "localhost.pem"
DEFAULT_KEY = PROJECT_DIR / "certs" / "localhost-key.pem"


@click.command()
@click.option("--host", default="localhost", help="Host to bind to")
@click.option("--port", default=10003, help="Port to listen on")
@click.option("--certfile", default=str(DEFAULT_CERT), help="HTTPS certificate")
@click.option("--keyfile", default=str(DEFAULT_KEY), help="HTTPS private key")
@click.option("--no-tls", is_flag=True, help="Plain HTTP (HTTP/1.1 only, no HTTP/2)")
def main(host: str, port: int, certfile: str, keyfile: str, no_tls: bool):
    use_tls = not no_tls
    if use_tls and not (Path(certfile).exists() and Path(keyfile).exists()):
        raise click.ClickException(
            "Certificates not found. Create them once with:  python scripts/make_cert.py\n"
            "  (or start without HTTPS/HTTP2:  python -m agents.math_helper --no-tls)")
    scheme = "https" if use_tls else "http"

    # ---- SKILL 1 -------------------------------------------------------------
    calculator_skill = AgentSkill(
        id="calculator",
        name="Calculator",
        description="Adds, subtracts, multiplies, divides and raises numbers to a power.",
        tags=["math", "arithmetic", "calculator"],
        examples=["What is 25 * 4?", "Divide 100 by 8", "2 to the power of 10"],
    )

    # ---- SKILL 2 -------------------------------------------------------------
    converter_skill = AgentSkill(
        id="unit_converter",
        name="Unit Converter",
        description="Converts km<->miles, m<->ft, kg<->lb and Celsius<->Fahrenheit.",
        tags=["units", "conversion", "temperature", "distance", "weight"],
        examples=["Convert 10 km to miles", "What is 100 F in Celsius?", "70 kg in pounds"],
    )

    # ---- AGENT CARD (contains both skills) -----------------------------------
    agent_card = AgentCard(
        name="MathHelperAgent",
        description="A helper agent that does arithmetic and unit conversions.",
        url=f"{scheme}://{host}:{port}/",
        version="1.0.0",
        defaultInputModes=MathHelperAgent.SUPPORTED_CONTENT_TYPES,
        defaultOutputModes=MathHelperAgent.SUPPORTED_CONTENT_TYPES,
        capabilities=AgentCapabilities(
            streaming=True,                # tasks/sendSubscribe sends live SSE events
            pushNotifications=False,
            stateTransitionHistory=True,   # we now record every state change
        ),
        skills=[calculator_skill, converter_skill],
    )

    server = A2AServer(
        agent_card=agent_card,
        task_manager=AgentTaskManager(agent=MathHelperAgent()),
        host=host,
        port=port,
        certfile=certfile if use_tls else None,
        keyfile=keyfile if use_tls else None,
    )
    mode = "HTTPS, HTTP/2 + HTTP/1.1" if use_tls else "plain HTTP/1.1"
    print(f"🚀 MathHelperAgent running at {scheme}://{host}:{port}/   ({mode})")
    print(f"🔎 Agent Card: {scheme}://{host}:{port}/.well-known/agent.json")
    server.start()


if __name__ == "__main__":
    main()
