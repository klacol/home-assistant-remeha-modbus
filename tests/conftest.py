"""Shared fixtures for the Remeha Modbus integration."""

from contextlib import asynccontextmanager

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.remeha_modbus.const import DOMAIN

from .fake_remeha import ENTRY_DATA, FakeModbusUnit, FakeRemehaModbusClient


@pytest.fixture
def mock_client(monkeypatch):
    """Replace the Remeha client with a fake implementation."""
    import custom_components.remeha_modbus as integration
    import custom_components.remeha_modbus.config_flow as config_flow

    FakeRemehaModbusClient.instances.clear()
    FakeRemehaModbusClient.shared_units.clear()
    FakeRemehaModbusClient.temporary_units.clear()
    FakeRemehaModbusClient.connect_result = True

    def get_unit(hass, entry, params, unit_id):
        unit = FakeModbusUnit(params, unit_id)
        FakeRemehaModbusClient.shared_units.append(unit)
        return unit

    @asynccontextmanager
    async def get_temporary_unit(hass, params, unit_id):
        unit = FakeModbusUnit(params, unit_id)
        FakeRemehaModbusClient.temporary_units.append(unit)
        yield unit

    monkeypatch.setattr(integration, "async_get_unit", get_unit)
    monkeypatch.setattr(config_flow, "async_get_temporary_unit", get_temporary_unit)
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
