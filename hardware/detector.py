"""
Hardware auto-detector — scans cameras, serial ports, and GPIO availability.
Used by the HardwareAgent and available as a standalone utility.
"""

import logging
from typing import Any

logger = logging.getLogger("hardware.detector")


def detect_cameras() -> list[dict]:
    """Scan for available cameras by trying OpenCV indices 0-3."""
    cameras = []
    try:
        import cv2
        for i in range(4):
            cap = cv2.VideoCapture(i)
            if cap.isOpened():
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                cameras.append({
                    "index": i,
                    "resolution": f"{width}x{height}",
                    "status": "available",
                })
                cap.release()
    except ImportError:
        logger.warning("OpenCV not available; camera detection skipped.")
    return cameras


def detect_serial_ports() -> list[dict]:
    """List all available serial ports."""
    ports = []
    try:
        import serial.tools.list_ports
        for p in serial.tools.list_ports.comports():
            ports.append({
                "device": p.device,
                "description": p.description,
                "manufacturer": p.manufacturer or "unknown",
                "hwid": p.hwid,
            })
    except ImportError:
        logger.warning("pyserial not available; serial detection skipped.")
    return ports


def detect_gpio() -> bool:
    """Return True if Raspberry Pi GPIO is available."""
    try:
        import RPi.GPIO  # noqa
        return True
    except (ImportError, RuntimeError):
        return False


def detect_all() -> dict[str, Any]:
    """Run full hardware detection and return results."""
    return {
        "cameras": detect_cameras(),
        "serial_ports": detect_serial_ports(),
        "gpio_available": detect_gpio(),
    }
