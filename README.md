# fork-meter

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/rcw3bb/fork-meter/blob/main/LICENSE) [![Version](https://img.shields.io/badge/Version-2.0.0-green.svg)](https://github.com/rcw3bb/fork-meter/blob/main/CHANGELOG.md) [![Python](https://img.shields.io/badge/Python-3.14%2B-blue)](https://www.python.org/) [![PyPI](https://img.shields.io/badge/PyPI-fork--meter-orange)](https://pypi.org/project/fork-meter/)

A command-line tool that measures cyclomatic complexity by counting decision points and branching paths in source code.

## Requirements

- Python `>=3.14`

## Installation

```bash
pip install fork-meter
```

## Supported Languages

| Language | Grammar |
|----------|---------|
| Python | tree-sitter-python |
| JavaScript | tree-sitter-javascript |
| TypeScript | tree-sitter-typescript |
| Java | tree-sitter-java |
| Go | tree-sitter-go |
| Gosu | tree-sitter-gosu |
| C | tree-sitter-c |
| C++ | tree-sitter-cpp |
| C# | tree-sitter-c-sharp |
| Rust | tree-sitter-rust |
| Kotlin | tree-sitter-kotlin |
| Scala | tree-sitter-scala |

## Usage

```
fork-meter [OPTIONS] PATHS...
```

`PATHS` may be files or directories; directories are scanned recursively. Only files of a
supported language are processed.

### Options

| Option | Default | Description |
|--------|---------|-------------|
| `--max INT` | `5` | Report functions with complexity strictly above this value (0 or greater) |
| `--output NAME` | `fork-meter-output` | Base name for output files (no folder part or extension) |
| `--output-dir DIR` | `<cwd>/reports` | Directory for output files |
| `--format [json\|html\|both]` | `json` | Output format |
| `--exclude PATTERN` | — | Glob pattern to exclude from scanning (repeatable) |
| `--target-list` | `false` | Treat `PATHS` as a single existing file listing target paths (files and/or directories), one per line, instead of separate arguments |
| `--write-baseline FILE` | — | Record the current findings in a `.json` baseline file |
| `--baseline FILE` | — | Report only findings that the baseline file does not cover |
| `--version` | | Show version and exit |
| `-h, --help` | | Show help and exit |

### Example

```bash
# Scan a project, flag anything above complexity 10, write HTML only
fork-meter src/ --max 10 --format html --exclude "**/*_test.py"
```

### Baseline

A baseline lets you adopt `fork-meter` on existing code: record today's findings once, then fail
only on what goes beyond them.

```bash
fork-meter src/ --write-baseline fork-meter-baseline.json   # exits 1 while there are findings
fork-meter src/ --baseline fork-meter-baseline.json         # exits 0 until something gets worse
```

- A function is identified by its file, class and name. Line numbers do not matter.
- Each recorded finding covers at most one current finding of the same function that is not more
  complex. New findings, and functions that became more complex, are reported.
- A renamed or moved file or class counts as new.
- File paths are stored relative to the directory you run `fork-meter` from, so run it from the
  same place (for example, the project root).
- `--write-baseline` and `--baseline` cannot be used together.
- The JSON and HTML reports state whether a baseline was applied and how many findings it hid.

The baseline is a UTF-8 JSON file that you can keep under version control:

```json
{
  "format": "fork-meter-baseline",
  "format_version": 1,
  "findings": [
    {
      "file": "src/service.py",
      "class": "OrderService",
      "name": "submit",
      "complexity": 7
    }
  ]
}
```

`class` is `null` for top-level functions. Functions that share a file, class and name, such as
overloads, have one entry each.

### Target List

Use `--target-list` to scan targets listed in a file instead of passing them as separate
arguments. `PATHS` must then be a single existing file, one target per line; blank lines
and lines starting with `#` are skipped. The file must be UTF-8 and list at least one path, and
every listed path must exist.

```bash
# targets.txt:
#   src/
#   lib/utils.py
fork-meter targets.txt --target-list
```

Each run starts with a version banner. While scanning, a live progress indicator shows how many
files have been checked:

```
fork-meter v2.0.0
fork-meter checking files ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━ 42/120 0:00:03
```

Once done, the indicator is replaced by the final summary:

```
fork-meter v2.0.0
fork-meter done in 0.08s
  ✓ reports/fork-meter-output.json
```

### Validation and Exit Status

Invalid values are rejected before any file is analysed, with a message naming the parameter, and
nothing is written.

| Status | Meaning |
|--------|---------|
| `0` | No reported findings |
| `1` | At least one reported finding, including on a `--write-baseline` run |
| `2` | Invalid input, or a report or baseline could not be written |

## Complexity Scale

| Range | Colour | Risk |
|-------|--------|------|
| 1 – 5 | 🟢 Green | Low |
| 6 – 10 | 🟡 Yellow | Moderate |
| 11 – 15 | 🟠 Orange | High |
| 16 + | 🔴 Red | Critical |

## Output Formats

- **HTML** — self-contained interactive report with a sortable complexity table.
- **JSON** — machine-readable report suitable for CI integration.

## Configuration

`fork-meter` bootstraps its log/config directory automatically, including a default `fm_ignore` file
(gitignore-style patterns) used to skip matching files during a scan. Override the location with:

```bash
export FORK_METER_CONFIG_DIR=/path/to/dir
```

A `config.ini` file is also bootstrapped into that directory. Its `[override]` section lets you
rename the ignore file `fork-meter` reads, in case you want to reuse an existing gitignore-style
file under a different name:

```ini
[override]
ignore-file = fm_ignore
```

If the configured file is missing, `fork-meter` logs a warning and falls back to the bundled
`fm_ignore` file.

## Development

### Setup

```bash
poetry install
```

### Format and Lint

```bash
poetry run black fork_meter; poetry run pylint fork_meter
```

### Run Tests with Coverage

```bash
poetry run pytest --cov=fork_meter tests --cov-report html
```

## [Changelog](https://github.com/rcw3bb/fork-meter/blob/main/CHANGELOG.md)

## License

This project is licensed under the MIT License — see the [LICENSE](https://github.com/rcw3bb/fork-meter/blob/main/LICENSE) file for details.
