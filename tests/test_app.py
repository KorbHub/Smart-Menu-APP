import shutil

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from tests.conftest import ROOT  # noqa: E402

pytestmark = pytest.mark.skipif(not shutil.which("tesseract"), reason="no Tesseract")


@pytest.fixture
def app():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    assert not at.exception
    return at


def _page(at) -> str:
    return "\n".join(m.value for m in at.markdown)


def test_the_first_screen_already_shows_a_result(app):
    assert "だし巻き卵" in _page(app)
    assert "Show this to the staff" in [h.value for h in app.subheader]


def test_typed_menu_text_is_escaped(app):
    app.text_area(key="typed").set_value(
        "味噌汁<img src=x onerror=alert(1)> 150円\n[click](http://evil.example)"
    )
    app.button[0].click().run()
    assert not app.exception
    assert "<img src=x" not in _page(app)
    assert "&lt;img" in _page(app)
    assert not any("evil.example" in c.value for c in app.caption)  # captions render links


def test_no_needs_is_an_instruction_not_an_error(app):
    app.multiselect(key="diets").set_value([])
    app.button[0].click().run()
    assert [w.value for w in app.warning] == ["Choose a diet or an allergy first."]
