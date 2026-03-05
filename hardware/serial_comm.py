"""
Serial communication with Arduino / ESP32.
Async read/write over serial port using pyserial-asyncio.
"""

import asyncio
import json
import logging
from typing import Any

import config

logger = logging.getLogger("hardware.serial")


class SerialComm:
    """
    Wraps asyncio serial communication with Arduino/ESP32.
    Sends JSON commands and reads JSON responses.
    """

    def __init__(
        self,
        port: str = config.SERIAL_PORT,
        baudrate: int = config.SERIAL_BAUDRATE,
    ) -> None:
        self.port = port
        self.baudrate = baudrate
        self._reader = None
        self._writer = None
        self._connected = False

    async def connect(self) -> bool:
        if not self.port:
            logger.warning("No serial port configured.")
            return False
        try:
            import serial_asyncio
            self._reader, self._writer = await serial_asyncio.open_serial_connection(
                url=self.port, baudrate=self.baudrate
            )
            self._connected = True
            logger.info("Serial connected: %s @ %d baud", self.port, self.baudrate)
            return True
        except ImportError:
            logger.error("serial_asyncio not installed. Run: pip install pyserial-asyncio")
            return False
        except Exception as e:
            logger.error("Serial connect failed: %s", e)
            return False

    async def send(self, data: dict) -> bool:
        """Send a JSON-encoded dict over serial."""
        if not self._connected or not self._writer:
            return False
        try:
            payload = json.dumps(data) + "\n"
            self._writer.write(payload.encode())
            await self._writer.drain()
            return True
        except Exception as e:
            logger.error("Serial write error: %s", e)
            return False

    async def read_line(self) -> dict | None:
        """Read a newline-terminated JSON line from the device."""
        if not self._connected or not self._reader:
            return None
        try:
            line = await asyncio.wait_for(self._reader.readline(), timeout=2.0)
            return json.loads(line.decode().strip())
        except asyncio.TimeoutError:
            return None
        except (json.JSONDecodeError, Exception) as e:
            logger.debug("Serial read error: %s", e)
            return None

    async def disconnect(self) -> None:
        if self._writer:
            self._writer.close()
            self._connected = False
            logger.info("Serial disconnected.")
