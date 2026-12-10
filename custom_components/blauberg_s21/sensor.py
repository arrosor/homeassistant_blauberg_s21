"""Diagnostic sensors for the Blauberg S21.

These expose values pybls21 already reads on every poll but the climate
entity never surfaced: per-fan RPM (supply vs. extract, which shows when the
unit stops the supply fan to defrost the heat exchanger), the outdoor intake
air temperature, and the controller's alarm/warning state.

The sensors do not poll the device themselves. The climate and number
entities already call client.poll() every scan interval, and these sensors
read the cached client.device, so adding them costs no extra Modbus traffic.
Values can lag the climate entity by up to one scan interval.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from pybls21.client import S21Client

from .const import DOMAIN

ALARM_STATES = {0: "none", 1: "alarm", 2: "warning"}


def _intake_temperature(device: Any) -> float | None:
    value = getattr(device, "current_intake_temperature", None)
    # pybls21 4.2.2 does not map the sensor-fault codes (0x8000 / 0x7FFF) to
    # None, so a broken or missing probe shows up as an absurd reading.
    if value is None or not -60 <= value <= 80:
        return None
    return value


def _alarm_state(device: Any) -> str | None:
    return ALARM_STATES.get(getattr(device, "alarm_state", None))


@dataclass(frozen=True, kw_only=True)
class BlS21SensorDescription(SensorEntityDescription):
    """Describes a Blauberg S21 sensor."""

    value_fn: Callable[[Any], Any]


SENSORS: tuple[BlS21SensorDescription, ...] = (
    BlS21SensorDescription(
        key="supply_fan_speed",
        translation_key="s21supplyfanspeed",
        native_unit_of_measurement="rpm",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fan-chevron-down",
        value_fn=lambda d: getattr(d, "supply_fan_speed", None),
    ),
    BlS21SensorDescription(
        key="extract_fan_speed",
        translation_key="s21extractfanspeed",
        native_unit_of_measurement="rpm",
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fan-chevron-up",
        value_fn=lambda d: getattr(d, "extract_fan_speed", None),
    ),
    BlS21SensorDescription(
        key="intake_temperature",
        translation_key="s21intaketemperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=1,
        value_fn=_intake_temperature,
    ),
    BlS21SensorDescription(
        key="alarm_state",
        translation_key="s21alarmstate",
        device_class=SensorDeviceClass.ENUM,
        options=list(ALARM_STATES.values()),
        entity_category=EntityCategory.DIAGNOSTIC,
        icon="mdi:alert-circle-outline",
        value_fn=_alarm_state,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up Blauberg S21 sensors."""
    client: S21Client = hass.data[DOMAIN][config_entry.entry_id]

    async_add_entities(
        BlS21Sensor(client, config_entry, description) for description in SENSORS
    )


class BlS21Sensor(SensorEntity):
    """A value read from the Blauberg S21's last poll."""

    _attr_has_entity_name = True
    entity_description: BlS21SensorDescription

    def __init__(
        self,
        client: S21Client,
        config_entry: ConfigEntry,
        description: BlS21SensorDescription,
    ) -> None:
        self._client = client
        self._config_entry = config_entry
        self.entity_description = description

    def _base_unique_id(self) -> str | None:
        if self._config_entry.unique_id:
            return self._config_entry.unique_id
        if self._client.device:
            return self._client.device.unique_id
        return None

    @property
    def available(self) -> bool:
        if self._client.device:
            return self._client.device.available
        return False

    @property
    def unique_id(self) -> str | None:
        base_unique_id = self._base_unique_id()
        if base_unique_id:
            return f"{base_unique_id}_{self.entity_description.key}"
        return None

    @property
    def native_value(self) -> Any:
        if self._client.device:
            return self.entity_description.value_fn(self._client.device)
        return None

    @property
    def device_info(self) -> DeviceInfo | None:
        """Attach to the same device as the climate entity."""
        base_unique_id = self._base_unique_id()
        if not base_unique_id:
            return None
        return DeviceInfo(identifiers={(DOMAIN, base_unique_id)})

    async def async_update(self) -> None:
        """Nothing to fetch: the climate entity polls the shared client."""
