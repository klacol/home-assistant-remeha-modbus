"""Tests for the Remeha Modbus config and options flows."""

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant.common import MockConfigEntry

from custom_components.remeha_modbus.const import (
    CONF_HOST,
    CONF_PORT,
    CONF_SLAVE_ID,
    DOMAIN,
)

from .fake_remeha import ENTRY_DATA


async def _start_user_flow(hass):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )


async def test_user_flow_creates_entry(hass, mock_client):
    """Test a successful user configuration flow."""
    result = await _start_user_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=dict(ENTRY_DATA)
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == ENTRY_DATA["name"]
    assert result["data"] == ENTRY_DATA
    unit = mock_client.temporary_units[-1]
    assert unit.params.host == ENTRY_DATA[CONF_HOST]
    assert unit.params.port == ENTRY_DATA[CONF_PORT]
    assert unit.unit_id == ENTRY_DATA[CONF_SLAVE_ID]


async def test_user_flow_rejects_duplicate_host(hass, mock_client):
    """Test that an already configured host is rejected."""
    MockConfigEntry(domain=DOMAIN, data=dict(ENTRY_DATA)).add_to_hass(hass)

    result = await _start_user_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=dict(ENTRY_DATA)
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_HOST: "already_configured"}


async def test_user_flow_reports_connection_failure(hass, mock_client):
    """Test that a failed connection keeps the form open with an error."""
    mock_client.connect_result = False

    result = await _start_user_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input=dict(ENTRY_DATA)
    )

    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {CONF_HOST: "cannot_connect"}
    assert mock_client.instances[-1].calls["read_register"] == 1


async def test_options_flow_updates_entry(hass, setup_entry, mock_client):
    """Test that the options flow updates host, port and slave ID."""
    result = await hass.config_entries.options.async_init(setup_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    updated = {
        CONF_HOST: "192.168.0.99",
        CONF_PORT: 1502,
        CONF_SLAVE_ID: 101,
    }
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], user_input=updated
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert setup_entry.data[CONF_HOST] == updated[CONF_HOST]
    assert setup_entry.data[CONF_PORT] == updated[CONF_PORT]
    assert setup_entry.data[CONF_SLAVE_ID] == updated[CONF_SLAVE_ID]
    unit = mock_client.shared_units[-1]
    assert unit.params.host == updated[CONF_HOST]
    assert unit.params.port == updated[CONF_PORT]
    assert unit.unit_id == updated[CONF_SLAVE_ID]
