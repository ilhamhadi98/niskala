"""
FastAPI Web Interface — REST and WebSocket endpoints for the AI Robot System.
"""

import asyncio
import logging
import uuid
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from core.event_bus import get_event_bus
from core.registry import get_agent_registry, get_tool_registry

logger = logging.getLogger("interface.api")

app = FastAPI(
    title="AI Robot System API",
    description="REST and WebSocket interface for the AI Robot System.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# === Request / Response Models ===

class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ChatResponse(BaseModel):
    session_id: str
    message: str


# === REST Endpoints ===

@app.get("/health", tags=["System"])
async def health() -> dict:
    """Check if the API is running."""
    return {"status": "ok", "service": "AI Robot System"}


@app.get("/agents", tags=["System"])
async def list_agents() -> dict:
    """List all registered agents."""
    registry = get_agent_registry()
    return {"agents": registry.list_agents()}


@app.get("/tools", tags=["System"])
async def list_tools() -> dict:
    """List all registered tools with descriptions."""
    registry = get_tool_registry()
    return {"tools": registry.list_tools()}


@app.post("/chat", response_model=ChatResponse, tags=["Chat"])
async def chat(request: ChatRequest) -> ChatResponse:
    """Send a message to the robot and receive a response."""
    bus = get_event_bus()
    session_id = request.session_id or str(uuid.uuid4())[:8]

    response_event = asyncio.Event()
    response_text: list[str] = []

    async def on_response(data: dict) -> None:
        if data.get("session_id") == session_id:
            response_text.append(data.get("content", ""))
            response_event.set()

    await bus.subscribe("user.output", on_response)

    await bus.publish("user.input", {
        "session_id": session_id,
        "content": request.message,
        "source": "api",
    })

    try:
        await asyncio.wait_for(response_event.wait(), timeout=90.0)
        reply = response_text[0] if response_text else "No response."
    except asyncio.TimeoutError:
        reply = "Request timed out."
    finally:
        await bus.unsubscribe("user.output", on_response)

    return ChatResponse(session_id=session_id, message=reply)


@app.get("/hardware", tags=["Hardware"])
async def hardware_status() -> dict:
    """Get the last known hardware discovery report."""
    bus = get_event_bus()
    result: list[dict] = []
    done = asyncio.Event()

    async def on_discovered(data: dict) -> None:
        result.append(data)
        done.set()

    await bus.subscribe("hardware.discovered", on_discovered)
    await bus.publish("hardware.scan", {})

    try:
        await asyncio.wait_for(done.wait(), timeout=10.0)
        hardware = result[0] if result else {}
    except asyncio.TimeoutError:
        hardware = {}
    finally:
        await bus.unsubscribe("hardware.discovered", on_discovered)

    return {"hardware": hardware}


@app.get("/sensors", tags=["Hardware"])
async def sensor_status() -> dict:
    """Get the latest sensor readings."""
    bus = get_event_bus()
    result: list[dict] = []
    done = asyncio.Event()

    async def on_reading(data: dict) -> None:
        result.append(data)
        done.set()

    await bus.subscribe("sensor.reading", on_reading)
    await bus.publish("sensor.request", {})

    try:
        await asyncio.wait_for(done.wait(), timeout=5.0)
        sensors = result[0] if result else {}
    except asyncio.TimeoutError:
        sensors = {}
    finally:
        await bus.unsubscribe("sensor.reading", on_reading)

    return {"sensors": sensors}


@app.post("/motor", tags=["Hardware"])
async def motor_command(command: str, speed: int = 150, duration: float = 1.0) -> dict:
    """Send a motor command to the robot."""
    bus = get_event_bus()
    await bus.publish("control.command", {
        "command": command,
        "params": {"left": speed, "right": speed, "duration": duration},
    })
    return {"status": "sent", "command": command}


# === WebSocket Endpoint ===

@app.websocket("/ws")
async def websocket_chat(ws: WebSocket) -> None:
    """
    Real-time bidirectional WebSocket chat.

    Client sends: {"message": "...", "session_id": "optional"}
    Server sends: {"session_id": "...", "message": "..."}
    """
    await ws.accept()
    bus = get_event_bus()
    session_id = str(uuid.uuid4())[:8]

    async def on_response(data: dict) -> None:
        if data.get("session_id") == session_id:
            try:
                await ws.send_json({
                    "session_id": session_id,
                    "message": data.get("content", ""),
                })
            except Exception:
                pass

    await bus.subscribe("user.output", on_response)
    logger.info("WebSocket connected: session=%s", session_id)

    try:
        while True:
            data = await ws.receive_json()
            msg = data.get("message", "").strip()
            if msg:
                await bus.publish("user.input", {
                    "session_id": session_id,
                    "content": msg,
                    "source": "websocket",
                })
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected: session=%s", session_id)
    finally:
        await bus.unsubscribe("user.output", on_response)
