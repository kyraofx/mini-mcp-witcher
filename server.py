"""Witcher Contract Board: an MCP server with a monster bestiary and a contract board.

Unofficial fan learning project. All lore text is short and written in our own words.
Data lives in memory, so every restart resets the board.
"""

from typing import Annotated

from pydantic import Field
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ResourceNotFoundError, ToolError

mcp = MCPServer("WitcherContractBoard", log_level="ERROR")


# ---------- Data ----------
# Errors: ToolError / ResourceNotFoundError send our message to Claude.
# A plain ValueError would reach Claude only as "Error executing tool", with the reason hidden.

BESTIARY = {
    "drowner": {
        "type": "necrophage",
        "weaknesses": ["igni", "necrophage oil", "dancing star"],
        "notes": "Lurks near water and attacks in groups. Fire breaks them up.",
    },
    "griffin": {
        "type": "hybrid",
        "weaknesses": ["aard", "hybrid oil", "grapeshot", "crossbow"],
        "notes": "Fights from the air. Ground it with a crossbow bolt or Aard.",
    },
    "werewolf": {
        "type": "cursed one",
        "weaknesses": ["igni", "cursed oil", "moon dust"],
        "notes": "Regenerates quickly. Moon dust stops the healing.",
    },
    "noonwraith": {
        "type": "specter",
        "weaknesses": ["yrden", "specter oil", "moon dust"],
        "notes": "Appears at midday and turns incorporeal. Yrden forces it into physical form.",
    },
    "leshen": {
        "type": "relict",
        "weaknesses": ["igni", "relict oil", "dragon's dream"],
        "notes": "Guards a forest and marks a villager to return through. Find the mark first.",
    },
    "wyvern": {
        "type": "draconid",
        "weaknesses": ["aard", "draconid oil", "grapeshot", "crossbow"],
        "notes": "Smaller than a dragon but just as fast. Bring it down before closing in.",
    },
}

# Contracts are invented for this project.
CONTRACTS = {
    "C1": {"monster": "drowner", "client": "a ferryman by the river", "reward": 60, "status": "open", "outcome": None},
    "C2": {"monster": "griffin", "client": "a village elder", "reward": 250, "status": "open", "outcome": None},
    "C3": {"monster": "noonwraith", "client": "farmers near a burned field", "reward": 180, "status": "open", "outcome": None},
    "C4": {"monster": "werewolf", "client": "a worried innkeeper", "reward": 300, "status": "open", "outcome": None},
}


def _monster_or_error(name: str, error=ToolError) -> dict:
    key = name.strip().lower()
    if key not in BESTIARY:
        raise error(f"No monster named '{name}' in the bestiary. Known: {', '.join(BESTIARY)}")
    return BESTIARY[key]


def _contract_or_error(contract_id: str) -> dict:
    key = contract_id.strip().upper()
    if key not in CONTRACTS:
        raise ToolError(f"No contract '{contract_id}'. Known: {', '.join(CONTRACTS)}")
    return CONTRACTS[key]


# ---------- Tools (the model decides when to call these) ----------

@mcp.tool(
    name="list_monsters",
    description="List the names of every monster in the bestiary. Use this to find valid names for get_monster.",
)
def list_monsters_tool() -> list[str]:
    return list(BESTIARY)


@mcp.tool(
    name="list_contracts",
    description=(
        "List every contract on the board with its id, monster, client, reward and status "
        "(open, accepted or completed). Use this to find a contract id before accepting or completing one."
    ),
)
def list_contracts_tool() -> dict:
    return CONTRACTS


@mcp.tool(
    name="get_monster",
    description="Look up one monster in the bestiary and return its type, weaknesses and field notes.",
)
def get_monster(
    name: Annotated[str, Field(description="Monster name, e.g. 'griffin'. Not case-sensitive.")],
) -> dict:
    return {"name": name.strip().lower(), **_monster_or_error(name)}


@mcp.tool(
    name="find_by_weakness",
    description=(
        "Find every monster weak to a sign, oil, bomb or weapon, e.g. 'igni' or 'moon dust'. "
        "Returns an empty list if none match."
    ),
)
def find_by_weakness(
    weakness: Annotated[str, Field(description="A sign, oil, bomb or weapon, e.g. 'igni'. Not case-sensitive.")],
) -> list[str]:
    target = weakness.strip().lower()
    return [name for name, m in BESTIARY.items() if target in m["weaknesses"]]


@mcp.tool(
    name="accept_contract",
    description="Accept an open contract from the board. Fails if the contract is already accepted or completed.",
)
def accept_contract(
    contract_id: Annotated[str, Field(description="Contract id from the board, e.g. 'C2'.")],
) -> str:
    contract = _contract_or_error(contract_id)
    if contract["status"] != "open":
        raise ToolError(f"Contract {contract_id.upper()} is already {contract['status']}.")
    contract["status"] = "accepted"
    return f"Accepted {contract_id.upper()}: {contract['monster']} for {contract['client']}, {contract['reward']} crowns."


@mcp.tool(
    name="complete_contract",
    description="Mark an accepted contract as completed and record how the hunt went. The contract must be accepted first.",
)
def complete_contract(
    contract_id: Annotated[str, Field(description="Contract id from the board, e.g. 'C2'.")],
    outcome: Annotated[str, Field(description="One or two sentences on how the hunt went.")],
) -> str:
    contract = _contract_or_error(contract_id)
    if contract["status"] != "accepted":
        raise ToolError(
            f"Contract {contract_id.upper()} is {contract['status']}; only accepted contracts can be completed."
        )
    if not outcome.strip():
        raise ToolError("Outcome can't be empty.")
    contract["status"] = "completed"
    contract["outcome"] = outcome.strip()
    return f"Completed {contract_id.upper()}. {contract['reward']} crowns earned."


# ---------- Resources (the app decides when to read these) ----------

@mcp.resource("bestiary://monsters", mime_type="application/json")
def list_monsters() -> list[str]:
    return list(BESTIARY)


@mcp.resource("bestiary://monsters/{name}", mime_type="application/json")
def monster_entry(name: str) -> dict:
    return {"name": name.lower(), **_monster_or_error(name, ResourceNotFoundError)}


@mcp.resource("contracts://board", mime_type="application/json")
def contract_board() -> dict:
    return CONTRACTS


# ---------- Prompts (the user decides when to use these) ----------

@mcp.prompt(
    name="prepare_hunt",
    description="Plan a hunt for one monster: signs, oils, bombs and tactics.",
)
def prepare_hunt(
    monster: Annotated[str, Field(description="Monster to hunt, e.g. 'griffin'.")],
) -> str:
    return f"""You are a witcher preparing for a hunt.

The target is:
<monster>
{monster}
</monster>

First use the 'get_monster' tool to look it up. Then write a short hunt plan with:
1. Which sign to use and why
2. Which oil to apply
3. Which bomb or weapon to bring
4. One tactic, based on the field notes

Only recommend things listed in its weaknesses. If the monster isn't in the bestiary, say so and stop."""


if __name__ == "__main__":
    mcp.run(transport="stdio")
