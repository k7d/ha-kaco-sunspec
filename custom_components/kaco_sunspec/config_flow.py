"""Config flow for KACO SunSpec integration."""

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.data_entry_flow import FlowResult

from .const import (
    DOMAIN,
    CONF_DEVICE_ID,
    CONF_SCAN_INTERVAL,
    DEFAULT_PORT,
    DEFAULT_DEVICE_ID,
    DEFAULT_SCAN_INTERVAL,
)

# Import from parent package
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from kaco_sunspec import SunSpecClient

_LOGGER = logging.getLogger(__name__)


class KacoSunSpecConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for KACO SunSpec."""

    VERSION = 1
    MINOR_VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        errors = {}

        if user_input is not None:
            host = user_input[CONF_HOST]
            port = user_input[CONF_PORT]
            device_id = user_input[CONF_DEVICE_ID]

            # Try to connect and read device info
            client = SunSpecClient(host, port, device_id)
            try:
                if await client.connect():
                    info = await client.read_common()
                    await client.close()

                    # Use serial number as unique ID
                    serial = info.get("serial", "").replace(" ", "_")
                    if serial:
                        await self.async_set_unique_id(serial)
                        self._abort_if_unique_id_configured()

                    # Create title from device info
                    model = info.get("model", "KACO Inverter")
                    title = f"{model} ({host})"

                    return self.async_create_entry(
                        title=title,
                        data={
                            CONF_HOST: host,
                            CONF_PORT: port,
                            CONF_DEVICE_ID: device_id,
                            CONF_SCAN_INTERVAL: user_input[CONF_SCAN_INTERVAL],
                        },
                    )
                else:
                    errors["base"] = "cannot_connect"
            except Exception as e:
                _LOGGER.exception("Error connecting to inverter")
                errors["base"] = "cannot_connect"
            finally:
                await client.close()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_HOST, default="10.0.42.118"): str,
                vol.Required(CONF_PORT, default=DEFAULT_PORT): int,
                vol.Required(CONF_DEVICE_ID, default=DEFAULT_DEVICE_ID): int,
                vol.Required(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): int,
            }),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle reconfiguration."""
        errors = {}
        entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])

        if user_input is not None:
            host = user_input[CONF_HOST]
            port = user_input[CONF_PORT]
            device_id = user_input[CONF_DEVICE_ID]

            client = SunSpecClient(host, port, device_id)
            try:
                if await client.connect():
                    await client.close()
                    return self.async_update_reload_and_abort(
                        entry,
                        data={
                            CONF_HOST: host,
                            CONF_PORT: port,
                            CONF_DEVICE_ID: device_id,
                            CONF_SCAN_INTERVAL: user_input[CONF_SCAN_INTERVAL],
                        },
                    )
                else:
                    errors["base"] = "cannot_connect"
            except Exception:
                errors["base"] = "cannot_connect"
            finally:
                await client.close()

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema({
                vol.Required(CONF_HOST, default=entry.data.get(CONF_HOST, "10.0.42.118")): str,
                vol.Required(CONF_PORT, default=entry.data.get(CONF_PORT, DEFAULT_PORT)): int,
                vol.Required(CONF_DEVICE_ID, default=entry.data.get(CONF_DEVICE_ID, DEFAULT_DEVICE_ID)): int,
                vol.Required(CONF_SCAN_INTERVAL, default=entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)): int,
            }),
            errors=errors,
        )
