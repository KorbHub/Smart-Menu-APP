"""The demo page. Run: streamlit run app.py"""

from __future__ import annotations

from html import escape
from pathlib import Path

import streamlit as st

from smartmenu.knowledge import default_knowledge
from smartmenu.llm import ModelUnavailable, model_from_env
from smartmenu.models import ItemResult, Verdict
from smartmenu.pipeline import run
from smartmenu.reader import ReaderUnavailable
from smartmenu.staff_card import staff_card

SAMPLES = {
    "Izakaya": "dev-04-izakaya",
    "Set-meal diner": "dev-02-teishoku",
    "Noodle shop": "dev-01-udon-soba",
    "Coffee shop (mostly unknown dishes)": "holdout-02-coffee-shop",
}
PICTURES = Path(__file__).parent / "evals" / "menus" / "img"

# No green anywhere: green would read as "safe", and the app never says that.
GROUPS = [
    (Verdict.AVOID, "Avoid", "avoid"),
    (Verdict.ASK, "Ask the staff", "ask"),
    (Verdict.NO_KNOWN_CONFLICT, "No known conflict, still confirm", "known"),
]

CSS = """
<style>
.block-container {max-width: 1080px; padding-top: 2.5rem}
h1 {font-size: 2.6rem !important; letter-spacing: -.02em; color: #27408B !important}
.group {margin: 1.6rem 0 .2rem; font-weight: 700; font-size: 1.05rem; padding-left: .7rem;
        border-left: 6px solid}
.group.avoid {border-color: #B3261E; color: #B3261E}
.group.ask {border-color: #9A6200; color: #7A4E00}
.group.known {border-color: #5B6B82; color: #43516A}
.dish {display: grid; grid-template-columns: 1fr auto; gap: 0 1rem; padding: .65rem 0 .7rem;
       border-bottom: 1px solid #C9D5E8}
.dish b {font-size: 1.2rem; font-weight: 700}
.dish .en {color: #52607A; font-size: .92rem; margin-left: .5rem}
.dish .price {font-variant-numeric: tabular-nums; color: #43516A}
.dish ul {grid-column: 1 / -1; margin: .25rem 0 0; padding-left: 1.1rem; font-size: .94rem;
          color: #2C374D}
[data-testid=stMarkdownContainer] .slip {margin-bottom: .8rem}
.slip {border: 2px solid #27408B; padding: 0 1.2rem 1rem; background: #fff; font-size: 1.25rem;
       line-height: 2.2rem;
       background-image: repeating-linear-gradient(#fff 0 2.15rem, #C9D5E8 2.15rem 2.2rem)}
.rest {margin-top: .7rem; color: #52607A; font-size: .9rem}
.slip.en {font-size: 1rem}
</style>
"""


def main() -> None:
    st.set_page_config(page_title="Smart Menu", page_icon="🍥", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)
    st.title("Smart Menu")
    st.write("Show it a Japanese menu. It tells you what to avoid and what to ask the staff.")
    k = default_knowledge()
    left, right = st.columns([2, 3], gap="large")

    with left:
        submitted = _ask_for_input(k)
    if submitted or "report" not in st.session_state:
        _check(k)
    with right:
        _show_result()


def _ask_for_input(k) -> bool:
    with st.form("menu", border=False):
        st.multiselect(
            "My diet",
            list(k.diets),
            default=["no_fish"],
            key="diets",
            format_func=lambda d: k.diets[d]["en"],
        )
        st.multiselect(
            "My allergies",
            list(k.tags),
            key="allergens",
            format_func=lambda t: k.tags[t]["en"].capitalize(),
        )
        st.selectbox("Menu", list(SAMPLES), key="sample")
        st.file_uploader("Or your own photo", type=["png", "jpg", "jpeg"], key="photo")
        st.text_area("Or type it, one dish per line", key="typed", placeholder="きつねうどん 620円")
        submitted = st.form_submit_button("Check this menu", type="primary")
    if not st.session_state.typed and not st.session_state.photo:
        st.image(str(_sample_picture()), caption="Generated sample, not a real restaurant")
    where = "sent to Anthropic's API to be read, and" if _model() else "read on this server and"
    st.caption(f"Your photo is {where} not saved here. Your diet is never sent to a model.")
    return submitted


def _check(k) -> None:
    s = st.session_state
    if not s.diets and not s.allergens:
        s.problem, s.report = "Choose a diet or an allergy first.", None
        return
    typed = s.typed.strip()
    photo = None if typed else (s.photo.getvalue() if s.photo else _sample_picture().read_bytes())
    needs = k.needs(s.diets, s.allergens)
    try:
        model = _model() if photo and s.photo else None
        s.report = run(needs, text=typed or None, photo=photo, model=model)
        s.needs, s.problem = needs, None
    except ReaderUnavailable as e:
        s.problem, s.report = str(e), None


def _show_result() -> None:
    s = st.session_state
    if s.problem:
        st.warning(s.problem)
        return
    report = s.report
    if report.unread_rows:
        st.warning(
            f"{report.unread_rows} printed row(s) could not be read. "
            "A dish may be missing below. Try a closer photo."
        )
    for verdict, title, css in GROUPS:
        group = [r for r in report.results if r.verdict is verdict]
        if group:
            rows = "".join(dish_html(r) for r in group)
            st.markdown(f'<div class="group {css}">{title}</div>{rows}', unsafe_allow_html=True)
    if report.unplaced_lines:
        lines = escape(" / ".join(report.unplaced_lines))
        st.markdown(
            f'<div class="rest">Not recognised as dishes: {lines}</div>', unsafe_allow_html=True
        )

    st.subheader("Show this to the staff")
    names = [r.item.name for r in report.results]
    ask = [r.item.name for r in report.results if r.verdict is Verdict.ASK]
    chosen = st.multiselect("Dishes to ask about", names, default=ask[:5], key="chosen")
    card = staff_card([r for r in report.results if r.item.name in chosen], s.needs)
    st.markdown(slip_html(card.japanese, "ja"), unsafe_allow_html=True)
    with st.expander("What the card says, in English"):
        st.markdown(slip_html(card.english, "en"), unsafe_allow_html=True)
    with st.expander("How this run went"):
        st.json(report.trace.model_dump())


def dish_html(r: ItemResult) -> str:
    """Menu text comes from a photo, so it is escaped like any other untrusted input."""
    dishes = default_knowledge().dishes
    exact = r.match.method == "exact" and len(r.match.dishes) == 1
    english = escape(dishes[r.match.dishes[0]]["en"]) if exact else ""
    price = f"{r.item.price_yen:,}円" if r.item.price_yen else ""
    reasons = "".join(f"<li>{escape(reason)}</li>" for reason in r.reasons[:3])
    return (
        f'<div class="dish"><div><b lang="ja">{escape(r.item.name)}</b>'
        f'<span class="en">{english}</span></div><div class="price">{price}</div>'
        + (f"<ul>{reasons}</ul>" if reasons else "")
        + "</div>"
    )


def slip_html(text: str, lang: str) -> str:
    lines = "<br>".join(escape(line) for line in text.split("\n"))
    return f'<div class="slip {lang}" lang="{lang}">{lines}</div>'


def _sample_picture() -> Path:
    return PICTURES / f"{SAMPLES[st.session_state.sample]}-phone.jpg"


@st.cache_resource
def _model():
    """One gateway per server, so its call budget covers every visitor."""
    try:
        return model_from_env()
    except ModelUnavailable:
        return None


main()
