"""
Hardware Agent — auto-detects cameras, serial ports, and GPIO availability at startup.
"""

import asyncio
import logging
from typing import Any

from core.base_agent import BaseAgent

logger = logging.getLogger("agent.hardware")


class HardwareAgent(BaseAgent):
    """
    Scans for available hardware at startup and on request.

    Publishes to:
        hardware.discovered — {cameras, serial_ports, gpio_available}

    Subscribes to:
        hardware.scan       — triggers a fresh scan
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(name="hardware", **kwargs)
        self._discovered: dict = {}

    async def setup(self) -> None:
        await self.subscribe("hardware.scan", self._handle_scan_request)
        # Auto-scan on startup
        await self._do_scan()
        logger.info("HardwareAgent ready. Discovered: %s", self._discovered)

    async def _run_loop(self) -> None:
        while self._running:
            await asyncio.sleep(30.0)  # Re-scan every 30 seconds
            await self._do_scan()

    async def _handle_scan_request(self, data: Any) -> None:
        await self._do_scan()

    async def _do_scan(self) -> None:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, self._scan_hardware)
        self._discovered = result
        await self.publish("hardware.discovered", result)

    def _scan_hardware(self) -> dict:
        """Synchronous hardware scan (runs in thread pool)."""
        return {
            "cameras": self._detect_cameras(),
            "serial_ports": self._detect_serial_ports(),
            "gpio_available": self._detect_gpio(),
        }

    def _detect_cameras(self) -> list[dict]:
        """Try opening camera indices 0-3 to find available cameras."""
        cameras = []
        try:
            import cv2
            for i in range(4):
                cap = cv2.VideoCapture(i)
                if cap.isOpened():
                    cameras.append({"index": i, "status": "available"})
                    cap.release()
        except ImportError:
            logger.warning("OpenCV not installed; cannot detect cameras.")
        except Exception as e:
            logger.warning("Camera detection error: %s", e)
        return cameras

    def _detect_serial_ports(self) -> list[dict]:
        """List all available serial ports."""
        ports = []
        try:
            import serial.tools.list_ports
            for p in serial.tools.list_ports.comports():
                ports.append({
                    "device": p.device,
                    "description": p.description,
                    "hwid": p.hwid,
                })
        except ImportError:
            logger.warning("pyserial not installed; cannot detect serial ports.")
        except Exception as e:
            logger.warning("Serial detection error: %s", e)
        return ports

    def _detect_gpio(self) -> bool:
        """Check if RPi.GPIO is available."""
        try:
            import RPi.GPIO  # noqa
            return True
        except (ImportError, RuntimeError):
            return False

    async def teardown(self) -> None:
        logger.info("HardwareAgent stopped.")
