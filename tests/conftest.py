"""Shared fixtures."""

import pytest


@pytest.fixture(autouse=True)
def _custom_integrations(enable_custom_integrations, socket_enabled):
    """Load custom_components and allow connections to our own port."""
