"""Selects: surround mode, input source and option-style sound settings."""

from __future__ import annotations

from dataclasses import replace

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import SURROUND_MODES
from .coordinator import DenonCoordinator
from .entity import DenonEntity, DenonSettingEntity
from .settings import SETTINGS


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: DenonCoordinator = entry.runtime_data
    async_add_entities(
        [
            DenonSurroundSelect(coordinator, entry),
            *(
                DenonSettingSelect(coordinator, entry, s)
                for s in SETTINGS
                if s.platform == "select"
            ),
        ]
    )


class DenonSurroundSelect(DenonEntity, SelectEntity):
    _attr_name = "Surround mode"

    def __init__(self, coordinator: DenonCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_surround_mode"

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data.mode is not None

    @property
    def options(self) -> list[str]:
        mode = self.coordinator.data.mode
        # Include the receiver's current mode even if it isn't in our list.
        if mode and mode not in SURROUND_MODES:
            return [*SURROUND_MODES, mode]
        return list(SURROUND_MODES)

    @property
    def current_option(self) -> str | None:
        return self.coordinator.data.mode

    async def async_select_option(self, option: str) -> None:
        await self._send(f"MS{option}")
        self.coordinator.async_set_updated_data(
            replace(self.coordinator.data, mode=option)
        )
        # Active channels change with the mode, so re-read them from the receiver.
        await self.coordinator.async_request_refresh()


class DenonSettingSelect(DenonSettingEntity, SelectEntity):
    @property
    def options(self) -> list[str]:
        raw = self._raw
        opts = list(self._setting.options)
        if raw and raw not in opts:
            opts.append(raw)
        return opts

    @property
    def current_option(self) -> str | None:
        return self._raw

    async def async_select_option(self, option: str) -> None:
        await self._write(option)
