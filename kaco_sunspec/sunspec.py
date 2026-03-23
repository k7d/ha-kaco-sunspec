"""SunSpec protocol client for KACO inverters."""

import asyncio
import logging
from . import modbus
from .models import (
    SUNSPEC_BASE_ADDRESS,
    SUNSPEC_IDENTIFIER,
    MODEL_COMMON,
    MODEL_INVERTER_3PHASE,
    MODEL_MPPT,
    MODEL_END,
    INVERTER_STATES,
    MODEL_103_OFFSETS,
    MODEL_160_OFFSETS,
    MODEL_160_MODULE_SIZE,
    MODEL_160_MODULE_OFFSETS,
    MODEL_1_LENGTH,
)

_LOGGER = logging.getLogger(__name__)


def apply_scale(raw: int | None, sf: int | None) -> float | None:
    """Apply scale factor to a raw value."""
    if raw is None or sf is None:
        return None
    # Check for "not implemented" values
    if raw in (0x7FFF, 0xFFFF, -32768, 32767, 65535):
        return None
    if sf == -32768:
        return None
    return raw * (10 ** sf)


class SunSpecClient:
    """SunSpec protocol client for KACO inverters."""

    def __init__(self, host: str, port: int = 502, device_id: int = 1):
        """Initialize the client."""
        self.host = host
        self.port = port
        self.device_id = device_id
        self._client = None
        self._models: dict[int, int] = {}  # model_id -> base_address

    async def connect(self) -> bool:
        """Connect to the inverter and discover SunSpec models."""
        try:
            self._client = await modbus.connect(self.host, self.port)

            # Verify SunSpec identifier
            identifier = await modbus.read_uint32(
                self._client, SUNSPEC_BASE_ADDRESS, self.device_id
            )
            if identifier is None:
                _LOGGER.error("Failed to read SunSpec identifier")
                return False
            if identifier != SUNSPEC_IDENTIFIER:
                _LOGGER.error(
                    f"Invalid SunSpec identifier: 0x{identifier:08X} "
                    f"(expected 0x{SUNSPEC_IDENTIFIER:08X})"
                )
                return False

            # Discover models
            self._models = await self.discover_models()
            _LOGGER.info(f"Discovered SunSpec models: {list(self._models.keys())}")

            # We need at least model 1 (common) to proceed
            if MODEL_COMMON not in self._models:
                _LOGGER.error("Model 1 (Common) not found, cannot proceed")
                return False

            return True

        except modbus.ModbusError as e:
            _LOGGER.error(f"Connection failed: {e}")
            return False
        except Exception as e:
            _LOGGER.error(f"Unexpected error during connect: {e}")
            return False

    async def close(self):
        """Close the connection."""
        if self._client:
            self._client.close()
            self._client = None

    async def ensure_connected(self) -> bool:
        """Ensure there is a live Modbus connection."""
        if self._client and getattr(self._client, "connected", False):
            return True

        await self.close()
        self._models = {}
        return await self.connect()

    async def discover_models(self) -> dict[int, int]:
        """Discover available SunSpec models.

        Returns a dict mapping model_id to the base address of that model's data.
        """
        models = {}
        # Start after "SunS" identifier (2 registers)
        address = SUNSPEC_BASE_ADDRESS + 2
        consecutive_errors = 0
        max_errors = 3

        while consecutive_errors < max_errors:
            # Small delay between reads to avoid overwhelming the inverter
            await asyncio.sleep(0.1)

            # Read model ID and length
            try:
                regs = await modbus.read_holding_registers(
                    self._client, address, 2, self.device_id
                )
            except Exception as e:
                _LOGGER.warning(f"Exception reading model header at {address}: {e}")
                consecutive_errors += 1
                continue

            if regs is None:
                _LOGGER.warning(f"Failed to read model header at {address}")
                consecutive_errors += 1
                continue

            consecutive_errors = 0  # Reset on success
            model_id = regs[0]
            length = regs[1]

            if model_id == MODEL_END:
                _LOGGER.debug(f"End of model map at address {address}")
                break

            if length == 0 or length > 1000:
                _LOGGER.warning(
                    f"Invalid model length {length} at {address}, stopping discovery"
                )
                break

            # Store base address (where model data starts, after ID and length)
            data_address = address + 2
            models[model_id] = data_address
            _LOGGER.debug(
                f"Found model {model_id} at address {data_address} "
                f"(length={length})"
            )

            # Move to next model
            address = data_address + length

        if consecutive_errors >= max_errors:
            _LOGGER.warning(
                f"Stopped model discovery after {max_errors} consecutive errors"
            )

        return models

    async def read_common(self) -> dict:
        """Read Model 1 (Common) data: manufacturer, model, serial, firmware."""
        if MODEL_COMMON not in self._models:
            _LOGGER.warning("Model 1 (Common) not available")
            return {}

        base = self._models[MODEL_COMMON]

        # Read all common data in one request
        regs = await modbus.read_holding_registers(
            self._client, base, MODEL_1_LENGTH, self.device_id
        )
        if regs is None:
            return {}

        def decode_string(start: int, length: int) -> str:
            """Decode a string from register values."""
            chars = []
            reg_count = (length + 1) // 2
            for i in range(reg_count):
                if start + i >= len(regs):
                    break
                reg = regs[start + i]
                chars.append(chr((reg >> 8) & 0xFF))
                chars.append(chr(reg & 0xFF))
            return ''.join(chars[:length]).rstrip('\x00').strip()

        return {
            "manufacturer": decode_string(0, 32),
            "model": decode_string(16, 32),
            "options": decode_string(32, 16),
            "firmware": decode_string(40, 16),
            "serial": decode_string(48, 32),
        }

    async def read_inverter(self) -> dict:
        """Read Model 103 (3-phase inverter) data."""
        if MODEL_INVERTER_3PHASE not in self._models:
            _LOGGER.warning("Model 103 (3-phase inverter) not available")
            return {}

        base = self._models[MODEL_INVERTER_3PHASE]

        # Read all model 103 registers (50 registers)
        regs = await modbus.read_holding_registers(
            self._client, base, 50, self.device_id
        )
        if regs is None:
            return {}

        def u16(offset: int) -> int | None:
            if offset >= len(regs):
                return None
            return regs[offset]

        def i16(offset: int) -> int | None:
            if offset >= len(regs):
                return None
            value = regs[offset]
            if value >= 0x8000:
                value -= 0x10000
            return value

        def u32(offset: int) -> int | None:
            if offset + 1 >= len(regs):
                return None
            return (regs[offset] << 16) | regs[offset + 1]

        # Read scale factors
        a_sf = i16(MODEL_103_OFFSETS["A_SF"])
        v_sf = i16(MODEL_103_OFFSETS["V_SF"])
        w_sf = i16(MODEL_103_OFFSETS["W_SF"])
        hz_sf = i16(MODEL_103_OFFSETS["Hz_SF"])
        pf_sf = i16(MODEL_103_OFFSETS["PF_SF"])
        wh_sf = i16(MODEL_103_OFFSETS["WH_SF"])
        dca_sf = i16(MODEL_103_OFFSETS["DCA_SF"])
        dcv_sf = i16(MODEL_103_OFFSETS["DCV_SF"])
        dcw_sf = i16(MODEL_103_OFFSETS["DCW_SF"])
        tmp_sf = i16(MODEL_103_OFFSETS["Tmp_SF"])

        # Get operating state and event flags
        state_code = u16(MODEL_103_OFFSETS["St"])
        state = INVERTER_STATES.get(state_code, f"Unknown ({state_code})")
        vendor_state = u16(MODEL_103_OFFSETS["StVnd"])
        evt1 = u32(MODEL_103_OFFSETS["Evt1"])
        evt2 = u32(MODEL_103_OFFSETS["Evt2"])
        evt_vnd1 = u32(MODEL_103_OFFSETS["EvtVnd1"])
        evt_vnd2 = u32(MODEL_103_OFFSETS["EvtVnd2"])
        evt_vnd3 = u32(MODEL_103_OFFSETS["EvtVnd3"])
        evt_vnd4 = u32(MODEL_103_OFFSETS["EvtVnd4"])

        return {
            # AC measurements
            "ac_current": apply_scale(u16(MODEL_103_OFFSETS["A"]), a_sf),
            "ac_current_a": apply_scale(u16(MODEL_103_OFFSETS["AphA"]), a_sf),
            "ac_current_b": apply_scale(u16(MODEL_103_OFFSETS["AphB"]), a_sf),
            "ac_current_c": apply_scale(u16(MODEL_103_OFFSETS["AphC"]), a_sf),
            "ac_voltage_a": apply_scale(u16(MODEL_103_OFFSETS["PhVphA"]), v_sf),
            "ac_voltage_b": apply_scale(u16(MODEL_103_OFFSETS["PhVphB"]), v_sf),
            "ac_voltage_c": apply_scale(u16(MODEL_103_OFFSETS["PhVphC"]), v_sf),
            "ac_power": apply_scale(i16(MODEL_103_OFFSETS["W"]), w_sf),
            "frequency": apply_scale(u16(MODEL_103_OFFSETS["Hz"]), hz_sf),
            "power_factor": apply_scale(i16(MODEL_103_OFFSETS["PF"]), pf_sf),
            # DC measurements (aggregate)
            "dc_current": apply_scale(u16(MODEL_103_OFFSETS["DCA"]), dca_sf),
            "dc_voltage": apply_scale(u16(MODEL_103_OFFSETS["DCV"]), dcv_sf),
            "dc_power": apply_scale(i16(MODEL_103_OFFSETS["DCW"]), dcw_sf),
            # Energy
            "energy_total": apply_scale(u32(MODEL_103_OFFSETS["WH"]), wh_sf),
            # Temperature
            "temp_cabinet": apply_scale(i16(MODEL_103_OFFSETS["TmpCab"]), tmp_sf),
            "temp_heatsink": apply_scale(i16(MODEL_103_OFFSETS["TmpSnk"]), tmp_sf),
            # Status
            "status": state,
            "status_code": state_code,
            "vendor_status": vendor_state,
            "evt1": evt1,
            "evt2": evt2,
            "evt_vnd1": evt_vnd1,
            "evt_vnd2": evt_vnd2,
            "evt_vnd3": evt_vnd3,
            "evt_vnd4": evt_vnd4,
        }

    async def read_mppt(self) -> list[dict]:
        """Read Model 160 (MPPT) per-string DC measurements."""
        if MODEL_MPPT not in self._models:
            _LOGGER.warning("Model 160 (MPPT) not available")
            return []

        base = self._models[MODEL_MPPT]

        # Read header (8 registers including scale factors and module count)
        header = await modbus.read_holding_registers(
            self._client, base, 8, self.device_id
        )
        if header is None:
            return []

        def i16(value: int) -> int:
            if value >= 0x8000:
                value -= 0x10000
            return value

        dca_sf = i16(header[MODEL_160_OFFSETS["DCA_SF"]])
        dcv_sf = i16(header[MODEL_160_OFFSETS["DCV_SF"]])
        dcw_sf = i16(header[MODEL_160_OFFSETS["DCW_SF"]])
        num_modules = header[MODEL_160_OFFSETS["N"]]

        _LOGGER.debug(
            f"MPPT: {num_modules} modules, SF: dca={dca_sf}, dcv={dcv_sf}, dcw={dcw_sf}"
        )

        modules = []
        module_base = base + 8  # Module data starts after header

        for i in range(num_modules):
            addr = module_base + (i * MODEL_160_MODULE_SIZE)
            mod_regs = await modbus.read_holding_registers(
                self._client, addr, MODEL_160_MODULE_SIZE, self.device_id
            )
            if mod_regs is None:
                continue

            module_id = mod_regs[MODEL_160_MODULE_OFFSETS["ID"]]
            dca_raw = mod_regs[MODEL_160_MODULE_OFFSETS["DCA"]]
            dcv_raw = mod_regs[MODEL_160_MODULE_OFFSETS["DCV"]]
            dcw_raw = mod_regs[MODEL_160_MODULE_OFFSETS["DCW"]]

            modules.append({
                "id": module_id,
                "current": apply_scale(dca_raw, dca_sf),
                "voltage": apply_scale(dcv_raw, dcv_sf),
                "power": apply_scale(dcw_raw, dcw_sf),
            })

        return modules

    async def read_all(self) -> dict:
        """Read all available data from the inverter."""
        data = {}

        common = await self.read_common()
        if common:
            data["device"] = common

        inverter = await self.read_inverter()
        if inverter:
            data["inverter"] = inverter

        mppt = await self.read_mppt()
        if mppt:
            data["mppt"] = mppt

        return data
