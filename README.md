# Home Assistant Remeha Modbus Integration

[![Home Assistant Marketplace](https://img.shields.io/badge/Home%20Assistant-Marketplace-41BDF5.svg)](https://www.home-assistant.io/integrations/marketplace/)

Custom Home Assistant integration for **Remeha Quinta Ace** gas boilers via the **GTW-08 Modbus gateway**.

> [!NOTE]
> **Alternative Integration Available:**  
> There is a more actively developed integration at [houthacker/remeha-modbus](https://github.com/houthacker/remeha-modbus) that may offer more features and better support.
> 
> This integration was created mainly for my personal use and is only maintained sporadically.

## Features

- Reads all relevant sensor data via Modbus TCP
- Flow/return temperature, outside temperature, flue gas temperature
- Water pressure, flow rate, actual power output
- Burner starts and burner hours
- Energy consumption (central heating, domestic hot water, cooling)
- Maintenance status and error codes
- Configuration via the Home Assistant UI (Config Flow)
- Bilingual UI: English and German translations included

## Requirements

- Home Assistant 2026.9 or newer for shared Modbus connections; the built-in Marketplace requires Home Assistant 2026.11 or newer
- Remeha Quinta Ace gas boiler
- GTW-08 Modbus gateway (connected to the boiler)
- Network connection to the GTW-08 (Modbus TCP, port 502)

## Installation

### Marketplace (recommended)

Home Assistant 2026.11 and newer includes the Marketplace, which replaces HACS.

1. Go to **Settings** → **Marketplace**.
2. If **Remeha Modbus** is not listed, select **Add from link** in the upper-right corner and enter `https://github.com/klacol/home-assistant-remeha-modbus`. Select **Add**. Adding a custom repository requires connecting GitHub when prompted.
3. Open **Remeha Modbus** and select **Install**.
4. Follow Home Assistant's prompt if a restart is required, then continue with the configuration below.

### Manual

1. Copy the `custom_components/remeha_modbus` folder into your Home Assistant `config/custom_components/` directory
2. Restart Home Assistant

## Configuration

1. Settings → Devices & Services → Add Integration
2. Search for "Remeha Modbus"
3. Enter the IP address of the GTW-08 gateway
4. Configure port (default: 502) and slave ID (rotary switch on the GTW-08)

## Sensors

| Sensor | Unit | Description |
|--------|------|-------------|
| Flow Temperature | °C | Supply flow temperature |
| Return Temperature | °C | Return flow temperature |
| Outside Temperature | °C | Measured outside temperature |
| Flue Gas Temperature | °C | Exhaust gas temperature |
| Water Pressure | bar | Current system water pressure |
| Power Actual | % | Current relative power output |
| Burner Starts | - | Total burner start count |
| Burner Hours | h | Total burner operating hours |
| CH Energy Consumption | kWh | Total central heating energy |
| DHW Energy Consumption | kWh | Total domestic hot water energy |
| Service Required | - | Maintenance status |

## Example dashboard

[dashboards/heizungsanlage.yaml](dashboards/heizungsanlage.yaml) contains a compact dashboard with:

- live flow and return temperatures, water pressure and heating setpoint
- a 24-hour temperature history
- status and demand information from the heat generator
- heating circuit setpoints, modes and pump information
- maintenance, error and energy counters

It uses only built-in Home Assistant cards. To use it, create a dashboard, open its raw configuration editor and paste the contents of the file. The entity IDs are for the German UI and the reference installation; if your IDs differ, adjust the common entity-ID prefix in the YAML.

## Based on

- [remeha-modbus](https://github.com/klacol/remeha-modbus) – Python library for Modbus communication with Remeha heating systems

# Development

The integration is built on the [remeha-modbus](https://github.com/klacol/remeha-modbus) Python library.

Integration tests use the official Home Assistant test package [pytest-homeassistant](https://github.com/home-assistant/core/tree/dev/packages/pytest-homeassistant).

## Disclaimer

Remeha® is a registered trademark of BDR Thermea Group. This project is not affiliated with, endorsed by, or connected to Remeha or BDR Thermea Group. All product names, trademarks, and registered trademarks are the property of their respective owners.

## License

MIT
