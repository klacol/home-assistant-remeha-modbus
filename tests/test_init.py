"""Tests for setup and unload of the Remeha Modbus integration."""

from homeassistant.config_entries import ConfigEntryState

from custom_components.remeha_modbus.const import DOMAIN


async def test_setup_and_unload_entry(hass, setup_entry, mock_client):
    """Test that a config entry is loaded, identified and unloaded."""
    assert setup_entry.state is ConfigEntryState.LOADED
    assert hass.data[DOMAIN]["model"] == "Remeha Quinta Ace 65 S-Control"

    client = mock_client.instances[-1]
    assert client.calls["read_device_info"] == 1
    assert client.calls["read_all_sensors"] == 1
    assert client.calls["read_zone"] == 4
    assert client.connected is True

    assert await hass.config_entries.async_unload(setup_entry.entry_id)
    await hass.async_block_till_done()
    assert setup_entry.state is ConfigEntryState.NOT_LOADED
    assert client.disconnected is True
    assert client.connected is False
