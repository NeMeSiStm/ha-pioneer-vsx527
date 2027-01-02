"""Local control for the Pioneer VSX-527."""

from homeassistant.const import Platform

DOMAIN = "pioneer_vsx527"
PLATFORMS = [
    Platform.MEDIA_PLAYER, Platform.SELECT, Platform.TEXT, Platform.REMOTE,
    Platform.BUTTON,
]


async def async_setup_entry(hass, entry):
    """Load the native receiver entities."""
    from .coordinator import PioneerCoordinator

    coordinator = entry.runtime_data = PioneerCoordinator(hass, entry)
    await coordinator.async_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    """Unload the native receiver entities and close the connection."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        await entry.runtime_data.client.aclose()
    return unloaded
