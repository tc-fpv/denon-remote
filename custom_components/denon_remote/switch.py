"""Switches: power, mute and on/off sound settings."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import DenonSettingEntity
from .settings import SETTINGS


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities(
        DenonSwitch(entry.runtime_data, entry, s) for s in SETTINGS if s.platform == "switch"
    )


class DenonSwitch(DenonSettingEntity, SwitchEntity):
    @property
    def is_on(self) -> bool | None:
        raw = self._raw
        return None if raw is None else raw == self._setting.on

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._write(self._setting.on)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._write(self._setting.off)
