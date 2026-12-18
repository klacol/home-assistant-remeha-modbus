"""Tests for Remeha Modbus sensor entities and their values."""

from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.remeha_modbus.const import (
    CONF_HOST,
    CONF_PORT,
    CONF_SLAVE_ID,
    DOMAIN,
)

from .fake_remeha import ENTRY_DATA


def _entity_id(hass, entry, unique_id_suffix):
    """Find the entity whose unique ID ends with the given suffix."""
    registry = er.async_get(hass)
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        if entity.domain == "sensor" and entity.unique_id.endswith(unique_id_suffix):
            return entity.entity_id
    raise AssertionError(f"No sensor with unique_id suffix {unique_id_suffix!r}")


async def test_setup_removes_orphaned_legacy_sensor_entities(hass, mock_client):
    """Test that stale entities from the old unique-ID format are cleaned up."""
    entry = MockConfigEntry(domain=DOMAIN, data=dict(ENTRY_DATA))
    entry.add_to_hass(hass)
    registry = er.async_get(hass)
    prefix = (
        f"{ENTRY_DATA[CONF_HOST]}_{ENTRY_DATA[CONF_PORT]}_"
        f"{ENTRY_DATA[CONF_SLAVE_ID]}_"
    )
    legacy = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{prefix}outside_temperature",
        config_entry=entry,
        suggested_object_id="test_remeha_outside_temperature_legacy",
    )
    current = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{prefix}outside_temperature_384",
        config_entry=entry,
        suggested_object_id="test_remeha_outside_temperature_current",
    )

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert registry.async_get(legacy.entity_id) is None
    assert registry.async_get(current.entity_id) is not None
    assert hass.states.get(current.entity_id).state == "9.51"
    assert hass.states.get(legacy.entity_id) is None


async def test_sensor_state_and_units(hass, setup_entry):
    """Test normal sensor states, units and device classes."""
    outside = _entity_id(hass, setup_entry, "outside_temperature_384")
    state = hass.states.get(outside)
    assert state is not None
    assert state.state == "9.51"
    assert state.attributes.get("unit_of_measurement") == "°C"
    assert state.attributes.get("device_class") == "temperature"

    power = _entity_id(hass, setup_entry, "appliance_power_actual_413")
    state = hass.states.get(power)
    assert state is not None
    assert state.state == "48"
    assert state.attributes.get("unit_of_measurement") == "%"


async def test_enum_sensor_returns_technical_name(hass, setup_entry):
    """Enum values from the library are exposed as stable names."""
    status = _entity_id(hass, setup_entry, "appliance_status_411")
    state = hass.states.get(status)
    assert state is not None
    assert state.state == "generator_ch"

    sub_status = _entity_id(hass, setup_entry, "appliance_sub_status_412")
    state = hass.states.get(sub_status)
    assert state is not None
    assert state.state == "normal_int_setpoint"


async def test_bitfield_is_localized_by_library_metadata(hass, setup_entry):
    """Bitfield values use the new library flag names and translations."""
    producer = _entity_id(hass, setup_entry, "producer_status_275")
    state = hass.states.get(producer)
    assert state is not None
    assert state.state == (
        "Direct zones allowed to run, Mixing circuits allowed to run, "
        "DHW circuits allowed to run, Heat engine active"
    )


async def test_bitfield_uses_german_translation(hass, mock_client):
    """Bitfield labels are German when Home Assistant uses German."""
    hass.config.language = "de"
    entry = MockConfigEntry(domain=DOMAIN, data=dict(ENTRY_DATA))
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    producer = _entity_id(hass, entry, "producer_status_275")
    state = hass.states.get(producer)
    assert state is not None
    assert state.state == (
        "Ungemischte Kreise freigegeben, Mischerkreise freigegeben, "
        "TWW-Kreise freigegeben, Brennereinheit aktiv"
    )


async def test_sentinels_are_unavailable(hass, setup_entry):
    """NOT_SUPPORTED, INACTIVE and DEVICE_NOT_AVAILABLE become unavailable."""
    for suffix in ("water_pressure_409", "flow_rate_410", "appliance_error_277"):
        entity_id = _entity_id(hass, setup_entry, suffix)
        state = hass.states.get(entity_id)
        assert state is not None
        assert state.state == "unknown"


async def test_zone_runtime_sensors(hass, setup_entry):
    """Test new zone runtime sensors and inactive pump values."""
    flow = _entity_id(
        hass, setup_entry, "zone2_current_flow_setpoint_1613_zone2"
    )
    state = hass.states.get(flow)
    assert state is not None
    assert state.state == "60.3"
    assert state.attributes.get("unit_of_measurement") == "°C"

    pump = _entity_id(hass, setup_entry, "zone2_pump_running_1622_zone2")
    state = hass.states.get(pump)
    assert state is not None
    assert state.state == "running"

    inactive_pump = _entity_id(hass, setup_entry, "zone1_pump_running_1110_zone1")
    state = hass.states.get(inactive_pump)
    assert state is not None
    assert state.state == "unknown"
