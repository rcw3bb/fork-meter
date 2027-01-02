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
      "count": 2,
      "complexities": [7, 9]
    },
    {
      "file": "src/util.py",
      "class": null,
      "name": "parse",
      "count": 1,
      "complexities": [12]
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
| `complexities` | non-empty array of integers, each >= 1 |
| `count` | integer equal to the length of `complexities` |
| identity (`file`, `class`, `name`) | unique in `findings` |

Booleans are not accepted as integers. Unknown extra keys are ignored. Any other violation rejects
the whole file.

## Writing

- Entries are sorted by `file`, `class`, `name`; complexities ascending.
- Two-space indentation and a trailing newline.
- Parent folders are created; an existing file is replaced.
- The destination is left unchanged if writing fails, and no temporary file is left behind.
