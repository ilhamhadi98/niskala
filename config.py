"""
Central configuration for the AI Robot System.
All settings are loaded from environment variables with sensible defaults.
"""

import os
from pathlib import Path

# --- Base Paths ---
BASE_DIR = Path(__file__).parent
WORKSPACE_DIR = BASE_DIR / "workspace"
LOGS_DIR = BASE_DIR / "logs"
MEMORY_DIR = BASE_DIR / "memory" / "data"

# Ensure directories exist
WORKSPACE_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)
MEMORY_DIR.mkdir(exist_ok=True)

# --- Ollama ---
OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3")
OLLAMA_TIMEOUT: int = int(os.getenv("OLLAMA_TIMEOUT", "120"))

# --- Event Bus ---
REDIS_ENABLED: bool = os.getenv("REDIS_ENABLED", "false").lower() == "true"
REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379")

# --- Voice ---
VOICE_ENABLED: bool = os.getenv("VOICE_ENABLED", "false").lower() == "true"
WHISPER_MODEL: str = os.getenv("WHISPER_MODEL", "base")
TTS_ENGINE: str = os.getenv("TTS_ENGINE", "piper")  # "piper" or "coqui"

# --- Camera ---
CAMERA_INDEX: int = int(os.getenv("CAMERA_INDEX", "0"))
CAMERA_ENABLED: bool = os.getenv("CAMERA_ENABLED", "false").lower() == "true"

# --- Hardware ---
SERIAL_PORT: str = os.getenv("SERIAL_PORT", "")
SERIAL_BAUDRATE: int = int(os.getenv("SERIAL_BAUDRATE", "115200"))
GPIO_ENABLED: bool = os.getenv("GPIO_ENABLED", "false").lower() == "true"

# --- Web API ---
API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
API_PORT: int = int(os.getenv("API_PORT", "8000"))
API_RELOAD: bool = os.getenv("API_RELOAD", "false").lower() == "true"

# --- Agent Settings ---
AGENT_POLL_INTERVAL: float = float(os.getenv("AGENT_POLL_INTERVAL", "0.1"))
SENSOR_POLL_INTERVAL: float = float(os.getenv("SENSOR_POLL_INTERVAL", "1.0"))
MAX_HISTORY_MESSAGES: int = int(os.getenv("MAX_HISTORY_MESSAGES", "20"))

# --- Tool Execution ---
BASH_TIMEOUT: int = int(os.getenv("BASH_TIMEOUT", "30"))
SANDBOX_DIR: str = str(WORKSPACE_DIR)
