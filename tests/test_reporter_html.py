"""Tests for fork_meter.reporter.html_reporter."""

from pathlib import Path

from fork_meter.analyzer import AnalysisResult
from fork_meter.models import BaselineOutcome, ComplexityResult
from fork_meter.reporter import html_reporter


def _result(complexity: int = 12) -> ComplexityResult:
    return ComplexityResult(
        "app.py", "Python", "function", "process", None, 1, 20, complexity
    )


def test_write_creates_file(tmp_path):
    out = tmp_path / "report.html"
    html_reporter.write(AnalysisResult(1, 1, [_result()]), 10, out)
    assert out.exists()


def test_write_contains_title(tmp_path):
    out = tmp_path / "r.html"
    html_reporter.write(AnalysisResult(1, 1, []), 10, out)
    content = out.read_text(encoding="utf-8")
    assert "fork-meter" in content


def test_write_shows_function_name(tmp_path):
    out = tmp_path / "r.html"
    res = ComplexityResult("a.py", "Python", "function", "my_func", None, 1, 10, 15)
    html_reporter.write(AnalysisResult(1, 1, [res]), 10, out)
    assert "my_func" in out.read_text(encoding="utf-8")


def test_write_empty_results_no_table(tmp_path):
    out = tmp_path / "r.html"
    html_reporter.write(AnalysisResult(2, 5, []), 10, out)
    content = out.read_text(encoding="utf-8")
    assert "<table" not in content
    assert "No functions exceed" in content


def test_write_creates_parent_directories(tmp_path):
    out = tmp_path / "sub" / "dir" / "report.html"
    html_reporter.write(AnalysisResult(0, 0, []), 10, out)
    assert out.exists()


def test_write_returns_resolved_path(tmp_path):
    out = tmp_path / "report.html"
    returned = html_reporter.write(AnalysisResult(0, 0, []), 10, out)
    assert isinstance(returned, Path)
    assert returned.is_absolute()


def _render(tmp_path: Path, analysis: AnalysisResult) -> str:
    """Return the HTML report for *analysis*."""
    out = tmp_path / "r.html"
    html_reporter.write(analysis, 5, out)
    return out.read_text(encoding="utf-8")


def test_write_states_that_no_baseline_was_applied(tmp_path: Path) -> None:
    """A run without a baseline says so."""
    content = _render(tmp_path, AnalysisResult(1, 1, [_result()]))

    assert "No baseline applied" in content
    assert "Hidden by Baseline" not in content


def test_write_shows_baseline_status_and_cards(tmp_path: Path) -> None:
    """A run with a baseline shows its file and counts, escaped."""
    analysis = AnalysisResult(
        1, 20, [_result()], baseline=BaselineOutcome("<base>.json", 12)
    )

    content = _render(tmp_path, analysis)

    assert "Baseline applied: <strong>&lt;base&gt;.json</strong>" in content
    assert "<base>.json" not in content
    assert "12 hidden, 1 reported" in content
    assert "Hidden by Baseline" in content
    assert '<div class="value">13</div>' in content
    assert "No baseline applied" not in content


def test_write_shows_baseline_empty_message(tmp_path: Path) -> None:
    """Nothing beyond the baseline has its own message."""
    analysis = AnalysisResult(1, 1, [], baseline=BaselineOutcome("b.json", 1))

    content = _render(tmp_path, analysis)

    assert "No findings exceed the baseline." in content
    assert "No functions exceed" not in content


def test_write_escapes_unpaired_surrogates_in_paths(tmp_path: Path) -> None:
    """A path that cannot be encoded as UTF-8 is escaped, not a reason to fail."""
    finding = ComplexityResult("a\udc80.py", "Python", "function", "f", None, 1, 2, 12)

    content = _render(tmp_path, AnalysisResult(1, 1, [finding]))

    assert "a\\udc80.py" in content


def test_write_threshold_in_output(tmp_path):
    out = tmp_path / "r.html"
    html_reporter.write(AnalysisResult(1, 5, []), 7, out)
    # Jinja2 autoescape renders '>' as '&gt;' inside {{ }} variables.
    assert "&gt; 7" in out.read_text(encoding="utf-8")
