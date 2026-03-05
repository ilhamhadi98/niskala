"""
Vision Agent — processes camera frames and performs object detection with YOLO.
"""

import asyncio
import logging
import time
from typing import Any

from core.base_agent import BaseAgent
import config

logger = logging.getLogger("agent.vision")


class VisionAgent(BaseAgent):
    """
    Subscribes to:
        camera.frame        — {image_path} or raw numpy frame

    Publishes to:
        vision.detection    — {timestamp, objects: [{label, confidence, bbox}]}
    """

    def __init__(self, **kwargs) -> None:
        super().__init__(name="vision", **kwargs)
        self._model = None
        self._last_detections: list[dict] = []

    async def setup(self) -> None:
        await self.subscribe("camera.frame", self._handle_frame)
        await self.subscribe("vision.request", self._handle_detection_request)

        if config.CAMERA_ENABLED:
            await self._load_model()

        logger.info("VisionAgent ready (YOLO %s).", "loaded" if self._model else "not loaded")

    async def _load_model(self) -> None:
        """Load YOLO model in a thread pool to avoid blocking the event loop."""
        loop = asyncio.get_event_loop()
        try:
            def _load():
                from ultralytics import YOLO
                return YOLO("yolov8n.pt")  # nano model — smallest and fastest

            self._model = await loop.run_in_executor(None, _load)
            logger.info("YOLO model loaded successfully.")
        except ImportError:
            logger.warning("ultralytics not installed. Vision detection disabled.")
        except Exception as e:
            logger.error("Failed to load YOLO model: %s", e)

    async def _run_loop(self) -> None:
        while self._running:
            await asyncio.sleep(1.0)

    async def _handle_frame(self, data: Any) -> None:
        """Process an incoming frame and publish detections."""
        if self._model is None:
            return

        image_path = data.get("image_path") if isinstance(data, dict) else None
        frame = data.get("frame") if isinstance(data, dict) else data

        if image_path is None and frame is None:
            return

        loop = asyncio.get_event_loop()
        try:
            detections = await loop.run_in_executor(
                None, self._detect, image_path or frame
            )
            self._last_detections = detections
            await self.publish("vision.detection", {
                "timestamp": time.time(),
                "objects": detections,
            })
        except Exception as e:
            logger.error("Detection error: %s", e)

    async def _handle_detection_request(self, data: dict) -> None:
        """Return the latest cached detections on request."""
        await self.publish("vision.detection", {
            "timestamp": time.time(),
            "objects": self._last_detections,
        })

    def _detect(self, source) -> list[dict]:
        """Run YOLO synchronously (in thread pool)."""
        results = self._model(source, verbose=False)
        detections = []
        for r in results:
            for box in r.boxes:
                label = self._model.names[int(box.cls[0])]
                conf = float(box.conf[0])
                bbox = box.xyxy[0].tolist()
                detections.append({
                    "label": label,
                    "confidence": round(conf, 3),
                    "bbox": [round(v, 1) for v in bbox],
                })
        return detections

    async def teardown(self) -> None:
        logger.info("VisionAgent stopped.")
