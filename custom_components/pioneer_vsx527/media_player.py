"""Media controls for the Pioneer VSX-527."""

from datetime import timedelta
import logging

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo

from . import DOMAIN
from .receiver import MAX_VOLUME, SOURCES, Receiver, ReceiverError, display_volume

SCAN_INTERVAL = timedelta(seconds=10)
_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    """Add one media player per receiver."""
    client = Receiver(entry.data[CONF_HOST], entry.data[CONF_PORT])
    async_add_entities([PioneerPlayer(entry, client)], True)


class PioneerPlayer(MediaPlayerEntity):
    """Expose the main zone with confirmed state only."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_device_class = MediaPlayerDeviceClass.RECEIVER
    _attr_source_list = list(SOURCES)
    _attr_volume_step = 1 / MAX_VOLUME
    _attr_supported_features = (
        MediaPlayerEntityFeature.SELECT_SOURCE
        | MediaPlayerEntityFeature.VOLUME_STEP
        | MediaPlayerEntityFeature.VOLUME_SET
        | MediaPlayerEntityFeature.VOLUME_MUTE
        | MediaPlayerEntityFeature.TURN_ON
        | MediaPlayerEntityFeature.TURN_OFF
    )

    def __init__(self, entry, client):
        self._client = client
        self._attr_unique_id = entry.entry_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            manufacturer="Pioneer",
            model="VSX-527",
            name=entry.title,
        )

    def _apply(self, data):
        self._attr_available = True
        self._attr_state = MediaPlayerState.ON if data.power else MediaPlayerState.OFF
        self._attr_source = data.source
        self._attr_volume_level = (
            display_volume(data.volume) / MAX_VOLUME if data.volume is not None else None
        )
        self._attr_is_volume_muted = data.muted

    async def async_update(self):
        try:
            self._apply(await self._client.status())
        except (OSError, ReceiverError) as err:
            if self.available:
                _LOGGER.warning("Pioneer VSX-527 unavailable: %s", err)
            self._attr_available = False

    async def _control(self, operation):
        try:
            self._apply(await operation)
        except (OSError, ReceiverError) as err:
            await self.async_update()
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="command_failed"
            ) from err
        finally:
            self.async_write_ha_state()

    async def async_turn_on(self):
        await self._control(self._client.power(True))

    async def async_turn_off(self):
        await self._control(self._client.power(False))

    async def async_select_source(self, source):
        await self._control(self._client.select_source(source))

    async def async_set_volume_level(self, volume):
        await self._control(self._client.set_volume(volume))

    async def async_volume_up(self):
        await self._control(self._client.step(True))

    async def async_volume_down(self):
        await self._control(self._client.step(False))

    async def async_mute_volume(self, mute):
        await self._control(self._client.mute(mute))
