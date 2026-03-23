"""DataUpdateCoordinator for KACO SunSpec integration."""

from datetime import timedelta
import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from kaco_sunspec import SunSpecClient

_LOGGER = logging.getLogger(__name__)


class KacoSunSpecCoordinator(DataUpdateCoordinator):
    """Coordinator to manage data updates from KACO inverter."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: SunSpecClient,
        scan_interval: int,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name="KACO SunSpec",
            update_interval=timedelta(seconds=scan_interval),
        )
        self.client = client

    async def _async_update_data(self) -> dict:
        """Fetch data from the inverter."""
        try:
            if not await self.client.ensure_connected():
                raise UpdateFailed("Failed to connect to inverter")

            data = await self.client.read_all()
            if not data:
                await self.client.close()
                raise UpdateFailed("No data received from inverter")
            return data
        except Exception as err:
            await self.client.close()
            raise UpdateFailed(f"Error communicating with inverter: {err}") from err
