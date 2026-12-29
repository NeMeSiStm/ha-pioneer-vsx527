"""Source-aware remote keys. Sending a key does not identify a sound mode."""

from homeassistant.components.remote import RemoteEntity
from homeassistant.exceptions import HomeAssistantError

from .controls import keys_for
from .coordinator import PioneerEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([PioneerRemote(entry.runtime_data, "_remote")])


class PioneerRemote(PioneerEntity, RemoteEntity):
    _attr_translation_key = "test_keys"

    @property
    def is_on(self):
        return self.powered

    @property
    def extra_state_attributes(self):
        source = self.coordinator.data.source if self.powered else None
        return {
            **super().extra_state_attributes,
            "vsx527_keys": list(keys_for(source)) if self.powered else [],
        }

    async def async_turn_on(self, **kwargs):
        await self.coordinator.run(self.coordinator.client.power(True))

    async def async_turn_off(self, **kwargs):
        await self.coordinator.run(self.coordinator.client.power(False))

    async def async_send_command(self, command, **kwargs):
        commands = [command] if isinstance(command, str) else list(command)
        if len(commands) != 1 or kwargs.get("num_repeats", 1) != 1:
            raise HomeAssistantError("Send one receiver key at a time")
        await self.coordinator.run(self.coordinator.client.press(commands[0]))
