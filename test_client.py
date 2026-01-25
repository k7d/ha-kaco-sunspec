#!/usr/bin/env python3
"""Standalone test script for KACO SunSpec client."""

import asyncio
import logging
import sys

from kaco_sunspec import SunSpecClient

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)


async def main():
    host = sys.argv[1] if len(sys.argv) > 1 else "10.0.42.118"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 502

    print(f"Connecting to {host}:{port}...")
    client = SunSpecClient(host, port)

    if not await client.connect():
        print("Failed to connect or verify SunSpec protocol")
        return 1

    print(f"Connected! Discovered models: {list(client._models.keys())}")

    print("\n=== Device Info ===")
    info = await client.read_common()
    if info:
        print(f"  Manufacturer: {info.get('manufacturer', 'N/A')}")
        print(f"  Model:        {info.get('model', 'N/A')}")
        print(f"  Serial:       {info.get('serial', 'N/A')}")
        print(f"  Firmware:     {info.get('firmware', 'N/A')}")
        print(f"  Options:      {info.get('options', 'N/A')}")

    print("\n=== Inverter Data ===")
    data = await client.read_inverter()
    if data:
        print(f"  Status:       {data.get('status', 'N/A')} (code: {data.get('status_code')}, vendor: {data.get('vendor_status')})")
        print(f"  AC Power:     {fmt(data.get('ac_power'))} W")
        print(f"  AC Voltage:   {fmt(data.get('ac_voltage_a'))}/{fmt(data.get('ac_voltage_b'))}/{fmt(data.get('ac_voltage_c'))} V")
        print(f"  AC Current:   {fmt(data.get('ac_current_a'))}/{fmt(data.get('ac_current_b'))}/{fmt(data.get('ac_current_c'))} A")
        print(f"  Frequency:    {fmt(data.get('frequency'))} Hz")
        print(f"  Power Factor: {fmt(data.get('power_factor'))}")
        print(f"  DC Power:     {fmt(data.get('dc_power'))} W")
        print(f"  DC Voltage:   {fmt(data.get('dc_voltage'))} V")
        print(f"  DC Current:   {fmt(data.get('dc_current'))} A")
        print(f"  Total Energy: {fmt(data.get('energy_total'))} Wh")
        print(f"  Cabinet Temp: {fmt(data.get('temp_cabinet'))} C")
        print(f"  Heatsink Temp:{fmt(data.get('temp_heatsink'))} C")

    print("\n=== MPPT Data ===")
    mppt = await client.read_mppt()
    if mppt:
        for i, module in enumerate(mppt, 1):
            print(f"  DC{i} (ID={module.get('id')}): "
                  f"{fmt(module.get('voltage'))} V, "
                  f"{fmt(module.get('current'))} A, "
                  f"{fmt(module.get('power'))} W")
    else:
        print("  No MPPT data available")

    await client.close()
    print("\nConnection closed.")
    return 0


def fmt(value):
    """Format a value for display."""
    if value is None:
        return "N/A"
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
