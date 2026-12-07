# =============================================================================
# app/cmd.py
# =============================================================================
# Terminal chat with the MathHelperAgent.
#   Run:  python -m app.cmd
#
# Commands:
#   <any question>    -> tasks/sendSubscribe (STREAMING, if the agent supports it)
#                        or tasks/send       (one final answer, with --no-stream)
#   :get <task_id>    -> tasks/get
#   :last             -> tasks/get for the last task you sent
#   :stream           -> switch streaming on/off
#   :card             -> show the Agent Card again
#   :q / quit         -> exit
# =============================================================================

import time
from pathlib import Path
from uuid import uuid4

import asyncclick as click

from client.client import A2AClient, A2AClientError

DEFAULT_CA = Path(__file__).resolve().parents[1] / "certs" / "ca.pem"


def print_timeline(task) -> None:
    """Show the task's stateTransitionHistory with time taken at each step."""
    if not task.statusHistory:
        print("   ⏱️  (no state history: agent does not support stateTransitionHistory)")
        return
    print("   ⏱️  State timeline:")
    start = task.statusHistory[0].timestamp
    prev = start
    for s in task.statusHistory:
        step = (s.timestamp - prev).total_seconds()
        total = (s.timestamp - start).total_seconds()
        print(f"      {s.timestamp:%H:%M:%S.%f}"[:-3]
              + f"  {s.state.value:<15} +{step:6.3f}s   (total {total:6.3f}s)")
        prev = s.timestamp


async def ask_streaming(client: A2AClient, payload: dict) -> None:
    """Send with tasks/sendSubscribe and print each event the moment it arrives."""
    start = time.perf_counter()
    stamp = lambda: f"[+{time.perf_counter() - start:5.2f}s]"
    answer_started = False
    first_event = True

    async for event in client.send_task_streaming(payload):
        if first_event:
            print(f"   🌐 Stream opened over {client.http_version}")
            first_event = False

        if "status" in event:                                   # TaskStatusUpdateEvent
            if answer_started:
                print()                                         # end the answer line
                answer_started = False
            state = event["status"]["state"]
            note = event["status"].get("message", {}).get("parts", [{}])[0].get("text", "")
            print(f"   {stamp()} 📡 status={state:<10} {note}")

        elif "artifact" in event:                               # TaskArtifactUpdateEvent
            text = event["artifact"]["parts"][0]["text"]
            if text:
                if not answer_started:
                    print(f"   {stamp()} 📡 answer:  ", end="")
                    answer_started = True
                print(text, end="", flush=True)                 # print chunk immediately


def print_card(card) -> None:
    print(f"\n🤖 Connected to: {card.name} v{card.version}")
    print(f"   {card.description}")
    caps = card.capabilities
    print(f"   Capabilities: streaming={caps.streaming}, "
          f"pushNotifications={caps.pushNotifications}, "
          f"stateTransitionHistory={caps.stateTransitionHistory}")
    print(f"   Skills ({len(card.skills)}):")
    for s in card.skills:
        print(f"    • {s.name} [{s.id}] - {s.description}")
        for ex in s.examples or []:
            print(f"        e.g. \"{ex}\"")


@click.command()
@click.option("--agent", default="https://localhost:10003", help="Agent base URL")
@click.option("--cafile", default=str(DEFAULT_CA), help="CA certificate to trust for https://")
@click.option("--http1", is_flag=True, help="Force HTTP/1.1 (to compare with HTTP/2)")
@click.option("--verbose", is_flag=True, help="Print raw JSON-RPC requests/responses")
@click.option("--no-stream", is_flag=True, help="Use tasks/send even if the agent can stream")
async def cli(agent: str, cafile: str, http1: bool, verbose: bool, no_stream: bool):
    use_ca = agent.startswith("https://") and Path(cafile).exists()
    client = A2AClient(agent, verbose=verbose,
                       cafile=cafile if use_ca else None, http2=not http1)

    # STEP 1: DISCOVERY - read the Agent Card before sending any task
    try:
        card = await client.get_agent_card()
    except Exception as e:
        print(f"❌ Could not reach the agent at {agent}: {e}")
        print("   Is the server running?  python -m agents.math_helper")
        print("   Plain-HTTP server?      use --agent http://localhost:10003")
        return
    print_card(card)
    print(f"   🌐 Protocol: {client.http_version} over "
          f"{'HTTPS (TLS)' if agent.startswith('https') else 'plain HTTP'}")

    # Use streaming only if the Agent Card says the agent supports it
    streaming = card.capabilities.streaming and not no_stream
    print(f"   Mode: {'STREAMING (tasks/sendSubscribe)' if streaming else 'normal (tasks/send)'}")

    session_id = uuid4().hex   # one conversation for this whole chat
    last_task_id = None

    while True:
        text = (await click.prompt("\nYou (:get <id>, :last, :stream, :card, :q)")).strip()
        if text.lower() in (":q", "quit", "exit"):
            break

        try:
            if text == ":card":
                print_card(await client.get_agent_card())

            elif text == ":stream":
                if not card.capabilities.streaming:
                    print("This agent does not support streaming.")
                else:
                    streaming = not streaming
                    print(f"Streaming is now {'ON' if streaming else 'OFF'}")

            elif streaming and not text.startswith(":"):
                # ACTION 3: tasks/sendSubscribe -> events arrive one by one
                task_id = uuid4().hex
                payload = {
                    "id": task_id,
                    "sessionId": session_id,
                    "message": {"role": "user", "parts": [{"type": "text", "text": text}]},
                }
                print()
                await ask_streaming(client, payload)
                last_task_id = task_id
                # The stream is over; the stored task still has the full timeline
                print_timeline(await client.get_task(task_id))

            elif text.startswith(":get") or text == ":last":
                # ACTION 2: tasks/get
                task_id = last_task_id if text == ":last" else text[4:].strip()
                if not task_id:
                    print("Usage: :get <task_id>   (or :last)")
                    continue
                task = await client.get_task(task_id)
                print(f"\n📋 Task {task.id}  status={task.status.state.value}")
                for m in task.history:
                    print(f"   [{m.role}] {m.parts[0].text}")
                print_timeline(task)

            else:
                # ACTION 1: tasks/send
                payload = {
                    "id": uuid4().hex,
                    "sessionId": session_id,
                    "message": {"role": "user", "parts": [{"type": "text", "text": text}]},
                }
                task = await client.send_task(payload)
                last_task_id = task.id
                answer = task.history[-1].parts[0].text if len(task.history) > 1 else "(no reply)"
                print(f"\n🤖 Agent: {answer}")
                print(f"   (task {task.id} -> {task.status.state.value}, {client.http_version})")
                print_timeline(task)   # timeline arrives INSIDE this one response

        except A2AClientError as e:
            print(f"\n⚠️  Agent returned an error: {e}")
        except Exception as e:
            print(f"\n❌ Error: {e}")


if __name__ == "__main__":
    cli()
