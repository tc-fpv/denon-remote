"""Shared entity bases."""

from __future__ import annotations

from dataclasses import replace

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, EntityCategory
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .client import DenonError
from .const import DOMAIN
from .coordinator import DenonCoordinator
from .settings import Setting


class DenonEntity(CoordinatorEntity[DenonCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: DenonCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"Denon {entry.data[CONF_HOST]}",
            manufacturer="Denon",
        )

    async def _send(self, command: str) -> None:
        try:
            await self.coordinator.client.send(command)
        except DenonError as err:
            raise HomeAssistantError(str(err)) from err


class DenonSettingEntity(DenonEntity):
    """An entity backed by one entry in settings.SETTINGS."""

    def __init__(
        self, coordinator: DenonCoordinator, entry: ConfigEntry, setting: Setting
    ) -> None:
        super().__init__(coordinator, entry)
        self._setting = setting
        self._attr_unique_id = f"{entry.entry_id}_{setting.key}"
        self._attr_name = setting.name
        if setting.config:
            self._attr_entity_category = EntityCategory.CONFIG

    @property
    def available(self) -> bool:
        return super().available and self._setting.key in self.coordinator.data.values

    @property
    def _raw(self) -> str | None:
        return self.coordinator.data.values.get(self._setting.key)

    async def _write(self, value: str) -> None:
        await self._send(self._setting.command.format(value=value))
        d = self.coordinator.data
        self.coordinator.async_set_updated_data(
            replace(d, values={**d.values, self._setting.key: value})
        )
        if self._setting.refresh:
            await self.coordinator.async_request_refresh()
