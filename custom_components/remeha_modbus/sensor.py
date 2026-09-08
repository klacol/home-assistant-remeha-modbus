"""Sensor platform for Remeha Modbus integration."""
import logging

from homeassistant import core, config_entries
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.components.sensor import (
    SensorStateClass,
    SensorEntity,
    SensorDeviceClass,
)
from homeassistant.helpers.entity import EntityCategory
from homeassistant.const import (
    UnitOfTemperature,
    UnitOfPressure,
    UnitOfTime,
    UnitOfEnergy,
    PERCENTAGE,
)

from remeha_modbus import NOT_SUPPORTED
from remeha_modbus.registers import (
    ALL_REGISTERS,
    DataType,
    RegisterDefinition,
    get_zone_registers,
)

from .const import DOMAIN, CONF_NAME, CONF_HOST, CONF_PORT, CONF_SLAVE_ID

_LOGGER = logging.getLogger(__name__)

# Lookup: register name -> RegisterDefinition (for bitfield registers only)
_BITFIELD_REGISTERS: dict[str, RegisterDefinition] = {
    reg.name: reg for reg in ALL_REGISTERS if reg.bit_definitions
}

# Translations for bitfield keys per language
_BITFIELD_LABELS: dict[str, dict[str, str]] = {
    "de": {
        # producer_status
        "pump_active": "Pumpe aktiv",
        "power_engine_active": "Leistungsmotor aktiv",
        "dhw_generating": "TWW-Erzeugung",
        "ch_possible": "Heizung möglich",
        "dhw_possible": "TWW möglich",
        "cooling_possible": "Kühlung möglich",
        "electric_possible": "Elektrisch möglich",
        "lockout_present": "Verriegelung aktiv",
        # producer_request
        "frost_protection": "Frostschutz",
        "frost_protection_pump_only": "Frostschutz nur Pumpe",
        "chimney_sweep": "Schornsteinfeger",
        "maintenance_request": "Wartungsanforderung",
        # appliance_status_1
        "flame": "Flamme",
        "heat_pump": "Wärmepumpe",
        "electric_backup": "Elektr. Zusatzerzeuger",
        "electric_backup_2": "Elektr. Zusatzerzeuger 2",
        "dhw_electric_backup": "TWW Elektr. Zusatzerzeuger",
        "maintenance_required": "Wartung erforderlich",
        "reset_required": "Reset erforderlich",
        "water_pressure_low": "Wasserdruck gering",
        # appliance_status_2
        "pump": "Pumpe",
        "three_way_valve_open": "3-Wege-Ventil offen",
        "three_way_valve": "3-Wege-Ventil",
        "three_way_valve_closed": "3-Wege-Ventil geschlossen",
        "dhw_active": "TWW aktiv",
        "ch_active": "Heizung aktiv",
        "cooling_active": "Kühlung aktiv",
    },
    "en": {
        # producer_status
        "pump_active": "Pump active",
        "power_engine_active": "Power engine active",
        "dhw_generating": "DHW generating",
        "ch_possible": "CH possible",
        "dhw_possible": "DHW possible",
        "cooling_possible": "Cooling possible",
        "electric_possible": "Electric possible",
        "lockout_present": "Lockout present",
        # producer_request
        "frost_protection": "Frost protection",
        "frost_protection_pump_only": "Frost protection pump only",
        "chimney_sweep": "Chimney sweep",
        "maintenance_request": "Maintenance request",
        # appliance_status_1
        "flame": "Flame",
        "heat_pump": "Heat pump",
        "electric_backup": "Electric backup",
        "electric_backup_2": "Electric backup 2",
        "dhw_electric_backup": "DHW electric backup",
        "maintenance_required": "Maintenance required",
        "reset_required": "Reset required",
        "water_pressure_low": "Water pressure low",
        # appliance_status_2
        "pump": "Pump",
        "three_way_valve_open": "3-way valve open",
        "three_way_valve": "3-way valve",
        "three_way_valve_closed": "3-way valve closed",
        "dhw_active": "DHW active",
        "ch_active": "CH active",
        "cooling_active": "Cooling active",
    },
}


# Mapping from library unit strings to HA unit constants
_UNIT_MAP = {
    "°C": UnitOfTemperature.CELSIUS,
    "bar": UnitOfPressure.BAR,
    "h": UnitOfTime.HOURS,
    "kWh": UnitOfEnergy.KILO_WATT_HOUR,
    "%": PERCENTAGE,
}

# Registers that represent total counters (state_class = TOTAL_INCREASING)
_TOTAL_INCREASING_KEYS = {
    "burner_starts", "burner_hours",
    "ch_energy_consumption", "dhw_energy_consumption", "cooling_energy_consumption",
}


def _derive_sensor_attrs(register: RegisterDefinition) -> dict:
    """Derive HA sensor attributes from a register definition."""
    unit = _UNIT_MAP.get(register.unit, register.unit or None)
    device_class = None
    state_class = None
    entity_category = None
    unique_key = f"{register.name}_{register.address}"

    # Determine device_class from unit
    if register.unit == "°C":
        device_class = SensorDeviceClass.TEMPERATURE
        state_class = SensorStateClass.MEASUREMENT
    elif register.unit == "bar":
        device_class = SensorDeviceClass.PRESSURE
        state_class = SensorStateClass.MEASUREMENT
    elif register.unit == "kWh":
        device_class = SensorDeviceClass.ENERGY
        state_class = SensorStateClass.TOTAL_INCREASING
    elif register.unit == "h":
        device_class = SensorDeviceClass.DURATION
        state_class = SensorStateClass.MEASUREMENT
    elif register.unit == "%":
        device_class = SensorDeviceClass.POWER_FACTOR
        state_class = SensorStateClass.MEASUREMENT
    elif register.unit == "l/min":
        state_class = SensorStateClass.MEASUREMENT

    # Override for known counters
    if register.name in _TOTAL_INCREASING_KEYS:
        state_class = SensorStateClass.TOTAL_INCREASING

    # === STAMMDATEN (Diagnostic) ===
    # Technical info that rarely changes
    stammdaten_keywords = [
        "firmware", "serial", "model", "number_of_", "device_id",
        "product_", "version", "configuration"
    ]
    
    # === STATISTIKEN (Diagnostic) ===
    # Counters and historical data
    statistik_keywords = [
        "burner_starts", "burner_hours", "pump_starts", "pump_hours",
        "energy_consumption", "operating_hours", "total_", "counter"
    ]
    
    # Bitfield registers return strings, no numeric class
    if register.bit_definitions:
        entity_category = EntityCategory.DIAGNOSTIC
        state_class = None
        device_class = None
    # Enum, status, and error registers are diagnostics
    elif register.data_type in (DataType.ENUM8, DataType.BOOL8):
        entity_category = EntityCategory.DIAGNOSTIC
        state_class = None
        device_class = None
    elif "error" in register.name or "status" in register.name or "state" in register.name:
        entity_category = EntityCategory.DIAGNOSTIC
    # Stammdaten
    elif any(keyword in register.name for keyword in stammdaten_keywords):
        entity_category = EntityCategory.DIAGNOSTIC
    # Statistiken (Zähler als Diagnostic, aber behalten state_class für Energy Dashboard)
    elif any(keyword in register.name for keyword in statistik_keywords):
        entity_category = EntityCategory.DIAGNOSTIC

    return {
        "key": register.name,
        "unique_key": unique_key,
        "unit": unit,
        "state_class": state_class,
        "device_class": device_class,
        "entity_category": entity_category,
    }


def _build_sensor_definitions() -> list[dict]:
    """Build sensor definitions from the library's ALL_REGISTERS."""
    definitions = []
    for register in ALL_REGISTERS:
        definitions.append(_derive_sensor_attrs(register))
    return definitions


SENSOR_DEFINITIONS = _build_sensor_definitions()


def _build_zone_sensor_definitions(zone_number: int) -> list[dict]:
    """Build sensor definitions for a specific zone."""
    definitions = []
    for register in get_zone_registers(zone_number):
        definitions.append(_derive_sensor_attrs(register))
    return definitions


async def async_setup_entry(
    hass: core.HomeAssistant,
    config_entry: config_entries.ConfigEntry,
    async_add_entities,
):
    """Set up Remeha Modbus sensors from a config entry."""
    _LOGGER.debug("Setting up Remeha Modbus sensors")
    config = config_entry.data

    device_name = config[CONF_NAME]
    host = config[CONF_HOST]
    port = config.get(CONF_PORT, 502)
    slave_id = config.get(CONF_SLAVE_ID, 100)

    coordinator = hass.data[DOMAIN]["coordinator"]
    model = hass.data[DOMAIN].get("model")

    # Create main sensors from ALL_REGISTERS
    entities = []
    for sensor_def in SENSOR_DEFINITIONS:
        entities.append(
            RemehaModbusSensor(
                coordinator=coordinator,
                device_name=device_name,
                host=host,
                port=port,
                slave_id=slave_id,
                sensor_key=sensor_def["key"],
                unique_sensor_key=sensor_def["unique_key"],
                unit=sensor_def["unit"],
                state_class=sensor_def["state_class"],
                device_class=sensor_def["device_class"],
                entity_category=sensor_def["entity_category"],
                model=model,
            )
        )

    # Create zone sensors if zones were discovered
    data = coordinator.data or {}
    device_data = data.get(device_name, {})
    num_zones = device_data.get("number_of_zones") or 0
    if isinstance(num_zones, int) and num_zones > 0:
        for zone_num in range(1, min(num_zones, 12) + 1):
            zone_defs = _build_zone_sensor_definitions(zone_num)
            for sensor_def in zone_defs:
                entities.append(
                    RemehaModbusSensor(
                        coordinator=coordinator,
                        device_name=device_name,
                        host=host,
                        port=port,
                        slave_id=slave_id,
                        sensor_key=sensor_def["key"],
                        unique_sensor_key=sensor_def["unique_key"],
                        unit=sensor_def["unit"],
                        state_class=sensor_def["state_class"],
                        device_class=sensor_def["device_class"],
                        entity_category=sensor_def["entity_category"],
                        model=model,
                        zone_number=zone_num,
                    )
                )

    async_add_entities(entities)


class RemehaModbusSensor(CoordinatorEntity, SensorEntity):
    """Representation of a Remeha Modbus sensor."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator,
        device_name: str,
        host: str,
        port: int,
        slave_id: int,
        sensor_key: str,
        unique_sensor_key: str,
        unit: str | None,
        state_class: SensorStateClass | None,
        device_class: SensorDeviceClass | None,
        entity_category: EntityCategory | None,
        model: str | None = None,
        zone_number: int | None = None,
    ):
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._device_name = device_name
        self._host = host
        self._port = port
        self._slave_id = slave_id
        self._sensor_key = sensor_key
        self._unique_sensor_key = unique_sensor_key
        self._model = model
        # For zone sensors, strip the "zoneN_" prefix from translation_key
        # and use translation_placeholders to inject the zone number
        if zone_number is not None:
            import re
            base_key = re.sub(r'^zone\d+_', '', sensor_key)
            self._attr_translation_key = base_key
            self._attr_translation_placeholders = {"zone": str(zone_number)}
        else:
            self._attr_translation_key = sensor_key
        self._attr_native_unit_of_measurement = unit
        self._attr_state_class = state_class
        self._attr_device_class = device_class
        if entity_category is not None:
            self._attr_entity_category = entity_category

    @property
    def device_info(self):
        """Return device info."""
        return {
            "identifiers": {(DOMAIN, self._device_name)},
            "name": self._device_name,
            "manufacturer": "Remeha",
            "model": self._model or "Unknown",
            "configuration_url": f"http://{self._host}",
        }

    @property
    def unique_id(self) -> str:
        """Return a unique ID based on hardware identifiers and register address."""
        # Use host+port+slave_id plus an address-based suffix so duplicate register
        # names in different sections do not collide in Home Assistant.
        suffix = self._unique_sensor_key
        if self._sensor_key.startswith("zone") and self._sensor_key.count("_") >= 2:
            suffix = f"{suffix}_{self._sensor_key.split('_')[0]}"
        return f"{self._host}_{self._port}_{self._slave_id}_{suffix}"

    @property
    def native_value(self):
        """Return the state of the sensor."""
        if self.coordinator.data is None:
            return None
        device_data = self.coordinator.data.get(self._device_name)
        if device_data is None:
            return None
        value = device_data.get(self._sensor_key)
        if isinstance(value, type(NOT_SUPPORTED)):
            return None
        # Decode bitfield registers to translated string
        register = _BITFIELD_REGISTERS.get(self._sensor_key)
        if register and isinstance(value, int):
            lang = self.hass.config.language or "en"
            labels = _BITFIELD_LABELS.get(lang, _BITFIELD_LABELS["en"])
            active = []
            for bit, key in register.bit_definitions.items():
                if value & (1 << bit):
                    active.append(labels.get(key, key))
            return ", ".join(active) if active else None
        return value
