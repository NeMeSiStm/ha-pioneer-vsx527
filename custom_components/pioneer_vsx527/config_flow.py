"""Set up a receiver through the Home Assistant UI."""

from ipaddress import IPv4Address

try:
    import probatio as vol
except ImportError:
    import voluptuous as vol

from homeassistant.config_entries import ConfigFlow
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers import config_validation as cv

from . import DOMAIN
from .receiver import DEFAULT_PORT, Receiver, ReceiverError


class PioneerConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add the VSX-527 without changing its state."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                host = str(IPv4Address(user_input[CONF_HOST].strip()))
            except ValueError:
                errors[CONF_HOST] = "invalid_host"
            else:
                self._async_abort_entries_match({CONF_HOST: host})
                port = user_input[CONF_PORT]
                try:
                    await Receiver(host, port).status()
                except (OSError, ReceiverError):
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(
                        title="Pioneer VSX-527",
                        data={CONF_HOST: host, CONF_PORT: port},
                    )
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_PORT, default=DEFAULT_PORT): cv.port,
            }),
            errors=errors,
        )
