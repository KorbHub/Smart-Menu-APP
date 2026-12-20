"""One run: read -> extract -> match -> check, with a trace of what happened."""

from __future__ import annotations

import time
from contextlib import contextmanager

from .check import check
from .extract import cross_check, extract
from .knowledge import Knowledge, default_knowledge
from .llm import MenuModel, ModelUnavailable
from .models import Needs, Report, Trace, Verdict
from .reader import Page, read_page

ORDER = {Verdict.NO_KNOWN_CONFLICT: 0, Verdict.ASK: 1, Verdict.AVOID: 2}


def run(
    needs: Needs,
    *,
    text: str | None = None,
    photo: bytes | None = None,
    model: MenuModel | None = None,
    knowledge: Knowledge | None = None,
) -> Report:
    if (text is None) == (photo is None):
        raise ValueError("Give either text or a photo.")
    knowledge = knowledge or default_knowledge()
    trace = Trace(reader="typed text" if photo is None else "tesseract")

    with _timed(trace, "read"):
        page = Page(lines=text.splitlines()) if photo is None else read_page(photo)
    with _timed(trace, "extract"):
        found = extract(page.lines, knowledge)

    if photo is not None and model is not None:
        trace.model = model.name
        with _timed(trace, "model"):
            try:
                reading = model.read_menu(photo)
                found = cross_check(reading.items, found)
                trace.input_tokens = reading.input_tokens
                trace.output_tokens = reading.output_tokens
            except ModelUnavailable as e:
                trace.fallback = str(e)

    with _timed(trace, "check"):
        results = [check(item, needs, knowledge) for item in found.items]

    trace.items = len(results)
    trace.one_reader_items = sum(not i.seen_by_both for i in found.items)
    trace.disputed_items = sum(i.other_reading is not None for i in found.items)
    results.sort(key=lambda r: ORDER[r.verdict])
    return Report(
        results=results,
        unplaced_lines=found.unplaced_lines,
        unread_rows=page.unread_rows,
        trace=trace,
    )


@contextmanager
def _timed(trace: Trace, step: str):
    start = time.perf_counter()
    try:
        yield
    finally:
        trace.ms[step] = round((time.perf_counter() - start) * 1000, 1)
