"""
AI Robot System — Main Entry Point

Bootstraps all agents, registers all tools, starts the event bus,
and launches the user-selected interface.

Usage:
    python main.py --interface chat
    python main.py --interface api
    python main.py --interface voice
    python main.py --interface streamlit
"""

import argparse
import asyncio
import logging
import sys
from pathlib import Path

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).parent))

import config
from core.event_bus import get_event_bus
from core.ollama_client import get_ollama_client
from core.registry import get_agent_registry, get_tool_registry

# --- Agents ---
from agents.interaction_agent import InteractionAgent
from agents.planner_agent import PlannerAgent
from agents.vision_agent import VisionAgent
from agents.sensor_agent import SensorAgent
from agents.hardware_agent import HardwareAgent
from agents.control_agent import ControlAgent
from agents.tool_executor_agent import ToolExecutorAgent

# --- Tools ---
from tools.bash_tool import BashTool
from tools.browser_tool import BrowserTool
from tools.filesystem_tool import FilesystemTool
from tools.coding_tool import CodingTool
from tools.camera_tool import CameraTool
from tools.sensor_tool import SensorTool
from tools.motor_tool import MotorTool
from tools.memory_tool import MemoryTool

# --- Setup logging ---
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(config.LOGS_DIR / "robot.log", encoding="utf-8"),
    ],
)
logger = logging.getLogger("main")


def register_tools() -> None:
    """Register all tools in the global ToolRegistry."""
    registry = get_tool_registry()
    tools = [
        BashTool(),
        BrowserTool(),
        FilesystemTool(),
        CodingTool(),
        CameraTool(),
        SensorTool(),
        MotorTool(),
        MemoryTool(),
    ]
    for tool in tools:
        registry.register(tool)
    logger.info("Registered %d tools.", len(tools))


def create_agents() -> list:
    """Instantiate all agents."""
    return [
        InteractionAgent(),
        PlannerAgent(),
        VisionAgent(),
        SensorAgent(),
        HardwareAgent(),
        ControlAgent(),
        ToolExecutorAgent(),
    ]


async def start_agents(agents: list) -> None:
    """Start all agents concurrently and register them."""
    registry = get_agent_registry()
    start_tasks = []
    for agent in agents:
        registry.register(agent)
        start_tasks.append(agent.start())
    await asyncio.gather(*start_tasks)
    logger.info("All %d agents started.", len(agents))


async def stop_agents(agents: list) -> None:
    """Stop all agents gracefully."""
    await asyncio.gather(*[agent.stop() for agent in agents])
    logger.info("All agents stopped.")


async def check_ollama() -> bool:
    """Verify that Ollama is reachable before starting."""
    client = get_ollama_client()
    ok = await client.is_available()
    if not ok:
        logger.error(
            "Cannot reach Ollama at %s\n"
            "  → Make sure Ollama is running: ollama serve\n"
            "  → Pull a model:                ollama pull %s",
            config.OLLAMA_BASE_URL,
            config.OLLAMA_MODEL,
        )
    else:
        models = await client.list_models()
        logger.info("Ollama is available. Models: %s", models or "[none pulled yet]")
    return ok


async def run(interface: str) -> None:
    """Main async bootstrap."""
    logger.info("=" * 60)
    logger.info("  AI Robot System starting...")
    logger.info("  Model : %s", config.OLLAMA_MODEL)
    logger.info("  Interface: %s", interface)
    logger.info("=" * 60)

    # 1. Check Ollama
    ollama_ok = await check_ollama()
    if not ollama_ok:
        logger.warning("Continuing anyway — some features may not work.")

    # 2. Register tools
    register_tools()

    # 3. Start agents
    agents = create_agents()
    await start_agents(agents)

    # 4. Launch interface
    try:
        if interface == "chat":
            from interface.chat import ChatInterface
            ui = ChatInterface()
            await ui.start()

        elif interface == "api":
            import uvicorn
            from interface.api import app
            config_uvicorn = uvicorn.Config(
                app,
                host=config.API_HOST,
                port=config.API_PORT,
                log_level="info",
            )
            server = uvicorn.Server(config_uvicorn)
            logger.info("API available at http://%s:%d/docs", config.API_HOST, config.API_PORT)
            await server.serve()

        elif interface == "voice":
            from interface.voice import VoiceInterface
            ui = VoiceInterface()
            await ui.start()

        elif interface == "streamlit":
            # Streamlit manages its own server; we launch it as a subprocess.
            # The streamlit_app.py boots its own agent system in a background thread.
            import subprocess
            app_path = Path(__file__).parent / "interface" / "streamlit_app.py"
            logger.info("Launching Streamlit UI: %s", app_path)
            proc = await asyncio.create_subprocess_exec(
                sys.executable, "-m", "streamlit", "run", str(app_path),
                "--server.address", config.API_HOST,
                "--server.port", str(config.API_PORT),
            )
            await proc.wait()

        else:
            logger.error("Unknown interface: %s. Use: chat, api, voice, streamlit", interface)

    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received.")
    finally:
        await stop_agents(agents)
        logger.info("AI Robot System shut down.")


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Robot System")
    parser.add_argument(
        "--interface",
        choices=["chat", "api", "voice", "streamlit"],
        default="streamlit",
        help="Interface to use (default: streamlit)",
    )
    args = parser.parse_args()

    try:
        asyncio.run(run(args.interface))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
