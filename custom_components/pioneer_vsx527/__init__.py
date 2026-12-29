"""Local control for the Pioneer VSX-527."""

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform

DOMAIN = "pioneer_vsx527"
PANEL = "pioneer-vsx527"
MODULE = "/pioneer_vsx527/panel.js"
PLATFORMS = [
    Platform.MEDIA_PLAYER, Platform.SELECT, Platform.TEXT, Platform.REMOTE,
    Platform.BUTTON,
]


async def async_setup(hass, config):
    """Serve the local panel module once, including across entry reloads."""
    await hass.http.async_register_static_paths([
        StaticPathConfig(MODULE, str(Path(__file__).with_name("panel.js")), False)
    ])
    return True


async def async_setup_entry(hass, entry):
    from .coordinator import PioneerCoordinator

    coordinator = entry.runtime_data = PioneerCoordinator(hass, entry)
    await coordinator.async_refresh()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    loaded = hass.data.setdefault(DOMAIN, set())
    if not loaded:
        await panel_custom.async_register_panel(
            hass, frontend_url_path=PANEL, webcomponent_name="vsx527-panel",
            sidebar_title="Pioneer VSX-527", sidebar_icon="mdi:audio-video",
            module_url=MODULE + "?v=1.1.0", embed_iframe=False,
        )
    loaded.add(entry.entry_id)
    return True


async def async_unload_entry(hass, entry):
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    loaded = hass.data[DOMAIN]
    loaded.discard(entry.entry_id)
    if not loaded:
        frontend.async_remove_panel(hass, PANEL)
    return True
