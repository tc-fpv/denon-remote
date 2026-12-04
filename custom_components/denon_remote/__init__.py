"""Denon Remote integration."""

from __future__ import annotations

import asyncio
import logging

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .client import DenonClient, DenonError, cv_param
from .const import (
    CHANNELS,
    DOMAIN,
    SERVICE_COMMAND,
    SERVICE_SET_BALANCE,
    SERVICE_SET_CHANNEL_LEVEL,
)

from .coordinator import DenonCoordinator

PLATFORMS = ["number", "select", "switch"]

_LOGGER = logging.getLogger(__name__)

COMMAND_SCHEMA = vol.Schema({vol.Required("command"): cv.string})
CHANNEL_SCHEMA = vol.Schema(
    {
        vol.Required("channel"): vol.All(cv.string, vol.Upper, vol.In(CHANNELS)),
        vol.Required("level_db"): vol.All(vol.Coerce(float), vol.Range(min=-12, max=12)),
    }
)
BALANCE_SCHEMA = vol.Schema(
    {vol.Required("balance_db"): vol.All(vol.Coerce(float), vol.Range(min=-12, max=12))}
)


def _client(hass: HomeAssistant) -> DenonClient:
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        raise ServiceValidationError("Denon Remote is not configured")
    return entries[0].runtime_data.client


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register services once for the domain."""

    async def _run(coro):
        try:
            return await coro
        except DenonError as err:
            raise HomeAssistantError(str(err)) from err

    async def handle_command(call: ServiceCall) -> ServiceResponse:
        cmd = call.data["command"]
        lines = await _run(_client(hass).send(cmd))
        _LOGGER.debug("%s -> %s", cmd, lines)
        return {"lines": lines}

    async def handle_channel(call: ServiceCall) -> None:
        ch, db = call.data["channel"], call.data["level_db"]
        await _run(_client(hass).send(f"CV{ch} {cv_param(db)}"))

    async def handle_balance(call: ServiceCall) -> None:
        b = call.data["balance_db"]
        client = _client(hass)
        await _run(client.send(f"CVFL {cv_param(-b / 2)}"))
        await asyncio.sleep(0.3)
        await _run(client.send(f"CVFR {cv_param(b / 2)}"))

    hass.services.async_register(
        DOMAIN,
        SERVICE_COMMAND,
        handle_command,
        schema=COMMAND_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SET_CHANNEL_LEVEL, handle_channel, schema=CHANNEL_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SET_BALANCE, handle_balance, schema=BALANCE_SCHEMA
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Create the client for this entry."""
    client = DenonClient(entry.data[CONF_HOST], entry.data[CONF_PORT])
    coordinator = DenonCoordinator(hass, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
