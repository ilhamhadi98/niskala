"""
Motor Tool — sends motor/servo control commands via the event bus.
"""

import asyncio
import logging

from core.event_bus import get_event_bus

logger = logging.getLogger("tool.motor")


class MotorTool:
    name = "motor"
    description = (
        "Control the robot's motors or servos. "
        "Commands: forward, backward, left, right, stop, servo. "
        "Provide 'command' and optional 'speed' (0-255) and 'duration' (seconds)."
    )

    async def execute(
        self,
        command: str = "stop",
        speed: int = 150,
        duration: float = 1.0,
        channel: int = 0,
        angle: int = 90,
    ) -> str:
        """
        Args:
            command: Motor command — forward, backward, left, right, stop, servo.
            speed: Motor speed 0-255 (for directional commands).
            duration: How long to run in seconds (for directional commands).
            channel: Servo channel (for servo command).
            angle: Servo angle 0-180 (for servo command).
        """
        bus = get_event_bus()

        command = command.lower().strip()
        logger.info("Motor command: %s speed=%d duration=%.1f", command, speed, duration)

        command_map = {
            "forward":  {"left": speed, "right": speed, "duration": duration},
            "backward": {"left": -speed, "right": -speed, "duration": duration},
            "left":     {"left": -speed // 2, "right": speed, "duration": duration},
            "right":    {"left": speed, "right": -speed // 2, "duration": duration},
            "stop":     {"left": 0, "right": 0, "duration": 0},
        }

        if command == "servo":
            await bus.publish("control.command", {
                "command": "servo",
                "params": {"channel": channel, "angle": angle},
            })
            return f"Servo channel {channel} set to {angle}°"

        if command in command_map:
            await bus.publish("control.command", {
                "command": "motor",
                "params": command_map[command],
            })
            return f"Motor command '{command}' sent (speed={speed}, duration={duration}s)"

        return f"Unknown motor command: '{command}'. Valid: forward, backward, left, right, stop, servo."
