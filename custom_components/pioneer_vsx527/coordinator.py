"""A single poll and one serialized AVR connection for all entities."""

from datetime import timedelta
import logging

from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity, DataUpdateCoordinator, UpdateFailed,
)

from . import DOMAIN
from .controls import rename
from .receiver import Receiver, ReceiverError, SOURCES

_LOGGER = logging.getLogger(__name__)


class PioneerCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(
            hass, _LOGGER, name=DOMAIN, config_entry=entry,
            update_interval=timedelta(seconds=10), always_update=False,
        )
        self.entry = entry
        self.client = Receiver(entry.data[CONF_HOST], entry.data[CONF_PORT])
        self.failures = 0

    async def _async_update_data(self):
        try:
            state = await self.client.status()
        except (OSError, ReceiverError) as err:
            self.failures += 1
            if self.failures == 1 and self.data is not None and self.last_update_success:
                _LOGGER.debug("Missed one receiver poll: %s", err)
                return self.data
            raise UpdateFailed("Receiver unavailable") from err
        self.failures = 0
        return state

    async def run(self, operation):
        try:
            state = await operation
        except (OSError, ReceiverError) as err:
            _LOGGER.debug("Receiver command failed: %s", err)
            await self.async_request_refresh()
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="command_failed"
            ) from err
        self.failures = 0
        self.async_set_updated_data(state)

    @property
    def names(self):
        aliases = self.entry.options.get("aliases", {})
        return {key: aliases.get(key, key) for key in SOURCES}

    def label(self, raw):
        return self.names.get(raw, raw)

    def original(self, value):
        return next((k for k, v in self.names.items() if v == value), value)

    def set_name(self, key, value):
        options = dict(self.entry.options)
        try:
            options["aliases"] = rename(options.get("aliases", {}), key, value)
        except ValueError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="invalid_name"
            ) from err
        self.hass.config_entries.async_update_entry(self.entry, options=options)
        self.async_update_listeners()


class PioneerEntity(CoordinatorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, suffix=""):
        super().__init__(coordinator)
        entry = coordinator.entry
        self._attr_unique_id = entry.entry_id + suffix
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)}, manufacturer="Pioneer",
            model="VSX-527", name=entry.title,
        )

    @property
    def extra_state_attributes(self):
        return {"vsx527_id": self.coordinator.entry.entry_id}

    @property
    def powered(self):
        return bool(self.coordinator.data and self.coordinator.data.power)
