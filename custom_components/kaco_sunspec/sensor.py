"""Sensor platform for KACO SunSpec integration."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Callable

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfTemperature,
    PERCENTAGE,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import KacoSunSpecCoordinator

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True)
class KacoSensorEntityDescription(SensorEntityDescription):
    """Describes a KACO sensor entity."""

    value_fn: Callable[[dict], float | str | None] = lambda x: None


INVERTER_SENSORS: tuple[KacoSensorEntityDescription, ...] = (
    KacoSensorEntityDescription(
        key="ac_power",
        name="AC Power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        value_fn=lambda data: data.get("inverter", {}).get("ac_power"),
    ),
    KacoSensorEntityDescription(
        key="ac_voltage_a",
        name="AC Voltage Phase A",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        value_fn=lambda data: data.get("inverter", {}).get("ac_voltage_a"),
    ),
    KacoSensorEntityDescription(
        key="ac_voltage_b",
        name="AC Voltage Phase B",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        value_fn=lambda data: data.get("inverter", {}).get("ac_voltage_b"),
    ),
    KacoSensorEntityDescription(
        key="ac_voltage_c",
        name="AC Voltage Phase C",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        value_fn=lambda data: data.get("inverter", {}).get("ac_voltage_c"),
    ),
    KacoSensorEntityDescription(
        key="ac_current_a",
        name="AC Current Phase A",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        value_fn=lambda data: data.get("inverter", {}).get("ac_current_a"),
    ),
    KacoSensorEntityDescription(
        key="ac_current_b",
        name="AC Current Phase B",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        value_fn=lambda data: data.get("inverter", {}).get("ac_current_b"),
    ),
    KacoSensorEntityDescription(
        key="ac_current_c",
        name="AC Current Phase C",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        value_fn=lambda data: data.get("inverter", {}).get("ac_current_c"),
    ),
    KacoSensorEntityDescription(
        key="dc_power",
        name="DC Power",
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfPower.WATT,
        value_fn=lambda data: data.get("inverter", {}).get("dc_power"),
    ),
    KacoSensorEntityDescription(
        key="dc_voltage",
        name="DC Voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        value_fn=lambda data: data.get("inverter", {}).get("dc_voltage"),
    ),
    KacoSensorEntityDescription(
        key="dc_current",
        name="DC Current",
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        value_fn=lambda data: data.get("inverter", {}).get("dc_current"),
    ),
    KacoSensorEntityDescription(
        key="frequency",
        name="Grid Frequency",
        device_class=SensorDeviceClass.FREQUENCY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfFrequency.HERTZ,
        value_fn=lambda data: data.get("inverter", {}).get("frequency"),
    ),
    KacoSensorEntityDescription(
        key="power_factor",
        name="Power Factor",
        device_class=SensorDeviceClass.POWER_FACTOR,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda data: data.get("inverter", {}).get("power_factor"),
    ),
    KacoSensorEntityDescription(
        key="energy_total",
        name="Total Energy",
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
        native_unit_of_measurement=UnitOfEnergy.WATT_HOUR,
        value_fn=lambda data: data.get("inverter", {}).get("energy_total"),
    ),
    KacoSensorEntityDescription(
        key="temp_cabinet",
        name="Cabinet Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=lambda data: data.get("inverter", {}).get("temp_cabinet"),
    ),
    KacoSensorEntityDescription(
        key="temp_heatsink",
        name="Heat Sink Temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=lambda data: data.get("inverter", {}).get("temp_heatsink"),
    ),
    KacoSensorEntityDescription(
        key="status",
        name="Status",
        device_class=SensorDeviceClass.ENUM,
        options=["Off", "Sleeping", "Starting", "MPPT", "Throttled", "Shutting Down", "Fault", "Standby"],
        value_fn=lambda data: data.get("inverter", {}).get("status"),
    ),
)


def create_mppt_sensors(num_strings: int) -> list[KacoSensorEntityDescription]:
    """Create MPPT sensor descriptions for each string."""
    sensors = []
    for i in range(1, num_strings + 1):
        sensors.extend([
            KacoSensorEntityDescription(
                key=f"dc{i}_voltage",
                name=f"DC{i} Voltage",
                device_class=SensorDeviceClass.VOLTAGE,
                state_class=SensorStateClass.MEASUREMENT,
                native_unit_of_measurement=UnitOfElectricPotential.VOLT,
                value_fn=lambda data, idx=i-1: (
                    data.get("mppt", [{}])[idx].get("voltage")
                    if len(data.get("mppt", [])) > idx else None
                ),
            ),
            KacoSensorEntityDescription(
                key=f"dc{i}_current",
                name=f"DC{i} Current",
                device_class=SensorDeviceClass.CURRENT,
                state_class=SensorStateClass.MEASUREMENT,
                native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
                value_fn=lambda data, idx=i-1: (
                    data.get("mppt", [{}])[idx].get("current")
                    if len(data.get("mppt", [])) > idx else None
                ),
            ),
            KacoSensorEntityDescription(
                key=f"dc{i}_power",
                name=f"DC{i} Power",
                device_class=SensorDeviceClass.POWER,
                state_class=SensorStateClass.MEASUREMENT,
                native_unit_of_measurement=UnitOfPower.WATT,
                value_fn=lambda data, idx=i-1: (
                    data.get("mppt", [{}])[idx].get("power")
                    if len(data.get("mppt", [])) > idx else None
                ),
            ),
        ])
    return sensors


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up KACO SunSpec sensors from a config entry."""
    coordinator: KacoSunSpecCoordinator = hass.data[DOMAIN][config_entry.entry_id]

    # Get device info from coordinator data
    device_data = coordinator.data.get("device", {})
    manufacturer = device_data.get("manufacturer", "KACO")
    model = device_data.get("model", "Inverter")
    serial = device_data.get("serial", "unknown")

    # Determine number of MPPT strings
    mppt_data = coordinator.data.get("mppt", [])
    num_strings = len(mppt_data)

    # Create all sensors
    all_sensors = list(INVERTER_SENSORS) + create_mppt_sensors(num_strings)

    entities = [
        KacoSunSpecSensor(
            coordinator=coordinator,
            description=description,
            manufacturer=manufacturer,
            model=model,
            serial=serial,
        )
        for description in all_sensors
    ]

    async_add_entities(entities)


class KacoSunSpecSensor(CoordinatorEntity[KacoSunSpecCoordinator], SensorEntity):
    """Representation of a KACO SunSpec sensor."""

    entity_description: KacoSensorEntityDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: KacoSunSpecCoordinator,
        description: KacoSensorEntityDescription,
        manufacturer: str,
        model: str,
        serial: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{serial}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, serial)},
            name=f"{model}",
            manufacturer=manufacturer,
            model=model,
            serial_number=serial,
        )

    @property
    def native_value(self) -> float | str | None:
        """Return the sensor value."""
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict | None:
        """Return extra diagnostic attributes for the status sensor."""
        if self.entity_description.key != "status" or self.coordinator.data is None:
            return None

        inverter = self.coordinator.data.get("inverter", {})

        def fmt_hex(value: int | None) -> str | None:
            return None if value is None else f"0x{value:08X}"

        def bit_indexes(value: int | None) -> list[int] | None:
            if value is None:
                return None
            return [bit for bit in range(32) if value & (1 << bit)]

        return {
            "status_code": inverter.get("status_code"),
            "vendor_status": inverter.get("vendor_status"),
            "evt1": inverter.get("evt1"),
            "evt1_hex": fmt_hex(inverter.get("evt1")),
            "evt1_bits": bit_indexes(inverter.get("evt1")),
            "evt2": inverter.get("evt2"),
            "evt2_hex": fmt_hex(inverter.get("evt2")),
            "evt2_bits": bit_indexes(inverter.get("evt2")),
            "evt_vnd1": inverter.get("evt_vnd1"),
            "evt_vnd1_hex": fmt_hex(inverter.get("evt_vnd1")),
            "evt_vnd1_bits": bit_indexes(inverter.get("evt_vnd1")),
            "evt_vnd2": inverter.get("evt_vnd2"),
            "evt_vnd2_hex": fmt_hex(inverter.get("evt_vnd2")),
            "evt_vnd2_bits": bit_indexes(inverter.get("evt_vnd2")),
            "evt_vnd3": inverter.get("evt_vnd3"),
            "evt_vnd3_hex": fmt_hex(inverter.get("evt_vnd3")),
            "evt_vnd3_bits": bit_indexes(inverter.get("evt_vnd3")),
            "evt_vnd4": inverter.get("evt_vnd4"),
            "evt_vnd4_hex": fmt_hex(inverter.get("evt_vnd4")),
            "evt_vnd4_bits": bit_indexes(inverter.get("evt_vnd4")),
        }

    @property
    def available(self) -> bool:
        """Return if entity is available."""
        if not super().available:
            return False
        return self.native_value is not None
