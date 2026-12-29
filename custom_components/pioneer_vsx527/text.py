"""Input aliases stored locally in config-entry options."""

from homeassistant.components.text import TextEntity
from homeassistant.const import EntityCategory

from .coordinator import PioneerEntity
from .receiver import SOURCES


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(InputName(entry.runtime_data, src) for src in SOURCES)


class InputName(PioneerEntity, TextEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:rename-box"
    _attr_native_min = 0
    _attr_native_max = 40

    def __init__(self, coordinator, key):
        super().__init__(coordinator, "_name_" + SOURCES[key])
        self.key = key
        self._attr_name = key

    @property
    def available(self):
        return True

    @property
    def native_value(self):
        return self.coordinator.label(self.key)

    @property
    def extra_state_attributes(self):
        return {**super().extra_state_attributes, "vsx527_port": self.key}

    async def async_set_value(self, value):
        self.coordinator.set_name(self.key, value)
