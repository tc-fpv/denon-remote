"""Buttons: network/USB transport controls (play, pause, stop, next, previous)."""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import DenonEntity


@dataclass(frozen=True)
class Transport:
    key: str
    name: str
    command: str
    icon: str


# Codes from Denon's AVR-X control protocol document (NS9x, "command only").
TRANSPORT = (
    Transport("play", "Play", "NS9A", "mdi:play"),
    Transport("pause", "Pause", "NS9B", "mdi:pause"),
    Transport("stop", "Stop", "NS9C", "mdi:stop"),
    Transport("next", "Next track", "NS9D", "mdi:skip-next"),
    Transport("previous", "Previous track", "NS9E", "mdi:skip-previous"),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities(DenonTransportButton(entry.runtime_data, entry, t) for t in TRANSPORT)


class DenonTransportButton(DenonEntity, ButtonEntity):
    def __init__(self, coordinator, entry: ConfigEntry, transport: Transport) -> None:
        super().__init__(coordinator, entry)
        self._transport = transport
        self._attr_unique_id = f"{entry.entry_id}_{transport.key}"
        self._attr_name = transport.name
        self._attr_icon = transport.icon

    async def async_press(self) -> None:
        await self._send(self._transport.command)
