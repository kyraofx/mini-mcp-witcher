"""Witcher Contract Board chat client.

Starts server.py over stdio, gives its tools to an OpenRouter model,
and opens a chat loop in the terminal. The model decides which tools to call.
"""

import asyncio
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).parent
MODEL = os.environ.get("OPENROUTER_MODEL", "z-ai/glm-5.3:free")  # free and supports tool calling
MAX_TOOL_ROUNDS = 5  # stop the model from calling tools forever

# How to start the server: run server.py with this same Python.
SERVER = StdioServerParameters(command=sys.executable, args=[str(HERE / "server.py")])


def to_llm_tools(mcp_tools):
    """Convert the MCP tool list into the "tools" format the LLM API expects."""
    return [
        {
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": {k: v for k, v in tool.input_schema.items() if k != "$schema"},
            },
        }
        for tool in mcp_tools
    ]


def result_text(result):
    """Join the text parts of an MCP tool result into one string for the model."""
    text = "\n".join(part.text for part in result.content if hasattr(part, "text"))
    return f"ERROR: {text}" if result.is_error else text


async def answer(session, llm, messages, llm_tools):
    """Ask the model; run any tools it asks for through MCP; repeat until it answers in words."""
    for _ in range(MAX_TOOL_ROUNDS):
        reply = llm.chat.completions.create(
            model=MODEL, messages=messages, tools=llm_tools
        ).choices[0].message

        if not reply.tool_calls:
            messages.append({"role": "assistant", "content": reply.content or ""})
            return reply.content

        messages.append(reply)
        for call in reply.tool_calls:
            args = json.loads(call.function.arguments or "{}")
            print(f"  [tool] {call.function.name}({args})")
            result = await session.call_tool(call.function.name, args)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result_text(result)})

    return "Stopped: too many tool calls in a row."


async def main():
    load_dotenv(HERE / ".env")         # a key next to this project, if there is one
    load_dotenv(HERE.parent / ".env")  # otherwise workshop/.env
    llm = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=os.environ["OPENROUTER_API_KEY"])

    async with stdio_client(SERVER) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            llm_tools = to_llm_tools(tools)

            print(f"Witcher Contract Board ({MODEL})")
            print("Tools:", ", ".join(t.name for t in tools))
            print("Type a message, or 'quit' to exit.\n")

            messages = [{
                "role": "system",
                "content": "You help a witcher with monsters and contracts. "
                           "Use the tools for facts; don't invent monsters or contracts.",
            }]
            while True:
                user = input("you> ").strip()
                if user.lower() in ("quit", "exit"):
                    break
                if not user:
                    continue
                messages.append({"role": "user", "content": user})
                try:
                    print("bot>", await answer(session, llm, messages, llm_tools), "\n")
                except Exception as error:  # network or model errors: report and keep chatting
                    print(f"error> {error}\n")


if __name__ == "__main__":
    asyncio.run(main())
