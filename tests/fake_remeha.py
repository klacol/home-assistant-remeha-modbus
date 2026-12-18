"""Fake Remeha Modbus client and sample data for integration tests."""

from copy import deepcopy

from remeha_modbus import DEVICE_NOT_AVAILABLE, INACTIVE, NOT_SUPPORTED
from remeha_modbus.registers import ALL_REGISTERS, get_zone_registers

from custom_components.remeha_modbus.const import (
    CONF_HOST,
    CONF_NAME,
    CONF_PORT,
    CONF_SLAVE_ID,
)


ENTRY_DATA = {
    CONF_NAME: "test_remeha",
    CONF_HOST: "192.168.0.78",
    CONF_PORT: 502,
    CONF_SLAVE_ID: 100,
}

DEVICE_INFO = {
    "manufacturer_code": "00040",
    "device_type_gtw08": 7688,
    "board_1": {
        "board1_device_type": 8,
        "board1_software_version": 267,
        "board1_config_table_version": 6,
        "board1_hardware_version": None,
        "board1_article_number": None,
    },
    "board_2": {
        "board2_device_type": 5123,
        "board2_software_version": 284,
        "board2_config_table_version": 0,
        "board2_hardware_version": 5,
        "board2_article_number": None,
    },
    "board_3": {
        "board3_device_type": 6410,
        "board3_software_version": 259,
        "board3_config_table_version": 1,
        "board3_hardware_version": 257,
        "board3_article_number": 7724481,
    },
    "board_4": {
        "board4_device_type": 7688,
        "board4_software_version": 256,
        "board4_config_table_version": 0,
        "board4_hardware_version": 1028,
        "board4_article_number": 7651932,
    },
}

SENSOR_SAMPLE = {
    "number_of_devices": 4,
    "number_of_zones": 4,
    "number_of_zones_ch": 2,
    "number_of_zones_dhw": 0,
    "outside_temperature": 9.51,
    "water_pressure": NOT_SUPPORTED,
    "flow_rate": INACTIVE,
    "appliance_error": DEVICE_NOT_AVAILABLE,
    "producer_status": 99,
    "appliance_status": "generator_ch",
    "appliance_sub_status": "normal_int_setpoint",
    "service_notification": "none",
    "appliance_power_actual": 48,
    "ionisation_current": 6.7,
    "service_burner_starts": 45427,
    "appliance_total_operating_hours": 46605,
    "main_controller_service_burner_starts": 45428,
}

ZONE_SAMPLES = {
    1: {
        "zone1_current_flow_setpoint": 41.8,
        "zone1_current_operating_mode": "scheduling",
        "zone1_pump_running": INACTIVE,
        "zone1_pump_run_hours": INACTIVE,
        "zone1_pump_starts": INACTIVE,
        "zone1_flow_temperature": INACTIVE,
    },
    2: {
        "zone2_current_flow_setpoint": 60.3,
        "zone2_heating_demand": "on",
        "zone2_current_activity": "comfort",
        "zone2_current_operating_mode": "scheduling",
        "zone2_current_heating_mode": "heating",
        "zone2_pump_running": "running",
        "zone2_pump_run_hours": 38994,
        "zone2_pump_starts": 392,
    },
}


class FakeRemehaModbusClient:
    """Fake replacement for RemehaModbusClient used by the integration tests."""

    instances = []
    shared_units = []
    temporary_units = []
    connect_result = True

    def __init__(self, unit=None):
        self.unit = unit
        self.calls = {"read_register": 0, "read_device_info": 0,
                      "read_all_sensors": 0, "read_zone": 0}
        FakeRemehaModbusClient.instances.append(self)

    @classmethod
    def from_unit(cls, unit, **kwargs):
        """Return a fake client bound to the supplied Home Assistant unit."""
        return cls(unit)

    async def read_register(self, register):
        """Simulate the probe read used by the config flow."""
        self.calls["read_register"] += 1
        if not self.connect_result:
            raise ConnectionError("fake connection failure")
        return 4

    async def read_device_info(self):
        """Return the observed board fingerprint."""
        self.calls["read_device_info"] += 1
        return deepcopy(DEVICE_INFO)

    async def read_all_sensors(self):
        """Return all main registers with sample values."""
        self.calls["read_all_sensors"] += 1
        data = {reg.name: None for reg in ALL_REGISTERS}
        # Keep the library's sentinel objects by identity, as read_register() does.
        data.update(SENSOR_SAMPLE)
        return data

    async def read_zone(self, zone_number):
        """Return all registers for a zone with sample values."""
        self.calls["read_zone"] += 1
        data = {reg.name: None for reg in get_zone_registers(zone_number)}
        data.update(ZONE_SAMPLES.get(zone_number, {}))
        return data


class FakeModbusUnit:
    """Identify the connection parameters handed over by Home Assistant."""

    def __init__(self, params, unit_id):
        self.params = params
        self.unit_id = unit_id
