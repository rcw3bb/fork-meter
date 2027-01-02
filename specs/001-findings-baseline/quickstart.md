# Quickstart: Validate the Findings Baseline

Run these after implementation. Details are in [contracts/cli.md](contracts/cli.md),
[contracts/reports.md](contracts/reports.md) and [data-model.md](data-model.md).

## Setup

From the repository root, in PowerShell 7.3 or later (needed to pass empty arguments):

```powershell
poetry install
$repo = (Get-Location).Path
$demo = Join-Path $env:TEMP "fm-demo"
New-Item -ItemType Directory -Force "$demo\src" | Out-Null
$branches = (1..6 | ForEach-Object { "    if a == $($_):`n        pass" }) -join "`n"
Set-Content "$demo\src\a.py" "def old(a):`n$branches"
Push-Location $demo
function fm { poetry -P $repo run fork-meter @args; "exit=$LASTEXITCODE" }
```

`old` has complexity 7.

## Scenarios

| # | Step | Expected |
|---|------|----------|
| 1 | `fm src` | Banner, JSON report only, `max_threshold` 5, exit 1 |
| 2 | `fm src --write-baseline baseline.json` | Baseline lists `src/a.py` / `old` with complexity 7, exit 1 |
| 3 | `fm src --baseline baseline.json` | `results` empty, `suppressed` 1, exit 0 |
| 4 | Add a function (below), then step 3 | Only `new` reported, exit 1 |
| 5 | Make `old` more complex (below), then step 3 | `old` reported with complexity 8, exit 1 |
| 6 | `fm src --baseline baseline.json --format html` | Baseline status line and cards in the HTML report |
| 7 | `Set-Content src\notes.txt hello`, then `fm src` | `files_scanned` stays 1 |
| 8 | Step 2, then copy the folder (below), then step 3 | `results` empty in the copy, exit 0 |

```powershell
# Step 4
Add-Content src\a.py "`ndef new(a):`n$branches"

# Step 5
Set-Content src\a.py "def old(a):`n$branches`n    if a:`n        pass"

# Step 8
Copy-Item $demo "$demo-copy" -Recurse; Set-Location "$demo-copy"
```

## Invalid input

Each command must exit 2, name the parameter and write nothing:

```powershell
fm src --max -1
fm src --output "a:b"
fm src --exclude ""
fm src --write-baseline baseline.txt
fm src --write-baseline x.json --baseline baseline.json
fm src --baseline reports\fork-meter-output.json --output other
```

## Cleanup

```powershell
Pop-Location
Remove-Item -Recurse -Force $demo, "$demo-copy"
```

## Quality gates

```powershell
poetry run black fork_meter; poetry run pylint fork_meter
poetry run pytest --cov=fork_meter tests --cov-report html
```
