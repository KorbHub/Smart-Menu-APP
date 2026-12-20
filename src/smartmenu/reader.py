"""Photo to lines of text, on this machine, with Tesseract.

Tesseract can skip a whole printed row and say nothing. For this app that is the worst kind of
mistake, because the person never learns that a dish was left out. So the page is also measured
without OCR: every row that has ink on it must end up as text or be counted as unread.
"""

from __future__ import annotations

import csv
import io
import re
import shutil
import subprocess
from dataclasses import dataclass, field

from PIL import Image, ImageChops, ImageFilter, ImageOps, ImageStat

from .text import clean

LONG_SIDE = 1600  # larger pictures read worse on the dev menus
_TWO_JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff].*[\u3040-\u30ff\u3400-\u9fff]")


class ReaderUnavailable(RuntimeError):
    pass


@dataclass
class Page:
    lines: list[str] = field(default_factory=list)
    unread_rows: int = 0


def prepare(photo: bytes) -> Image.Image:
    """Upright, grey, same size. Photo metadata such as location is dropped here."""
    try:
        image = ImageOps.exif_transpose(Image.open(io.BytesIO(photo))).convert("L")
    except (OSError, Image.DecompressionBombError) as e:
        raise ReaderUnavailable("This file could not be opened as a picture.") from e
    scale = LONG_SIDE / max(image.size)
    return image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)


def flatten_light(image: Image.Image) -> Image.Image:
    """Remove shadows: estimate the bare paper, then keep only how much darker the ink is."""
    small = image.resize((image.width // 8, image.height // 8))
    paper = small.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(6))
    ink = ImageChops.subtract(paper.resize(image.size), image)
    page = ImageOps.autocontrast(ImageOps.invert(ink), cutoff=1)
    # The table around the paper also looks like ink. Letters are thin, so anything that
    # survives a wide closing is background, not text.
    half = page.resize((page.width // 2, page.height // 2))
    solid = half.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.MinFilter(19))
    page.paste(255, mask=solid.resize(page.size).point(lambda v: 255 if v < 200 else 0))
    return page


def straighten(image: Image.Image) -> Image.Image:
    """Turn a slightly tilted page upright. Upright rows give the sharpest light/dark profile."""
    small = image.copy()
    small.thumbnail((600, 600))

    def sharpness(angle: float) -> float:
        turned = small.rotate(angle, fillcolor=255, resample=Image.BILINEAR)
        return ImageStat.Stat(turned.resize((1, turned.height), Image.BOX)).var[0]

    angle = max((a / 4 for a in range(-16, 17)), key=sharpness)
    return image.rotate(angle, fillcolor=255, resample=Image.BICUBIC) if angle else image


def read_page(photo: bytes) -> Page:
    if not shutil.which("tesseract"):
        raise ReaderUnavailable("Tesseract is not installed. Type the menu as text instead.")
    image = straighten(flatten_light(prepare(photo)))
    read = _ocr_lines(image)  # (top, bottom, text)
    page = Page()
    for top, bottom in ink_rows(image):
        middle = (top + bottom) / 2
        if any(t <= middle <= b for t, b, _ in read):
            continue
        pad = (bottom - top) // 3
        strip = image.crop((0, max(0, top - pad), image.width, min(image.height, bottom + pad)))
        text = clean(_tesseract(ImageOps.expand(strip, 20, 255), "7"))
        if _TWO_JAPANESE.search(text):
            read.append((top, bottom, text))
        else:
            page.unread_rows += 1
    page.lines = [text for _, _, text in sorted(read)]
    return page


def ink_rows(image: Image.Image) -> list[tuple[int, int]]:
    """Top and bottom of each horizontal band that looks like a row of text."""
    dark = image.point(lambda v: 255 if v < 140 else 0)
    coverage = dark.resize((1, image.height), Image.BOX).tobytes()
    rows, start = [], None
    for y, value in enumerate([*coverage, 0]):
        if value >= 2 and start is None:
            start = y
        elif value < 2 and start is not None:
            rows.append((start, y))
            start = None
    tall = sorted(b - t for t, b in rows if b - t >= 8)
    if not tall:
        return []
    usual = tall[len(tall) // 2]
    return [(t, b) for t, b in rows if b - t >= usual * 0.5]  # drops rules and specks


def _ocr_lines(image: Image.Image) -> list[tuple[int, int, str]]:
    grouped: dict[tuple, list[dict]] = {}
    tsv = _tesseract(image, "6", "tsv")
    for word in csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE):
        if word["level"] == "5" and word["text"].strip():
            key = (word["block_num"], word["par_num"], word["line_num"])
            grouped.setdefault(key, []).append(word)
    lines = []
    for words in grouped.values():
        text = " ".join(w["text"] for w in words)
        if _TWO_JAPANESE.search(text):
            top = min(int(w["top"]) for w in words)
            bottom = max(int(w["top"]) + int(w["height"]) for w in words)
            lines.append((top, bottom, text))
    return lines


def _tesseract(image: Image.Image, layout: str, *output: str, timeout_s: float = 30) -> str:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    command = ["tesseract", "-", "-", "-l", "jpn", "--psm", layout, *output]
    try:
        done = subprocess.run(
            command, input=buffer.getvalue(), capture_output=True, timeout=timeout_s, check=True
        )
    except subprocess.TimeoutExpired as e:
        raise ReaderUnavailable("Reading the photo took too long.") from e
    except subprocess.CalledProcessError as e:
        raise ReaderUnavailable(f"Tesseract failed: {e.stderr.decode()[:200]}") from e
    return done.stdout.decode("utf-8")
