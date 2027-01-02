"""
Click callbacks that reject invalid parameter values.

:author: Ron Webb
:since: 2.0.0
"""

import ntpath
import unicodedata

import click

_INVALID_NAME_CHARACTERS = frozenset('<>:"/\\|?*')


def _is_valid_name(name: str) -> bool:
    """Return ``True`` if *name* is a plain file name on every operating system."""
    return (
        name not in ("", ".", "..")
        and not ntpath.isreserved(name)
        and not any(
            char in _INVALID_NAME_CHARACTERS or unicodedata.category(char) == "Cc"
            for char in name
        )
    )


def require_output_name(ctx: click.Context, param: click.Parameter, value: str) -> str:
    """Reject an output base name that has a folder part or is not a valid file name."""
    if not _is_valid_name(value):
        raise click.BadParameter(
            "must be a file name without a folder part or invalid characters.",
            ctx=ctx,
            param=param,
        )
    return value


def require_non_blank(
    ctx: click.Context, param: click.Parameter, value: str | tuple[str, ...] | None
) -> str | tuple[str, ...] | None:
    """Reject an empty or blank value, including any one of a repeated option."""
    values = value if isinstance(value, tuple) else (value,)
    if any(item is not None and not item.strip() for item in values):
        raise click.BadParameter("must not be empty.", ctx=ctx, param=param)
    return value


def require_json_file(
    ctx: click.Context, param: click.Parameter, value: str | None
) -> str | None:
    """Reject a value that is given but does not name a ``.json`` file."""
    if value is not None and not value.lower().endswith(".json"):
        raise click.BadParameter("must be a .json file path.", ctx=ctx, param=param)
    return value
