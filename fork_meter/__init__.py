"""
fork_meter package.

A command-line tool that measures cyclomatic complexity by counting
decision points and branching paths in source code.

:author: Ron Webb
:since: 1.0.0
"""

from importlib.metadata import PackageNotFoundError, version

from env_dir_bootstrap import EnvDirBootstrap
from logenrich import setup_logger


def _read_version() -> str:
    """Return the installed package version, or ``unknown`` without package metadata."""
    try:
        return version("fork-meter")
    except PackageNotFoundError:
        return "unknown"


__version__ = _read_version()

_bootstrapper = EnvDirBootstrap(
    env_var="FORK_METER_CONFIG_DIR",
    resources=["logging.ini", "fm_ignore", "config.ini"],
    package="fork_meter",
)

_bootstrapper.setup()

CONF_DIR = str(_bootstrapper.get_dir())
IGNORE_FILE = str(_bootstrapper.resolve("fm_ignore"))

setup_logger("fork_meter", conf_dir=CONF_DIR)
