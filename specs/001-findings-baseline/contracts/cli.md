# Contract: Command Line

```
fork-meter [OPTIONS] PATHS...
```

## Parameters

| Parameter | Default | Rejected when | How |
|-----------|---------|---------------|-----|
| `PATHS` | required | a path does not exist | existing click check |
| `--max INT` | `5` | not a whole number, or below 0 | `click.IntRange(min=0)` |
| `--output NAME` | `fork-meter-output` | empty, `.`, `..`, reserved, or has `<>:"/\|?*` or control characters | callback |
| `--output-dir DIR` | `<cwd>/reports` | empty, or an existing file | `click.Path(file_okay=False)` and callback |
| `--format` | `json` | not `json`, `html` or `both` | existing click choice |
| `--exclude PATTERN` | none | empty or blank (repeatable) | callback |
| `--target-list` | off | `PATHS` is not one file; not readable UTF-8; no entries; an entry does not exist | CLI check; a byte-order mark is accepted |
| `--write-baseline FILE` | none | empty, a folder, or not ending `.json` (any case) | `click.Path(dir_okay=False)` and callback |
| `--baseline FILE` | none | missing, a folder, unreadable or malformed | `click.Path(exists=True, dir_okay=False)` and loader |
| `--version`, `-h`, `--help` | | same parameters; no banner | |

Combinations that are rejected:

- `--write-baseline` with `--baseline`.
- `--write-baseline` or `--baseline` resolving to a report file that this run would write.

Relative `--target-list` entries resolve from the run directory, as today.

## Order of a run

1. Parse and validate parameters and combinations; load the baseline. Nothing is written on failure.
2. Print the banner.
3. Discover supported files and analyse them.
4. Apply the baseline, or build one.
5. Write reports, then the new baseline.
6. Print the summary, listing every file written.

## Exit status

| Status | Meaning |
|--------|---------|
| 0 | No reported findings |
| 1 | At least one reported finding, including on a `--write-baseline` run |
| 2 | Invalid input, or a report or baseline could not be written |

## Messages

Errors name the parameter, for example:

```text
Error: Invalid value for '--max': -1 is not in the range x>=0.
Error: --write-baseline and --baseline cannot be used together.
Error: Invalid value for '--baseline': not a fork-meter baseline file.
```

Messages never include file contents or a traceback.

## Console output

```text
fork-meter v2.0.0
fork-meter done in 0.08s
  ✓ C:\project\reports\fork-meter-output.json
  ✓ C:\project\baseline.json
```

The progress indicator appears between the banner and the summary, as today.
