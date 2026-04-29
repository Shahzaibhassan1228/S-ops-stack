# 🤖 Jarvis AI Assistant

A production-level AI voice assistant with multi-agent autonomous coding capabilities. Inspired by ChatGPT Voice Mode and Devin-style autonomous agents.

## Features

### Voice System
- **Real-time voice streaming** via WebSocket with continuous microphone capture
- **Voice Activity Detection (VAD)** using WebRTC VAD for natural speech boundaries
- **Speech-to-Text** powered by [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
- **Text-to-Speech** via [Edge-TTS](https://github.com/rany2/edge-tts) (free) or [ElevenLabs](https://elevenlabs.io) (premium)
- **Interruption support** — speak while the AI is talking and it stops to listen

### Multi-Agent System
| Agent | Role |
|-------|------|
| **Planner** | Breaks tasks into numbered, actionable steps |
| **Coder** | Generates clean, production-ready code |
| **Debugger** | Analyses errors and produces fixes |
| **Reviewer** | Improves code quality, security, and performance |

Agents work in a loop: **Plan → Code → Execute → Debug → Review**

### Autonomous Coding
- Generates full multi-file projects from natural language
- Executes code via subprocess and captures output
- Automatically retries fixing errors (configurable retries)
- Writes proper folder structures, modules, and `requirements.txt`

### Project Memory (FAISS)
- Embeds conversations using `sentence-transformers`
- Stores vectors in a FAISS index for fast retrieval
- Retrieves relevant past context for better responses

### Tools
- **File operations** — read, write, edit, delete files in the workspace
- **Terminal execution** — run shell commands safely
- **Project scanner** — tree-view of any directory
- **Git integration** — init, add, commit, status, log

### Web UI
- Real-time chat with message history
- Voice recording button with visual feedback
- Agent logs panel showing the pipeline stages
- Code preview with syntax highlighting
- Responsive dark-mode design

## Architecture

```
jarvis-ai-assistant/
├── backend/
│   ├── main.py              # FastAPI + WebSocket server
│   ├── config.py             # Pydantic settings from .env
│   ├── websocket_handler.py  # Real-time message routing
│   ├── voice/
│   │   ├── vad.py            # WebRTC Voice Activity Detection
│   │   ├── stt.py            # faster-whisper Speech-to-Text
│   │   ├── tts.py            # Edge-TTS / ElevenLabs TTS
│   │   └── audio_stream.py   # Audio buffering utilities
│   ├── agents/
│   │   ├── base_agent.py     # Base LLM agent
│   │   ├── planner.py        # Task planning
│   │   ├── coder.py          # Code generation
│   │   ├── debugger.py       # Error analysis & fixing
│   │   ├── reviewer.py       # Code review & improvement
│   │   └── orchestrator.py   # Agent pipeline coordinator
│   ├── memory/
│   │   ├── vector_store.py   # FAISS vector database
│   │   └── conversation.py   # Sliding-window history
│   ├── tools/
│   │   ├── file_ops.py       # File CRUD operations
│   │   ├── terminal.py       # Shell command execution
│   │   ├── project_scanner.py# Directory tree scanner
│   │   └── git_ops.py        # Git commands
│   └── coding/
│       ├── executor.py       # Subprocess code runner
│       └── generator.py      # Multi-file project generator
├── frontend/
│   └── src/
│       ├── App.tsx            # Main React application
│       ├── components/        # ChatWindow, VoiceButton, etc.
│       ├── hooks/             # useWebSocket, useVoice
│       └── styles/            # CSS
├── run.py                     # Server entry-point
├── requirements.txt
└── pyproject.toml
```

## Quick Start

### Prerequisites
- Python 3.10+
- Node.js 18+ (for frontend)
- An OpenAI API key (or compatible LLM endpoint)

### 1. Clone & Install Backend

```bash
git clone https://github.com/Shahzaibhassan1228/jarvis-ai-assistant.git
cd jarvis-ai-assistant

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env and set your OPENAI_API_KEY
```

### 3. Install & Build Frontend

```bash
cd frontend
npm install
npm run build
cd ..
```

### 4. Run

```bash
python run.py
```

The server starts at **http://localhost:8000**. The React UI is served from the same port.

### Development Mode

Run backend and frontend separately for hot-reload:

```bash
# Terminal 1 — Backend
python run.py

# Terminal 2 — Frontend (dev server on port 3000)
cd frontend && npm start
```

## Configuration

All settings are managed via environment variables (see `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | — | Your LLM API key |
| `OPENAI_MODEL` | `gpt-4o` | Model name |
| `TTS_ENGINE` | `edge-tts` | `edge-tts` or `elevenlabs` |
| `EDGE_TTS_VOICE` | `en-US-AriaNeural` | Edge-TTS voice name |
| `WHISPER_MODEL` | `base` | Whisper model size (`tiny`, `base`, `small`, `medium`, `large`) |
| `MAX_FIX_RETRIES` | `3` | Max debug-fix attempts |
| `CODE_EXECUTION_TIMEOUT` | `30` | Subprocess timeout (seconds) |

## Exit Behavior

Say **"exit"**, **"quit"**, or **"stop"** — the assistant speaks "Goodbye, have a great day.", then closes the session cleanly.

## License

MIT
