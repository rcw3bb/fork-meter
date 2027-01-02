"""
File-system scanner that discovers source files for complexity analysis.

:author: Ron Webb
:since: 1.0.0
"""

import fnmatch
import logging
from collections.abc import Iterator
from pathlib import Path

from braincraft import IgnoreFile

_logger = logging.getLogger(__name__)

EXTENSION_TO_LANGUAGE: dict[str, str] = {
    ".py": "Python",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".java": "Java",
    ".go": "Go",
    ".gs": "Gosu",
    ".gsx": "Gosu",
    ".c": "C",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".c++": "C++",
    ".cs": "C#",
    ".rs": "Rust",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".scala": "Scala",
    ".sc": "Scala",
}

_DEFAULT_EXCLUDE_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".svn",
        ".hg",
        ".venv",
        "venv",
        "env",
        ".env",
        "__pycache__",
        "node_modules",
        "build",
        "dist",
        "target",
        "out",
        ".tox",
        ".pytest_cache",
        "htmlcov",
        ".mypy_cache",
        ".ruff_cache",
    }
)


def scan(
    paths: tuple[Path, ...],
    exclude_patterns: tuple[str, ...] = (),
    ignore_file: IgnoreFile | None = None,
) -> list[tuple[Path, str]]:
    """Walk *paths* and return ``(path, language)`` pairs for supported source files.

    :param paths: File or directory paths to scan.
    :param exclude_patterns: fnmatch-style glob patterns whose matching paths are skipped.
    :param ignore_file: Optional gitignore-style filter; matched paths are skipped.
    :returns: List of ``(absolute_path, language_name)`` tuples.
    """
    results: list[tuple[Path, str]] = []
    seen: set[Path] = set()

    for path in paths:
        path = path.resolve()
        _logger.debug("Scanning: %s", path)
        if path.is_file():
            language = _language_of(path)
            if language is None or path in seen:
                continue
            if _is_skipped(path, exclude_patterns, ignore_file):
                continue
            seen.add(path)
            results.append((path, language))
        elif path.is_dir():
            for entry, language in _walk(path, exclude_patterns, ignore_file):
                if entry not in seen:
                    seen.add(entry)
                    results.append((entry, language))

    _logger.debug("Found %d source files across %d path(s)", len(results), len(paths))
    return results


def _language_of(path: Path) -> str | None:
    """Return the language of *path*, or ``None`` when its type is not supported."""
    return EXTENSION_TO_LANGUAGE.get(path.suffix.lower())


def _is_skipped(
    path: Path,
    exclude_patterns: tuple[str, ...],
    ignore_file: IgnoreFile | None,
) -> bool:
    """Return ``True`` if an exclude pattern or the ignore file rejects *path*."""
    if _matches_any(path, exclude_patterns):
        return True
    if ignore_file is not None and ignore_file.is_ignored(path):
        _logger.debug("Ignored (ignore file): %s", path)
        return True
    return False


def _walk(
    root: Path,
    exclude_patterns: tuple[str, ...],
    ignore_file: IgnoreFile | None,
) -> Iterator[tuple[Path, str]]:
    """Yield supported files under *root*, skipping excluded directories and files."""
    try:
        for child in sorted(root.iterdir()):
            if child.is_dir():
                if child.name in _DEFAULT_EXCLUDE_DIRS:
                    continue
                if not _is_skipped(child, exclude_patterns, ignore_file):
                    yield from _walk(child, exclude_patterns, ignore_file)
            elif child.is_file():
                language = _language_of(child)
                if language and not _is_skipped(child, exclude_patterns, ignore_file):
                    yield child, language
    except PermissionError as exc:
        _logger.warning("Permission denied reading %s: %s", root, exc)


def _matches_any(path: Path, patterns: tuple[str, ...]) -> bool:
    """Return ``True`` if *path* matches any fnmatch-style pattern in *patterns*."""
    path_str = str(path)
    return any(fnmatch.fnmatch(path_str, p) for p in patterns)
