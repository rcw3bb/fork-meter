# Changelog

## 2.0.0 - 2027-01-02

### Added

- `--write-baseline FILE` records the current findings in a JSON baseline file, with one entry per
  finding holding its `file`, `class`, `name` and `complexity`.
- `--baseline FILE` reports, and fails on, only the findings that the baseline does not cover.
- JSON reports have a new `baseline` object, and HTML reports show whether a baseline was applied.
  With a baseline, `above_threshold` still counts every finding.
- A version banner is shown at the start of each analysis run.

### Changed

- **Breaking:** the default of `--max` is now `5` (was `10`).
- **Breaking:** the default of `--format` is now `json` (was `both`).
- **Breaking:** invalid values are now rejected with exit status `2` before analysis: a negative
  `--max`, an empty `--output-dir` or `--exclude`, an `--output-dir` that is a file, an `--output`
  that is not a plain file name, and a `--target-list` file that is not UTF-8, has no entries or
  names a missing path.
- A report that cannot be written now ends with exit status `2` instead of a traceback.
- A `--target-list` file may start with a byte-order mark.
- Unsupported files are dropped before exclude and ignore patterns are applied.

### Fixed

- The HTML report no longer crashes, emptying the previous report, on a file name that cannot be
  encoded as UTF-8; the name is escaped instead.
- A function whose name cannot be read from broken source is now treated as anonymous and not
  reported.
- A very long expression, such as thousands of concatenated strings, no longer crashes the run.
- The summary shows written paths as they are, even when they contain square brackets, and no longer
  breaks long paths across lines.

## 1.2.1 - 2026-12-31

### Changed

- Raised the minimum versions of the runtime dependencies to the latest releases:
  `tree-sitter` 0.27.0, `tree-sitter-gosu` 0.3.1, `tree-sitter-c-sharp` 0.25.1,
  `tree-sitter-kotlin` 1.2.0, `tree-sitter-scala` 0.26.15, `click` 8.5.1, `braincraft` 1.3.2,
  `jinja2` 3.1.6, and `env-dir-bootstrap` 1.1.0.
- Raised the minimum versions of the development dependencies: `black` 26.12.0, `pylint` 4.2.1,
  and `pytest` 9.2.0.
- Updated the GitHub workflows to `actions/checkout@v7` and `actions/setup-python@v7`.

## 1.2.0 - 2026-09-12

### Added

- `--target-list` CLI flag: treats the positional `PATHS` argument as a single existing file
  listing target paths (files and/or directories), one per line (blank lines and `#`-comment
  lines skipped), instead of separate command-line path arguments.
- `config.ini` — new bundled default file (seeded into `FORK_METER_CONFIG_DIR` like
  `logging.ini`/`fm_ignore`) with an `[override]` section; its `ignore-file` key names the file
  used in place of `fm_ignore`, resolved relative to `FORK_METER_CONFIG_DIR`. Read via a new
  `Config` class in `fork_meter/config.py`.
- `_load_ignore_file()` now falls back to the bundled `fm_ignore` (logging a warning) when the
  configured custom ignore filename is missing, instead of giving up immediately.

### Changed

- Bumped `braincraft` dependency to `>=1.3.1,<2.0.0`.

## 1.1.1 - 2026-09-05

### Fixed

- Reconfigure `stdout`/`stderr` to UTF-8 (with `errors="replace"`) before creating the Rich
  console, preventing `UnicodeEncodeError` crashes when output is piped/redirected by another
  process (e.g. a calling app capturing subprocess output on a non-UTF-8 codepage).

## 1.1.0 - 2026-09-04


### Added

- Support for C, C++, C#, Rust, Kotlin, and Scala source files.
- Ignore-file support via `braincraft.IgnoreFile`, backed by a bundled `fm_ignore` file
  bootstrapped into `FORK_METER_CONFIG_DIR` (editable like `logging.ini`).
- `fork-meter` now exits with status code `1` when any function exceeds `--max` complexity.
- Live progress indicator showing how many files have been checked during a scan.

## 1.0.0 - 2026-08-21

### Added

- Initial release of fork-meter.
- Command-line interface via `fork-meter` script.
- Cyclomatic complexity measurement by counting decision points and branching paths in source code.
- Logging via `logenrich` with configurable log directory (`FORK_METER_CONFIG_DIR`).
- Configuration directory bootstrapping via `env-dir-bootstrap`.
