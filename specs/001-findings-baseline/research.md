# Research: Findings Baseline

No `NEEDS CLARIFICATION` items remained after reading the code. These are the design decisions.

## 1. File identity in a baseline

- **Decision**: Path relative to the run directory, with `/` separators. Resolve both the file and the
  run directory first, so junctions and symlinks do not change the result. If no relative path exists
  (another Windows drive), use the absolute path.
- **Rationale**: Works in another copy of the project and across operating systems (FR-008).
  `os.path.relpath` raises `ValueError` across drives, so the fallback is required.
- **Alternatives**: Absolute paths (not portable); relative to the scanned path (changes with how the
  command is typed); relative to the baseline file (differs from FR-008).

## 2. Matching rule

- **Decision**: Per identity, sort current and baselined complexities ascending. Walk the current
  findings and cover each with the smallest unused baselined value that is not lower.
- **Rationale**: Covers the most findings possible and is deterministic (FR-007).
- **Alternatives**: Match on start line (breaks on any edit above); compare counts only (rejected by
  the requester); compare totals per identity (hides an increase offset by a decrease).

## 3. Baseline file format

- **Decision**: JSON with a `format` marker, `format_version`, and one sorted entry per finding
  holding its identity and `complexity`. No timestamp or tool version.
- **Rationale**: The marker rejects ordinary reports; stable ordering gives small version-control
  diffs. Nothing derivable is stored: the count for an identity is its number of entries.
- **Alternatives**: Reusing the report format (path is absolute, no relative identity); one entry per
  identity with `count` and `complexities` (`count` repeats the list length and is usually 1).

## 4. Safe writing

- **Decision**: Write to a temporary file in the destination folder, then replace the destination.
  Remove the temporary file if writing fails.
- **Rationale**: A failed write never leaves a truncated baseline (Principle V).
- **Alternatives**: Direct write.

## 5. Parameter validation

- **Decision**: Use click types (`IntRange(min=0)`, `Path(file_okay=False)`, `Path(dir_okay=False)`)
  plus small callbacks for the rest. Check combinations and load the baseline before analysis.
- **Rationale**: Reuses the library's messages and exit status 2. click currently accepts `--max -1`
  and `--output-dir ""`.
- **Output name**: Reject empty, `.`, `..`, control characters, any of `<>:"/\|?*`, and names for
  which `ntpath.isreserved` is true. The character set is explicit because `isreserved("a:b")` is
  false. The same rule applies on every operating system.

## 6. Exit status

- **Decision**: 0 no reported findings, 1 reported findings, 2 invalid input or unwritable output.
- **Rationale**: 1 and 2 already match today's behaviour and click's usage errors (FR-012, FR-013).
- **Alternatives**: `click.ClickException` unchanged (exits 1, same as findings).

## 7. Carrying baseline results to the reports

- **Decision**: `AnalysisResult` gains an optional `baseline` outcome and an `above_threshold`
  property. Filtering replaces `results` with the reported findings.
- **Rationale**: Writer signatures and the exit rule stay unchanged, and the total has one definition.
- **Alternatives**: An extra argument on each writer.

## 8. Supported files only

- **Finding**: The scanner already returns, and the analyzer opens, only supported files. The waste
  is that exclude and ignore patterns are evaluated for every file first.
- **Decision**: Check the extension before those patterns, for both named files and walked folders.
- **Rationale**: Unsupported files are dropped at the first step (FR-016). Results do not change.

## 9. Dependency injection

- **Decision**: `main` creates `Console` and `Config` and passes them, with the report writers and
  baseline load and save functions, to the helpers that use them, replacing the module-level
  `_console` and `_config`. `analyze` takes `scan`, `parse` and `get_language` parameters that
  default to the current functions.
- **Rationale**: Principle IV. Existing tests that patch `_config` change with it; callers of
  `analyze` need no change.

## 10. Banner, defaults and version

- **Banner**: Print `fork-meter vX.Y.Z` after validation and before analysis, from the same format
  constant as `--version`.
- **Defaults**: One `DEFAULT_MAX_THRESHOLD = 5` used by both the CLI and `analyze`.
- **Version**: 2.0.0, declared in `pyproject.toml` only; `__version__` reads it from package metadata
  (Principle I), or is `unknown` if the metadata is missing, so `poetry install` is needed after changing
  it. The README badge is updated too. The
  lock file needs no change because dependencies do not change.
