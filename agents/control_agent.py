"""
Control Agent — executes hardware control commands (motor, servo) via serial or GPIO.
"""

import asyncio
import logging
from typing import Any

from core.base_agent import BaseAgent
import config

logger = logging.getLogger("agent.control")

# Simple command protocol for Arduino/ESP32:
# {"cmd": "motor", "left": 100, "right": 100, "duration": 1.0}
# {"cmd": "servo", "channel": 0, "angle": 90}
# {"cmd": "stop"}


class ControlAgent(BaseAgent):
    """
    Subscribes to:
        control.command     — {command, params}

    Publishes to:
        control.ack         — {command, status}
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(name="control", **kwargs)
        self._writer = None  # asyncio serial writer
        self._gpio_initialized = False

    async def setup(self) -> None:
        await self.subscribe("control.command", self._handle_command)

        if config.SERIAL_PORT:
            await self._connect_serial()
        elif config.GPIO_ENABLED:
            self._init_gpio()
        else:
            logger.info("No hardware control configured. Running in simulation mode.")

        logger.info("ControlAgent ready.")

    async def _connect_serial(self) -> None:
        try:
            import serial_asyncio
            reader, writer = await serial_asyncio.open_serial_connection(
                url=config.SERIAL_PORT, baudrate=config.SERIAL_BAUDRATE
            )
            self._writer = writer
            logger.info("ControlAgent connected to serial: %s", config.SERIAL_PORT)
        except ImportError:
            logger.warning("serial_asyncio not installed. Control in simulation mode.")
        except Exception as e:
            logger.warning("Serial connection failed: %s. Simulating.", e)

    def _init_gpio(self) -> None:
        try:
            import RPi.GPIO as GPIO
            GPIO.setmode(GPIO.BCM)
            self._gpio_initialized = True
            logger.info("GPIO initialized.")
        except ImportError:
            logger.warning("RPi.GPIO not available. GPIO disabled.")

    async def _run_loop(self) -> None:
        while self._running:
            await asyncio.sleep(1.0)

    async def _handle_command(self, data: dict) -> None:
        command = data.get("command", "")
        params = data.get("params", {})
        logger.info("Control command: %s %s", command, params)

        try:
            if self._writer:
                await self._send_serial(command, params)
            elif self._gpio_initialized:
                self._send_gpio(command, params)
            else:
                logger.info("[SIMULATED] Command: %s %s", command, params)

            await self.publish("control.ack", {
                "command": command,
                "status": "ok",
            })
        except Exception as e:
            logger.error("Control error: %s", e)
            await self.publish("control.ack", {
                "command": command,
                "status": "error",
                "error": str(e),
            })

    async def _send_serial(self, command: str, params: dict) -> None:
        import json
        payload = json.dumps({"cmd": command, **params}) + "\n"
        self._writer.write(payload.encode())
        await self._writer.drain()

    def _send_gpio(self, command: str, params: dict) -> None:
        import RPi.GPIO as GPIO
        if command == "motor":
            # Example: left/right PWM pins
            logger.info("GPIO motor command (stub): %s", params)
        elif command == "servo":
            logger.info("GPIO servo command (stub): %s", params)
        elif command == "stop":
            logger.info("GPIO stop command")

    async def teardown(self) -> None:
        if self._writer:
            self._writer.close()
        logger.info("ControlAgent stopped.")
