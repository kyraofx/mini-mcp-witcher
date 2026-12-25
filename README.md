# Witcher Contract Board

An MCP server that gives an AI assistant a monster bestiary and a board of hunting contracts, with a terminal chat client that connects an AI model to it.

*Part of [Workshop](https://github.com/kyraofx/workshop) — a collection of hands-on technical learning projects.*

**Category:** AI Integrations  
**Learning Focus:** Model Context Protocol (MCP): tools, resources, and prompts  
**Created:** December 2026  
**Status:** Completed  
**Availability:** Local Only

## Overview

Witcher Contract Board was created to explore the Model Context Protocol by building both sides of an MCP connection: a server and a client.

AI assistants can look up monsters, find monsters by weakness, accept and complete contracts, and plan a hunt through MCP Inspector, Claude Code, or the project's own chat client.

## Features

- Monster bestiary and contract board
- 6 MCP tools
- 3 MCP resources, including a resource template
- 1 MCP prompt
- Contract status validation
- Error messages returned to the AI model
- Terminal chat client with AI tool calling
- OpenRouter model integration

## Technologies

- Python
- MCP Python SDK
- Pydantic
- OpenAI Python SDK
- OpenRouter
- python-dotenv
- MCP Inspector
- Claude Code

## How It Works

1. An MCP client starts the server and communicates with it over stdio.
2. The client discovers the server's tools, resources, and prompts.
3. The AI model decides when to call tools.
4. The application reads resources directly.
5. The user selects prompts.
6. Monster and contract data is stored in memory and resets when the server restarts.

## MCP Features

| Type | Name | Description |
|---|---|---|
| Tool | `list_monsters` | List all monsters |
| Tool | `list_contracts` | List all contracts and their status |
| Tool | `get_monster` | Retrieve a monster's type, weaknesses, and notes |
| Tool | `find_by_weakness` | Find monsters with a given weakness |
| Tool | `accept_contract` | Accept an open contract |
| Tool | `complete_contract` | Complete an accepted contract |
| Resource | `bestiary://monsters` | All monster names |
| Resource | `bestiary://monsters/{name}` | A single monster entry |
| Resource | `contracts://board` | The current contract board |
| Prompt | `prepare_hunt` | Plan a hunt for a monster |

## Project Structure

- `server.py` — MCP server with data, tools, resources, and prompt
- `client.py` — Terminal chat client using an OpenRouter model
- `requirements.txt` — Project dependencies
- `.env.example` — Environment configuration template
- `.gitignore` — Excluded local and sensitive files
- `README.md` — Project documentation

## How to Run

Clone the repository:

```bash
git clone https://github.com/kyraofx/mini-mcp-witcher.git
cd mini-mcp-witcher
```

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### MCP Inspector

```bash
npx @modelcontextprotocol/inspector python server.py
```

### Claude Code

```bash
claude mcp add witcher -- "$(pwd)/.venv/bin/python" "$(pwd)/server.py"
```

Open a new Claude Code session and ask, for example, "Which monsters are weak to Igni?"

### Chat Client

Copy `.env.example` to `.env` and add your OpenRouter API key:

```bash
cp .env.example .env
```

```env
OPENROUTER_API_KEY=your_api_key
```

The app reads `.env` in this folder first, then a shared `.env` one folder up (`workshop/.env`). Never commit `.env`; `.gitignore` keeps it out of Git.

Run the client. It starts the server automatically.

```bash
python client.py
```

Type `quit` to exit.

## Testing & Results

| Test Scenario | Result |
|---|---|
| List monsters and contracts | All 6 monsters and 4 contracts returned |
| Get a known monster | Entry returned |
| Get an unknown monster | Error listing known monsters |
| Find monsters by weakness | Matching monsters returned |
| Complete a contract before accepting it | Rejected |
| Accept the same contract twice | Rejected |
| Read the contract board after completing a contract | Updated status shown |
| `prepare_hunt` prompt | Prompt returned with the monster name |
| Chat client: "list the monsters" | Model called `list_monsters` and listed all 6 |

All scenarios were tested with a Python MCP client over stdio.

This is an unofficial fan project and is not affiliated with CD PROJEKT RED.

---

### About Workshop

Workshop is my personal collection of small technical projects created to explore technologies through hands-on learning and experimentation.

Projects are intentionally limited in scope. They may be deployed, run locally, remain experimental, or be unfinished. They are not intended for production use or active maintenance.
