"""
Streamlit Chat Interface for the AI Robot System.

Uses Streamlit native components for reliability:
  - st.chat_message()  → chat messages
  - st.chat_input()    → message input (stable, no rerun conflicts)
  - st.camera_input()  → browser webcam capture

The robot agent system runs in a background daemon thread.

Run with:
    streamlit run interface/streamlit_app.py
"""

import asyncio
import queue
import sys
import threading
import time
from pathlib import Path

import streamlit as st

# Ensure project root is on path
sys.path.insert(0, str(Path(__file__).parent.parent))

import config

# ─────────────────────────────────────────────────
# Shared state (thread-safe)
# ─────────────────────────────────────────────────
class RobotState:
    def __init__(self):
        self.lock = threading.Lock()
        self.ready = False
        self.ollama_ok = False
        self.agents: list[str] = []
        self.tools: list[dict] = []
        self.hardware: dict = {}
        self.sensors: dict = {}
        self.sensor_ts: float = 0.0
        self.memories: dict = {}   # long-term memory snapshot
        # Message passing
        self.user_queue: queue.Queue = queue.Queue()
        self.bot_queue: queue.Queue = queue.Queue()


def get_state() -> RobotState:
    if "robot_state" not in st.session_state:
        st.session_state.robot_state = RobotState()
    return st.session_state.robot_state


# ─────────────────────────────────────────────────
# Background robot thread
# ─────────────────────────────────────────────────
def _run_in_thread(state: RobotState):
    """Run the full async robot system in a daemon thread."""
    asyncio.run(_async_robot(state))


async def _async_robot(state: RobotState):
    from core.event_bus import get_event_bus
    from core.ollama_client import get_ollama_client
    from core.registry import get_agent_registry, get_tool_registry

    from agents.interaction_agent import InteractionAgent
    from agents.planner_agent import PlannerAgent
    from agents.vision_agent import VisionAgent
    from agents.sensor_agent import SensorAgent
    from agents.hardware_agent import HardwareAgent
    from agents.control_agent import ControlAgent
    from agents.tool_executor_agent import ToolExecutorAgent

    from tools.bash_tool import BashTool
    from tools.browser_tool import BrowserTool
    from tools.filesystem_tool import FilesystemTool
    from tools.coding_tool import CodingTool
    from tools.camera_tool import CameraTool
    from tools.sensor_tool import SensorTool
    from tools.motor_tool import MotorTool
    from tools.memory_tool import MemoryTool

    bus = get_event_bus()

    # Check Ollama
    ollama = get_ollama_client()
    state.ollama_ok = await ollama.is_available()

    # Register tools
    tr = get_tool_registry()
    for t in [BashTool(), BrowserTool(), FilesystemTool(), CodingTool(),
               CameraTool(), SensorTool(), MotorTool(), MemoryTool()]:
        tr.register(t)
    with state.lock:
        state.tools = tr.list_tools()

    # Start agents
    agents = [InteractionAgent(), PlannerAgent(), VisionAgent(),
              SensorAgent(), HardwareAgent(), ControlAgent(), ToolExecutorAgent()]
    ar = get_agent_registry()
    for a in agents:
        ar.register(a)
    await asyncio.gather(*[a.start() for a in agents])

    with state.lock:
        state.agents = ar.list_agents()
        state.ready = True

    SESSION = "streamlit"

    async def on_output(data: dict):
        if data.get("session_id") == SESSION:
            state.bot_queue.put(data.get("content", ""))

    async def on_hardware(data: dict):
        with state.lock:
            state.hardware = data

    async def on_sensor(data: dict):
        with state.lock:
            state.sensors = data.get("sensors", {})
            state.sensor_ts = data.get("timestamp", 0.0)

    await bus.subscribe("user.output", on_output)
    await bus.subscribe("hardware.discovered", on_hardware)
    await bus.subscribe("sensor.reading", on_sensor)

    # Pre-load memory snapshot
    from core.memory import LongTermMemory
    ltm = LongTermMemory("robot")
    await ltm.load()
    with state.lock:
        state.memories = ltm.all()

    # Main dispatch loop
    while True:
        await asyncio.sleep(0.05)
        try:
            msg = state.user_queue.get_nowait()
            await bus.publish("user.input", {
                "session_id": SESSION,
                "content": msg,
                "source": "streamlit",
            })
            # Refresh memory snapshot after every user message
            await ltm.load()
            with state.lock:
                state.memories = ltm.all()
        except queue.Empty:
            pass


def ensure_robot_started(state: RobotState):
    if "robot_thread_started" not in st.session_state:
        t = threading.Thread(target=_run_in_thread, args=(state,), daemon=True)
        t.start()
        st.session_state.robot_thread_started = True


# ─────────────────────────────────────────────────
# Page config & CSS
# ─────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Robot System",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

.stApp {
    background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: rgba(10, 8, 30, 0.97) !important;
    border-right: 1px solid rgba(99,102,241,0.3);
}

/* Chat input */
[data-testid="stChatInput"] textarea {
    background: rgba(255,255,255,0.07) !important;
    border: 1px solid rgba(99,102,241,0.4) !important;
    border-radius: 12px !important;
    color: #e2e8f0 !important;
}

/* Resource card */
.res-card {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(99,102,241,0.2);
    border-radius: 10px;
    padding: 10px 12px;
    margin-bottom: 8px;
}
.res-title {
    font-size: 0.68rem;
    color: #818cf8;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    font-weight: 700;
    margin-bottom: 6px;
}
.badge {
    display: inline-block;
    padding: 2px 9px;
    border-radius: 20px;
    font-size: 0.73rem;
    margin: 2px;
    border: 1px solid rgba(99,102,241,0.3);
    background: rgba(99,102,241,0.2);
    color: #a5b4fc;
}
.badge-g { background:rgba(16,185,129,.18); color:#6ee7b7; border-color:rgba(16,185,129,.3); }
.badge-y { background:rgba(245,158,11,.18); color:#fcd34d; border-color:rgba(245,158,11,.3); }

.sensor-row {
    display: flex;
    justify-content: space-between;
    padding: 3px 0;
    font-size: 0.8rem;
    border-bottom: 1px solid rgba(255,255,255,0.05);
    color: #cbd5e1;
}
.sensor-val { color: #818cf8; font-weight: 600; font-family: monospace; }

.dot { width:8px;height:8px;border-radius:50%;display:inline-block;margin-right:5px; }
.dot-g{background:#10b981;box-shadow:0 0 5px #10b981;}
.dot-r{background:#ef4444;box-shadow:0 0 5px #ef4444;}
.dot-y{background:#f59e0b;box-shadow:0 0 5px #f59e0b;}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #4f46e5, #7c3aed) !important;
    color: #fff !important;
    border: none !important;
    border-radius: 8px !important;
    font-size: 0.8rem !important;
    padding: 4px 10px !important;
}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────
# Init
# ─────────────────────────────────────────────────
state = get_state()
ensure_robot_started(state)

# Init message history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Pick up any new bot replies
new_replies = []
try:
    while True:
        new_replies.append(state.bot_queue.get_nowait())
except queue.Empty:
    pass

for reply in new_replies:
    st.session_state.messages.append({"role": "assistant", "content": reply})


# ─────────────────────────────────────────────────
# SIDEBAR — Resource Monitor
# ─────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🤖 AI Robot System")

    # Refresh controls
    col_r1, col_r2 = st.columns(2)
    with col_r1:
        st.markdown(f"**Model:** `{config.OLLAMA_MODEL}`")
    with col_r2:
        if st.button("🔄 Refresh", use_container_width=True):
            st.rerun()

    st.divider()

    with state.lock:
        ready = state.ready
        ollama_ok = state.ollama_ok
        agents = list(state.agents)
        tools = list(state.tools)
        hardware = dict(state.hardware)
        sensors = dict(state.sensors)
        sensor_ts = state.sensor_ts
        memories = dict(state.memories)

    # Status
    if not ready:
        st.warning("⏳ System booting…", icon="⏳")
    else:
        dot = "dot-g" if ollama_ok else "dot-r"
        txt = f"<span class='dot {dot}'></span> Ollama {'Connected ✓' if ollama_ok else 'Offline ✗'}"
        st.markdown(f"<div class='res-card'><div class='res-title'>LLM Status</div>{txt}</div>",
                    unsafe_allow_html=True)

    # Agents
    st.markdown("**🧠 Active Agents**")
    AGENT_ICONS = {"interaction":"💬","planner":"🗂️","vision":"👁️",
                   "sensor":"📡","hardware":"🔌","control":"🎮","tool_executor":"⚙️"}
    if agents:
        html = "<div class='res-card'>" + "".join(
            f"<span class='badge badge-g'>{AGENT_ICONS.get(a,'🔹')} {a}</span>"
            for a in agents
        ) + "</div>"
        st.markdown(html, unsafe_allow_html=True)
    else:
        st.caption("Starting…")

    # Tools
    st.markdown("**🛠️ Available Tools**")
    TOOL_ICONS = {"bash":"🖥️","browser":"🌐","filesystem":"📁",
                  "coding":"💻","camera":"📷","sensor":"📡","motor":"⚙️"}
    if tools:
        html = "<div class='res-card'>" + "".join(
            f"<span class='badge'>{TOOL_ICONS.get(t['name'],'🔧')} {t['name']}</span>"
            for t in tools
        ) + "</div>"
        st.markdown(html, unsafe_allow_html=True)

    # Hardware
    st.markdown("**🔌 Hardware**")
    cameras = hardware.get("cameras", [])
    ports = hardware.get("serial_ports", [])
    gpio = hardware.get("gpio_available", False)
    hw_html = "<div class='res-card'>"
    hw_html += "".join(
        f"<span class='badge badge-g'>📷 Camera #{c['index']} ({c.get('resolution','?')})</span>"
        for c in cameras
    ) or "<span class='badge badge-y'>📷 No camera</span>"
    hw_html += "".join(
        f"<span class='badge badge-g'>🔌 {p['device']}</span>" for p in ports
    ) or " <span class='badge badge-y'>🔌 No serial</span>"
    hw_html += f" <span class='badge {'badge-g' if gpio else 'badge-y'}'>GPIO {'✓' if gpio else '—'}</span>"
    hw_html += "</div>"
    st.markdown(hw_html, unsafe_allow_html=True)

    # Sensors
    st.markdown("**📡 Sensor Readings**")
    if sensors:
        ts_str = time.strftime("%H:%M:%S", time.localtime(sensor_ts)) if sensor_ts else "—"
        rows = "".join(
            f"<div class='sensor-row'><span>{k.replace('_',' ')}</span>"
            f"<span class='sensor-val'>{v}</span></div>"
            for k, v in sensors.items()
        )
        st.markdown(f"<div class='res-card'><div class='res-title'>Updated {ts_str}</div>{rows}</div>",
                    unsafe_allow_html=True)
    else:
        st.caption("Waiting for sensor data…")

    # ── Long-Term Memory ──────────────────────────
    st.markdown("**🧠 Long-Term Memory**")
    if memories:
        rows = "".join(
            f"<div class='sensor-row'><span>{k}</span>"
            f"<span class='sensor-val'>{v}</span></div>"
            for k, v in memories.items()
        )
        st.markdown(f"<div class='res-card'>{rows}</div>", unsafe_allow_html=True)
    else:
        st.caption("No memories yet. Tell the robot to remember something!")


# ─────────────────────────────────────────────────
# MAIN — Tabs: Chat | Camera
# ─────────────────────────────────────────────────
tab_chat, tab_camera = st.tabs(["💬 Chat", "📷 Camera"])


# ══════════════ CHAT TAB ══════════════
with tab_chat:
    st.markdown("### Talk to your Robot")

    if not state.ready:
        st.info("⏳ System is starting up, please wait a moment…")

    # Quick commands row
    q_cols = st.columns(5)
    quick = [
        ("🔍 Hardware", "What hardware do you detect?"),
        ("📡 Sensors",  "Read all sensor values"),
        ("📁 Files",    "List workspace files"),
        ("🧠 Memory",   "What do you remember about me?"),
        ("👋 Hello",    "Hello! What can you do?"),
    ]
    for col, (label, cmd) in zip(q_cols, quick):
        with col:
            if st.button(label, use_container_width=True, disabled=not state.ready):
                st.session_state.messages.append({"role": "user", "content": cmd})
                state.user_queue.put(cmd)
                st.rerun()

    st.divider()

    # Render chat history using native st.chat_message
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"],
                             avatar="🧑" if msg["role"] == "user" else "🤖"):
            st.markdown(msg["content"])

    # Show spinner if waiting
    if st.session_state.get("waiting_for_bot", False) and not new_replies:
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("Thinking…"):
                # Wait briefly for reply to arrive, then rerun
                time.sleep(0.5)
                st.rerun()
    else:
        st.session_state.waiting_for_bot = False

    # Chat input — st.chat_input is stable and doesn't conflict with rerun
    prompt = st.chat_input(
        "Type a message…",
        disabled=not state.ready,
    )
    if prompt and prompt.strip():
        st.session_state.messages.append({"role": "user", "content": prompt.strip()})
        state.user_queue.put(prompt.strip())
        st.session_state.waiting_for_bot = True
        st.rerun()


# ══════════════ CAMERA TAB ══════════════
with tab_camera:
    st.markdown("### Camera")

    cam_col1, cam_col2 = st.columns([1, 1])

    with cam_col1:
        st.markdown("#### 📸 Browser Webcam")
        st.caption("Uses your browser's webcam directly.")
        img_data = st.camera_input("Take a photo", label_visibility="collapsed")
        if img_data:
            st.success("Photo captured! Sending to Vision Agent…")
            # Save to workspace and notify vision agent
            import io
            from PIL import Image

            img = Image.open(img_data)
            fname = f"webcam_{int(time.time())}.jpg"
            save_path = Path(config.SANDBOX_DIR) / fname
            img.save(str(save_path))

            st.image(img, caption="Captured image", use_container_width=True)
            st.code(str(save_path), language="text")

            # Ask the robot to analyse it via chat
            analyse_msg = f"I just captured a photo and saved it to {save_path}. Please describe what you see or analyse it."
            st.session_state.messages.append({"role": "user", "content": analyse_msg})
            state.user_queue.put(analyse_msg)
            st.session_state.waiting_for_bot = True

    with cam_col2:
        st.markdown("#### 🤖 Robot Camera Capture")
        st.caption("Captures from the robot's attached camera (OpenCV).")

        hw = hardware  # already read from lock above
        robot_cams = hw.get("cameras", [])
        if robot_cams:
            cam_idx = st.selectbox(
                "Camera index",
                options=[c["index"] for c in robot_cams],
                format_func=lambda i: f"Camera #{i}",
            )
        else:
            cam_idx = 0

        if st.button("📷 Capture from Robot Camera", use_container_width=True):
            if not config.CAMERA_ENABLED:
                st.warning("Camera disabled. Set `CAMERA_ENABLED=true` in `.env`.")
            else:
                with st.spinner("Capturing…"):
                    from hardware.camera import Camera
                    cam = Camera(index=cam_idx)
                    if cam.open():
                        path = cam.capture_to_file(config.SANDBOX_DIR)
                        cam.release()
                        if path:
                            st.image(path, caption=f"Captured from Camera #{cam_idx}",
                                     use_container_width=True)
                            st.success(f"Saved: `{path}`")
                        else:
                            st.error("Failed to capture frame.")
                    else:
                        st.error(f"Cannot open Camera #{cam_idx}.")

        if not robot_cams:
            st.info("No robot camera detected. Scan hardware in the sidebar → 🔄 Refresh, or set `CAMERA_ENABLED=true`.")
