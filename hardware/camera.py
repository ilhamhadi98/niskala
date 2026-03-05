"""
Camera hardware interface — wraps OpenCV for frame capture and continuous streaming.
"""

import asyncio
import logging
import time
from pathlib import Path
from typing import Any, Callable

import config

logger = logging.getLogger("hardware.camera")


class Camera:
    """
    OpenCV camera interface.

    Usage:
        cam = Camera()
        cam.open()
        frame = cam.capture()
        cam.release()
    """

    def __init__(self, index: int = config.CAMERA_INDEX) -> None:
        self.index = index
        self._cap = None

    def open(self) -> bool:
        try:
            import cv2
            self._cap = cv2.VideoCapture(self.index)
            opened = self._cap.isOpened()
            if opened:
                logger.info("Camera opened at index %d", self.index)
            else:
                logger.warning("Failed to open camera at index %d", self.index)
            return opened
        except ImportError:
            logger.error("OpenCV not installed.")
            return False

    def capture(self) -> Any | None:
        """Capture and return a single frame (numpy array), or None on failure."""
        if self._cap is None or not self._cap.isOpened():
            return None
        ret, frame = self._cap.read()
        return frame if ret else None

    def capture_to_file(self, directory: str = config.SANDBOX_DIR) -> str | None:
        """Capture a frame and save it to `directory`. Returns file path or None."""
        frame = self.capture()
        if frame is None:
            return None
        try:
            import cv2
            filename = f"capture_{int(time.time())}.jpg"
            filepath = str(Path(directory) / filename)
            cv2.imwrite(filepath, frame)
            return filepath
        except Exception as e:
            logger.error("Failed to save frame: %s", e)
            return None

    def release(self) -> None:
        if self._cap:
            self._cap.release()
            self._cap = None
            logger.info("Camera released.")

    async def stream_loop(
        self,
        frame_callback: Callable,
        fps: float = 10.0,
    ) -> None:
        """
        Continuously capture frames and pass them to `frame_callback`.
        Run this in an asyncio task.
        """
        interval = 1.0 / fps
        loop = asyncio.get_event_loop()
        while True:
            frame = await loop.run_in_executor(None, self.capture)
            if frame is not None:
                await frame_callback(frame)
            await asyncio.sleep(interval)
