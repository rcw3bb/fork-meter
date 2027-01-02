"""
Tests for fork_meter.baseline_file.

:author: Ron Webb
:since: 2.0.0
"""

import json
from pathlib import Path

import pytest

from fork_meter import baseline_file
from fork_meter.baseline import FunctionIdentity
from fork_meter.baseline_file import BaselineError

_BASELINE = {
    FunctionIdentity("src/b.py", None, "parse"): [12],
    FunctionIdentity("src/a.py", "Order", "submit"): [9, 7],
    FunctionIdentity("src/a.py", None, "submit"): [6],
}


def _entry(**changes: object) -> dict[str, object]:
    """Return a valid ``findings`` entry with *changes* applied."""
    entry = {"file": "a.py", "class": None, "name": "f", "complexity": 7}
    return entry | changes


def _document(**changes: object) -> dict[str, object]:
    """Return a valid baseline document with *changes* applied."""
    document = {
        "format": "fork-meter-baseline",
        "format_version": 1,
        "findings": [_entry()],
    }
    return document | changes


def test_round_trip(tmp_path: Path) -> None:
    """A saved baseline loads with the same content."""
    destination = tmp_path / "deep" / "baseline.json"

    written = baseline_file.save(_BASELINE, destination)

    assert written == destination.resolve()
    assert baseline_file.load(destination) == {
        identity: sorted(values) for identity, values in _BASELINE.items()
    }


def test_output_is_sorted_and_ends_with_newline(tmp_path: Path) -> None:
    """The file has a stable order and layout."""
    destination = tmp_path / "baseline.json"

    baseline_file.save(_BASELINE, destination)

    text = destination.read_text(encoding="utf-8")
    entries = json.loads(text)["findings"]
    assert [(e["file"], e["class"], e["complexity"]) for e in entries] == [
        ("src/a.py", None, 6),
        ("src/a.py", "Order", 7),
        ("src/a.py", "Order", 9),
        ("src/b.py", None, 12),
    ]
    assert list(entries[0]) == ["file", "class", "name", "complexity"]
    assert text.startswith('{\n  "format"') and text.endswith("}\n")


def test_byte_order_mark_and_empty_findings_are_accepted(tmp_path: Path) -> None:
    """A byte-order mark and an empty list are valid."""
    source = tmp_path / "baseline.json"
    source.write_text(json.dumps(_document(findings=[])), encoding="utf-8-sig")

    assert baseline_file.load(source) == {}


def test_repeated_identities_are_all_accepted(tmp_path: Path) -> None:
    """Each entry of an overloaded function adds one accepted complexity."""
    source = tmp_path / "baseline.json"
    findings = [_entry(complexity=9), _entry(complexity=7), _entry(complexity=7)]
    source.write_text(json.dumps(_document(findings=findings)), encoding="utf-8")

    assert baseline_file.load(source) == {
        FunctionIdentity("a.py", None, "f"): [9, 7, 7]
    }


def test_unknown_keys_are_ignored(tmp_path: Path) -> None:
    """Extra keys do not make a file invalid."""
    source = tmp_path / "baseline.json"
    source.write_text(json.dumps(_document(extra=True)), encoding="utf-8")

    assert baseline_file.load(source) == {FunctionIdentity("a.py", None, "f"): [7]}


@pytest.mark.parametrize(
    "content",
    [
        b"secret text",
        b"\xff\xfe\x00",
        b"[" * 100_000,
        *(
            json.dumps(document).encode()
            for document in [
                [],
                {"results": [], "summary": {}},
                _document(format="other"),
                _document(format_version=2),
                _document(format_version=True),
                _document(format_version=1.0),
                _document(findings={}),
                _document(findings=["secret"]),
                _document(findings=[_entry(file="")]),
                _document(findings=[_entry(name=None)]),
                _document(findings=[_entry(**{"class": ""})]),
                _document(
                    findings=[{k: v for k, v in _entry().items() if k != "class"}]
                ),
                _document(findings=[_entry(complexity=0)]),
                _document(findings=[_entry(complexity=7.5)]),
                _document(findings=[_entry(complexity=True)]),
                _document(findings=[_entry(complexity=[7])]),
                _document(
                    findings=[{k: v for k, v in _entry().items() if k != "complexity"}]
                ),
            ]
        ),
    ],
)
def test_malformed_files_are_rejected(tmp_path: Path, content: bytes) -> None:
    """Every rule violation rejects the file without quoting it."""
    source = tmp_path / "baseline.json"
    source.write_bytes(content)

    with pytest.raises(BaselineError) as error:
        baseline_file.load(source)

    assert "secret" not in str(error.value)


def test_failed_write_keeps_destination_and_leaves_no_temporary_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failed replace changes nothing on disk."""
    destination = tmp_path / "baseline.json"
    destination.write_text("original", encoding="utf-8")

    def _fail(*_args: object) -> None:
        """Fail the way replacing a locked file does."""
        raise PermissionError("locked")

    monkeypatch.setattr(Path, "replace", _fail)

    with pytest.raises(OSError):
        baseline_file.save(_BASELINE, destination)

    assert destination.read_text(encoding="utf-8") == "original"
    assert list(tmp_path.iterdir()) == [destination]
