"""Polls the receiver for channel levels, surround mode and settings."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta
import logging
import re

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import DenonClient, DenonError, param_to_db
from .const import CHANNELS, DOMAIN
from .settings import SETTINGS, parse_values

_LOGGER = logging.getLogger(__name__)
_MODE_RX = re.compile(r"MS(?!\?)(.+)")


@dataclass
class DenonData:
    """Everything the entities read."""

    levels: dict[str, float] = field(default_factory=dict)  # active channels only
    mode: str | None = None  # surround mode
    values: dict[str, str] = field(default_factory=dict)  # setting key -> raw value


class DenonCoordinator(DataUpdateCoordinator[DenonData]):
    def __init__(self, hass: HomeAssistant, client: DenonClient) -> None:
        super().__init__(
            hass, _LOGGER, name=DOMAIN, update_interval=timedelta(seconds=10)
        )
        self.client = client

    async def _async_update_data(self) -> DenonData:
        queries = ["CV?", "MS?", *(s.query for s in SETTINGS)]
        try:
            lines = await self.client.send_many(queries)
        except DenonError as err:
            raise UpdateFailed(str(err)) from err

        levels: dict[str, float] = {}
        mode = None
        for line in lines:
            line = line.strip()
            if line.startswith("CV") and " " in line:
                ch, _, param = line[2:].partition(" ")
                if ch in CHANNELS and param.isdigit():
                    levels[ch] = param_to_db(param)
            elif mode is None and (m := _MODE_RX.fullmatch(line)):
                mode = m.group(1)

        # A receiver in standby may answer little or nothing: that is not an error.
        # Entities for values it didn't report simply show as unavailable.
        return DenonData(levels=levels, mode=mode, values=parse_values(lines))
