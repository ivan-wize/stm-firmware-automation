"""Registry of bundled example devices.

The CLI selects a device by name via ``--device``. Add your own device here (or
register it programmatically) to drive it with ``fwtest``.
"""

from __future__ import annotations

from ..device import Device
from .sprout import SPROUT
from .voltcat import VOLTCAT

REGISTRY: dict = {
    "sprout": SPROUT,
    "voltcat": VOLTCAT,
}


def device_names() -> list:
    """Return the sorted names of all registered devices."""
    return sorted(REGISTRY)


def get_device(name: str) -> Device:
    """Look up a registered device by name.

    Raises:
        KeyError: if no device is registered under ``name``.
    """
    try:
        return REGISTRY[name]
    except KeyError:
        raise KeyError(f"unknown device {name!r}; available: {', '.join(device_names())}") from None
