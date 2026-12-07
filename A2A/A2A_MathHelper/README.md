# 🧮 MathHelperAgent — A2A agent with 2 skills (Google ADK + Gemini)

A small **Agent-to-Agent (A2A)** example. One agent, **two skills**, **three A2A actions**,
with **streaming** and **state transition history**.

| Skills (what the agent can do) | Real code (tool) |
|---|---|
| **Calculator**: add, subtract, multiply, divide, power | `calculate(a, b, operation)` |
| **Unit Converter**: km↔miles, m↔ft, kg↔lb, °C↔°F | `convert_units(value, from_unit, to_unit)` |

| A2A actions (JSON-RPC methods) | Meaning |
|---|---|
| `tasks/send` | "Please do this task" (one final answer) |
| `tasks/get`  | "Show me task X (status + history + timeline)" |
| `tasks/sendSubscribe` | "Do this task and **stream** me live updates" (SSE) |

| Capability (Agent Card) | Value | Meaning |
|---|---|---|
| `streaming` | **True** | `tasks/sendSubscribe` sends events one by one while the agent works |
| `pushNotifications` | False | No webhook callbacks |
| `stateTransitionHistory` | **True** | Every task keeps a `statusHistory` timeline, returned with the Task |

Gemini reads your question and **decides which tool to call**.

---

## 📦 Project structure

```
A2A_MathHelper/
├── .env.example              # copy to .env and add GOOGLE_API_KEY
├── pyproject.toml
├── scripts/make_cert.py      # creates local HTTPS certificates (for HTTP/2)
├── certs/                    # generated certificates (not committed)
├── models/                   # data shapes (Pydantic)
│   ├── agent.py              # AgentCard, AgentSkill, AgentCapabilities
│   ├── json_rpc.py           # JSON-RPC envelope + error codes
│   ├── task.py               # Task, Message, TaskState, streaming events
│   └── request.py            # tasks/send, tasks/get, tasks/sendSubscribe
├── server/                   # generic A2A server (works for any agent)
│   ├── server.py             # Hypercorn + HTTPS + HTTP/2, SSE streaming
│   └── task_manager.py       # in-memory task storage + tasks/get
├── agents/math_helper/       # THIS agent
│   ├── __main__.py           # builds Agent Card (2 skills) + starts server
│   ├── agent.py              # Gemini LlmAgent with 2 tools (invoke + stream)
│   ├── tools.py              # calculate() and convert_units()
│   └── task_manager.py       # submitted -> working -> completed (+ streaming)
├── client/client.py          # A2AClient (HTTP/2 + TLS)
└── app/cmd.py                # terminal chat
```

---

## ▶️ Run it (Windows PowerShell)

```powershell
# one-time setup
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
copy .env.example .env      # then edit .env and paste your key
python scripts/make_cert.py # creates certs/ for HTTPS + HTTP/2
```

**Terminal 1: start the agent** (HTTPS, HTTP/2)
```powershell
python -m agents.math_helper
```

**Terminal 2: chat with it**
```powershell
python -m app.cmd
```
Options: `--verbose` (raw JSON-RPC), `--http1` (force HTTP/1.1 to compare), `--no-stream`.

---

## 🌐 HTTP/2

The server runs on **Hypercorn** with **HTTPS**. During the TLS handshake, client and
server agree on the protocol (ALPN): `h2` = HTTP/2, otherwise `http/1.1`.

| Where | What you see |
|---|---|
| CLI | `🌐 Protocol: HTTP/2 over HTTPS (TLS)` and `🌐 Stream opened over HTTP/2` |
| Server log | `🌐 POST /  HTTP/2  (HTTPS)` for every request |
| curl | `curl.exe -v --cacert certs/ca.pem https://localhost:10003/.well-known/agent.json` → `ALPN: server accepted h2` / `< HTTP/2 200` |
| Browser | DevTools → Network → **Protocol** column → `h2` |

**Browser note:** `certs/ca.pem` is a local CA that Windows does not trust, so the browser
shows a warning. Click *Advanced → Continue to localhost* to view the page. To remove the
warning, import `certs/ca.pem` into Windows *Trusted Root Certification Authorities*
(only for local learning; remove it later).

Why HTTPS? Browsers and most clients use HTTP/2 **only** over TLS. Uvicorn cannot do
HTTP/2 at all, which is why the server uses Hypercorn.

Plain HTTP/1.1 is still possible: `python -m agents.math_helper --no-tls` and
`python -m app.cmd --agent http://localhost:10003`.

Open https://localhost:10003/.well-known/agent.json in a browser to see the Agent Card.

---

## 💬 Example session

```
🤖 Connected to: MathHelperAgent v1.0.0
   Skills (2):
    • Calculator [calculator] - Adds, subtracts, multiplies, divides ...
    • Unit Converter [unit_converter] - Converts km<->miles, ...

You: What is 25 times 4?
🤖 Agent: 25 times 4 is 100.
   (task 3f2a... -> completed)

You: Convert 10 km to miles
🤖 Agent: 10 kilometers is approximately 6.21 miles.

You: :last
📋 Task 9c1d...  status=completed
   [user] Convert 10 km to miles
   [agent] 10 kilometers is approximately 6.21 miles.
```

Chat commands: `:get <task_id>`, `:last`, `:stream` (on/off), `:card`, `:q`

---

## 📡 Streaming (tasks/sendSubscribe)

The CLI streams by default (because the Agent Card says `streaming: true`).
Use `--no-stream` or type `:stream` to switch to normal `tasks/send`.

```
You: Convert 100 F to Celsius, then multiply the result by 3
   [+ 0.86s] 📡 status=submitted
   [+ 0.86s] 📡 status=working    Thinking...
   [+ 2.21s] 📡 status=working    🔧 Calling convert_units(from_unit=f, to_unit=c, value=100)
   [+ 2.21s] 📡 status=working    ✅ convert_units returned {'status': 'success', 'result': 37.7778}
   [+ 2.69s] 📡 status=working    🔧 Calling calculate(operation=multiply, b=3, a=37.7778)
   [+ 2.69s] 📡 status=working    ✅ calculate returned {'status': 'success', 'result': 113.3334}
   [+ 3.35s] 📡 answer:  100°F is approximately 37.78°C, and multiplying that by 3 gives 113.33.
   [+ 3.62s] 📡 status=completed
   ⏱️  State timeline:
      00:56:41.524  submitted  ...  working  ...  completed  (+3.365s)
```

On the wire the server keeps the HTTP response open (`Content-Type: text/event-stream`)
and writes one `data: {json-rpc response}` line per event:

| Event | Meaning |
|---|---|
| `TaskStatusUpdateEvent` | State changed, or a progress note (`🔧 Calling ...`). `final: true` = stream ends |
| `TaskArtifactUpdateEvent` | A chunk of the answer. `append: true` = add to previous chunk, `lastChunk: true` = done |

Try it raw:
```bash
curl -N --cacert certs/ca.pem -X POST https://localhost:10003/ -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":"1","method":"tasks/sendSubscribe","params":{"message":{"role":"user","parts":[{"type":"text","text":"5 to the power 3"}]}}}'
```

Note: progress notes are **not** added to `statusHistory`. The timeline records only real
state changes (submitted → working → completed).

---

## 🔁 Flow of one request

1. **Discovery:** the client calls `GET /.well-known/agent.json` and sees 2 skills.
2. The client sends `tasks/send` with your question.
3. The task becomes **submitted**, then **working**.
4. Gemini picks a tool, e.g. `convert_units(10, "km", "miles")` (shown in the server log as 🔧).
5. The task becomes **completed**, and the answer is added to its history.
6. Later, `tasks/get` can fetch that same task by its id.

## ⚠️ Errors (standard JSON-RPC codes)

| Code | When |
|---|---|
| -32600 | Invalid request (bad JSON / missing fields) |
| -32601 | Unknown method (e.g. `tasks/cancel`) |
| -32603 | Internal server error |
| -32001 | `tasks/get` with an unknown task id |
