from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location(
    "validate_notes", ROOT / "agent_state/validate_notes.py"
)
assert spec and spec.loader
validate_notes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validate_notes)


def test_every_note_in_repo_is_valid() -> None:
    assert validate_notes.main() == 0


def test_bad_notes_are_rejected(tmp_path: Path, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setattr(validate_notes, "NOTES", tmp_path)
    good = tmp_path / "20261207-1555Z_claude_ok.md"
    good.write_text("From: claude\nTo: codex\nKind: fyi\nRe: none\n\nhello\n")
    assert validate_notes.errors_for(good) == []
    wrong_author = tmp_path / "20261207-1556Z_codex_x.md"
    wrong_author.write_text("From: claude\nTo: claude\nKind: fyi\nRe: none\n")
    assert validate_notes.errors_for(wrong_author)
    bad_name = tmp_path / "note.md"
    bad_name.write_text("From: claude\n")
    assert validate_notes.errors_for(bad_name)
    leaky = tmp_path / "20261207-1557Z_claude_leak.md"
    leaky.write_text("From: claude\nTo: codex\nKind: fyi\nRe: none\n\nsk-" + "a" * 30 + "\n")
    assert any("secret" in e for e in validate_notes.errors_for(leaky))
