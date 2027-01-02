"""
Tests for fork_meter.validation.

:author: Ron Webb
:since: 2.0.0
"""

import click
import pytest

from fork_meter.validation import require_non_blank, require_output_name

_CONTEXT = click.Context(click.Command("fork-meter"))
_PARAMETER = click.Option(["--value"])


@pytest.mark.parametrize("name", ["report", "my report.v2", ".hidden"])
def test_valid_output_names_are_accepted(name: str) -> None:
    """A plain file name is returned unchanged."""
    assert require_output_name(_CONTEXT, _PARAMETER, name) == name


@pytest.mark.parametrize(
    "name",
    ["", "  ", ".", "..", "a:b", "a/b", "a\\b", "a?b", "CON", "a\x01b", "report."],
)
def test_invalid_output_names_are_rejected(name: str) -> None:
    """Folder parts, reserved names and invalid characters are rejected."""
    with pytest.raises(click.BadParameter):
        require_output_name(_CONTEXT, _PARAMETER, name)


@pytest.mark.parametrize("value", [None, "reports", (), ("*.py", "*/x/*")])
def test_non_blank_values_are_accepted(value: str | tuple[str, ...] | None) -> None:
    """Missing and non-blank values pass through."""
    assert require_non_blank(_CONTEXT, _PARAMETER, value) == value


@pytest.mark.parametrize("value", ["", "   ", ("*.py", "")])
def test_blank_values_are_rejected(value: str | tuple[str, ...]) -> None:
    """An empty or blank value is rejected."""
    with pytest.raises(click.BadParameter):
        require_non_blank(_CONTEXT, _PARAMETER, value)
