"""
Tests for fork_meter.baseline.

:author: Ron Webb
:since: 2.0.0
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from fork_meter.baseline import FunctionIdentity, apply_baseline, build_baseline
from fork_meter.models import ComplexityResult


def _finding(
    file_path: Path, complexity: int, name: str = "f", parent: str | None = None
) -> ComplexityResult:
    """Return a Python function finding in *file_path*."""
    return ComplexityResult(
        str(file_path), "Python", "function", name, parent, 1, 2, complexity
    )


@pytest.mark.parametrize(
    ("baselined", "current", "reported"),
    [
        ([8], [8], []),
        ([8], [20], [20]),
        ([8], [6], []),
        ([10], [8, 12], [12]),
        ([6], [6, 6], [6]),
        ([10, 8], [9, 9], [9]),
        ([], [7], [7]),
    ],
)
def test_matching_rule(
    tmp_path: Path, baselined: list[int], current: list[int], reported: list[int]
) -> None:
    """Each accepted value covers at most one finding that is not more complex."""
    identity = FunctionIdentity("a.py", None, "f")
    baseline = {identity: baselined} if baselined else {}
    findings = [_finding(tmp_path / "a.py", value) for value in current]

    kept, suppressed = apply_baseline(findings, baseline, tmp_path)

    assert [finding.complexity for finding in kept] == reported
    assert suppressed == len(current) - len(reported)


def test_reported_findings_keep_their_original_order(tmp_path: Path) -> None:
    """Filtering does not reorder what remains."""
    findings = [
        _finding(tmp_path / "b.py", 9, "z"),
        _finding(tmp_path / "a.py", 7, "covered"),
        _finding(tmp_path / "a.py", 8, "a"),
    ]
    baseline = {FunctionIdentity("a.py", None, "covered"): [7]}

    kept, _ = apply_baseline(findings, baseline, tmp_path)

    assert [finding.name for finding in kept] == ["z", "a"]


def test_identity_uses_relative_slash_path_class_and_name(tmp_path: Path) -> None:
    """A function is identified by its relative path, class and name."""
    finding = _finding(tmp_path / "src" / "svc.py", 7, "submit", "Order")

    baseline = build_baseline([finding], tmp_path)

    assert baseline == {FunctionIdentity("src/svc.py", "Order", "submit"): [7]}


def test_identity_is_absolute_when_no_relative_path_exists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The absolute path is used when no relative one exists."""

    def _other_drive(*_args: object) -> None:
        """Fail the way ``relpath`` does across Windows drives."""
        raise ValueError("path is on another drive")

    monkeypatch.setattr(os.path, "relpath", _other_drive)
    file_path = tmp_path / "a.py"

    (identity,) = build_baseline([_finding(file_path, 7)], tmp_path)

    assert identity.file == file_path.resolve().as_posix()


def test_linked_run_directory_gives_the_same_paths(tmp_path: Path) -> None:
    """Running from a link to the project does not change identities."""
    project = tmp_path / "project"
    project.mkdir()
    link = tmp_path / "link"
    if sys.platform == "win32":
        subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(link), str(project)],
            check=True,
            capture_output=True,
        )
    else:
        link.symlink_to(project, target_is_directory=True)

    (identity,) = build_baseline([_finding(project / "a.py", 7)], link)

    assert identity.file == "a.py"
