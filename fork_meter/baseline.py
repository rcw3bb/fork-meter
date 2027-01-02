"""
Baseline matching: which findings are already covered by an accepted baseline.

:author: Ron Webb
:since: 2.0.0
"""

import os
from bisect import bisect_left
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from .models import ComplexityResult


@dataclass(frozen=True)
class FunctionIdentity:
    """What makes a function the same one from run to run.

    :param file: Path relative to the run directory, with ``/`` separators.
    :param class_name: Enclosing class name, or ``None`` for top-level functions.
    :param name: Declared name.
    """

    file: str
    class_name: str | None
    name: str


type Baseline = dict[FunctionIdentity, list[int]]


def _relative_file(file_path: str, run_dir: Path) -> str:
    """Return *file_path* relative to *run_dir*, or absolute when no relative path exists."""
    resolved = Path(file_path).resolve()
    try:
        return Path(os.path.relpath(resolved, run_dir)).as_posix()
    except ValueError:
        return resolved.as_posix()


def _group_by_identity(
    findings: list[ComplexityResult], run_dir: Path
) -> dict[FunctionIdentity, list[int]]:
    """Return the positions in *findings* of each function identity."""
    root = run_dir.resolve()
    groups: dict[FunctionIdentity, list[int]] = defaultdict(list)
    for position, finding in enumerate(findings):
        identity = FunctionIdentity(
            _relative_file(finding.file_path, root),
            finding.parent_class,
            finding.name,
        )
        groups[identity].append(position)
    return groups


def build_baseline(findings: list[ComplexityResult], run_dir: Path) -> Baseline:
    """Return the baseline that accepts exactly *findings*.

    :param findings: Results above the threshold.
    :param run_dir: Directory that file identities are relative to.
    :returns: Accepted complexity values per function identity.
    """
    return {
        identity: sorted(findings[position].complexity for position in positions)
        for identity, positions in _group_by_identity(findings, run_dir).items()
    }


def apply_baseline(
    findings: list[ComplexityResult], baseline: Baseline, run_dir: Path
) -> tuple[list[ComplexityResult], int]:
    """Remove the findings that *baseline* covers.

    Each accepted value covers at most one finding of the same identity that is not more complex.

    :param findings: Results above the threshold.
    :param baseline: Accepted complexity values per function identity.
    :param run_dir: Directory that file identities are relative to.
    :returns: Findings to report, in their original order, and the number covered.
    """
    covered: set[int] = set()
    for identity, positions in _group_by_identity(findings, run_dir).items():
        accepted = sorted(baseline.get(identity, []))
        used = 0
        for position in sorted(positions, key=lambda i: findings[i].complexity):
            used = bisect_left(accepted, findings[position].complexity, used)
            if used == len(accepted):
                break
            covered.add(position)
            used += 1
    reported = [f for position, f in enumerate(findings) if position not in covered]
    return reported, len(covered)
