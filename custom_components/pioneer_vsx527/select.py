"""Native input dropdown on the Home Assistant device page."""

from homeassistant.components.select import SelectEntity

from .coordinator import PioneerEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([InputSelect(entry.runtime_data, "_input")])


class InputSelect(PioneerEntity, SelectEntity):
    _attr_translation_key = "input"
    _attr_icon = "mdi:video-input-hdmi"

    @property
    def available(self):
        return super().available and self.powered

    @property
    def current_option(self):
        return self.coordinator.label(self.coordinator.data.source) if self.powered else None

    @property
    def options(self):
        options = list(self.coordinator.names.values())
        if self.current_option and self.current_option not in options:
            options.append(self.current_option)
        return options

    async def async_select_option(self, option):
        if option != self.current_option:
            await self.coordinator.run(
                self.coordinator.client.select_source(self.coordinator.original(option))
            )
