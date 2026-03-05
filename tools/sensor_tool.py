"""
Sensor Tool — reads the latest cached sensor value from the event bus state.
"""

import logging

from core.event_bus import get_event_bus

logger = logging.getLogger("tool.sensor")

# Shared state populated by the SensorAgent
_latest_reading: dict = {}


async def _update_cache(data: dict) -> None:
    """Callback subscribed to sensor.reading to keep cache current."""
    _latest_reading.update(data)


class SensorTool:
    name = "sensor"
    description = "Read the latest sensor values (ultrasonic, temperature, IMU, etc.)."

    _subscribed = False

    async def _ensure_subscribed(self) -> None:
        if not SensorTool._subscribed:
            bus = get_event_bus()
            await bus.subscribe("sensor.reading", _update_cache)
            SensorTool._subscribed = True

    async def execute(self, sensor_name: str = "") -> str:
        """
        Args:
            sensor_name: Specific sensor to read. Leave empty to get all.

        Returns:
            Sensor reading as string.
        """
        await self._ensure_subscribed()

        sensors = _latest_reading.get("sensors", {})

        if not sensors:
            return "No sensor data available yet. Ensure SensorAgent is running."

        if sensor_name and sensor_name in sensors:
            return f"{sensor_name}: {sensors[sensor_name]}"

        lines = [f"{k}: {v}" for k, v in sensors.items()]
        return "\n".join(lines)
