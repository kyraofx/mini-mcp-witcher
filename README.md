# Witcher Contract Board

An MCP server that gives an AI assistant a monster bestiary and a board of hunting contracts, plus a terminal chat client that connects any OpenRouter model to it, built to learn the Model Context Protocol by hand.

*Part of [Workshop](https://github.com/kyraofx/workshop) — a collection of hands-on technical learning projects.*

**Category:** AI Integrations  
**Learning Focus:** Model Context Protocol (MCP): tools, resources and prompts  
**Created:** December 2026  
**Status:** Completed  
**Availability:** Local Only

## Overview

Witcher Contract Board is a small MCP server themed on the world of *The Witcher 3*. Any MCP client (MCP Inspector, Claude Code, or this project's own `client.py`) can look up monsters, find which ones share a weakness, accept and complete contracts, and plan a hunt.

The project was built in three parts:

- **Part 1, the client side:** inspected a reference MCP server in MCP Inspector and Claude Code, then wrote a small Python client that lists and calls tools over stdio.
- **Part 2, the server side:** built this server with all three MCP features, each controlled by a different party: tools by the model, resources by the app, prompts by the user.
- **Part 3, a client for this server:** `client.py` starts `server.py`, hands its tools to an OpenRouter model, and runs a chat loop where the model picks and calls the tools.

Concepts learned from Anthropic Academy's [Introduction to Model Context Protocol](https://academy.claude.com/courses/introduction-to-model-context-protocol). The code, data and theme are original to this project.

> Unofficial fan learning project. Not affiliated with or endorsed by CD PROJEKT RED. All monster notes and contracts are short, original text written for this project.

## Features

- **6 tools:** `list_monsters`, `list_contracts`, `get_monster`, `find_by_weakness`, `accept_contract`, `complete_contract`
- **3 resources:** `bestiary://monsters` (direct), `bestiary://monsters/{name}` (templated), `contracts://board` (changes as contracts are accepted and completed)
- **1 prompt:** `prepare_hunt` plans a hunt with signs, oils and bombs, using the `get_monster` tool
- Guards on every state change: a contract can't be accepted twice or completed before it's accepted
- Errors that reach the model: failures raise `ToolError` / `ResourceNotFoundError`, so the AI sees the reason and can recover instead of failing silently

## Technologies

- Python
- MCP Python SDK 2.x (`MCPServer`)
- Pydantic
- MCP Inspector
- Claude Code
- OpenRouter (free model `z-ai/glm-5.3:free`, via the OpenAI Python SDK)
- python-dotenv

## How It Works

1. An MCP client (MCP Inspector, Claude Code or `client.py`) starts `server.py` as a local process and talks to it over stdio with JSON-RPC. The server has no network port: only the client that started it holds its input and output, so you run the client, not the server.
2. On connect, the client discovers the server's tools, resources and prompts.
3. **Tools:** the model decides when to call them, e.g. `accept_contract("C2")` changes the contract's status in memory.
4. **Resources:** the app reads them directly, e.g. `contracts://board` returns the current board without a tool call.
5. **Prompts:** the user picks one, e.g. `prepare_hunt("griffin")` returns instructions that tell the model to look the monster up and write a plan.
6. Data lives in Python dictionaries in memory, so restarting the server resets the board.

## Project Structure

- `server.py` — The MCP server: data, tools, resources and prompt
- `client.py` — Terminal chat client: starts the server, gives its tools to an OpenRouter model, runs the model's tool calls
- `requirements.txt` — Project dependencies
- `.gitignore` — Excluded local and sensitive files
- `README.md` — Project documentation

## How to Run

Create and activate a virtual environment, then install dependencies.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Test in MCP Inspector:**

```bash
npx @modelcontextprotocol/inspector python server.py
```

**Connect to Claude Code:**

```bash
claude mcp add witcher -- "$(pwd)/.venv/bin/python" "$(pwd)/server.py"
```

Then ask Claude Code things like *"Which monsters are weak to Igni?"* or *"Accept contract C2"*.

**Chat through your own client (OpenRouter):**

Put your key in a `.env` file in this folder (or in the parent folder):

```bash
OPENROUTER_API_KEY=your-key-here
```

Then run the client. It starts `server.py` by itself; don't start the server separately.

```bash
python client.py
```

Each tool the model calls is printed as `[tool] name(args)`. Type `quit` to exit. To try another model that supports tool calling, set `OPENROUTER_MODEL`, e.g. `OPENROUTER_MODEL=google/gemma-4-31b-it:free python client.py`.

> Tip: if the project lives in an iCloud-synced folder (like Desktop on macOS), name the virtual environment `.venv.nosync` so iCloud doesn't sync or evict its files.

## Testing & Results

Every tool, resource and prompt was exercised through a Python MCP client over stdio:

| Test | Expected | Result |
|---|---|---|
| `list_monsters` / `list_contracts` | All 6 monsters / all 4 contracts with status | ✅ |
| `get_monster("Griffin")` | Entry returned, case-insensitive | ✅ |
| `get_monster("dragon")` | Error naming the known monsters | ✅ |
| `find_by_weakness("igni")` | drowner, werewolf, leshen | ✅ |
| `find_by_weakness("garlic")` | Empty list, not an error | ✅ |
| `complete_contract("C2")` before accepting | Error: only accepted contracts can be completed | ✅ |
| `accept_contract("C2")` twice | Second call errors: already accepted | ✅ |
| `contracts://board` after completing C2 | C2 shows `completed` | ✅ |
| `prepare_hunt("griffin")` | Prompt message naming the monster | ✅ |
| `client.py`: "list the monsters" | Model calls `list_monsters`; answer names all 6 monsters | ✅ |

**Design note:** the list tools duplicate the `bestiary://monsters` and `contracts://board` resources on purpose. The model can only call tools, and many hosts only pass resources to the model when the user attaches them, so without list tools the model couldn't discover valid names or contract ids on its own.

**Lesson learned:** in MCP SDK 2.x, a plain `ValueError` reaches the model only as "Error executing tool", with the reason hidden. Switching to `ToolError` made the real message visible, so the model can correct itself.

---

### About Workshop

Workshop is my personal collection of small technical projects created to explore technologies through hands-on learning and experimentation.

Projects are intentionally limited in scope. They may be deployed, run locally, remain experimental, or be unfinished. They are not intended for production use or active maintenance.
