# Contract: Baseline File

UTF-8 JSON. A leading byte-order mark is accepted.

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
    },
    {
      "file": "src/service.py",
      "class": "OrderService",
      "name": "submit",
      "complexity": 9
    },
    {
      "file": "src/util.py",
      "class": null,
      "name": "parse",
      "complexity": 12
    }
  ]
}
```

## Rules

| Field | Rule |
|-------|------|
| root | object |
| `format` | exactly `fork-meter-baseline` |
| `format_version` | integer `1` |
| `findings` | array, may be empty |
| `file`, `name` | non-empty string |
| `class` | non-empty string or `null` |
| `complexity` | integer >= 1 |

There is one entry per finding. Functions that share an identity (`file`, `class`, `name`), such as
overloads, have one entry each.

Booleans are not accepted as integers. Unknown extra keys are ignored. Any other violation rejects
the whole file.

## Writing

- Entries are sorted by `file`, `class`, `name`, then `complexity`.
- Two-space indentation and a trailing newline.
- Parent folders are created; an existing file is replaced.
- The destination is left unchanged if writing fails, and no temporary file is left behind.
