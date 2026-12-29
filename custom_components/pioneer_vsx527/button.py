"""Momentary listening mode keys, without an invented active mode."""

from homeassistant.components.button import ButtonEntity

from .controls import MODES
from .coordinator import PioneerEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(ModeButton(entry.runtime_data, name) for name in MODES)


class ModeButton(PioneerEntity, ButtonEntity):
    _attr_icon = "mdi:surround-sound"

    def __init__(self, coordinator, name):
        super().__init__(coordinator, "_mode_" + MODES[name])
        self._attr_name = name

    @property
    def available(self):
        return super().available and self.powered

    @property
    def extra_state_attributes(self):
        return {**super().extra_state_attributes, "vsx527_mode_key": self._attr_name}

    async def async_press(self):
        await self.coordinator.run(self.coordinator.client.press(self._attr_name))
