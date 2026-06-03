"""Shared fixtures.

The package lives at the repo root (flat layout) and pytest's ``pythonpath = ["."]``
(see pyproject.toml) makes ``import fwtest`` work with no install.
"""

import pytest
from fwtest import DeviceClient, LoopbackTransport
from fwtest.devices import get_device


@pytest.fixture
def device():
    """The default device used by the Sprout-specific behaviour tests."""
    return get_device("sprout")


@pytest.fixture
def spec(device):
    return device.spec


@pytest.fixture
def client(device):
    return DeviceClient(LoopbackTransport(device.make_simulator()), device.spec)
