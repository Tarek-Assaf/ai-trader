"""Checks the files in agent_state/notes/ (name, header lines, no secrets). Run in CI."""

from __future__ import annotations

import re
import sys
from pathlib import Path

NOTES = Path(__file__).resolve().parent / "notes"
NAME = re.compile(r"^\d{8}-\d{4}Z_(claude|codex)_[a-z0-9][a-z0-9-]*\.md$")
KINDS = {"task", "answer", "fyi", "done"}
SECRET = re.compile(
    r"(ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{30,}|"
    r"gsk_[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,}|\d{8,10}:[A-Za-z0-9_-]{30,})"
)


def errors_for(path: Path) -> list[str]:
    errors: list[str] = []
    if not NAME.match(path.name):
        return [f"{path.name}: name must be YYYYMMDD-HHMMZ_<claude|codex>_<slug>.md"]
    text = path.read_text(encoding="utf-8")
    header: dict[str, str] = {}
    for line in text.splitlines()[:8]:
        key, sep, value = line.partition(":")
        if sep and key in {"From", "To", "Kind", "Re"}:
            header[key] = value.strip()
    author = path.name.split("_")[1]
    if header.get("From") != author:
        errors.append(f"{path.name}: From must be {author}")
    if header.get("To") not in {"claude", "codex", "owner"}:
        errors.append(f"{path.name}: To must be claude, codex or owner")
    if header.get("Kind") not in KINDS:
        errors.append(f"{path.name}: Kind must be one of {sorted(KINDS)}")
    if "Re" not in header:
        errors.append(f"{path.name}: Re line is required (use 'Re: none')")
    elif header["Re"] != "none" and not (NOTES / header["Re"]).exists():
        errors.append(f"{path.name}: Re names a note that does not exist")
    if SECRET.search(text):
        errors.append(f"{path.name}: looks like it contains a secret")
    return errors


def main() -> int:
    errors: list[str] = []
    for path in sorted(NOTES.glob("*.md")):
        if path.name != "README.md":
            errors.extend(errors_for(path))
    for line in errors:
        print(line)
    print("notes ok" if not errors else f"{len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
