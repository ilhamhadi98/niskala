<div align="center">

# 🤖 Niskala — AI Robot System

**A modular, event-driven AI Robot System powered by local LLMs via Ollama.**

Multi-agent architecture · Hardware interaction · Tool execution · Voice & Chat · Persistent Memory

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)](https://python.org)
[![Ollama](https://img.shields.io/badge/LLM-Ollama-black?logo=ollama)](https://ollama.ai)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

</div>

---

## 🧠 What is Niskala?

**Niskala** is a fully local, open-source AI Robot System designed for robotics research, home automation, and AI experimentation. It runs entirely on your own hardware — no cloud services, no API keys — using [Ollama](https://ollama.ai) as the LLM engine.

The system is built around a **multi-agent architecture** where each agent runs concurrently and communicates through an event-driven pub/sub bus. New agents, tools, or hardware adapters can be added without touching the core system.

### ✨ Key Capabilities

| Capability | Description |
|---|---|
| 💬 **Chat & Voice** | Talk to the robot via CLI, Streamlit UI, REST API, or voice (Whisper STT + TTS) |
| 🧠 **Persistent Memory** | Robot remembers facts between sessions (saved to disk as JSON) |
| 👁️ **Computer Vision** | Object detection via YOLOv8 on camera feed |
| 📡 **Sensor Monitoring** | Real-time polling of ultrasonic, IMU, temperature sensors |
| 🔌 **Hardware Auto-Detection** | Automatically finds cameras, serial ports (Arduino/ESP32), GPIO |
| 🎮 **Motor Control** | High-level commands (forward, backward, left, right, servo) |
| 🛠️ **Tool Execution** | Sandboxed bash, web browsing, file system, code generation & execution |
| 🌐 **Web API** | FastAPI REST + WebSocket interface |

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│                   INTERFACE LAYER                   │
│        Streamlit · CLI Chat · Voice · FastAPI       │
└────────────────────┬────────────────────────────────┘
                     │ Events (pub/sub)
┌────────────────────▼────────────────────────────────┐
│                    AGENT SYSTEM                     │
│  Interaction · Planner · Vision · Sensor            │
│  Hardware · Control · Tool Executor                 │
└────────────────────┬────────────────────────────────┘
                     │
        ┌────────────┼────────────┐
        ▼            ▼            ▼
   ┌─────────┐  ┌─────────┐  ┌────────────┐
   │  TOOLS  │  │HARDWARE │  │   MEMORY   │
   │ bash    │  │ camera  │  │ short-term │
   │ browser │  │ serial  │  │ long-term  │
   │ fs/code │  │ GPIO    │  │ (JSON)     │
   │ memory  │  └─────────┘  └────────────┘
   └─────────┘
        │
   ┌─────────┐
   │  OLLAMA │  ← Local LLM (llama3, mistral, etc.)
   └─────────┘
```

---

## ⚙️ Requirements

- **Python** 3.10 or newer
- **[Ollama](https://ollama.ai)** running locally
- At minimum one model pulled (e.g. `llama3`, `mistral`, `phi3`)
- **Optional:** Camera, Arduino/ESP32, Raspberry Pi GPIO, microphone

---

## 🚀 Installation

### 1. Clone the repository

```bash
git clone https://github.com/ilhamhadi98/niskala.git
cd niskala
```

### 2. Create a virtual environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux / macOS
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> **Note:** Heavy optional dependencies (Whisper, Coqui TTS, YOLO) are not installed by default. See [Optional Dependencies](#optional-dependencies) below.

### 4. Start Ollama and pull a model

```bash
# In a separate terminal
ollama serve

# Pull your preferred model
ollama pull llama3
# or: ollama pull mistral
# or: ollama pull phi3
```

### 5. Configure the environment (optional)

```bash
cp .env.example .env
# Edit .env with your preferred settings
```

### 6. Run the system

```bash
# Streamlit UI (recommended — chat + camera + live resource monitor)
streamlit run interface/streamlit_app.py

# CLI chat mode
python main.py --interface chat

# REST API (visit http://localhost:8000/docs)
python main.py --interface api

# Voice mode (requires Whisper + pyaudio)
python main.py --interface voice
```

---

## 🖥️ Streamlit UI

The Streamlit interface provides:
- **💬 Chat tab** — full conversation UI with quick commands and typing indicator
- **📷 Camera tab** — browser webcam capture + robot OpenCV camera
- **Sidebar** — live display of active agents, tools, hardware, sensors, and long-term memory

---

## 🛠️ Available Tools

| Tool | Description |
|---|---|
| `bash` | Execute sandboxed shell commands |
| `browser` | Fetch and parse web pages |
| `filesystem` | Read / write / list / delete files in workspace |
| `coding` | Generate Python code via LLM and execute it |
| `camera` | Capture image from robot camera |
| `sensor` | Read latest sensor values |
| `motor` | Send motor/servo commands |
| `memory` | Save and recall facts persistently |

---

## 🤖 Agents

| Agent | Role |
|---|---|
| `interaction` | Handles user input/output (chat, voice, API) |
| `planner` | Reasoning engine — selects tools or replies directly |
| `vision` | YOLOv8 object detection on camera frames |
| `sensor` | Polls hardware sensors (or simulates them) |
| `hardware` | Auto-detects cameras, serial ports, GPIO |
| `control` | Executes motor/servo commands |
| `tool_executor` | Dispatches and runs tool calls |

---

## 🔧 Configuration

All settings use environment variables. Copy `.env.example` to `.env` and customize:

```env
OLLAMA_MODEL=llama3
OLLAMA_BASE_URL=http://localhost:11434

CAMERA_ENABLED=false
VOICE_ENABLED=false
REDIS_ENABLED=false

API_PORT=8000
SERIAL_PORT=          # e.g. COM3 or /dev/ttyUSB0
```

---

## 📦 Optional Dependencies

Install these manually if you need them:

```bash
# Voice (speech-to-text + text-to-speech)
pip install openai-whisper pyaudio pyttsx3

# YOLO object detection
pip install ultralytics

# Coqui TTS (higher quality voice)
pip install TTS
```

---

## 🧪 Running Tests

```bash
python -m pytest tests/ -v
```

---

## 📁 Project Structure

```
niskala/
├── main.py              # Entry point
├── config.py            # All configuration
├── requirements.txt
├── .env.example
├── core/                # Event bus, agents, Ollama client, memory, registry
├── agents/              # 7 independent async agents
├── tools/               # 8 pluggable tools
├── hardware/            # Camera, serial, GPIO abstractions
├── interface/           # Streamlit, CLI chat, voice, FastAPI
├── memory/              # Persistent long-term memory storage
├── workspace/           # Sandboxed tool execution directory
├── logs/                # System logs
└── tests/               # Unit tests
```

---

## 📄 License

MIT License — free to use, modify, and distribute.

---

<div align="center">
Built with ❤️ using Python · Ollama · Streamlit · FastAPI
</div>
