"""
Camera Tool — captures a still image from the camera and saves it to workspace.
"""

import logging
import time
from pathlib import Path

import config

logger = logging.getLogger("tool.camera")


class CameraTool:
    name = "camera"
    description = "Capture a still image from the robot camera. Returns the saved image path."

    async def execute(self, camera_index: int = None) -> str:
        """
        Capture a frame from the camera.

        Args:
            camera_index: Camera device index (default from config).

        Returns:
            Path to the saved image file.
        """
        index = camera_index if camera_index is not None else config.CAMERA_INDEX

        if not config.CAMERA_ENABLED:
            return (
                "Camera is disabled. Set CAMERA_ENABLED=true in config to enable. "
                "(Returning simulated result)"
            )

        import asyncio
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, self._capture, index)
        return result

    def _capture(self, index: int) -> str:
        try:
            import cv2
            cap = cv2.VideoCapture(index)
            if not cap.isOpened():
                return f"Error: cannot open camera at index {index}."

            ret, frame = cap.read()
            cap.release()

            if not ret:
                return "Error: failed to capture frame."

            filename = f"capture_{int(time.time())}.jpg"
            filepath = Path(config.SANDBOX_DIR) / filename
            cv2.imwrite(str(filepath), frame)
            logger.info("Camera capture saved: %s", filepath)
            return str(filepath)

        except ImportError:
            return "Error: OpenCV (cv2) is not installed."
        except Exception as e:
            logger.error("Camera error: %s", e)
            return f"Error: {e}"
