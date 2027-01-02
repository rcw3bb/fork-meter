# Contract: Report Additions

All existing fields and elements stay.

## JSON

A new top-level `baseline` object is always present.

```json
{
  "max_threshold": 5,
  "baseline": {
    "applied": true,
    "file": "baseline.json",
    "suppressed": 12,
    "reported": 1
  },
  "summary": {
    "files_scanned": 20,
    "functions_analyzed": 85,
    "above_threshold": 13
  },
  "results": []
}
```

(Other existing top-level fields are omitted here, and `results` is shortened.)

| Case | `applied` | `file` | `suppressed` | `reported` |
|------|-----------|--------|--------------|------------|
| With `--baseline` | `true` | path as given | findings hidden | length of `results` |
| Without | `false` | `null` | `0` | length of `results` |

`summary.above_threshold` always equals `suppressed + reported`.

## HTML

| Element | Without baseline | With baseline |
|---------|------------------|---------------|
| Status line under the title | `No baseline applied` | Highlighted `Baseline applied: FILE`, with hidden and reported numbers |
| "Above Threshold" card | all findings | all findings |
| Extra cards | none | `Hidden by Baseline`, `Reported` |
| Table | all findings | reported findings |
| Empty message | unchanged | `No findings exceed the baseline.` |

The baseline path is HTML-escaped.
