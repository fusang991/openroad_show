"""OpenROAD PPA Dashboard - parse OpenROAD reports and render HTML dashboard."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("orpt")
except PackageNotFoundError:
    __version__ = "0.3.0"
