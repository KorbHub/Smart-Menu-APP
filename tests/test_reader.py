import io
import shutil

import pytest
from PIL import Image, ImageDraw

from smartmenu.reader import ReaderUnavailable, flatten_light, ink_rows, prepare, read_page

needs_tesseract = pytest.mark.skipif(not shutil.which("tesseract"), reason="no Tesseract")


def test_every_printed_row_is_counted(menus):
    """Counting rows does not use OCR, so it can catch what OCR skips."""
    from smartmenu.reader import straighten
    from tests.conftest import ROOT

    for menu, path in zip(menus, sorted((ROOT / "evals/menus").glob("*.yaml")), strict=True):
        for picture in ("clean.png", "phone.jpg"):
            photo = (ROOT / "evals/menus/img" / f"{path.stem}-{picture}").read_bytes()
            rows = ink_rows(straighten(flatten_light(prepare(photo))))
            assert len(rows) == len(menu["lines"]) + 1, (path.stem, picture)  # + the title


@needs_tesseract
def test_a_row_that_cannot_be_read_is_reported():
    image = Image.new("L", (900, 700), 255)
    pen = ImageDraw.Draw(image)
    for x in range(100, 600, 12):  # scribble, the height of a line of text
        pen.line((x, 300, x + 9, 340), fill=0, width=4)
        pen.line((x + 9, 300, x, 340), fill=0, width=4)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    assert read_page(buffer.getvalue()).unread_rows == 1


def test_a_file_that_is_not_a_picture():
    with pytest.raises(ReaderUnavailable, match="picture"):
        prepare(b"%PDF-1.4 not a picture")
