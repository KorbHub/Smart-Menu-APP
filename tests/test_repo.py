"""The 2023 version had API keys in its source. This keeps that from happening again."""

import re
import subprocess

from tests.conftest import ROOT

KEYS = re.compile(
    r"AIza[0-9A-Za-z_\-]{35}"  # Google
    r"|sk-[A-Za-z0-9_\-]{20,}"  # Anthropic, OpenAI
    r"|gh[pousr]_[A-Za-z0-9]{36}"  # GitHub
    r"|(?i:key|token|secret)[\"']?\s*[:=]\s*[\"'][0-9a-zA-Z]{24,}"  # anything named like one
)


def test_no_tracked_file_holds_a_key():
    names = subprocess.run(
        ["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True
    ).stdout.decode()
    found = []
    for name in filter(None, names.split("\0")):
        path = ROOT / name
        if path.suffix in {".png", ".jpg", ".pdf"} or not path.exists():
            continue
        if KEYS.search(path.read_text(encoding="utf-8").replace('\\"', '"')):
            found.append(name)
    assert found == []
