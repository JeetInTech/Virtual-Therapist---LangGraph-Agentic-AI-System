"""
FastAPI Application for Virtual Therapist - Modern Async Architecture
Migrated from Flask to support async LangGraph agents, WebSocket, and real-time processing
"""

import os
import json
import base64
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from pathlib import Path

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, UploadFile, File, Form, BackgroundTasks, Depends, Request, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse, HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
import uvicorn

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import our organized modules
from core.shared import get_text_analyzer, get_vector_manager
from agents.therapy_agent import TherapyAgent as LegacyTherapyAgent
from agents.voice_agent import VoiceAgent
from agents.realtime_voice_agent import RealtimeVoiceAgent
from agents.video_agent import VideoAgent
from core.legacy_system import AgenticTherapySystem

# Import NEW LangGraph Agents
from core.agent import TherapyAgent
from core.multimodal_agent import MultiModalTherapyAgent
from core.react_agent import ReActTherapyAgent

# Import LangChain tools for direct access
from tools.voice_tools import voice_tools
from tools.video_tools import video_tools
from tools.crisis_tools import crisis_tools

# Initialize FastAPI app
app = FastAPI(
    title="Virtual Therapist API",
    description="AI-powered mental health therapy with multi-modal sentiment analysis",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize components
print("🚀 Initializing FastAPI Virtual Therapist...")

# Core System
agentic_system = AgenticTherapySystem()

# Text Analyzer and Vector Manager (shared singletons)
text_analyzer = get_text_analyzer()

# NEW: LangGraph Therapy Agent (DAG workflow)
langgraph_agent = TherapyAgent()

# NEW: TRUE ReAct Agent (LLM autonomously chooses tools)
react_agent = ReActTherapyAgent()

# NEW: Multi-Modal Agent with Voice/Video/Crisis tools (24 total tools)
multimodal_agent = MultiModalTherapyAgent()

# Legacy Therapy Agent (fallback)
legacy_therapy_agent = LegacyTherapyAgent()

# Voice Agent
voice_agent = VoiceAgent()

# Realtime Voice Agent
realtime_voice_agent = RealtimeVoiceAgent()

# Video Agent
video_agent = VideoAgent()

# Vector Session Manager (shared singleton)
vector_manager = get_vector_manager()

print("✅ All components initialized successfully!")
print("✅ LangGraph Agent ready with 7 tools and ReAct loop!")
print("✅ MultiModal Agent ready with 24 tools (voice/video/crisis)!")
print("🤖 TRUE ReAct Agent ready - LLM autonomously chooses tools!")

# Setup static files and templates
BASE_DIR = Path(__file__).resolve().parent
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "templates")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

# ============================================================================
# Helper Functions (migrated from Flask)
# ============================================================================

def _get_fallback_analysis(message: str) -> Dict[str, Any]:
    """
    Get fallback analysis when text analyzer is unavailable.
    Provides basic keyword-based analysis.
    """
    message_lower = message.lower()
    
    # Basic emotion detection via keywords
    emotions = {
        'happy': ['happy', 'joy', 'excited', 'great', 'wonderful', 'amazing', 'good'],
        'sad': ['sad', 'depressed', 'down', 'unhappy', 'miserable', 'blue'],
        'angry': ['angry', 'mad', 'frustrated', 'annoyed', 'furious'],
        'anxious': ['anxious', 'worried', 'nervous', 'stressed', 'panic'],
        'fear': ['scared', 'afraid', 'terrified', 'frightened']
    }
    
    detected_emotion = 'neutral'
    for emotion, keywords in emotions.items():
        if any(kw in message_lower for kw in keywords):
            detected_emotion = emotion
            break
    
    # Basic crisis detection
    crisis_keywords = ['suicide', 'kill myself', 'end my life', 'want to die', 'hurt myself', 'self harm']
    crisis_detected = any(kw in message_lower for kw in crisis_keywords)
    
    return {
        'dominant_emotion': detected_emotion,
        'emotion_confidence': 0.5,
        'sentiment': 'negative' if detected_emotion in ['sad', 'angry', 'anxious', 'fear'] else 'positive' if detected_emotion == 'happy' else 'neutral',
        'sentiment_confidence': 0.5,
        'crisis_classification': 'HIGH' if crisis_detected else 'LOW',
        'crisis_level': 0.8 if crisis_detected else 0.1,
        'fallback_used': True
    }

def _get_fallback_response(message: str, analysis: Dict[str, Any]) -> Dict[str, Any]:
    """
    Get fallback therapeutic response when LLM is unavailable.
    """
    emotion = analysis.get('dominant_emotion', 'neutral')
    
    responses = {
        'sad': "I hear that you're feeling down. It's okay to feel this way. Would you like to talk about what's been on your mind?",
        'angry': "I can sense some frustration. It's valid to feel this way. Let's explore what's triggering these feelings.",
        'anxious': "It sounds like you're dealing with some anxiety. Let's take a moment to breathe together. What's on your mind?",
        'fear': "I understand you're feeling scared. You're safe here. Would you like to share what's worrying you?",
        'happy': "It's wonderful to hear you're feeling positive! What's contributing to this good mood?",
        'neutral': "Thank you for sharing. I'm here to listen. How can I support you today?"
    }
    
    return {
        'content': responses.get(emotion, responses['neutral']),
        'provider': 'fallback',
        'technique': 'active_listening',
        'personalized': False
    }

def _log_crisis_event(session_id: str, analysis: Dict[str, Any]):
    """
    Log crisis events for safety monitoring.
    """
    crisis_data = {
        'timestamp': datetime.now().isoformat(),
        'session_id': session_id,
        'crisis_classification': analysis.get('crisis_classification'),
        'crisis_level': analysis.get('crisis_level'),
        'indicators': analysis.get('crisis_indicators', [])
    }
    
    logger.warning(f"🚨 CRISIS DETECTED: {crisis_data}")
    
    # Optionally save to file for audit
    try:
        log_dir = BASE_DIR / "logs"
        log_dir.mkdir(exist_ok=True)
        log_file = log_dir / "crisis_events.log"
        with open(log_file, 'a') as f:
            f.write(json.dumps(crisis_data) + '\n')
    except Exception as e:
        logger.error(f"Failed to write crisis log: {e}")

def _get_video_emotion_observation(video_analysis: Dict[str, Any]) -> str:
    """
    Generate an observation string based on video emotion analysis.
    """
    if not video_analysis or video_analysis.get('faces_detected', 0) == 0:
        return ""
    
    video_emotion = video_analysis.get('dominant_emotion', 'neutral')
    video_confidence = video_analysis.get('confidence', 0.0)
    
    emotion_observations = {
        'happy': "I can see from your facial expression that you're feeling positive",
        'sad': "I notice from your face that you seem sad or down",
        'angry': "I can see you might be feeling frustrated or upset",
        'fear': "Your expression shows you might be anxious or worried",
        'surprise': "You look surprised",
        'neutral': "I'm observing your expression as we talk",
        'disgust': "Your expression suggests something is bothering you"
    }
    
    observation = emotion_observations.get(video_emotion, f"I notice your {video_emotion} expression")
    
    if video_confidence > 0.6:
        return f"{observation}. "
    else:
        return f"{observation}, though I'm reading between the lines. "

# ============================================================================
# Pydantic Models for Request/Response Validation
# ============================================================================

class SessionCreate(BaseModel):
    user_id: Optional[str] = None
    session_type: str = "therapy"

class ConsentRequest(BaseModel):
    session_id: str
    data_types: List[str]

class UserChoice(BaseModel):
    choice: str = 'private'  # 'private' or 'remember'
    retention_days: Optional[int] = 30
    preferred_name: Optional[str] = None
    password: Optional[str] = None

class ConsentResponse(BaseModel):
    session_id: Optional[str] = None
    consent_given: bool = True
    data_types: List[str] = []
    user_choice: Optional[UserChoice] = None

class UserAuth(BaseModel):
    user_id: str
    password: str
    session_id: Optional[str] = None

class SessionConsent(BaseModel):
    session_id: str
    consent: bool

class ChatMessage(BaseModel):
    session_id: str
    message: str
    user_id: Optional[str] = None
    include_video: Optional[bool] = False  # Include video emotion analysis

class GoalCreate(BaseModel):
    session_id: str
    goal: str
    category: Optional[str] = None
    target_date: Optional[str] = None

class UserDelete(BaseModel):
    user_id: str
    confirm: bool

class SessionSearch(BaseModel):
    session_id: str
    query: str
    top_k: Optional[int] = 5

class SessionHistory(BaseModel):
    session_id: str
    limit: Optional[int] = 50

class SessionSettings(BaseModel):
    session_id: str
    settings: Dict[str, Any]

class VoiceSpeak(BaseModel):
    text: str
    session_id: Optional[str] = None

class VoiceConversationStart(BaseModel):
    session_id: str

class VoiceConversationStop(BaseModel):
    session_id: str

class VoiceConversationInterrupt(BaseModel):
    session_id: str

class VoiceConversationSpeak(BaseModel):
    session_id: str
    text: str

class VideoStart(BaseModel):
    session_id: str

class VideoAnalyze(BaseModel):
    session_id: str
    frame_data: str  # base64 encoded

class VideoStop(BaseModel):
    session_id: str

class MultimodalChat(BaseModel):
    session_id: str
    text: Optional[str] = None
    image_data: Optional[str] = None
    audio_data: Optional[str] = None

# ============================================================================
# Health & Status Routes
# ============================================================================

@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """Serve the main frontend HTML page (migrated from Flask)"""
    try:
        return templates.TemplateResponse("index.html", {"request": request})
    except Exception as e:
        logger.error(f"Failed to serve index.html: {e}")
        # Fallback to API info if template fails
        return HTMLResponse(content="""
            <html>
                <head><title>Virtual Therapist</title></head>
                <body>
                    <h1>Virtual Therapist API v2.0</h1>
                    <p>Frontend template not found. API is running.</p>
                    <ul>
                        <li><a href='/docs'>API Documentation (Swagger)</a></li>
                        <li><a href='/redoc'>API Documentation (ReDoc)</a></li>
                        <li><a href='/api'>API Info</a></li>
                    </ul>
                </body>
            </html>
        """)

@app.get("/api")
async def api_root():
    """API root endpoint with quick links"""
    return {
        "message": "Virtual Therapist API v2.0 - LangGraph Agent",
        "status": "running",
        "features": [
            "LangGraph ReAct Agent with 7 tools",
            "Multi-modal analysis (text, voice, video)",
            "RAG memory with ChromaDB",
            "Crisis intervention routing",
            "Autonomous decision-making"
        ],
        "endpoints": {
            "docs": "/docs",
            "redoc": "/redoc",
            "health": "/health",
            "chat": "/api/chat/send",
            "sessions": "/api/sessions"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "2.0.0",
        "framework": "FastAPI",
        "components": {
            "text_analyzer": "initialized",
            "therapy_agent": "initialized",
            "voice_agent": "initialized",
            "video_agent": "initialized",
            "vector_store": "initialized"
        }
    }

# ============================================================================
# Session Management Routes
# ============================================================================

@app.post("/api/session/new")
async def create_session(session_data: SessionCreate = Body(default=SessionCreate())):
    """Create a new therapy session"""
    try:
        session_id = agentic_system.create_session(
            user_id=session_data.user_id,
            session_type=session_data.session_type
        )
        
        return {
            "success": True,  # Frontend expects 'success' boolean
            "session_id": session_id,
            "message": "Session created successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/session/consent")
async def session_consent(consent_data: SessionConsent):
    """Handle session consent"""
    try:
        result = agentic_system.handle_consent(
            session_id=consent_data.session_id,
            consent=consent_data.consent
        )
        return {"status": "success", "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/session/stats/{session_id}")
async def session_stats(session_id: str):
    """Get session statistics"""
    try:
        stats = agentic_system.get_session_stats(session_id)
        return {"status": "success", "stats": stats}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/api/session/reset/{session_id}")
async def reset_session(session_id: str):
    """Reset a session"""
    try:
        result = agentic_system.reset_session(session_id)
        return {"status": "success", "message": "Session reset successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/session/settings")
async def update_settings(settings_data: SessionSettings):
    """Update session settings"""
    try:
        result = agentic_system.update_session_settings(
            session_id=settings_data.session_id,
            settings=settings_data.settings
        )
        return {"status": "success", "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/session/history")
async def session_history(history_data: SessionHistory):
    """Get session conversation history"""
    try:
        history = agentic_system.get_session_history(
            session_id=history_data.session_id,
            limit=history_data.limit
        )
        return {"status": "success", "history": history}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/session/search")
async def session_search(search_data: SessionSearch):
    """Search session using RAG"""
    try:
        results = await vector_manager.search_sessions(
            query=search_data.query,
            session_id=search_data.session_id,
            top_k=search_data.top_k
        )
        return {"status": "success", "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Privacy & Consent Routes
# ============================================================================

@app.post("/api/privacy/consent/request")
async def request_consent(consent_req: ConsentRequest):
    """Request user consent for data collection"""
    try:
        result = agentic_system.request_consent(
            session_id=consent_req.session_id,
            data_types=consent_req.data_types
        )
        return {"status": "success", "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/privacy/consent/respond")
async def respond_consent(consent_resp: ConsentResponse = Body(default=ConsentResponse())):
    """Handle consent response - supports both private and agentic modes"""
    try:
        user_choice = consent_resp.user_choice
        
        # Determine if this is agentic mode (remember) or private mode
        is_agentic = user_choice and user_choice.choice == 'remember'
        
        if is_agentic and user_choice:
            # Agentic mode - create account with memory
            result = agentic_system.handle_consent_response(
                session_id=consent_resp.session_id,
                consent_given=True,
                data_types=['chat', 'emotions', 'goals']
            )
            
            # Create user account
            user_id = f"user_{consent_resp.session_id[:8]}" if consent_resp.session_id else f"user_{hash(user_choice.preferred_name) % 100000}"
            password = user_choice.password
            
            # Register user with agentic system using create_user method
            try:
                # Use the memory manager to create the user
                success = agentic_system.memory_manager.create_user(
                    user_id=user_id,
                    password=password,
                    preferred_name=user_choice.preferred_name or "Friend"
                )
                
                if success:
                    logger.info(f"✅ User {user_id} created successfully")
                else:
                    logger.warning(f"⚠️ User creation returned False for {user_id}")
                
                return {
                    "success": True,
                    "agentic_mode": True,
                    "consent_result": {
                        "user_id": user_id,
                        "password": password,
                        "preferred_name": user_choice.preferred_name
                    },
                    "result": result
                }
            except Exception as reg_error:
                logger.error(f"Registration error: {reg_error}")
                # Still return success but log the error
                return {
                    "success": True,
                    "agentic_mode": True,
                    "consent_result": {
                        "user_id": user_id,
                        "password": password,
                        "preferred_name": user_choice.preferred_name
                    },
                    "result": result
                }
        else:
            # Private mode - no memory
            result = agentic_system.handle_consent_response(
                session_id=consent_resp.session_id,
                consent_given=consent_resp.consent_given,
                data_types=[]
            )
            return {
                "success": True,
                "agentic_mode": False,
                "result": result
            }
    except Exception as e:
        logger.error(f"Consent error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# User Authentication & Management Routes
# ============================================================================

@app.post("/api/user/authenticate")
async def authenticate_user(auth_data: UserAuth):
    """Authenticate returning user and load their history"""
    try:
        result = agentic_system.authenticate_returning_user(
            user_id=auth_data.user_id,
            password=auth_data.password
        )
        
        if result.get("status") == "success":
            # Load chat history for returning user using vector store
            chat_history = []
            try:
                chat_history = get_vector_manager().get_user_chat_history(auth_data.user_id, limit=20)
                logger.info(f"Loaded {len(chat_history)} messages for returning user {auth_data.user_id}")
            except Exception as e:
                logger.warning(f"Could not load chat history: {e}")
            
            return {
                "success": True, 
                "auth_result": result,
                "chat_history": chat_history
            }
        else:
            return {"success": False, "auth_result": result}
    except Exception as e:
        logger.error(f"Authentication error: {e}")
        return {"success": False, "auth_result": {"status": "error", "message": str(e)}}

@app.post("/api/user/delete")
async def delete_user(delete_data: UserDelete):
    """Delete user data (GDPR compliance)"""
    try:
        if not delete_data.confirm:
            raise HTTPException(status_code=400, detail="Confirmation required")
        
        result = agentic_system.delete_user_data(user_id=delete_data.user_id)
        return {"status": "success", "message": "User data deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/dashboard")
async def get_dashboard(user_id: Optional[str] = None):
    """Get user dashboard data"""
    try:
        dashboard_data = agentic_system.get_dashboard_data(user_id=user_id)
        return {"status": "success", "data": dashboard_data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Chat & Therapy Routes (Core Functionality)
# ============================================================================

@app.post("/api/chat/send")
async def send_message(chat_data: ChatMessage):
    """
    Send message and get therapy response using LangGraph Agent
    
    Features (migrated from Flask + enhanced):
    - Autonomous tool selection via LangGraph ReAct loop
    - RAG context retrieval from ChromaDB
    - Crisis detection with automatic routing
    - Video emotion analysis integration
    - Evidence-based therapeutic interventions
    - Fallback responses when LLM unavailable
    """
    try:
        # Step 1: Analyze video if enabled
        video_analysis = None
        video_observation = ""
        if chat_data.include_video:
            try:
                video_result = video_agent.get_latest_analysis()
                if video_result and video_result.get('success'):
                    video_analysis = video_result
                    video_observation = _get_video_emotion_observation(video_analysis)
                    logger.info(f"Video emotion detected: {video_analysis.get('dominant_emotion')}")
            except Exception as e:
                logger.warning(f"Video analysis failed: {e}")
        
        # Step 2: Try TRUE ReAct Agent (LLM autonomously chooses tools)
        result = None
        agent_type = "react_autonomous"
        try:
            result = await react_agent.chat(
                session_id=chat_data.session_id,
                message=chat_data.message,
                user_id=chat_data.user_id
            )
        except Exception as agent_error:
            logger.warning(f"ReAct agent failed: {agent_error}, trying LangGraph DAG...")
            
            # Fallback to DAG workflow agent
            try:
                result = await langgraph_agent.chat(
                    session_id=chat_data.session_id,
                    message=chat_data.message,
                    user_id=chat_data.user_id
                )
                agent_type = "langgraph_dag"
            except Exception as dag_error:
                logger.warning(f"LangGraph agent failed: {dag_error}")
                
                # Fallback to legacy therapy agent
                try:
                    analysis = _get_fallback_analysis(chat_data.message)
                    if text_analyzer:
                        try:
                            analysis = text_analyzer.analyze_text(chat_data.message)
                        except:
                            pass
                    
                    fallback_response = legacy_therapy_agent.generate_response(
                        chat_data.message, analysis, []
                    )
                    result = {
                        "response": fallback_response.get('content', 'I\'m here to listen. How can I support you?'),
                        "emotion_analysis": analysis,
                        "sentiment_analysis": {"sentiment": analysis.get('sentiment', 'neutral')},
                        "crisis_detected": analysis.get('crisis_classification') in ['HIGH', 'CRITICAL'],
                        "crisis_level": analysis.get('crisis_classification', 'LOW')
                    }
                    agent_type = "legacy_fallback"
                except Exception as fallback_error:
                    logger.error(f"Fallback also failed: {fallback_error}")
                    analysis = _get_fallback_analysis(chat_data.message)
                    fallback_resp = _get_fallback_response(chat_data.message, analysis)
                    result = {
                        "response": fallback_resp['content'],
                        "emotion_analysis": analysis,
                        "sentiment_analysis": {"sentiment": analysis.get('sentiment', 'neutral')},
                        "crisis_detected": analysis.get('crisis_classification') in ['HIGH', 'CRITICAL'],
                        "crisis_level": analysis.get('crisis_classification', 'LOW')
                    }
                    agent_type = "rule_fallback"
        
        # Step 3: Prepend video observation to response if available
        response_text = result["response"]
        if video_observation:
            response_text = video_observation + response_text
        
        # Step 4: Log crisis events if detected
        crisis_detected = result.get("crisis_detected", False)
        if crisis_detected:
            _log_crisis_event(chat_data.session_id, {
                'crisis_classification': result.get('crisis_level'),
                'crisis_level': 0.8 if crisis_detected else 0.1,
                'crisis_indicators': result.get('crisis_indicators', [])
            })
        
        # Return format matching frontend expectations
        return {
            "success": True,  # Frontend expects boolean 'success', not 'status'
            "assistant_response": {  # Frontend expects 'assistant_response' object
                "role": "assistant",
                "content": response_text,
                "timestamp": datetime.now().isoformat()
            },
            "analysis": {
                "emotion": result.get("emotion_analysis"),
                "sentiment": result.get("sentiment_analysis"),
                "crisis_detected": crisis_detected,
                "crisis_level": result.get("crisis_level")
            },
            "video_analysis": video_analysis,
            "crisis_detected": crisis_detected,  # Frontend checks this at top level too
            "context_used": result.get("retrieved_context", []),
            "agent_type": agent_type,
            "tools_used": result.get("tools_used", []),  # Show which tools LLM chose
            "autonomous": result.get("autonomous", agent_type == "react_autonomous")
        }
    except Exception as e:
        logger.error(f"Chat endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat/react")
async def react_chat(chat_data: ChatMessage):
    """
    🚀 TRUE ReAct Agent - LLM AUTONOMOUSLY chooses which tools to call!
    
    Unlike the DAG workflow agent (fixed tool order), this endpoint uses
    a real ReAct loop where the LLM decides:
    - WHICH tools to call
    - IN WHAT ORDER to call them
    - WHEN to stop and respond
    
    The LLM can choose from 8 tools:
    - analyze_emotion, analyze_sentiment, detect_crisis
    - get_coping_strategy, retrieve_past_context, store_conversation
    - get_crisis_resources, suggest_grounding_exercise
    """
    try:
        # Use the TRUE ReAct agent
        result = await react_agent.chat(
            session_id=chat_data.session_id,
            message=chat_data.message,
            user_id=chat_data.user_id or "anonymous"
        )
        
        # Check for crisis in result
        crisis_detected = result.get("crisis_detected", False)
        if crisis_detected:
            _log_crisis_event(chat_data.session_id, {
                'crisis_classification': result.get('crisis_level', 'HIGH'),
                'crisis_level': 0.9,
                'crisis_indicators': result.get('crisis_indicators', [])
            })
        
        response_text = result.get("response", "I'm here to support you.")
        
        # Return format matching frontend expectations
        return {
            "success": True,
            "assistant_response": {
                "role": "assistant",
                "content": response_text,
                "timestamp": datetime.now().isoformat()
            },
            "analysis": {
                "emotion": result.get("emotion_analysis"),
                "sentiment": result.get("sentiment_analysis"),
                "crisis_detected": crisis_detected,
                "crisis_level": result.get("crisis_level")
            },
            "crisis_detected": crisis_detected,
            "tools_called": result.get("tools_called", []),
            "agent_reasoning": result.get("reasoning_trace", []),
            "agent_type": "true_react"
        }
    except Exception as e:
        logger.error(f"ReAct agent error: {e}")
        # Fallback to the DAG workflow agent
        try:
            result = await langgraph_agent.chat(
                session_id=chat_data.session_id,
                message=chat_data.message,
                user_id=chat_data.user_id
            )
            response_text = result.get("response", "I'm here to listen.")
            return {
                "success": True,
                "assistant_response": {
                    "role": "assistant",
                    "content": response_text,
                    "timestamp": datetime.now().isoformat()
                },
                "analysis": result.get("emotion_analysis", {}),
                "agent_type": "dag_fallback"
            }
        except:
            raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat/multimodal")
async def multimodal_chat(
    session_id: str = Form(...),
    text: Optional[str] = Form(None),
    image: Optional[UploadFile] = File(None),
    audio: Optional[UploadFile] = File(None)
):
    """
    Handle multimodal therapy input (text + image + audio)
    NOW uses MultiModalTherapyAgent for true agentic processing!
    """
    try:
        # Determine modality
        modality = "text"
        if audio and image:
            modality = "multimodal"
        elif audio:
            modality = "voice"
        elif image:
            modality = "video"
        
        # Process audio to get transcribed text if present
        transcribed_text = text or ""
        if audio:
            audio_data = await audio.read()
            try:
                audio_result = voice_agent.recognize_speech_from_audio(audio_data)
                if audio_result.get("text"):
                    transcribed_text = audio_result["text"] + (" " + text if text else "")
            except Exception as e:
                logger.warning(f"Audio transcription failed: {e}")
        
        # Process image to base64 if present
        image_base64 = None
        if image:
            image_data = await image.read()
            image_base64 = base64.b64encode(image_data).decode('utf-8')
        
        # Use MultiModalTherapyAgent for full agentic processing
        result = await multimodal_agent.chat(
            session_id=session_id,
            message=transcribed_text or "User sent media without text",
            modality=modality,
            image_data=image_base64,
            audio_data=audio_data if audio else None
        )
        
        return {
            "status": "success",
            "response": result.get("response"),
            "modality": modality,
            "analyses": {
                "emotion": result.get("emotion_analysis"),
                "sentiment": result.get("sentiment_analysis"),
                "facial_emotion": result.get("facial_emotion"),
                "crisis_detected": result.get("crisis_detected"),
                "crisis_level": result.get("crisis_level")
            },
            "tools_used": result.get("tools_used", []),
            "agent_type": "multimodal_langgraph"
        }
    except Exception as e:
        logger.error(f"Multimodal chat error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Goals Management Routes
# ============================================================================

@app.post("/api/goals/create")
async def create_goal(goal_data: GoalCreate):
    """Create a therapy goal"""
    try:
        result = agentic_system.create_goal(
            session_id=goal_data.session_id,
            goal=goal_data.goal,
            category=goal_data.category,
            target_date=goal_data.target_date
        )
        return {"status": "success", "goal_id": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/goals/list")
async def list_goals(session_id: str):
    """List all goals for a session"""
    try:
        goals = agentic_system.get_goals(session_id)
        return {"status": "success", "goals": goals}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Provider Status Routes
# ============================================================================

@app.get("/api/providers/status")
async def providers_status():
    """Check status of all providers (Ollama, Groq)"""
    try:
        status = legacy_therapy_agent.check_providers()
        return {"status": "success", "providers": status}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/providers/test")
async def test_providers():
    """Test all providers"""
    try:
        results = legacy_therapy_agent.test_providers()
        return {"status": "success", "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Voice Agent Routes
# ============================================================================

@app.get("/api/voice/status")
async def voice_status():
    """Check voice agent status"""
    try:
        status = voice_agent.get_voice_status()
        return {"status": "success", "voice_status": status}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/voice/speak")
async def voice_speak(voice_data: VoiceSpeak):
    """Text-to-speech"""
    try:
        result = voice_agent.speak_text(voice_data.text)
        return {"status": "success", "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/voice/speak/audio")
async def voice_speak_audio(voice_data: VoiceSpeak):
    """Text-to-speech - returns audio file for browser playback"""
    import tempfile
    import asyncio
    try:
        # Check if edge-tts is available
        try:
            import edge_tts
            EDGE_TTS_AVAILABLE = True
        except ImportError:
            EDGE_TTS_AVAILABLE = False
        
        if not EDGE_TTS_AVAILABLE:
            raise HTTPException(status_code=500, detail="Edge TTS not available")
        
        # Get the neural voice from voice agent
        neural_voice = getattr(voice_agent, 'neural_voice', 'en-US-JennyNeural')
        
        # Generate audio to temp file
        temp_file = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False).name
        
        communicate = edge_tts.Communicate(voice_data.text, neural_voice)
        await communicate.save(temp_file)
        
        # Read file into memory and delete temp file immediately
        with open(temp_file, 'rb') as f:
            audio_data = f.read()
        
        try:
            os.unlink(temp_file)
        except:
            pass
        
        # Return audio from memory (faster than FileResponse)
        from fastapi.responses import Response
        return Response(
            content=audio_data,
            media_type="audio/mpeg",
            headers={"Content-Disposition": "inline; filename=speech.mp3"}
        )
    except Exception as e:
        logger.error(f"TTS audio error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/voice/listen")
async def voice_listen(audio: UploadFile = File(...)):
    """Speech-to-text"""
    try:
        audio_data = await audio.read()
        result = voice_agent.recognize_speech_from_audio(audio_data)
        return {"status": "success", "text": result.get("text", ""), "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/voice/conversation/start")
async def start_voice_conversation(conv_data: VoiceConversationStart):
    """Start realtime voice conversation"""
    try:
        result = realtime_voice_agent.start_conversation()
        return {"status": "success", "session_id": conv_data.session_id, "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/voice/conversation/stop")
async def stop_voice_conversation(conv_data: VoiceConversationStop):
    """Stop realtime voice conversation"""
    try:
        result = realtime_voice_agent.stop_conversation()
        return {"status": "success", "session_id": conv_data.session_id, "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/voice/conversation/interrupt")
async def interrupt_voice_conversation(conv_data: VoiceConversationInterrupt):
    """Interrupt ongoing voice conversation"""
    try:
        result = realtime_voice_agent.interrupt()
        return {"status": "success", "session_id": conv_data.session_id, "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/voice/conversation/status")
async def voice_conversation_status(session_id: str):
    """Get voice conversation status"""
    try:
        status = realtime_voice_agent.get_status()
        return {"status": "success", "session_id": session_id, "conversation_status": status}
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/api/voice/conversation/speak")
async def voice_conversation_speak(speak_data: VoiceConversationSpeak):
    """Send text to ongoing voice conversation"""
    try:
        result = realtime_voice_agent.speak(speak_data.text)
        return {"status": "success", "session_id": speak_data.session_id, "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Video Agent Routes
# ============================================================================

@app.get("/api/video/status")
async def video_status():
    """Check video agent status"""
    try:
        status = video_agent.get_video_status()
        return {"status": "success", "video_status": status}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/video/start")
async def start_video(video_data: VideoStart):
    """Start video monitoring"""
    try:
        result = video_agent.start_camera(auto_start_monitoring=True)
        return {"status": "success", "session_id": video_data.session_id, "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/video/analyze")
async def analyze_video_frame(frame: UploadFile = File(...), session_id: str = Form(...)):
    """Analyze a video frame for emotion detection"""
    try:
        import numpy as np
        import cv2
        
        frame_data = await frame.read()
        nparr = np.frombuffer(frame_data, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is not None:
            # Use DeepFace if available (most accurate), then FER, then basic
            if hasattr(video_agent, 'deepface_available') and video_agent.deepface_available:
                analysis = video_agent.analyze_emotion_deepface(img)
            elif hasattr(video_agent, 'analyze_emotion_fer'):
                analysis = video_agent.analyze_emotion_fer(img)
            else:
                analysis = video_agent.analyze_emotion_basic(img)
        else:
            analysis = {"error": "Failed to decode image", "success": False}
        
        return {"status": "success", "session_id": session_id, "analysis": analysis}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/video/stream")
async def video_stream(session_id: str):
    """Stream video analysis results via Server-Sent Events"""
    import asyncio
    
    async def event_generator():
        """Generate SSE events with latest video analysis"""
        try:
            while True:
                analysis = video_agent.get_latest_analysis()
                if analysis:
                    yield f"data: {json.dumps(analysis)}\n\n"
                await asyncio.sleep(1)  # Poll every second
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream"
    )

@app.post("/api/video/stop")
async def stop_video(video_data: VideoStop):
    """Stop video monitoring"""
    try:
        result = video_agent.stop_camera()
        return {"status": "success", "session_id": video_data.session_id, "result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# WebSocket for Real-time Communication
# ============================================================================

class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
    
    async def connect(self, session_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[session_id] = websocket
    
    def disconnect(self, session_id: str):
        if session_id in self.active_connections:
            del self.active_connections[session_id]
    
    async def send_message(self, session_id: str, message: dict):
        if session_id in self.active_connections:
            await self.active_connections[session_id].send_json(message)

manager = ConnectionManager()

@app.websocket("/ws/{session_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str):
    """WebSocket endpoint for real-time bidirectional communication"""
    await manager.connect(session_id, websocket)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            
            # Process based on message type
            msg_type = data.get("type")
            
            if msg_type == "chat":
                # Process chat message
                analysis = text_analyzer.analyze_text(data["message"])
                response = legacy_therapy_agent.generate_response(
                    data["message"],
                    analysis,
                    []  # Empty history for WebSocket
                )
                
                await manager.send_message(session_id, {
                    "type": "chat_response",
                    "message": response.get("content", ""),
                    "analysis": analysis
                })
            
            elif msg_type == "video_frame":
                # Process video frame (base64 encoded)
                import numpy as np
                import cv2
                
                frame_b64 = data.get("frame", "")
                frame_bytes = base64.b64decode(frame_b64)
                nparr = np.frombuffer(frame_bytes, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                
                if img is not None:
                    if hasattr(video_agent, 'analyze_emotion_fer'):
                        analysis = video_agent.analyze_emotion_fer(img)
                    else:
                        analysis = video_agent.analyze_emotion_basic(img)
                else:
                    analysis = {"error": "Failed to decode frame"}
                
                await manager.send_message(session_id, {
                    "type": "video_analysis",
                    "analysis": analysis
                })
            
            elif msg_type == "audio":
                # Process audio (base64 encoded)
                audio_b64 = data.get("audio", "")
                audio_bytes = base64.b64decode(audio_b64)
                result = voice_agent.recognize_speech_from_audio(audio_bytes)
                
                await manager.send_message(session_id, {
                    "type": "audio_transcription",
                    "text": result.get("text", ""),
                    "result": result
                })
            
            else:
                await manager.send_message(session_id, {
                    "type": "error",
                    "message": f"Unknown message type: {msg_type}"
                })
    
    except WebSocketDisconnect:
        manager.disconnect(session_id)
        print(f"WebSocket disconnected for session: {session_id}")
    except Exception as e:
        print(f"WebSocket error for session {session_id}: {str(e)}")
        manager.disconnect(session_id)

# ============================================================================
# Crisis API Router Integration
# ============================================================================

from crisis_fastapi import router as crisis_router
app.include_router(crisis_router, prefix="/api/crisis", tags=["crisis"])

# ============================================================================
# Startup & Shutdown Events
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Run on application startup"""
    print("🚀 FastAPI Virtual Therapist starting up...")
    print("✅ All systems ready!")
    print("📖 API Documentation: http://localhost:8000/docs")

@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown"""
    print("🛑 FastAPI Virtual Therapist shutting down...")
    # Cleanup resources if methods exist
    try:
        if hasattr(video_agent, 'cleanup'):
            video_agent.cleanup()
        if hasattr(voice_agent, 'cleanup'):
            voice_agent.cleanup()
    except Exception as e:
        print(f"Cleanup warning: {e}")
    print("✅ Cleanup complete!")

# ============================================================================
# Main Entry Point
# ============================================================================

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Auto-reload on code changes
        reload_excludes=[
            "session_data/*",
            "vector_db/*",
            "uploads/*",
            "__pycache__/*",
            "*.pyc",
            "*.log",
            ".git/*",
        ],
        log_level="info"
    )
