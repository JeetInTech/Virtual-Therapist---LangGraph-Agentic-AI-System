# 🧠 Virtual Therapist - LangGraph Agentic AI System

## TRUE Autonomous Agent with ReAct Loop, RAG, and Multi-Modal Analysis

A production-ready **agentic AI system** that combines LangGraph orchestration, RAG memory, and multi-modal analysis to provide autonomous mental health support with crisis intervention.

**🚀 Architecture: FastAPI + LangGraph + LangChain + ChromaDB + Groq LLM + Edge TTS**

---

## 📋 Table of Contents

- [Overview](#-overview)
- [What Makes It A TRUE Agent](#-what-makes-it-a-true-agent)
- [Agent Architecture](#-agent-architecture)
- [All Agents & Their Roles](#-all-agents--their-roles)
- [LangGraph Tools](#-langgraph-tools-24-total)
- [System Flow](#-system-flow)
- [AI Models & LLMs Used](#-ai-models--llms-used)
- [Project Structure](#-project-structure)
- [Installation](#-installation)
- [Configuration](#-configuration)
- [Usage](#-usage)
- [API Endpoints](#-api-endpoints)
- [Privacy & Security](#-privacy--security)
- [Crisis Resources](#-crisis-resources)
- [Troubleshooting](#-troubleshooting)

---

## 🌟 Overview

This is a **LangGraph-powered autonomous agent** that provides mental health support through:

| Feature | Description |
|---------|-------------|
| **Autonomous Tool Selection** | LLM decides which tools to use based on context |
| **ReAct Loop** | Think → Act → Observe pattern with StateGraph |
| **RAG Memory** | Retrieves relevant past conversations from ChromaDB |
| **Multi-Modal Analysis** | Text, voice, and video emotion detection |
| **Crisis Intervention** | Conditional routing to immediate safety support |
| **Proactive Monitoring** | Adaptive learning and intervention engines |
| **Edge TTS** | Neural voice synthesis (en-US-JennyNeural) |
| **Browser Voice Input** | Real-time speech-to-text for chat |

---

## 🤖 What Makes It A TRUE Agent?

### The ReAct Pattern (Reason + Act)

```
User Message → Agent (LLM decides) → [Tools if needed] → Agent → ... → Response
```

**The LLM autonomously decides:**
- ✅ **Which tools** to call (or none at all)
- ✅ **In what order** to call them
- ✅ **When to stop** and provide a final response

### ❌ Old System (Simple Chatbot)
```python
def chat(message):
    analysis = analyze(message)      # Always runs
    response = llm.generate(message) # Always runs
    return response                   # Fixed flow
```

### ✅ New System (TRUE ReAct Agent)
```python
# LangGraph StateGraph - LLM Controls Everything
workflow.add_conditional_edges(
    "agent",
    should_continue,   # LLM decides: use tools or respond?
    {
        "tools": "tools",  # Go to tools if LLM called them
        "end": END         # End if LLM is done
    }
)
workflow.add_edge("tools", "agent")  # After tools, back to agent
```

**The agent CHOOSES its own path based on context!**

---

## 🏗️ Agent Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         Frontend (templates/index.html)                      │
│  ┌─────────────┐  ┌──────────────────┐  ┌─────────────┐  ┌──────────────┐  │
│  │  Text Chat  │  │ Browser Voice-In │  │  Edge TTS   │  │  Video Feed  │  │
│  │   Input     │  │ (SpeechRecog.)   │  │   Output    │  │  (Camera)    │  │
│  └─────────────┘  └──────────────────┘  └─────────────┘  └──────────────┘  │
└──────────────────────────────────┬──────────────────────────────────────────┘
                                   │ HTTP REST API
                                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     FastAPI Backend (main.py)                                │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │                    Request Router & Session Manager                     │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
│         │              │               │               │                     │
│         ▼              ▼               ▼               ▼                     │
│  ┌────────────┐ ┌─────────────┐ ┌────────────┐ ┌─────────────────┐         │
│  │  ReAct     │ │  LangGraph  │ │ MultiModal │ │    Legacy       │         │
│  │  Agent     │ │  DAG Agent  │ │   Agent    │ │    Fallback     │         │
│  │ (Primary)  │ │ (Fallback)  │ │ (24 tools) │ │    System       │         │
│  └────────────┘ └─────────────┘ └────────────┘ └─────────────────┘         │
│         │              │               │               │                     │
│         └──────────────┴───────────────┴───────────────┘                     │
│                                   │                                          │
│                                   ▼                                          │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │                         Shared Singletons (core/shared.py)              │ │
│  │   ┌─────────────────────┐        ┌────────────────────────────┐        │ │
│  │   │    TextAnalyzer     │        │   VectorSessionManager     │        │ │
│  │   │  (Emotion/Sentiment)│        │     (ChromaDB RAG)         │        │ │
│  │   └─────────────────────┘        └────────────────────────────┘        │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                   │
          ┌────────────────────────┼────────────────────────┐
          ▼                        ▼                        ▼
┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│   Groq LLM API   │    │    ChromaDB      │    │  SQLite Database │
│ llama-3.3-70b    │    │  Vector Store    │    │  user_memory.db  │
│   (Cloud)        │    │  (Local RAG)     │    │  (Encrypted)     │
└──────────────────┘    └──────────────────┘    └──────────────────┘
```

---

## 🎭 All Agents & Their Roles

### 1. **ReActTherapyAgent** (Primary) — `core/react_agent.py`

The **TRUE autonomous agent** using LangGraph's ReAct pattern.

| Property | Value |
|----------|-------|
| **Type** | Autonomous ReAct Loop |
| **Tools** | 8 tools (LLM chooses which to use) |
| **LLM** | Groq llama-3.3-70b-versatile |
| **Decision Authority** | Full autonomy over tool selection |

**How it works:**
```python
# LLM bound with tools - IT decides when to call them
llm = ChatGroq(model="llama-3.3-70b-versatile").bind_tools(tools)

# StateGraph with conditional routing
workflow.add_node("agent", agent_node)      # LLM thinks
workflow.add_node("tools", ToolNode(tools)) # Execute tools
workflow.add_conditional_edges("agent", should_continue, {...})
```

**Tools available to this agent:**
| Tool | Purpose |
|------|---------|
| `analyze_emotion` | Detect user's emotional state |
| `analyze_sentiment` | Gauge positive/negative/neutral |
| `detect_crisis` | Check for self-harm/suicide indicators |
| `get_coping_strategy` | Provide CBT techniques |
| `retrieve_past_context` | RAG-based memory recall |
| `store_conversation` | Save to vector database |
| `get_crisis_resources` | Hotline numbers by region |
| `suggest_grounding_exercise` | 5-4-3-2-1 grounding technique |

---

### 2. **TherapyAgent** (DAG Fallback) — `core/agent.py`

A **LangGraph DAG workflow** agent with fixed node order.

| Property | Value |
|----------|-------|
| **Type** | Directed Acyclic Graph (DAG) |
| **Tools** | 7 tools (always executed in order) |
| **Flow** | analyze → crisis_check → retrieve → generate → store |
| **Use Case** | Fallback when ReAct fails |

**Workflow nodes:**
```
analyze_input → check_crisis → retrieve_context → generate_response → store_conversation
```

---

### 3. **MultiModalTherapyAgent** — `core/multimodal_agent.py`

An extended agent with **24 tools** for voice, video, and crisis handling.

| Property | Value |
|----------|-------|
| **Type** | Multi-Modal ReAct |
| **Tools** | 24 tools total |
| **Modalities** | Text, Voice, Video, Crisis |
| **State** | Extended state with audio/image data |

**Tool categories:**
- **Core tools** (8) — Same as ReActTherapyAgent
- **Voice tools** — Transcription, speech synthesis, voice emotion
- **Video tools** — Facial emotion detection, trend analysis
- **Crisis tools** — Intervention protocols, safety planning

---

### 4. **AgenticTherapySystem** — `core/legacy_system.py`

The **orchestration system** with learning and intervention engines.

| Component | Purpose |
|-----------|---------|
| `UserMemoryManager` | Encrypted user profiles & sessions |
| `GoalTracker` | Therapeutic goal tracking |
| `AdaptiveLearningEngine` | Learns which techniques work for each user |
| `ProactiveInterventionEngine` | Decides when to initiate check-ins |
| `EncryptionManager` | AES-256 (Fernet) encryption |

---

### 5. **Supporting Agents** — `agents/` directory

| Agent | File | Purpose |
|-------|------|---------|
| `VoiceAgent` | `voice_agent.py` | Speech recognition & synthesis |
| `RealtimeVoiceAgent` | `realtime_voice_agent.py` | Real-time voice streaming |
| `VideoAgent` | `video_agent.py` | Camera & facial emotion detection |
| `TherapyAgent` (Legacy) | `therapy_agent.py` | Rule-based therapeutic responses |
| `CrisisCounselor` | `crisis_counselor.py` | Crisis-specific intervention |

---

## 🛠️ LangGraph Tools (24 Total)

### Core Analysis Tools
| Tool | Description | Source |
|------|-------------|--------|
| `analyze_emotion` | Detect emotions (joy, sadness, anger, fear, etc.) | TextAnalyzer |
| `analyze_sentiment` | Positive/negative/neutral classification | TextAnalyzer |
| `detect_crisis` | Crisis keyword & pattern detection | TextAnalyzer |

### Therapeutic Tools
| Tool | Description |
|------|-------------|
| `get_coping_strategy` | CBT techniques based on emotion |
| `suggest_grounding_exercise` | 5-4-3-2-1 grounding for anxiety |
| `get_crisis_resources` | Hotlines by country (US, UK, India) |

### Memory/RAG Tools
| Tool | Description | Backend |
|------|-------------|---------|
| `retrieve_past_context` | Semantic search of past conversations | ChromaDB |
| `store_conversation` | Save interaction to vector database | ChromaDB |
| `retrieve_session_context` | Session-specific retrieval | ChromaDB |

### Voice Tools (`tools/voice_tools.py`)
| Tool | Description |
|------|-------------|
| `transcribe_audio` | Convert speech to text |
| `synthesize_speech` | Text-to-speech (Edge TTS) |
| `analyze_voice_emotion` | Detect emotion from voice |

### Video Tools (`tools/video_tools.py`)
| Tool | Description |
|------|-------------|
| `capture_frame` | Get current camera frame |
| `detect_facial_emotion` | FER-based emotion detection |
| `analyze_emotion_trends` | Track emotion over time |

### Crisis Tools (`tools/crisis_tools.py`)
| Tool | Description |
|------|-------------|
| `assess_crisis_level` | Determine severity (low/medium/high/critical) |
| `get_safety_plan` | Generate personalized safety plan |
| `escalate_to_human` | Flag for human intervention |

---

## 🔄 System Flow

### Main Chat Flow (ReAct Agent)
```
┌─────────────┐
│ User Input  │
└──────┬──────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────┐
│                    ReActTherapyAgent                          │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │                    LLM (Groq)                            │ │
│  │  "Should I use tools or respond directly?"               │ │
│  └─────────────────────────────────────────────────────────┘ │
│         │                                                     │
│         ├─── [No tools needed] ──────────────────┐           │
│         │                                         │           │
│         ▼                                         ▼           │
│  ┌─────────────┐                          ┌─────────────┐    │
│  │ Call Tools  │                          │   Respond   │    │
│  │ (1 or more) │                          │   Directly  │    │
│  └──────┬──────┘                          └──────┬──────┘    │
│         │                                         │           │
│         ▼                                         │           │
│  ┌─────────────────┐                              │           │
│  │ Process Results │                              │           │
│  │ → Back to LLM   │──────────────────────────────┤           │
│  └─────────────────┘                              │           │
│                                                   │           │
└───────────────────────────────────────────────────┼───────────┘
                                                    │
                                                    ▼
                                            ┌─────────────┐
                                            │  Response   │
                                            │  to User    │
                                            └─────────────┘
```

### Crisis Detection Flow
```
User Message
     │
     ▼
┌────────────────┐     ┌─────────────────────────────────┐
│ detect_crisis  │────▶│ crisis_detected = True?         │
│    tool        │     │ crisis_level = high/critical?   │
└────────────────┘     └─────────────────────────────────┘
                                    │
                    ┌───────────────┴───────────────┐
                    │                               │
                    ▼                               ▼
            ┌─────────────┐                 ┌─────────────┐
            │   Normal    │                 │   Crisis    │
            │  Response   │                 │ Intervention│
            └─────────────┘                 └──────┬──────┘
                                                   │
                                                   ▼
                                    ┌─────────────────────────┐
                                    │ • Display crisis banner │
                                    │ • Show hotline numbers  │
                                    │ • Log crisis event      │
                                    │ • Empathetic response   │
                                    └─────────────────────────┘
```

### Voice Input/Output Flow
```
┌─────────────────┐                              ┌─────────────────┐
│  User speaks    │                              │  AI speaks      │
│  (Browser mic)  │                              │  (Edge TTS)     │
└────────┬────────┘                              └────────▲────────┘
         │                                                │
         ▼                                                │
┌─────────────────────┐                          ┌────────┴────────┐
│ SpeechRecognition   │                          │ /api/tts/stream │
│ API (Browser)       │                          │ (Neural Voice)  │
└────────┬────────────┘                          └────────▲────────┘
         │                                                │
         ▼                                                │
┌─────────────────┐    ┌───────────────┐    ┌─────────────┴─────┐
│ Text Transcript │───▶│ /api/chat     │───▶│ Response Text     │
└─────────────────┘    └───────────────┘    └───────────────────┘
```

### Memory/RAG Flow
```
┌─────────────────┐
│ User Message    │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────────────────────┐
│                  VectorSessionManager                    │
│  ┌─────────────────────────────────────────────────┐   │
│  │           ChromaDB Collection                    │   │
│  │  ┌─────────────────────────────────────────┐    │   │
│  │  │ Previous conversations (embedded)       │    │   │
│  │  │ • "I've been feeling anxious about..."  │    │   │
│  │  │ • "Last week we discussed coping..."    │    │   │
│  │  │ • "Your goal was to practice..."        │    │   │
│  │  └─────────────────────────────────────────┘    │   │
│  └─────────────────────────────────────────────────┘   │
│                          │                              │
│                          ▼                              │
│              ┌───────────────────────┐                 │
│              │ Semantic Search       │                 │
│              │ find_similar_conversations()           │
│              └───────────────────────┘                 │
│                          │                              │
│                          ▼                              │
│              ┌───────────────────────┐                 │
│              │ Top-K Relevant Context │                │
│              │ → Injected into prompt │                │
│              └───────────────────────┘                 │
└─────────────────────────────────────────────────────────┘
```

### Agent Fallback Chain
```
┌─────────────────┐
│   User Request  │
└────────┬────────┘
         │
         ▼
┌─────────────────┐     Success     ┌─────────────┐
│  ReAct Agent    │────────────────▶│  Response   │
│  (Primary)      │                 └─────────────┘
└────────┬────────┘
         │ Failure
         ▼
┌─────────────────┐     Success     ┌─────────────┐
│ LangGraph DAG   │────────────────▶│  Response   │
│  (Fallback 1)   │                 └─────────────┘
└────────┬────────┘
         │ Failure
         ▼
┌─────────────────┐     Success     ┌─────────────┐
│  Legacy Agent   │────────────────▶│  Response   │
│  (Fallback 2)   │                 └─────────────┘
└────────┬────────┘
         │ Failure
         ▼
┌─────────────────┐                 ┌─────────────┐
│  Rule-Based     │────────────────▶│  Response   │
│  (Fallback 3)   │                 └─────────────┘
└─────────────────┘
```

---

## 🤖 AI Models & LLMs Used

### Large Language Model
| Model | Provider | Purpose |
|-------|----------|---------|
| `llama-3.3-70b-versatile` | Groq Cloud | Primary therapeutic conversation |

### Text Analysis Models (HuggingFace)
| Model | Purpose |
|-------|---------|
| `j-hartmann/emotion-english-distilroberta-base` | 7-class emotion detection |
| `cardiffnlp/twitter-roberta-base-sentiment-latest` | Sentiment analysis |

### Voice
| Component | Technology |
|-----------|------------|
| Speech-to-Text | Browser SpeechRecognition API |
| Text-to-Speech | Edge TTS (en-US-JennyNeural) |

### Video
| Library | Purpose |
|---------|---------|
| OpenCV | Face detection (Haar Cascade) |
| FER | Facial emotion recognition |

---

## 📁 Project Structure

```
Virtual-Therapist/
├── main.py                    # FastAPI application entry point
├── run_fastapi.py             # Uvicorn server launcher
├── config.json                # API keys, model settings
├── requirements.txt           # Python dependencies
├── requirements_fastapi.txt   # FastAPI-specific dependencies
│
├── core/                      # 🧠 Agent Core
│   ├── react_agent.py         # TRUE ReAct Agent (Primary)
│   ├── agent.py               # LangGraph DAG Agent (Fallback)
│   ├── multimodal_agent.py    # 24-tool Multi-Modal Agent
│   ├── legacy_system.py       # UserMemory, Goals, Learning Engines
│   └── shared.py              # Singleton pattern for shared resources
│
├── agents/                    # 🎭 Specialized Agents
│   ├── therapy_agent.py       # Legacy therapeutic response generator
│   ├── voice_agent.py         # Speech recognition & synthesis
│   ├── realtime_voice_agent.py # Real-time voice streaming
│   ├── video_agent.py         # Camera & facial emotion
│   └── crisis_counselor.py    # Crisis intervention specialist
│
├── tools/                     # 🛠️ LangChain Tools
│   ├── text_analyzer.py       # Emotion/sentiment/crisis analysis
│   ├── voice_tools.py         # Voice-related tools
│   ├── video_tools.py         # Video-related tools
│   └── crisis_tools.py        # Crisis intervention tools
│
├── memory/                    # 💾 Persistence Layer
│   └── vector_store.py        # ChromaDB RAG implementation
│
├── templates/                 # 🎨 Frontend
│   └── index.html             # Single-page app (4000+ lines)
│
├── vector_db/                 # ChromaDB storage
├── session_data/              # Session JSON files
├── multimodal_profiles/       # User preference profiles
└── uploads/                   # Uploaded files
```

---

## 🚀 Installation

### Prerequisites
- Python 3.10+ (tested with 3.13)
- Windows/macOS/Linux
- Camera & Microphone (optional)

### Quick Install

```bash
# 1. Clone Repository
git clone https://github.com/JeetInTech/Agentic-AI-for-personalized-mental-health-therapy-recommendations-via-multi-modal-sentiment-analysis.git
cd Virtual-Therapist

# 2. Create Virtual Environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# 3. Install Dependencies
pip install -r requirements.txt

# 4. Run the Application
python run_fastapi.py
```

Access at: **http://localhost:8000**

### Configuration

Edit `config.json`:
```json
{
  "llm": {
    "groq_api_key": "YOUR_GROQ_API_KEY",
    "groq_model": "llama-3.3-70b-versatile"
  },
  "models": {
    "emotion_model": "j-hartmann/emotion-english-distilroberta-base",
    "sentiment_model": "cardiffnlp/twitter-roberta-base-sentiment-latest"
  }
}
```

Get your Groq API key from: https://console.groq.com/

---

## 📖 Usage

### 1. **New User Flow**
```
Start Session → Consent Prompt → Choose "Remember" or "Private"
                                          │
                    ┌─────────────────────┴─────────────────────┐
                    ▼                                           ▼
          ┌─────────────────┐                         ┌─────────────────┐
          │ Agentic Mode    │                         │ Private Mode    │
          │ • Credentials   │                         │ • No memory     │
          │   displayed     │                         │ • Anonymous     │
          │ • Chat history  │                         │ • Each session  │
          │   saved         │                         │   independent   │
          └─────────────────┘                         └─────────────────┘
```

### 2. **Returning User Flow**
```
Enter Username/Password → Authenticate → Load Chat History → Continue Session
```

### 3. **Text Chat**
- Type messages in the chat interface
- Receive AI-powered therapeutic responses
- View real-time emotion and sentiment analysis

### 4. **Voice Input**
- Click the 🎤 microphone button
- Speak your message
- Automatic transcription to chat
- Click Send or auto-submit

### 5. **Voice Output (Edge TTS)**
- AI responses automatically spoken
- Neural voice: en-US-JennyNeural
- Natural, calming delivery

### 6. **Video Analysis**
- Click "Enable Video"
- Allow camera permissions
- Real-time facial emotion detection
- Emotion trends tracked

---

## 🔌 API Endpoints

### Session Management
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/session/new` | Create new session |
| `POST` | `/api/privacy/consent` | Submit consent choice |
| `POST` | `/api/user/authenticate` | Login returning user |

### Chat
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/chat` | Main chat endpoint (ReAct agent) |
| `POST` | `/api/chat/react` | Explicit ReAct agent endpoint |
| `POST` | `/api/chat/multimodal` | Multi-modal agent endpoint |

### Text-to-Speech
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/tts/stream` | Stream Edge TTS audio |

### Video
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/video/start` | Start camera |
| `POST` | `/api/video/analyze` | Analyze current frame |
| `POST` | `/api/video/stop` | Stop camera |

### Crisis
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/crisis/assess` | Assess crisis risk |
| `GET` | `/api/crisis/resources` | Get crisis hotlines |

---

## 🔒 Privacy & Security

| Feature | Implementation |
|---------|----------------|
| **Encryption** | AES-256 (Fernet) for user data |
| **Storage** | Local SQLite + ChromaDB (no cloud) |
| **Password Hashing** | PBKDF2 with SHA-256 |
| **Session Security** | UUID-based session tokens |
| **User Control** | Delete data anytime |

---

## 🆘 Crisis Resources

### India
- **KIRAN Mental Health**: 1800-599-0019 (24/7)
- **Vandrevala Foundation**: 9152987821 (24/7)
- **Emergency Services**: 112

### US
- **National Suicide Prevention**: 988
- **Crisis Text Line**: Text HOME to 741741
- **Emergency**: 911

### UK
- **Samaritans**: 116 123
- **Crisis Text**: Text SHOUT to 85258
- **Emergency**: 999

---

## 🛠️ Troubleshooting

### Models Not Loading
```bash
# Ensure HuggingFace cache is working
pip install --upgrade transformers torch
```

### ChromaDB Issues
```bash
pip install chromadb --upgrade
```

### Edge TTS Not Working
```bash
pip install edge-tts --upgrade
```

### Voice Input Not Working
- Ensure browser has microphone permissions
- Use Chrome/Edge for best SpeechRecognition support

---

## 📄 License

MIT License - see LICENSE file for details.

---

## 👥 Author

**JeetInTech** - [GitHub](https://github.com/JeetInTech)

---

## ⚠️ Medical Disclaimer

This application provides supportive information only and is **NOT a substitute for professional medical advice**, diagnosis, or treatment. Always consult qualified healthcare providers for mental health concerns. In emergencies, call your local emergency number immediately.

---

Made with ❤️ for mental health awareness
