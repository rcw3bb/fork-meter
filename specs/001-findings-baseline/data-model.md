# Data Model: Findings Baseline

## Finding (existing `ComplexityResult`)

Unchanged. A finding is a result with `complexity > max_threshold`.

## Function identity

| Field | Type | Notes |
|-------|------|-------|
| `file` | `str` | Relative to the resolved run directory, `/` separators; absolute across drives |
| `class` | `str \| None` | `parent_class`; `None` for top-level functions |
| `name` | `str` | Declared name |

Several findings may share one identity (overloads, same-named nested functions).

## Baseline

A mapping from function identity to a non-empty list of complexity values. The count for an identity
is the length of its list. It may be empty when there are no findings.

Serialized form: [contracts/baseline-file.md](contracts/baseline-file.md). The file holds one entry per
finding (identity and one complexity), so an identity with several findings is repeated.

## BaselineOutcome (new, in `models.py`)

| Field | Type | Notes |
|-------|------|-------|
| `file` | `str` | Baseline path as the user gave it |
| `suppressed` | `int` | Findings covered by the baseline, >= 0 |

## AnalysisResult (extended)

| Member | Type | Notes |
|--------|------|-------|
| `results` | `list[ComplexityResult]` | Reported findings only |
| `baseline` | `BaselineOutcome \| None` | `None` when no baseline was applied |
| `above_threshold` | `int` (property) | `len(results)` plus `baseline.suppressed` |

## Operations

| Operation | Module | Input | Output |
|-----------|--------|-------|--------|
| Build | `baseline.py` | findings, run directory | Baseline |
| Apply | `baseline.py` | findings, Baseline, run directory | reported findings (original order), suppressed count |
| Save | `baseline_file.py` | Baseline, destination | file |
| Load | `baseline_file.py` | file | Baseline, or `BaselineError` |

## Matching rule

For each identity, each baselined value covers at most one current finding whose complexity is not
higher. Current findings are processed from least complex, each taking the smallest adequate value.

| Baselined | Current | Reported |
|-----------|---------|----------|
| 8 | 8 | none |
| 8 | 20 | 20 |
| 8 | 6 | none |
| 10 | 8, 12 | 12 |
| 6 | 6, 6 | one 6 |
| 10, 8 | 9, 9 | one 9 |
| none | 7 | 7 |

## Validation

Parameter rules are in [contracts/cli.md](contracts/cli.md); file rules are in
[contracts/baseline-file.md](contracts/baseline-file.md).
