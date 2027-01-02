# Implementation Plan: Findings Baseline

**Branch**: `001-findings-baseline` (not created; checked out branch is `baseline`) |
**Date**: 2027-01-02 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-findings-baseline/spec.md`

## Summary

Add `--write-baseline` and `--baseline` so a run reports, and fails on, only findings that a recorded
baseline does not cover. Also add a version banner, change the `--max` and `--format` defaults,
validate every parameter, restrict discovery to supported files and release as 2.0.0.

Baseline matching and file handling go in two new modules. Filtering replaces the result list before
reporting, so the existing "exit 1 when results exist" rule covers FR-013 to FR-015.

## Technical Context

**Language/Version**: Python `>=3.14` (development environment: 3.14.4)

**Primary Dependencies**: click, rich, jinja2, tree-sitter grammars, braincraft, logenrich,
env-dir-bootstrap. No new dependencies.

**Storage**: Local JSON files (baseline, report) and HTML report

**Testing**: pytest with pytest-cov; 118 tests pass today at 93.72% coverage

**Target Platform**: Cross-platform command line (Windows, Linux, macOS)

**Project Type**: CLI

**Performance Goals**: No slower than today for the same supported files; baseline matching adds at
most a sort per function identity

**Constraints**: Keep all languages and existing report fields; a baseline must work in another copy
of the project and across operating systems

**Scale/Scope**: One package; two new source modules, one new validation module, seven changed modules

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle / gate | Before research | After design |
|------------------|-----------------|--------------|
| I. DRY | **Existing violation**: version declared twice | Pass: version declared in `pyproject.toml` and read from package metadata, one version format, one default threshold constant, one above-threshold property, one skip check in the scanner |
| II. SOLID | Pass | Pass: matching, file format, validation and CLI orchestration are separate; `main` is split into private helpers |
| III. Composition | Pass | Pass: only `BaselineError` inherits, from `ValueError` (required exception base) |
| IV. Dependency Injection | **Existing violations** in `__main__.py` and `analyzer.py` | Pass: `main` builds `Console` and `Config` and passes them, with the report writers and baseline load and save functions, to its helpers; `analyze` takes `scan`, `parse` and `get_language` parameters; the run directory is passed to baseline functions |
| V. Defensive Programming | Pass | Pass: strict baseline validation, atomic write, file errors reported without traceback |
| VI. Secured Logs | Pass | Pass: counts at info, paths at debug for new code, baseline content never logged above trace |
| Type hints, docstrings, `collections.abc` | Pass | Pass |
| Black, Pylint 10/10, coverage >=90%, changelog | Pass | Required of the implementation |

**Gate result**: Pass, with no exceptions to record.

## Project Structure

### Documentation (this feature)

```text
specs/001-findings-baseline/
├── intent.md
├── spec.md
├── plan.md              # This file
├── research.md          # Design decisions
├── data-model.md        # Entities, matching rule, validation
├── quickstart.md        # End-to-end validation scenarios
├── contracts/
│   ├── cli.md           # Parameters, validation, exit status, console output
│   ├── baseline-file.md # Baseline JSON format
│   └── reports.md       # Report additions
├── checklists/
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
fork_meter/
├── __init__.py          # change: read the version from package metadata
├── __main__.py          # change: options, defaults, banner, orchestration, injected collaborators
├── validation.py        # new: click parameter callbacks
├── baseline.py          # new: function identity, building a baseline, matching
├── baseline_file.py     # new: load, validate and atomically write the JSON file
├── models.py            # change: BaselineOutcome
├── analyzer.py          # change: DEFAULT_MAX_THRESHOLD, injected scan and parser, new AnalysisResult members
├── scanner.py           # change: drop unsupported files first
└── reporter/
    ├── json_reporter.py # change: baseline object, above_threshold
    └── html_reporter.py # change: baseline status, cards, empty message

tests/
├── test_baseline.py         # new
├── test_baseline_file.py    # new
├── test_validation.py       # new
├── test_main.py             # change
├── test_scanner.py          # change
├── test_reporter_json.py    # change
└── test_reporter_html.py    # change

pyproject.toml, CHANGELOG.md, README.md   # change: version 2.0.0 and documentation
```

**Structure Decision**: Keep the existing single package and flat `tests/` folder.

## Complexity Tracking

No constitution violations need justification.
