"""
Reading and writing the baseline JSON file.

:author: Ron Webb
:since: 2.0.0
"""

import json
from pathlib import Path
from uuid import uuid4

from .baseline import Baseline, FunctionIdentity

_FORMAT = "fork-meter-baseline"
_FORMAT_VERSION = 1


class BaselineError(ValueError):
    """A file is not a well-formed baseline. The message never quotes the file."""


def _is_integer(value: object) -> bool:
    """Return ``True`` for integers, excluding booleans."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_text(value: object) -> bool:
    """Return ``True`` for a non-empty string."""
    return isinstance(value, str) and value != ""


def _parse_entry(entry: object) -> tuple[FunctionIdentity, int]:
    """Return the identity and complexity of one ``findings`` entry."""
    if not isinstance(entry, dict):
        raise BaselineError("a finding is not an object.")
    if not _is_text(entry.get("file")) or not _is_text(entry.get("name")):
        raise BaselineError("a finding has an invalid 'file' or 'name'.")
    if "class" not in entry or not (entry["class"] is None or _is_text(entry["class"])):
        raise BaselineError("a finding has an invalid 'class'.")
    complexity = entry.get("complexity")
    if not _is_integer(complexity) or complexity < 1:
        raise BaselineError("a finding has an invalid 'complexity'.")
    identity = FunctionIdentity(entry["file"], entry["class"], entry["name"])
    return identity, complexity


def load(source: Path) -> Baseline:
    """Read and strictly validate the baseline at *source*.

    :param source: Baseline file.
    :returns: Accepted complexity values per function identity.
    :raises BaselineError: When the file is not a well-formed baseline.
    :raises OSError: When the file cannot be read.
    """
    try:
        document = json.loads(source.read_text(encoding="utf-8-sig"))
    except ValueError, RecursionError:
        raise BaselineError("not a fork-meter baseline file.") from None
    if not isinstance(document, dict) or document.get("format") != _FORMAT:
        raise BaselineError("not a fork-meter baseline file.")
    version = document.get("format_version")
    if not _is_integer(version) or version != _FORMAT_VERSION:
        raise BaselineError("unsupported baseline 'format_version'.")
    findings = document.get("findings")
    if not isinstance(findings, list):
        raise BaselineError("'findings' is not a list.")
    baseline: Baseline = {}
    for entry in findings:
        identity, complexity = _parse_entry(entry)
        # Overloads and same-named functions share an identity.
        baseline.setdefault(identity, []).append(complexity)
    return baseline


def _serialize(baseline: Baseline) -> str:
    """Return *baseline* as sorted, indented JSON with a trailing newline."""
    ordered = sorted(
        baseline.items(),
        key=lambda item: (item[0].file, item[0].class_name or "", item[0].name),
    )
    document = {
        "format": _FORMAT,
        "format_version": _FORMAT_VERSION,
        "findings": [
            {
                "file": identity.file,
                "class": identity.class_name,
                "name": identity.name,
                "complexity": complexity,
            }
            for identity, values in ordered
            for complexity in sorted(values)
        ],
    }
    return json.dumps(document, indent=2) + "\n"


def save(baseline: Baseline, destination: Path) -> Path:
    """Atomically write *baseline* to *destination*, replacing any existing file.

    :param baseline: Accepted complexity values per function identity.
    :param destination: Baseline file to write; parent folders are created.
    :returns: Resolved path of the written file.
    :raises OSError: When the file cannot be written.
    """
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{uuid4().hex}.tmp")
    try:
        with temporary.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(_serialize(baseline))
        temporary.replace(destination)
    finally:
        temporary.unlink(missing_ok=True)
    return destination.resolve()
