"""The same check as a tool for an assistant, over MCP (stdio)."""

from __future__ import annotations

from .knowledge import default_knowledge
from .pipeline import run
from .staff_card import staff_card


def check_menu_text(menu_text: str, diets: list[str], allergens: list[str]) -> dict:
    """Check typed Japanese menu lines against diets and allergens.

    Returns a verdict per dish: avoid, ask, or no_known_conflict. None of them means safe.
    Always pass on the reasons and the staff card, and tell the person to confirm with staff.
    """
    k = default_knowledge()
    unknown = [d for d in diets if d not in k.diets] + [a for a in allergens if a not in k.tags]
    if unknown or not (diets or allergens):
        return {
            "error": "unknown or missing needs",
            "unknown": unknown,
            "diets": sorted(k.diets),
            "allergens": sorted(k.tags),
        }
    needs = k.needs(diets, allergens)
    report = run(needs, text=menu_text)
    return {
        "dishes": [
            {"name": r.item.name, "verdict": r.verdict.value, "reasons": r.reasons}
            for r in report.results
        ],
        "lines_not_understood": report.unplaced_lines,
        "staff_card_japanese": staff_card(report.results, needs).japanese,
        "note": "Nothing here means a dish is safe. Confirm with the staff.",
    }


def build_server():
    from mcp.server.mcpserver import MCPServer

    server = MCPServer("smart-menu")
    server.tool()(check_menu_text)
    return server


def main() -> None:
    build_server().run()


if __name__ == "__main__":
    main()
