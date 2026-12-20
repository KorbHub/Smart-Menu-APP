"""The card the person shows to the staff.

The Japanese is fixed text with names filled in. No model writes it, because the person
holding the phone cannot read it and so cannot catch a mistake.
"""

from __future__ import annotations

from pydantic import BaseModel

from .models import ItemResult, Needs

ANSWERS = [
    ("入っていません", "Not in it"),
    ("入っています", "It is in it"),
    ("わかりません", "Not sure"),
]


class StaffCard(BaseModel):
    japanese: str
    english: str


def staff_card(results: list[ItemResult], needs: Needs) -> StaffCard:
    # The price helps the staff find the dish when the camera misread its name.
    names = [
        r.item.name + (f"（{r.item.price_yen:,}円）" if r.item.price_yen else "") for r in results
    ]
    ja = ["すみません。食べられないものがあります。", "", "【食べられないもの】"]
    en = ["Excuse me. There are things I cannot eat.", "", "[My diet and allergies]"]
    ja += [f"・{label}" for label in needs.labels_ja]
    en += [f"- {label}" for label in needs.labels_en]
    ja += ["", "次の料理に入っていますか？だし・ソース・たれも含めて教えてください。"]
    en += ["", "Are any of these in the dishes below? Please include stock, sauces and marinades."]
    ja += [f"□ {name}" for name in names]
    en += [f"[ ] {name}" for name in names]
    if needs.has_allergy:
        ja += ["", "アレルギーがあります。同じ油や調理器具を使っているかどうかも教えてください。"]
        en += ["", "I have an allergy. Please also tell me if the same oil or tools are used."]
    ja += ["", "お答え：", " ／ ".join(a for a, _ in ANSWERS)]
    en += ["", "Answer: " + " / ".join(b for _, b in ANSWERS)]
    return StaffCard(japanese="\n".join(ja), english="\n".join(en))
