"""Shared fixtures for the Remeha Modbus integration."""

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.remeha_modbus.const import DOMAIN

from .fake_remeha import ENTRY_DATA, FakeRemehaModbusClient


@pytest.fixture
def mock_client(monkeypatch):
    """Replace the Remeha client with a fake implementation."""
    import custom_components.remeha_modbus as integration
    import custom_components.remeha_modbus.config_flow as config_flow

    FakeRemehaModbusClient.instances.clear()
    FakeRemehaModbusClient.connect_result = True
    monkeypatch.setattr(integration, "RemehaModbusClient", FakeRemehaModbusClient)
    monkeypatch.setattr(config_flow, "RemehaModbusClient", FakeRemehaModbusClient)
    return FakeRemehaModbusClient


@pytest.fixture
async def setup_entry(hass, mock_client):
    """Set up the integration with a fake Remeha client."""
    entry = MockConfigEntry(domain=DOMAIN, data=dict(ENTRY_DATA))
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
