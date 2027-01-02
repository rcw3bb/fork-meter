---
description: "Task list for the Findings Baseline feature"
---

# Tasks: Findings Baseline

**Input**: Design documents in `specs/001-findings-baseline/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md),
[data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included, because the constitution requires at least 90% coverage and the plan names the
test files. In each story, write the tests first and see them fail.

**Organization**: Tasks are grouped by user story so each story can be checked on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel with its neighbouring [P] tasks (different files, no open dependency)
- **[Story]**: The user story from spec.md (US1 to US4)

Every code task follows the constitution: type hints, docstrings with `:author: Ron Webb` and
`:since: 2.0.0` on new modules, private members prefixed `_`, lines of at most 120 characters, and no module
`setup_logger` calls.

## Phase 1: Setup

**Purpose**: Mark the new major version. No new dependencies or project structure are needed.

- [X] T001 Set the version to 2.0.0 in `pyproject.toml` only; set `__version__` in `fork_meter/__init__.py`
  from `importlib.metadata.version("fork-meter")` through a private `_read_version` helper that returns
  `unknown` on `PackageNotFoundError`, test that fallback in `tests/test_main.py`, and run `poetry install`

---

## Phase 2: Foundational (blocks US1 to US3)

**Purpose**: Make `fork_meter/__main__.py` ready for the new behaviour (research.md decisions 6 and 9).

- [X] T002 Update the `_load_ignore_file` tests in `tests/test_main.py` to pass a config object instead
  of patching the module-level `_config`, and add a test that a report that cannot be written
  (`--output-dir` below an existing file) exits 2 without a traceback
- [X] T003 In `fork_meter/__main__.py`, replace the module-level `_config` and `_console` with objects
  created in `main` and passed to `_load_ignore_file`, `_print_elapsed` and `_build_progress`; split
  `main` into private helpers for resolving targets and writing reports, passing the report writers from
  `main` into the report helper; use one helper that returns the report file paths for the chosen format;
  and add one helper that raises a `click.ClickException` with `exit_code = 2`, used when writing a report
  raises `OSError`

**Checkpoint**: All existing tests pass and behaviour is unchanged apart from the exit status 2.

---

## Phase 3: User Story 1 - Report only findings beyond a baseline (Priority: P1) 🎯 MVP

**Goal**: Record findings with `--write-baseline`; report and fail only on what `--baseline` does not
cover, and show that in both reports.

**Independent Test**: Write a baseline for a folder with findings, rerun with it and get no findings
and exit 0, then add one over-threshold function and see only that function reported.

### Tests for User Story 1

- [X] T004 [P] [US1] Create `tests/test_baseline.py`: every row of the table in data-model.md
  "Matching rule", original order of reported findings, identity from a relative `/` path, the
  absolute-path fallback when `os.path.relpath` raises `ValueError`, and that a run directory that is a
  link to the project gives the same paths (a junction on Windows, a symlink elsewhere)
- [X] T005 [P] [US1] Create `tests/test_baseline_file.py` from
  [contracts/baseline-file.md](contracts/baseline-file.md): round trip, byte-order mark, sorted output,
  empty `findings`, each rejection rule, and, when writing fails, destination unchanged and no temporary
  file left behind
- [X] T006 [P] [US1] Add tests in `tests/test_reporter_json.py` for the `baseline` object with and
  without a baseline and for `summary.above_threshold`, per [contracts/reports.md](contracts/reports.md)
- [X] T007 [P] [US1] Add tests in `tests/test_reporter_html.py` for both status lines, the extra cards,
  the "No findings exceed the baseline." message and escaping of the baseline path
- [X] T008 [P] [US1] Add CLI tests in `tests/test_main.py`, always passing `--max`: write exits 1 and
  still writes the report; rerun exits 0, also from a copied project folder; a new function and a more
  complex one are reported;
  both options together, a non-`.json` or folder destination, a malformed or missing baseline and a
  baseline path equal to a report file all exit 2 with nothing written; an unwritable destination exits 2

### Implementation for User Story 1

- [X] T009 [P] [US1] Add `BaselineOutcome` to `fork_meter/models.py` with the fields in `data-model.md`
  `BaselineOutcome.file` and `BaselineOutcome.suppressed`
- [X] T010 [US1] In `fork_meter/analyzer.py`, extend `AnalysisResult` per `data-model.md`
  `AnalysisResult.results`, `AnalysisResult.baseline` and `AnalysisResult.above_threshold`; give `analyze`
  `scan`, `parse` and `get_language` parameters, defaulting to the current functions, and pass `parse` and
  `get_language` down to the helpers that use them
- [X] T011 [P] [US1] Create `fork_meter/baseline.py` with the identity type (`data-model.md`
  `Function identity.file`, `Function identity.class`, `Function identity.name`), the `Baseline` type
  (`data-model.md` `Baseline`), and functions to build a baseline and apply it using the "Matching rule",
  taking the run directory as a parameter and resolving it the same way as scanned files before making
  paths relative
- [X] T012 [US1] Create `fork_meter/baseline_file.py` with `BaselineError(ValueError)`, a strict loader
  and an atomic writer (temporary file in the destination folder, then replace; remove the temporary
  file if writing fails) that follow [contracts/baseline-file.md](contracts/baseline-file.md); error
  messages must not include file contents (depends on T011)
- [X] T013 [P] [US1] Create `fork_meter/validation.py` with a click callback that rejects an empty
  `--write-baseline` value or one not ending `.json`, per [contracts/cli.md](contracts/cli.md)
- [X] T014 [P] [US1] In `fork_meter/reporter/json_reporter.py`, add the top-level `baseline` object and
  use `result.above_threshold`, per [contracts/reports.md](contracts/reports.md) (depends on T010)
- [X] T015 [P] [US1] In `fork_meter/reporter/html_reporter.py`, add the status line, the two extra cards
  and the baseline empty message, and use `result.above_threshold`, per
  [contracts/reports.md](contracts/reports.md) (depends on T010)
- [X] T016 [US1] In `fork_meter/__main__.py`, add `--write-baseline` (`click.Path(dir_okay=False)`) and
  `--baseline` (`click.Path(exists=True, dir_okay=False)`); before analysis, reject both together, reject
  either path when it is also a report file for this run (use the report path helper from T003), and load
  the baseline with the load function passed from `main`, reporting `BaselineError` or `OSError` as a
  `click.BadParameter` for `--baseline` (depends on T012, T013)
- [X] T017 [US1] In `fork_meter/__main__.py`, after analysis either apply the baseline (replace
  `results` and set the outcome with `dataclasses.replace`) or, after writing reports, save the new
  baseline with the save function passed from `main` and list it in the summary; report a failed save
  with the exit-2 helper; log counts at info and paths at debug (depends on T014, T015, T016)

**Checkpoint**: User Story 1 works on its own; quickstart.md scenarios 2 to 6 and 8 can be run with
`--max 5`.

---

## Phase 4: User Story 2 - Fail clearly on findings and bad input (Priority: P2)

**Goal**: Every invalid parameter value is rejected before analysis, and the exit status is reliable.

**Independent Test**: Run with findings, without findings and with each invalid value; check exit
status 1, 0 and 2, the named parameter, and that nothing was written.

### Tests for User Story 2

- [X] T018 [P] [US2] Create `tests/test_validation.py` for the output-name and non-empty callbacks,
  including `.`, `..`, `a:b`, `a/b`, `CON`, a control character and a blank value
- [X] T019 [P] [US2] Add CLI tests in `tests/test_main.py` for `--max -1`, empty `--output-dir` and
  `--exclude`, an `--output-dir` that is a file, a bad `--output`, an unknown `--format`, a missing
  path, and a target list that is not UTF-8, has no entries or names a missing path: each exits 2, names
  the parameter and writes nothing; also check that a target list with a byte-order mark scans all its
  entries

### Implementation for User Story 2

- [X] T020 [US2] Add the output-name and non-empty callbacks to `fork_meter/validation.py`, using the
  rules in [research.md](research.md) decision 5 (depends on T013)
- [X] T021 [US2] In `fork_meter/__main__.py`, apply `click.IntRange(min=0)` to `--max`,
  `click.Path(file_okay=False)` and the non-empty callback to `--output-dir`, and the callbacks to
  `--output` and `--exclude` (depends on T020)
- [X] T022 [US2] In the target-resolving helper in `fork_meter/__main__.py`, reject a list that cannot
  be read as UTF-8, has no entries or names a missing path; in `_read_target_list`, read the list as
  `utf-8-sig` (depends on T021)

**Checkpoint**: Every row of the parameter table in contracts/cli.md is enforced.

---

## Phase 5: User Story 3 - New defaults and a version banner (Priority: P3)

**Goal**: Show the version on each analysis run; default to `--max 5` and `--format json`.

**Independent Test**: Run with only a path; see the banner once, threshold 5 and only a JSON report.

### Tests for User Story 3

- [X] T023 [US3] Add CLI tests in `tests/test_main.py`: with only a path, the banner appears once,
  a complexity 6 function is reported and only JSON is written; `--version` prints its line exactly
  once, and `--help` and rejected input show no banner

### Implementation for User Story 3

- [X] T024 [P] [US3] In `fork_meter/analyzer.py`, add `DEFAULT_MAX_THRESHOLD = 5` and use it as the
  default of `analyze`
- [X] T025 [US3] In `fork_meter/__main__.py`, default `--max` to `DEFAULT_MAX_THRESHOLD` and `--format`
  to `json`, and update the command help text (depends on T024)
- [X] T026 [US3] In `fork_meter/__main__.py`, print the banner `fork-meter vX.Y.Z` after all validation
  and before analysis, using one format constant for both the banner and `--version` (depends on T025)

**Checkpoint**: User Story 3 works on its own; quickstart.md scenario 1 passes.

---

## Phase 6: User Story 4 - Process only supported files (Priority: P4)

**Goal**: Drop unsupported files at discovery, before exclude and ignore matching.

**Independent Test**: Scan a mixed folder; only supported files are matched, analysed and counted.

### Tests for User Story 4

- [X] T027 [P] [US4] Add a test in `tests/test_scanner.py` with a recording ignore-file stub proving
  that unsupported files, both walked and named directly, are never passed to it, while supported files
  and folders still are

### Implementation for User Story 4

- [X] T028 [US4] In `fork_meter/scanner.py`, check the extension first for named and walked files, and
  move the shared language lookup and exclude/ignore check into private helpers

**Checkpoint**: Results are unchanged; quickstart.md scenario 7 passes.

---

## Phase 7: Polish and cross-cutting concerns

- [X] T029 [P] Update `README.md`: version badge, options and defaults, baseline usage and file format,
  validation, exit statuses 0, 1 and 2, and the banner; remove the `-V` alias, which does not exist
- [X] T030 [P] Add a 2.0.0 entry to `CHANGELOG.md`, marking the new defaults and stricter validation as
  breaking changes
- [X] T031 Run `poetry run black fork_meter`, `poetry run pylint fork_meter` (10/10) and
  `poetry run pytest --cov=fork_meter tests --cov-report html` (at least 90%), and fix any failures in
  `fork_meter/` and `tests/`
- [X] T032 Run every scenario in `specs/001-findings-baseline/quickstart.md`, including invalid input

---

## Dependencies and execution order

### Phases

T001 → Phase 2 (T002, T003) → US1 to US3 → Phase 7. US4 needs only T001 and must finish before
Phase 7.

### User stories

| Story | Depends on | Reason |
|-------|------------|--------|
| US1 (P1) | Phase 2 | None on other stories |
| US2 (P2) | Phase 2, T013 | Extends `validation.py` created in US1 |
| US3 (P3) | Phase 2 | None on other stories |
| US4 (P4) | Phase 1 | Touches only the scanner |

US1, US2 and US3 all edit `fork_meter/__main__.py` and `tests/test_main.py`, so do them one after
another in priority order. US4 can run at any time.

## Parallel examples

- **US1 tests**: T004, T005, T006, T007 and T008 together.
- **US1 code**: T009, T011 and T013 together; then T014 and T015 together after T010.
- **US2 tests**: T018 and T019 together.
- **US3**: T024 can be written alongside the T023 test.
- **US4**: T027 and T028 can be done while any other story is in progress.
- **Polish**: T029 and T030 together.

## Implementation strategy

### MVP first

Complete T001 to T003, then US1 (T004 to T017), and validate it on its own. This delivers the stated
problem, but it is not yet the full 2.0.0 release.

### Incremental delivery

Add US2, then US3, then US4, running the tests at each checkpoint. Release 2.0.0 after Phase 7.

## Phase 8: Convergence

- [X] T033 CRITICAL: In `fork_meter/reporter/html_reporter.py`, write the report when a scanned path holds an
  unpaired surrogate (escape it) instead of ending with a traceback, exit status 1 and an emptied previous
  report, with a regression test in `tests/test_reporter_html.py` per FR-018, Constitution V (partial)
- [X] T034 CRITICAL: Add type hints and docstrings to the test functions, helpers and classes this feature
  added or changed under `tests/`, and `:author: Ron Webb` and `:since: 2.0.0` to the module docstrings of
  `tests/test_baseline.py`, `tests/test_baseline_file.py` and `tests/test_validation.py` per Constitution
  Technical Constraints (contradicts)
- [X] T035 Make every file written by `--write-baseline` load with `--baseline` when broken Java or C# source
  yields an empty function name (for example, treat it as anonymous in `fork_meter/analyzer.py`), keeping the
  baseline file contract, with a regression test in `tests/test_main.py` per FR-006, US1/AC2 (partial)
- [X] T036 In `fork_meter/__main__.py`, reject a `--write-baseline` or `--baseline` path that differs from a
  report path of the run only in letter case, with a test in `tests/test_main.py` per FR-012 (partial)

## Phase 9: Convergence

- [X] T037 CRITICAL: In `fork_meter/analyzer.py`, count decision points without recursion, with the same
  results, so a long expression (for example a 2,000-term concatenation) no longer ends in `RecursionError`
  with exit status 1 and no report, with a regression test in `tests/test_analyzer.py` per Constitution V,
  FR-013 (contradicts)
- [X] T038 In `fork_meter/__main__.py`, print written paths in the summary literally (escape Rich markup), so
  a name such as `[bold]` is shown, with a test in `tests/test_main.py` per contracts/cli.md console output
  (partial)
