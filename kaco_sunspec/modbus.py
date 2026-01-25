"""Async Modbus TCP client wrapper for SunSpec communication."""

import logging
import struct
from pymodbus.client import AsyncModbusTcpClient
from pymodbus import ExceptionResponse

_LOGGER = logging.getLogger(__name__)


class ModbusError(Exception):
    """Exception for Modbus communication errors."""


async def connect(host: str, port: int = 502) -> AsyncModbusTcpClient:
    """Connect to a Modbus TCP device."""
    client = AsyncModbusTcpClient(host=host, port=port)
    await client.connect()
    if not client.connected:
        raise ModbusError(f"Failed to connect to {host}:{port}")
    return client


async def read_holding_registers(
    client: AsyncModbusTcpClient,
    address: int,
    count: int,
    device_id: int = 1
) -> list[int] | None:
    """Read holding registers from the device."""
    try:
        rr = await client.read_holding_registers(address, count=count, device_id=device_id)
        if rr.isError() or isinstance(rr, ExceptionResponse):
            _LOGGER.warning(f"Modbus error reading registers {address}-{address+count}: {rr}")
            return None
        return rr.registers
    except Exception as e:
        _LOGGER.warning(f"Exception reading registers {address}-{address+count}: {e}")
        return None


async def read_uint16(
    client: AsyncModbusTcpClient,
    address: int,
    device_id: int = 1
) -> int | None:
    """Read a single unsigned 16-bit register."""
    regs = await read_holding_registers(client, address, 1, device_id)
    if regs is None or len(regs) == 0:
        return None
    return regs[0]


async def read_int16(
    client: AsyncModbusTcpClient,
    address: int,
    device_id: int = 1
) -> int | None:
    """Read a single signed 16-bit register (2's complement)."""
    regs = await read_holding_registers(client, address, 1, device_id)
    if regs is None or len(regs) == 0:
        return None
    value = regs[0]
    if value >= 0x8000:
        value -= 0x10000
    return value


async def read_uint32(
    client: AsyncModbusTcpClient,
    address: int,
    device_id: int = 1
) -> int | None:
    """Read an unsigned 32-bit value from 2 registers (big-endian)."""
    regs = await read_holding_registers(client, address, 2, device_id)
    if regs is None or len(regs) < 2:
        return None
    return (regs[0] << 16) | regs[1]


async def read_string(
    client: AsyncModbusTcpClient,
    address: int,
    length: int,
    device_id: int = 1
) -> str | None:
    """Read a string from registers (2 chars per register, big-endian)."""
    reg_count = (length + 1) // 2
    regs = await read_holding_registers(client, address, reg_count, device_id)
    if regs is None:
        return None

    chars = []
    for reg in regs:
        chars.append(chr((reg >> 8) & 0xFF))
        chars.append(chr(reg & 0xFF))

    result = ''.join(chars[:length])
    return result.rstrip('\x00').strip()
