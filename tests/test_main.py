"""Tests for the fork_meter CLI entry point."""

import json
import shutil
import subprocess
import sys
from importlib.metadata import PackageNotFoundError
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from click.testing import CliRunner, Result

import fork_meter
from fork_meter.__main__ import (
    _ensure_utf8_streams,
    _load_ignore_file,
    _read_target_list,
    main,
)

_FORK_METER_EXE = shutil.which("fork-meter")


@pytest.fixture
def target_path(tmp_path):
    """Return a temporary directory containing a single low-complexity Python file."""
    (tmp_path / "sample.py").write_bytes(b"def foo():\n    return 1\n")
    return tmp_path


def test_help_exits_zero():
    result = CliRunner().invoke(main, ["--help"])
    assert result.exit_code == 0


def test_version_exits_zero():
    result = CliRunner().invoke(main, ["--version"])
    assert result.exit_code == 0


def test_basic_scan_json(tmp_path):
    (tmp_path / "sample.py").write_bytes(b"def foo():\n    return 1\n")
    result = CliRunner().invoke(
        main,
        [
            str(tmp_path),
            "--format",
            "json",
            "--output-dir",
            str(tmp_path),
            "--max",
            "0",
        ],
    )
    assert result.exit_code == 1
    assert (tmp_path / "fork-meter-output.json").exists()


def test_basic_scan_html(tmp_path):
    (tmp_path / "sample.py").write_bytes(b"def foo():\n    return 1\n")
    result = CliRunner().invoke(
        main,
        [
            str(tmp_path),
            "--format",
            "html",
            "--output-dir",
            str(tmp_path),
            "--max",
            "0",
        ],
    )
    assert result.exit_code == 1
    assert (tmp_path / "fork-meter-output.html").exists()


def test_no_results_above_threshold(tmp_path):
    (tmp_path / "sample.py").write_bytes(b"def foo():\n    return 1\n")
    result = CliRunner().invoke(
        main,
        [
            str(tmp_path),
            "--format",
            "json",
            "--output-dir",
            str(tmp_path),
            "--max",
            "100",
        ],
    )
    assert result.exit_code == 0


def test_custom_output_name(tmp_path):
    (tmp_path / "a.py").write_bytes(b"def foo():\n    pass\n")
    CliRunner().invoke(
        main,
        [
            str(tmp_path),
            "--format",
            "json",
            "--output-dir",
            str(tmp_path),
            "--output",
            "my-report",
        ],
    )
    assert (tmp_path / "my-report.json").exists()


def test_exit_code_zero_when_clean(tmp_path):
    (tmp_path / "sample.py").write_bytes(b"def foo():\n    return 1\n")
    result = CliRunner().invoke(
        main,
        [str(tmp_path), "--format", "json", "--output-dir", str(tmp_path)],
    )
    assert result.exit_code == 0


def test_exit_code_one_when_complex_block_found(tmp_path):
    source = "def foo(a):\n" + "".join(
        f"    if a == {i}:\n        pass\n" for i in range(15)
    )
    (tmp_path / "complex.py").write_bytes(source.encode("utf-8"))
    result = CliRunner().invoke(
        main,
        [str(tmp_path), "--format", "json", "--output-dir", str(tmp_path)],
    )
    assert result.exit_code == 1


def _config_for(ignore_file: str) -> MagicMock:
    """Return a config that names *ignore_file*."""
    config = MagicMock()
    config.get_ignore_file.return_value = ignore_file
    return config


def test_load_ignore_file_returns_ignore_file() -> None:
    """The configured ignore file is loaded."""
    ignore_file = _load_ignore_file(_config_for("fm_ignore"))
    assert ignore_file is not None


def test_load_ignore_file_missing_returns_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Without any ignore file, none is used."""
    monkeypatch.setattr("fork_meter.__main__.IGNORE_FILE", "/does/not/exist/.fm_ignore")
    assert _load_ignore_file(_config_for("missing.ignore")) is None


def test_load_ignore_file_falls_back_to_default_when_custom_missing(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A missing custom ignore file falls back to the bundled one."""
    with caplog.at_level("WARNING"):
        ignore_file = _load_ignore_file(_config_for("missing.ignore"))
    assert ignore_file is not None
    assert "falling back to default" in caplog.text


def test_version_is_unknown_without_package_metadata(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The version falls back when the package is not installed."""

    def _missing(name: str) -> None:
        """Fail the way ``version`` does for an unknown package."""
        raise PackageNotFoundError(name)

    monkeypatch.setattr("fork_meter.version", _missing)
    assert fork_meter._read_version() == "unknown"


def test_unwritable_report_exits_two(target_path: Path) -> None:
    """A report that cannot be written is not mistaken for findings."""
    result = CliRunner().invoke(
        main, [str(target_path), "--output-dir", str(target_path / "sample.py" / "out")]
    )
    assert result.exit_code == 2
    assert "Cannot write" in result.output
    assert "Traceback" not in result.output


def test_read_target_list_parses_one_path_per_line(tmp_path):
    list_file = tmp_path / "targets.txt"
    list_file.write_text("src\nlib\ntests\n", encoding="utf-8")

    result = _read_target_list(list_file)

    assert result == [Path("src"), Path("lib"), Path("tests")]


def test_read_target_list_skips_blank_and_comment_lines(tmp_path):
    list_file = tmp_path / "targets.txt"
    list_file.write_text("src\n\n# a comment\n  \nlib\n", encoding="utf-8")

    result = _read_target_list(list_file)

    assert result == [Path("src"), Path("lib")]


def test_main_target_list_scans_listed_targets(tmp_path):
    sample_file = tmp_path / "code.py"
    sample_file.write_bytes(b"def foo():\n    return 1\n")
    list_file = tmp_path / "targets.txt"
    list_file.write_text(f"{sample_file}\n", encoding="utf-8")

    result = CliRunner().invoke(
        main,
        [
            str(list_file),
            "--target-list",
            "--format",
            "json",
            "--output-dir",
            str(tmp_path),
        ],
    )

    assert result.exit_code == 0
    assert (tmp_path / "fork-meter-output.json").exists()


def test_main_target_list_rejects_multiple_paths(tmp_path):
    other_dir = tmp_path / "other"
    other_dir.mkdir()

    result = CliRunner().invoke(main, [str(tmp_path), str(other_dir), "--target-list"])

    assert result.exit_code != 0
    assert "--target-list" in result.output


def test_main_target_list_rejects_directory_path(tmp_path):
    result = CliRunner().invoke(main, [str(tmp_path), "--target-list"])

    assert result.exit_code != 0
    assert "--target-list" in result.output


def test_ensure_utf8_streams_reconfigures_non_utf8(monkeypatch):
    fake_stdout = MagicMock(encoding="cp1252")
    fake_stderr = MagicMock(encoding="cp1252")
    monkeypatch.setattr(sys, "stdout", fake_stdout)
    monkeypatch.setattr(sys, "stderr", fake_stderr)

    _ensure_utf8_streams()

    fake_stdout.reconfigure.assert_called_once_with(encoding="utf-8", errors="replace")
    fake_stderr.reconfigure.assert_called_once_with(encoding="utf-8", errors="replace")


def test_ensure_utf8_streams_skips_already_utf8(monkeypatch):
    fake_stdout = MagicMock(encoding="utf-8")
    fake_stderr = MagicMock(encoding="UTF-8")
    monkeypatch.setattr(sys, "stdout", fake_stdout)
    monkeypatch.setattr(sys, "stderr", fake_stderr)

    _ensure_utf8_streams()

    fake_stdout.reconfigure.assert_not_called()
    fake_stderr.reconfigure.assert_not_called()


def test_ensure_utf8_streams_skips_streams_without_reconfigure(monkeypatch):
    class _NoReconfigure:  # pylint: disable=too-few-public-methods
        encoding = "cp1252"

    monkeypatch.setattr(sys, "stdout", _NoReconfigure())
    monkeypatch.setattr(sys, "stderr", _NoReconfigure())

    _ensure_utf8_streams()


def _function(name: str, decisions: int) -> str:
    """Return Python source for a function of complexity ``decisions + 1``."""
    branches = "".join(f"    if a == {i}:\n        pass\n" for i in range(decisions))
    return f"def {name}(a):\n{branches}"


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return a run directory holding ``src/a.py`` with one function of complexity 7."""
    root = tmp_path / "project"
    (root / "src").mkdir(parents=True)
    (root / "src" / "a.py").write_text(_function("old", 6), encoding="utf-8")
    monkeypatch.chdir(root)
    return root


def _run(*args: str) -> Result:
    """Analyse ``src`` with a threshold of 5 and the extra *args*."""
    return CliRunner().invoke(main, ["src", "--max", "5", *args])


def _report(root: Path) -> dict:
    """Return the JSON report written under *root*."""
    report = root / "reports" / "fork-meter-output.json"
    return json.loads(report.read_text(encoding="utf-8"))


def test_write_baseline_records_findings_and_still_fails(project: Path) -> None:
    """Writing a baseline records findings and still exits 1."""
    result = _run("--write-baseline", "baseline.json")

    assert result.exit_code == 1
    assert "baseline.json" in result.output
    (entry,) = json.loads((project / "baseline.json").read_text())["findings"]
    assert (entry["file"], entry["name"]) == ("src/a.py", "old")
    assert entry["complexity"] == 7
    assert len(_report(project)["results"]) == 1


def test_baseline_hides_findings_in_a_copy_of_the_project(
    project: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """A baseline hides the same findings in another copy of the project."""
    _run("--write-baseline", "baseline.json")
    assert _run("--baseline", "baseline.json").exit_code == 0
    copy = tmp_path / "copy"
    shutil.copytree(project, copy)
    monkeypatch.chdir(copy)

    result = _run("--baseline", "baseline.json")

    assert result.exit_code == 0
    report = _report(copy)
    assert report["results"] == []
    assert report["baseline"]["suppressed"] == 1
    assert report["summary"]["above_threshold"] == 1


@pytest.mark.parametrize(
    ("source", "reported"),
    [
        (_function("old", 6) + _function("new", 6), [("new", 7)]),
        (_function("old", 7), [("old", 8)]),
    ],
    ids=["new-function", "more-complex"],
)
def test_baseline_reports_what_exceeds_it(
    project: Path, source: str, reported: list[tuple[str, int]]
) -> None:
    """New and more complex functions are reported."""
    _run("--write-baseline", "baseline.json")
    (project / "src" / "a.py").write_text(source, encoding="utf-8")

    result = _run("--baseline", "baseline.json")

    assert result.exit_code == 1
    assert [(r["name"], r["complexity"]) for r in _report(project)["results"]] == (
        reported
    )


@pytest.mark.parametrize(
    ("args", "named"),
    [
        (["--write-baseline", "x.json", "--baseline", "ok.json"], "--write-baseline"),
        (["--write-baseline", "baseline.txt"], "--write-baseline"),
        (["--write-baseline", ""], "--write-baseline"),
        (["--write-baseline", "src"], "--write-baseline"),
        (["--baseline", "bad.json"], "--baseline"),
        (["--baseline", "missing.json"], "--baseline"),
        (["--write-baseline", "reports/fork-meter-output.json"], "--write-baseline"),
        (["--write-baseline", "reports/Fork-Meter-Output.json"], "--write-baseline"),
        (
            ["--baseline", "ok.json", "--output-dir", ".", "--output", "OK"],
            "--baseline",
        ),
        (
            ["--baseline", "ok.json", "--output-dir", ".", "--output", "ok"],
            "--baseline",
        ),
    ],
)
def test_invalid_baseline_use_exits_two_and_writes_nothing(
    project: Path, args: list[str], named: str
) -> None:
    """Unusable baseline options are rejected before anything is written."""
    (project / "bad.json").write_text("{}", encoding="utf-8")
    (project / "ok.json").write_text(
        '{"format": "fork-meter-baseline", "format_version": 1, "findings": []}',
        encoding="utf-8",
    )
    before = {p: p.read_bytes() for p in project.rglob("*") if p.is_file()}

    result = _run(*args)

    assert result.exit_code == 2
    assert named in result.output
    assert {p: p.read_bytes() for p in project.rglob("*") if p.is_file()} == before


@pytest.mark.parametrize(
    ("args", "named"),
    [
        (["src", "--max", "-1"], "--max"),
        (["src", "--output-dir", ""], "--output-dir"),
        (["src", "--output-dir", "src/a.py"], "--output-dir"),
        (["src", "--exclude", ""], "--exclude"),
        (["src", "--output", "a:b"], "--output"),
        (["src", "--format", "xml"], "--format"),
        (["missing"], "PATHS"),
        (["latin1.txt", "--target-list"], "--target-list"),
        (["empty.txt", "--target-list"], "--target-list"),
        (["absent.txt", "--target-list"], "--target-list"),
    ],
)
def test_invalid_input_exits_two_and_writes_nothing(
    project: Path, args: list[str], named: str
) -> None:
    """Invalid values name the parameter and write nothing."""
    (project / "latin1.txt").write_bytes(b"caf\xe9\n")
    (project / "empty.txt").write_text("# nothing\n\n", encoding="utf-8")
    (project / "absent.txt").write_text("src\nsecret-path\n", encoding="utf-8")
    before = set(project.rglob("*"))

    result = CliRunner().invoke(main, args)

    assert result.exit_code == 2
    assert named in result.output
    assert "secret-path" not in result.output
    assert set(project.rglob("*")) == before


def test_target_list_with_byte_order_mark_scans_every_entry(project: Path) -> None:
    """A byte-order mark does not spoil the first entry."""
    (project / "b.py").write_text(_function("other", 6), encoding="utf-8")
    (project / "targets.txt").write_text("src\nb.py\n", encoding="utf-8-sig")

    result = CliRunner().invoke(main, ["targets.txt", "--target-list", "--max", "5"])

    assert result.exit_code == 1
    assert _report(project)["summary"]["files_scanned"] == 2


def test_only_a_path_uses_the_new_defaults_and_shows_the_banner(
    project: Path,
) -> None:
    """The defaults are threshold 5 and a JSON report, with one banner."""
    (project / "src" / "a.py").write_text(_function("six", 5), encoding="utf-8")

    result = CliRunner().invoke(main, ["src"])

    assert result.exit_code == 1
    assert result.output.count(f"fork-meter v{fork_meter.__version__}") == 1
    report = _report(project)
    assert report["max_threshold"] == 5
    assert [r["complexity"] for r in report["results"]] == [6]
    assert [p.name for p in (project / "reports").iterdir()] == [
        "fork-meter-output.json"
    ]


def test_version_prints_its_line_once() -> None:
    """``--version`` prints only its own line."""
    result = CliRunner().invoke(main, ["--version"])

    assert result.output == f"fork-meter v{fork_meter.__version__}\n"


@pytest.mark.parametrize("args", [["--help"], ["src", "--max", "-1"]])
def test_help_and_rejected_input_show_no_banner(project: Path, args: list[str]) -> None:
    """Only analysis runs show the banner."""
    result = CliRunner().invoke(main, args)

    assert f"fork-meter v{fork_meter.__version__}" not in result.output


@pytest.mark.parametrize(
    ("file_name", "source"),
    [
        ("A.java", "class A { void (int a) { if (a>0) {} } }"),
        ("A.cs", "class A { void (int a) { if (a>0) {} } }"),
    ],
)
def test_baseline_written_from_broken_source_loads(
    project: Path, file_name: str, source: str
) -> None:
    """A function whose name parses as empty does not produce an unloadable baseline."""
    (project / "src" / file_name).write_text(source, encoding="utf-8")
    CliRunner().invoke(main, ["src", "--max", "0", "--write-baseline", "b.json"])

    result = CliRunner().invoke(main, ["src", "--max", "0", "--baseline", "b.json"])

    assert result.exit_code == 0


def test_summary_shows_bracketed_names_literally(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A path is printed as it is, on one line, however narrow the console."""
    monkeypatch.setenv("COLUMNS", "20")

    result = CliRunner().invoke(main, ["src", "--output", "[bold]", "--max", "100"])

    assert str((project / "reports" / "[bold].json").resolve()) in result.output


def test_unwritable_baseline_exits_two(project: Path) -> None:
    """A baseline that cannot be written is not mistaken for findings."""
    result = _run("--write-baseline", "src/a.py/baseline.json")

    assert result.exit_code == 2
    assert "Cannot write" in result.output


@pytest.mark.skipif(
    _FORK_METER_EXE is None, reason="fork-meter console script not found on PATH"
)
def test_cli_subprocess_help_exits_zero():
    result = subprocess.run(
        [_FORK_METER_EXE, "--help"], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0


@pytest.mark.skipif(
    _FORK_METER_EXE is None, reason="fork-meter console script not found on PATH"
)
def test_cli_subprocess_exits_zero_when_clean(target_path):
    result = subprocess.run(
        [
            _FORK_METER_EXE,
            str(target_path),
            "--format",
            "json",
            "--output-dir",
            str(target_path),
            "--max",
            "10",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0
    assert "Traceback" not in result.stderr
    assert (target_path / "fork-meter-output.json").exists()


@pytest.mark.skipif(
    _FORK_METER_EXE is None, reason="fork-meter console script not found on PATH"
)
def test_cli_subprocess_exits_one_when_complex(target_path):
    result = subprocess.run(
        [
            _FORK_METER_EXE,
            str(target_path),
            "--format",
            "json",
            "--output-dir",
            str(target_path),
            "--max",
            "0",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert "Traceback" not in result.stderr
    assert "UnicodeEncodeError" not in result.stderr
    assert (target_path / "fork-meter-output.json").exists()
