import asyncio
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# How to start the server: the same command you gave Claude Code.
server = StdioServerParameters(
    command="npx",
    args=["-y", "@modelcontextprotocol/server-everything"],
)


async def main():
    # 1. Start the server as a local process and open the STDIO pipe to it.
    async with stdio_client(server) as (read, write):
        # 2. Wrap the pipe in an MCP session (it speaks JSON-RPC for us).
        async with ClientSession(read, write) as session:
            # 3. Handshake: initialize -> capabilities -> initialized.
            await session.initialize()

            # 4. Discover: ask the server which tools it offers.
            result = await session.list_tools()
            print(f"Server offers {len(result.tools)} tools:")
            for tool in result.tools:
                print(f"- {tool.name}")

            # 5. Use: call one tool with arguments that match its input schema.
            weather = await session.call_tool(
                "get-structured-content",
                {"location": "Chicago"},
            )
            print("\nWeather tool replied:")
            print("text:      ", weather.content[0].text)
            print("structured:", weather.structured_content)
            print("error?     ", weather.is_error)

            # 6. call the echo tool
            echo = await session.call_tool(
                "echo",
                {"message":"hello"},
            )
            print("Echo tool replied")
            print(echo)

            # 7. Let an LLM pick the tool: list tools, ask "What is 5 plus 4?"
            load_dotenv(Path(__file__).parent.parent / ".env")  # workshop/.env
            llm = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=os.environ["OPENROUTER_API_KEY"],
            )
            model = "openai/gpt-4o-mini"

            # MCP tool list -> the "tools" format the LLM API expects.
            tools = await session.list_tools()
            llm_tools = [
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description or "",
                        "parameters": {
                            k: v for k, v in tool.input_schema.items() if k != "$schema"
                        },
                    },
                }
                for tool in tools.tools
            ]

            messages = [{"role": "user", "content": "What is 5 plus 4?"}]
            reply = llm.chat.completions.create(
                model=model, messages=messages, tools=llm_tools
            ).choices[0].message

            # If the LLM asked for tools, run them through MCP and send results back.
            if reply.tool_calls:
                messages.append(reply)
                for call in reply.tool_calls:
                    args = json.loads(call.function.arguments)
                    result = await session.call_tool(call.function.name, args)
                    messages.append({
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": result.content[0].text,
                    })
                reply = llm.chat.completions.create(
                    model=model, messages=messages, tools=llm_tools
                ).choices[0].message

            print("\nLLM answer:", reply.content)


asyncio.run(main())
