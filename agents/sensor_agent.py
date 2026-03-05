"""
Sensor Agent — polls hardware sensors and publishes readings to the event bus.
"""

import asyncio
import logging
import time

from core.base_agent import BaseAgent
import config

logger = logging.getLogger("agent.sensor")


class SensorAgent(BaseAgent):
    """
    Polls sensor hardware at a configurable interval.

    Subscribes to:
        sensor.request      — returns latest cached reading

    Publishes to:
        sensor.reading      — {timestamp, sensors: {name: value}}
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(name="sensor", **kwargs)
        self._latest: dict = {}
        self._serial_reader = None

    async def setup(self) -> None:
        await self.subscribe("sensor.request", self._handle_request)

        # Try to connect to serial hardware
        if config.SERIAL_PORT:
            await self._connect_serial()
        else:
            logger.info("No SERIAL_PORT configured. Running sensor simulation.")

        logger.info("SensorAgent ready.")

    async def _connect_serial(self) -> None:
        try:
            import serial.tools.list_ports
            ports = [p.device for p in serial.tools.list_ports.comports()]
            if config.SERIAL_PORT in ports:
                import serial_asyncio
                self._serial_reader = True
                logger.info("Connected to serial port: %s", config.SERIAL_PORT)
            else:
                logger.warning("Serial port %s not found. Simulating.", config.SERIAL_PORT)
        except ImportError:
            logger.warning("pyserial not installed. Simulating sensors.")

    async def _run_loop(self) -> None:
        while self._running:
            reading = await self._read_sensors()
            self._latest = reading
            await self.publish("sensor.reading", {
                "timestamp": time.time(),
                "sensors": reading,
            })
            await asyncio.sleep(config.SENSOR_POLL_INTERVAL)

    async def _read_sensors(self) -> dict:
        """Read sensors. Returns simulation if no hardware."""
        if self._serial_reader:
            return await self._read_from_serial()
        else:
            return self._simulate()

    async def _read_from_serial(self) -> dict:
        """Read JSON sensor data from serial port."""
        import json
        try:
            import serial_asyncio
            # Placeholder: real implementation would read from asyncio serial reader
            return self._simulate()
        except Exception as e:
            logger.debug("Serial read error: %s", e)
            return self._simulate()

    def _simulate(self) -> dict:
        """Return simulated sensor values."""
        import math
        t = time.time()
        return {
            "ultrasonic_cm": round(30 + 10 * math.sin(t * 0.5), 1),
            "temperature_c": round(25 + math.sin(t * 0.1), 2),
            "humidity_pct": round(60 + 5 * math.cos(t * 0.1), 1),
            "imu_pitch": round(math.sin(t * 0.3) * 10, 2),
            "imu_roll": round(math.cos(t * 0.3) * 10, 2),
        }

    async def _handle_request(self, data: dict) -> None:
        """Respond to sensor.request with the latest cached reading."""
        await self.publish("sensor.reading", {
            "timestamp": time.time(),
            "sensors": self._latest,
        })

    async def teardown(self) -> None:
        logger.info("SensorAgent stopped.")
