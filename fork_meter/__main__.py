"""
Entry point for the fork-meter command-line tool.

:author: Ron Webb
:since: 1.0.0
"""

import dataclasses
import logging
import sys
import time
from collections.abc import Callable, Mapping
from functools import partial
from pathlib import Path

import click
from braincraft import IgnoreFile
from rich.console import Console
from rich.markup import escape
from rich.progress import BarColumn, Progress, TextColumn, TimeElapsedColumn

from . import CONF_DIR, IGNORE_FILE, __version__, baseline_file
from .analyzer import DEFAULT_MAX_THRESHOLD, AnalysisResult, analyze
from .baseline import Baseline, apply_baseline, build_baseline
from .baseline_file import BaselineError
from .config import Config
from .models import BaselineOutcome
from .reporter import html_reporter, json_reporter
from .validation import require_json_file, require_non_blank, require_output_name

_logger = logging.getLogger(__name__)

_PROG_NAME = "fork-meter"
_VERSION_FORMAT = "%(prog)s v%(version)s"

type ReportWriter = Callable[..., Path]
type BaselineLoader = Callable[[Path], Baseline]
type BaselineSaver = Callable[[Baseline, Path], Path]


def _ensure_utf8_streams() -> None:
    """Reconfigure stdout/stderr to UTF-8 so redirected/piped output never raises UnicodeEncodeError."""
    for stream in (sys.stdout, sys.stderr):
        encoding: str = str(getattr(stream, "encoding", None) or "")
        if hasattr(stream, "reconfigure") and encoding.lower() != "utf-8":
            stream.reconfigure(encoding="utf-8", errors="replace")


_ensure_utf8_streams()

_CC_STYLE = {
    (1, 5): "green",
    (6, 10): "yellow",
    (11, 15): "orange3",
    (16, 9999): "red",
}


def _print_banner(console: Console) -> None:
    """Print the tool name and version."""
    name = f"[bold cyan]{_PROG_NAME}[/bold cyan]"
    console.print(
        _VERSION_FORMAT % {"prog": name, "version": __version__}, highlight=False
    )


def _print_elapsed(console: Console, elapsed: float, written: list[Path]) -> None:
    """Print a single-line elapsed status with the paths of the written files."""
    console.print(
        f"[bold cyan]fork-meter[/bold cyan] done in [bold]{elapsed:.2f}s[/bold]"
    )
    for path in written:
        # soft_wrap keeps each path whole, so it can be copied from a log.
        console.print(
            f"  [green]\u2713[/green] {escape(str(path))}", emoji=False, soft_wrap=True
        )


def _load_ignore_file(config: Config) -> IgnoreFile | None:
    """Return the configured :class:`~braincraft.IgnoreFile`, falling back to the bundled default."""
    ignore_path = Path(CONF_DIR) / config.get_ignore_file()
    _logger.debug("Loading ignore file from: %s", ignore_path)
    try:
        return IgnoreFile(ignore_path)
    except FileNotFoundError as exc:
        if ignore_path == Path(IGNORE_FILE):
            _logger.warning("Ignore file unavailable: %s", exc)
            return None
        _logger.warning(
            "Configured ignore file unavailable (%s); falling back to default.", exc
        )
    try:
        return IgnoreFile(Path(IGNORE_FILE))
    except FileNotFoundError as exc:
        _logger.warning("Ignore file unavailable: %s", exc)
        return None


def _read_target_list(list_file: Path) -> list[Path]:
    """Read one target path per line from *list_file*, skipping blanks and ``#`` comments."""
    result: list[Path] = []
    for line in list_file.read_text(encoding="utf-8-sig").splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            result.append(Path(stripped))
    return result


def _build_progress(console: Console) -> Progress:
    """Return a transient :class:`~rich.progress.Progress` for the file-checking status."""
    return Progress(
        TextColumn("[bold cyan]fork-meter[/bold cyan] checking files"),
        BarColumn(),
        TextColumn("{task.completed}/{task.total}"),
        TimeElapsedColumn(),
        console=console,
        transient=True,
    )


def _target_list_error(message: str) -> click.BadParameter:
    """Return the exception for an unusable ``--target-list`` file."""
    return click.BadParameter(message, param_hint="'--target-list'")


def _resolve_targets(paths: tuple[str, ...], target_list: bool) -> tuple[Path, ...]:
    """Return the paths to scan, reading them from a list file when *target_list* is set."""
    if not target_list:
        return tuple(Path(p) for p in paths)
    if len(paths) != 1 or not Path(paths[0]).is_file():
        raise click.UsageError(
            "--target-list requires PATHS to be a single existing file."
        )
    try:
        targets = _read_target_list(Path(paths[0]))
    except (OSError, UnicodeDecodeError) as exc:
        raise _target_list_error("the list cannot be read as UTF-8 text.") from exc
    if not targets:
        raise _target_list_error("the list has no entries.")
    for number, target in enumerate(targets, start=1):
        if not target.exists():
            raise _target_list_error(f"path entry {number} of the list does not exist.")
    return tuple(targets)


def _report_paths(out_dir: Path, name: str, output_format: str) -> dict[str, Path]:
    """Return the report file to write for each requested format."""
    formats = ("json", "html") if output_format == "both" else (output_format,)
    return {kind: out_dir / f"{name}.{kind}" for kind in formats}


def _output_error(path: Path, error: OSError) -> click.ClickException:
    """Return the exit-status-2 exception for a file that cannot be written."""
    failure = click.ClickException(f"Cannot write {path}: {error.strerror or error}")
    failure.exit_code = 2
    return failure


def _write_reports(
    writers: Mapping[str, ReportWriter],
    report_paths: Mapping[str, Path],
    result: AnalysisResult,
) -> list[Path]:
    """Write each requested report and return the written paths."""
    written: list[Path] = []
    for kind, path in report_paths.items():
        try:
            written.append(writers[kind](result, output_path=path))
        except OSError as exc:
            raise _output_error(path, exc) from exc
    return written


def _comparable_path(path: Path) -> str:
    """Return *path* in a form that ignores letter case, as some file systems do."""
    return str(path.resolve()).casefold()


def _reject_report_collision(
    report_paths: Mapping[str, Path], baseline_options: Mapping[str, str | None]
) -> None:
    """Reject a baseline path that is also a report file of this run."""
    reports = {_comparable_path(path) for path in report_paths.values()}
    for option, value in baseline_options.items():
        if value is not None and _comparable_path(Path(value)) in reports:
            raise click.BadParameter(
                "is also a report file of this run.", param_hint=f"'{option}'"
            )


def _load_baseline(load: BaselineLoader, path: str) -> Baseline:
    """Return the baseline at *path*, reporting a bad file as a bad ``--baseline``."""
    _logger.debug("Loading baseline from: %s", path)
    try:
        baseline = load(Path(path))
    except BaselineError as exc:
        raise click.BadParameter(str(exc), param_hint="'--baseline'") from exc
    except OSError as exc:
        raise click.BadParameter(
            f"cannot read the file: {exc.strerror or exc}", param_hint="'--baseline'"
        ) from exc
    _logger.info("Baseline loaded with %d function(s)", len(baseline))
    return baseline


def _filter_by_baseline(
    result: AnalysisResult, baseline: Baseline, path: str
) -> AnalysisResult:
    """Return *result* holding only the findings that *baseline* does not cover."""
    reported, suppressed = apply_baseline(result.results, baseline, Path.cwd())
    _logger.info("Baseline hid %d, reported %d", suppressed, len(reported))
    return dataclasses.replace(
        result, results=reported, baseline=BaselineOutcome(path, suppressed)
    )


def _save_baseline(
    save: BaselineSaver, result: AnalysisResult, destination: Path
) -> Path:
    """Write the baseline that accepts the findings in *result*."""
    baseline = build_baseline(result.results, Path.cwd())
    try:
        written = save(baseline, destination)
    except OSError as exc:
        raise _output_error(destination, exc) from exc
    _logger.info("Baseline written with %d function(s)", len(baseline))
    _logger.debug("Baseline written to: %s", written)
    return written


def _run_analysis(
    console: Console,
    paths: tuple[Path, ...],
    exclude: tuple[str, ...],
    max_threshold: int,
    ignore_file: IgnoreFile | None,
) -> AnalysisResult:
    """Analyze *paths* while showing the file-checking progress."""
    with _build_progress(console) as progress:
        task = progress.add_task("checking", total=None)
        return analyze(
            paths,
            exclude_patterns=exclude,
            max_threshold=max_threshold,
            ignore_file=ignore_file,
            on_progress=lambda done, total: progress.update(
                task, completed=done, total=total
            ),
        )


@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.argument("paths", nargs=-1, required=True, type=click.Path(exists=True))
@click.option(
    "--max",
    "max_threshold",
    default=DEFAULT_MAX_THRESHOLD,
    show_default=True,
    type=click.IntRange(min=0),
    metavar="INT",
    help="Report functions with complexity strictly above this value.",
)
@click.option(
    "--output",
    "output_name",
    default="fork-meter-output",
    show_default=True,
    callback=require_output_name,
    metavar="NAME",
    help="Base name for output files (no extension).",
)
@click.option(
    "--output-dir",
    default=None,
    type=click.Path(file_okay=False),
    callback=require_non_blank,
    metavar="DIR",
    help="Directory for output files. Defaults to <cwd>/reports.",
)
@click.option(
    "--format",
    "output_format",
    default="json",
    type=click.Choice(["json", "html", "both"], case_sensitive=False),
    show_default=True,
    help="Output format.",
)
@click.option(
    "--exclude",
    multiple=True,
    callback=require_non_blank,
    metavar="PATTERN",
    help="Glob pattern to exclude from scanning (repeatable).",
)
@click.option(
    "--target-list",
    "target_list",
    is_flag=True,
    default=False,
    help=(
        "Treat PATHS as a single existing file listing target paths (files "
        "and/or directories), one per line, instead of separate arguments. "
        "Blank lines and lines starting with '#' are skipped."
    ),
)
@click.option(
    "--write-baseline",
    type=click.Path(dir_okay=False),
    callback=require_json_file,
    metavar="FILE",
    help="Record the current findings in a .json baseline file.",
)
@click.option(
    "--baseline",
    "baseline_path",
    type=click.Path(exists=True, dir_okay=False),
    metavar="FILE",
    help="Report only findings that this baseline file does not cover.",
)
@click.version_option(
    version=__version__, prog_name=_PROG_NAME, message=_VERSION_FORMAT
)
def main(  # pylint: disable=too-many-arguments,too-many-positional-arguments,too-many-locals
    paths: tuple[str, ...],
    max_threshold: int,
    output_name: str,
    output_dir: str | None,
    output_format: str,
    exclude: tuple[str, ...],
    target_list: bool,
    write_baseline: str | None,
    baseline_path: str | None,
) -> None:
    """Measure cyclomatic complexity of source code.

    PATH arguments may be files or directories; directories are scanned recursively.
    Only functions with complexity strictly above --max are included in the report,
    which is JSON unless --format says otherwise.
    With --target-list, PATHS must be a single file listing targets, one per line.
    With --baseline, only findings beyond the baseline are reported and fail the run.

    Exit status: 0 no reported findings, 1 reported findings, 2 invalid input or
    unwritable output.
    """
    _logger.info("fork-meter started")
    if write_baseline is not None and baseline_path is not None:
        raise click.UsageError(
            "--write-baseline and --baseline cannot be used together."
        )
    console = Console()
    config = Config()

    resolved_paths = _resolve_targets(paths, target_list)
    out_dir = Path(output_dir) if output_dir else Path.cwd() / "reports"
    report_paths = _report_paths(out_dir, output_name, output_format)
    _reject_report_collision(
        report_paths,
        {"--write-baseline": write_baseline, "--baseline": baseline_path},
    )
    baseline = (
        None
        if baseline_path is None
        else _load_baseline(baseline_file.load, baseline_path)
    )
    writers: dict[str, ReportWriter] = {
        "json": partial(
            json_reporter.write,
            scan_paths=[str(p) for p in resolved_paths],
            max_threshold=max_threshold,
        ),
        "html": partial(html_reporter.write, max_threshold=max_threshold),
    }

    _print_banner(console)
    start = time.monotonic()
    result = _run_analysis(
        console, resolved_paths, exclude, max_threshold, _load_ignore_file(config)
    )
    if baseline is not None:
        result = _filter_by_baseline(result, baseline, baseline_path)
    written = _write_reports(writers, report_paths, result)
    if write_baseline is not None:
        written.append(_save_baseline(baseline_file.save, result, Path(write_baseline)))

    _print_elapsed(console, time.monotonic() - start, written)

    if result.results:
        sys.exit(1)


if __name__ == "__main__":
    main()  # pylint: disable=no-value-for-parameter
