"""Main-zone media player, retaining the original entity identity."""

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass, MediaPlayerEntity, MediaPlayerEntityFeature, MediaPlayerState,
)

from .coordinator import PioneerEntity
from .receiver import MAX_VOLUME, display_volume

PARALLEL_UPDATES = 0


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([PioneerPlayer(entry.runtime_data)])


class PioneerPlayer(PioneerEntity, MediaPlayerEntity):
    _attr_name = None
    _attr_device_class = MediaPlayerDeviceClass.RECEIVER
    _attr_volume_step = 1 / MAX_VOLUME
    _attr_supported_features = (
        MediaPlayerEntityFeature.SELECT_SOURCE
        | MediaPlayerEntityFeature.VOLUME_STEP
        | MediaPlayerEntityFeature.VOLUME_SET
        | MediaPlayerEntityFeature.VOLUME_MUTE
        | MediaPlayerEntityFeature.TURN_ON
        | MediaPlayerEntityFeature.TURN_OFF
    )

    @property
    def state(self):
        return MediaPlayerState.ON if self.powered else MediaPlayerState.OFF

    @property
    def source(self):
        return self.coordinator.label(self.coordinator.data.source) if self.powered else None

    @property
    def media_title(self):
        return self.source

    @property
    def source_list(self):
        return list(self.coordinator.names.values())

    @property
    def extra_state_attributes(self):
        state = self.coordinator.data
        return {
            **super().extra_state_attributes,
            "vsx527_inputs": self.coordinator.names,
            "vsx527_input": state.source if state else None,
        }

    @property
    def volume_level(self):
        raw = self.coordinator.data.volume if self.powered else None
        return display_volume(raw) / MAX_VOLUME if raw is not None else None

    @property
    def is_volume_muted(self):
        return self.coordinator.data.muted if self.powered else None

    async def async_turn_on(self):
        await self.coordinator.run(self.coordinator.client.power(True))

    async def async_turn_off(self):
        await self.coordinator.run(self.coordinator.client.power(False))

    async def async_select_source(self, source):
        await self.coordinator.run(
            self.coordinator.client.select_source(self.coordinator.original(source))
        )

    async def async_set_volume_level(self, volume):
        await self.coordinator.run(self.coordinator.client.set_volume(volume))

    async def async_volume_up(self):
        await self.coordinator.run(self.coordinator.client.step(True))

    async def async_volume_down(self):
        await self.coordinator.run(self.coordinator.client.step(False))

    async def async_mute_volume(self, mute):
        await self.coordinator.run(self.coordinator.client.mute(mute))
