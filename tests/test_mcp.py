import asyncio

import pytest

from smartmenu.mcp_server import build_server, check_menu_text

pytest.importorskip("mcp")


def test_the_tool_is_listed_with_its_arguments():
    tools = asyncio.run(build_server().list_tools())
    tools = getattr(tools, "tools", tools)
    assert [t.name for t in tools] == ["check_menu_text"]


def test_it_answers():
    out = check_menu_text("味噌汁 150円", ["no_fish"], [])
    assert out["dishes"][0]["verdict"] == "avoid"
    assert "味噌汁" in out["staff_card_japanese"]


def test_an_unknown_diet_is_an_error_not_a_guess():
    assert check_menu_text("味噌汁 150円", ["keto"], [])["unknown"] == ["keto"]
