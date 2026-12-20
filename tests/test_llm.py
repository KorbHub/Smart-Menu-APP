"""The model gateway, against a stand-in client. No live model has been scored yet."""

import io
import json
from types import SimpleNamespace as NS

import pytest
from PIL import Image

from smartmenu import pipeline
from smartmenu.llm import ClaudeMenuModel, ModelUnavailable, _Line, _Menu
from smartmenu.reader import Page


@pytest.fixture
def photo():
    buffer = io.BytesIO()
    Image.new("RGB", (800, 600), "white").save(buffer, format="PNG")
    return buffer.getvalue()


class FakeClient:
    def __init__(self, reply=None, error=None):
        self.reply, self.error, self.calls = reply, error, []
        self.messages = self

    def parse(self, **request):
        self.calls.append(request)
        if self.error:
            raise self.error
        return self.reply


def reply(*names, stop="end_turn"):
    menu = _Menu(items=[_Line(name=n, price_yen=500) for n in names])
    return NS(stop_reason=stop, parsed_output=menu, usage=NS(input_tokens=1200, output_tokens=80))


def test_the_model_is_never_told_what_the_person_avoids(k, photo, monkeypatch):
    monkeypatch.setattr(pipeline, "read_page", lambda p: Page(lines=["枝豆 500円"]))
    client = FakeClient(reply("枝豆"))
    needs = k.needs(diets=["halal"], allergens=["peanut"])
    report = pipeline.run(needs, photo=photo, model=ClaudeMenuModel("m", client))
    sent = json.dumps(client.calls[0], default=str, ensure_ascii=False).lower()
    assert not any(word in sent for word in ("halal", "ハラール", "peanut", "落花生"))
    trace = report.trace.model_dump_json().lower()
    assert not any(word in trace for word in ("halal", "peanut", "枝豆"))
    assert report.trace.input_tokens == 1200


@pytest.mark.parametrize(
    "client",
    [
        FakeClient(error=TimeoutError()),
        FakeClient(error=RuntimeError("500")),
        FakeClient(reply("枝豆", stop="max_tokens")),
        FakeClient(reply("枝豆", stop="refusal")),
    ],
)
def test_any_model_failure_falls_back_to_the_offline_reader(k, photo, monkeypatch, client):
    monkeypatch.setattr(pipeline, "read_page", lambda p: Page(lines=["味噌汁 150円"]))
    report = pipeline.run(
        k.needs(diets=["no_fish"]), photo=photo, model=ClaudeMenuModel("m", client)
    )
    assert report.trace.fallback
    assert [(r.item.name, r.verdict.value) for r in report.results] == [("味噌汁", "avoid")]


def test_the_call_budget_is_a_hard_stop(photo):
    client = FakeClient(reply("枝豆"))
    model = ClaudeMenuModel("m", client, max_calls=1)
    model.read_menu(photo)
    with pytest.raises(ModelUnavailable, match="budget"):
        model.read_menu(photo)
    assert len(client.calls) == 1
