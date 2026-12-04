"""Sliders: channel levels, balance, volume, bass/treble, LFE."""

from __future__ import annotations

import asyncio
from dataclasses import replace

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .client import cv_param
from .const import CHANNELS
from .coordinator import DenonCoordinator
from .entity import DenonEntity, DenonSettingEntity
from .settings import SETTINGS, native_to_raw, raw_to_native

CHANNEL_NAMES = {
    "FL": "Front left",
    "FR": "Front right",
    "C": "Centre",
    "SW": "Subwoofer",
    "SL": "Surround left",
    "SR": "Surround right",
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: DenonCoordinator = entry.runtime_data
    entities: list[NumberEntity] = [
        DenonChannelNumber(coordinator, entry, ch) for ch in CHANNELS
    ]
    entities.append(DenonBalanceNumber(coordinator, entry))
    entities.extend(
        DenonSettingNumber(coordinator, entry, s) for s in SETTINGS if s.platform == "number"
    )
    async_add_entities(entities)


class _LevelBase(DenonEntity, NumberEntity):
    _attr_native_min_value = -12
    _attr_native_max_value = 12
    _attr_native_step = 0.5
    _attr_native_unit_of_measurement = "dB"
    _attr_mode = NumberMode.SLIDER

    @property
    def available(self) -> bool:
        return super().available and self._is_active()

    def _is_active(self) -> bool:
        return True


class DenonChannelNumber(_LevelBase):
    def __init__(self, coordinator, entry, channel: str) -> None:
        super().__init__(coordinator, entry)
        self._channel = channel
        self._attr_unique_id = f"{entry.entry_id}_{channel}"
        self._attr_name = f"{CHANNEL_NAMES[channel]} level"

    def _is_active(self) -> bool:
        return self._channel in self.coordinator.data.levels

    @property
    def native_value(self) -> float | None:
        return self.coordinator.data.levels.get(self._channel)

    async def async_set_native_value(self, value: float) -> None:
        await self._send(f"CV{self._channel} {cv_param(value)}")
        d = self.coordinator.data
        self.coordinator.async_set_updated_data(
            replace(d, levels={**d.levels, self._channel: value})
        )


class DenonBalanceNumber(_LevelBase):
    _attr_name = "Balance"

    def __init__(self, coordinator, entry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_balance"

    def _is_active(self) -> bool:
        lv = self.coordinator.data.levels
        return "FL" in lv and "FR" in lv

    @property
    def native_value(self) -> float | None:
        lv = self.coordinator.data.levels
        if "FL" in lv and "FR" in lv:
            return max(-12.0, min(12.0, lv["FR"] - lv["FL"]))
        return None

    async def async_set_native_value(self, value: float) -> None:
        await self._send(f"CVFL {cv_param(-value / 2)}")
        await asyncio.sleep(0.3)
        await self._send(f"CVFR {cv_param(value / 2)}")
        d = self.coordinator.data
        self.coordinator.async_set_updated_data(
            replace(d, levels={**d.levels, "FL": -value / 2, "FR": value / 2})
        )


class DenonSettingNumber(DenonSettingEntity, NumberEntity):
    _attr_mode = NumberMode.SLIDER

    def __init__(self, coordinator, entry, setting) -> None:
        super().__init__(coordinator, entry, setting)
        self._attr_native_min_value = setting.min
        self._attr_native_max_value = setting.max
        self._attr_native_step = setting.step
        self._attr_native_unit_of_measurement = setting.unit

    @property
    def native_value(self) -> float | None:
        raw = self._raw
        return None if raw is None else raw_to_native(self._setting, raw)

    async def async_set_native_value(self, value: float) -> None:
        await self._write(native_to_raw(self._setting, value))
