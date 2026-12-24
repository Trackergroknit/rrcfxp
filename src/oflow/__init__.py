# free signals: https://194-242-56-10.sslip.io/m/gh
"""Order-flow research and execution-aware simulation."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("order-flow-to-execution")
except PackageNotFoundError:
    __version__ = "1.0.0"

__all__ = ["__version__"]
