"""Draw the test menus as pictures: one clean, one like a hurried phone photo.

These are generated, not real photos. Real menus have columns, handwriting and vertical text.
Run: python -m evals.render   (needs the Noto CJK fonts; the pictures are committed)
"""

from __future__ import annotations

import random
from pathlib import Path

import yaml
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).parent
FONTS = Path("/usr/share/fonts/opentype/noto")


def draw(menu: dict) -> Image.Image:
    title = ImageFont.truetype(str(FONTS / "NotoSerifCJK-Bold.ttc"), 64)
    body = ImageFont.truetype(str(FONTS / "NotoSansCJK-Regular.ttc"), 42)
    width, step = 1100, 78
    image = Image.new("RGB", (width, 220 + step * len(menu["lines"])), "#fbf6ea")
    pen = ImageDraw.Draw(image)
    pen.text((width / 2, 85), menu["title"], font=title, fill="#2a2320", anchor="mm")
    pen.line((90, 145, width - 90, 145), fill="#8c2f22", width=4)
    for n, line in enumerate(menu["lines"]):
        pen.text((110, 180 + n * step), line, font=body, fill="#2a2320")
    return image


def like_a_phone_photo(image: Image.Image, seed: int) -> Image.Image:
    rnd = random.Random(seed)
    w, h = image.size
    lean = rnd.uniform(0.01, 0.03)
    image = image.rotate(rnd.uniform(-1.5, 1.5), expand=True, fillcolor="#6d5a48", resample=3)
    tilt = (1, lean, 0, 0, 1 + lean, 0, 0, lean / w)
    image = image.transform((w, h), Image.PERSPECTIVE, tilt, 3, fillcolor="#6d5a48")
    shade = Image.linear_gradient("L").rotate(90).resize((w, h))
    shade = shade.point(lambda v: 130 + v * 125 // 255)
    image = ImageChops.multiply(image, Image.merge("RGB", [shade] * 3))
    image = image.resize((w * 2 // 3, h * 2 // 3), 3).filter(ImageFilter.GaussianBlur(0.8))
    noise = Image.effect_noise(image.size, 22)
    return Image.blend(image, Image.merge("RGB", [noise] * 3), 0.08)


def main() -> None:
    out = HERE / "menus" / "img"
    out.mkdir(exist_ok=True)
    for n, path in enumerate(sorted((HERE / "menus").glob("*.yaml"))):
        menu = yaml.safe_load(path.read_text(encoding="utf-8"))
        clean = draw(menu)
        clean.save(out / f"{path.stem}-clean.png")
        like_a_phone_photo(clean, seed=n).save(out / f"{path.stem}-phone.jpg", quality=70)


if __name__ == "__main__":
    main()
