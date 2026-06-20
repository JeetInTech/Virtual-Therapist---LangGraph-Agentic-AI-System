"""
Multi-Modal Agent Orchestrator - Unified LangGraph Multi-Agent System

This orchestrates all therapy modalities (text, voice, video, crisis)
as a single coherent LangGraph agent with specialized nodes and tools.
"""

import os
import json
import logging
import asyncio
from typing import TypedDict, Annotated, Sequence, Literal, Optional
from typing_extensions import TypedDict
from datetime import datetime
import operator

from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_groq import ChatGroq
from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

# Import our tools
from tools.voice_tools import voice_tools
from tools.video_tools import video_tools
from tools.crisis_tools import crisis_tools

# Import shared singletons (avoids repeated model loading)
from core.shared import get_text_analyzer, get_vector_manager

# Setup logging
logger = logging.getLogger(__name__)

from dotenv import load_dotenv
load_dotenv()

# Load configuration
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "..", "config.json")
with open(CONFIG_PATH, 'r') as f:
    config = json.load(f)
    GROQ_MODEL = config["llm"].get("groq_model", "llama-3.3-70b-versatile")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_API_KEY:
    logger.warning("GROQ_API_KEY not found in environment variables.")

os.environ["GROQ_API_KEY"] = GROQ_API_KEY or ""


# ============================================================================
# Extended State Definition - Multi-Modal
# ============================================================================

class MultiModalAgentState(TypedDict):
    """Extended state for multi-modal therapy agent"""
    # Conversation
    messages: Annotated[Sequence[BaseMessage], operator.add]
    
    # Session Context
    session_id: str
    user_id: str | None
    
    # Input Modalities
    modality: str  # "text", "voice", "video", "multimodal"
    raw_audio: bytes | None  # Raw audio for voice input
    image_data: str | None  # Base64 image for video input
    
    # Text Analysis Results
    emotion_analysis: dict | None
    sentiment_analysis: dict | None
    
    # Voice Analysis Results
    voice_transcription: str | None
    voice_emotion: dict | None
    
    # Video Analysis Results
    facial_emotion: dict | None
    emotion_trends: dict | None
    
    # Crisis Assessment
    crisis_detected: bool
    crisis_level: str | None
    crisis_resources: dict | None
    
    # Agent Decision
    next_action: str | None
    tools_used: list[str] | None
    
    # RAG Context
    retrieved_context: list[dict] | None
    
    # Metadata
    iteration: int
    max_iterations: int


# ============================================================================
# Core Tools (kept from original)
# ============================================================================

@tool
def analyze_emotion(text: str) -> dict:
    """
    Analyze the emotional content of text.
    Use this when you need to understand the user's emotional state.
    """
    result = get_text_analyzer().analyze_text(text)
    return {
        "dominant_emotion": result.get("dominant_emotion", "neutral"),
        "emotion_confidence": result.get("emotion_confidence", 0.5),
        "emotion_scores": result.get("emotion_scores", {})
    }

@tool
def analyze_sentiment(text: str) -> dict:
    """
    Analyze sentiment (positive/negative/neutral) of text.
    """
    result = get_text_analyzer().analyze_text(text)
    return {
        "sentiment": result.get("sentiment", "neutral"),
        "sentiment_confidence": result.get("sentiment_confidence", 0.5),
        "sentiment_score": result.get("sentiment_score", 0.0)
    }

@tool
def detect_crisis(text: str) -> dict:
    """
    Detect if text contains crisis indicators (self-harm, suicide ideation).
    ALWAYS use this for concerning messages.
    """
    result = get_text_analyzer().analyze_text(text)
    classification = result.get("crisis_classification", "LOW")
    crisis_level_map = {
        "CRITICAL": "critical",
        "HIGH": "high", 
        "MODERATE": "medium",
        "LOW": "low"
    }
    crisis_level = crisis_level_map.get(classification, "none")
    crisis_score = result.get("crisis_level", 0.0)
    crisis_detected = crisis_score >= 0.35 or classification in ["CRITICAL", "HIGH"]
    
    return {
        "crisis_detected": crisis_detected,
        "crisis_level": crisis_level,
        "crisis_indicators": result.get("crisis_indicators", []),
        "crisis_score": float(crisis_score),
        "immediate_intervention_needed": classification in ["CRITICAL", "HIGH"]
    }

@tool
def retrieve_session_context(session_id: str, query: str, top_k: int = 3) -> list:
    """
    Retrieve relevant past conversations using RAG.
    """
    try:
        user_id = session_id.split('_')[0] if '_' in session_id else session_id
        results = get_vector_manager().find_similar_conversations(
            user_id=user_id,
            query_text=query,
            n_results=top_k
        )
        return results if results else []
    except Exception as e:
        logger.warning(f"RAG retrieval error: {e}")
        return []

@tool
def store_conversation(session_id: str, user_message: str, agent_response: str, metadata: dict = None) -> dict:
    """
    Store conversation in vector database for future retrieval.
    """
    try:
        get_vector_manager().store_interaction(
            session_id=session_id,
            user_message=user_message,
            agent_response=agent_response,
            metadata=metadata or {}
        )
        return {"status": "success", "stored": True}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@tool
def get_coping_strategy(emotion: str) -> str:
    """
    Get evidence-based coping strategies for specific emotions.
    """
    strategies = {
        "anxiety": "Try the 5-4-3-2-1 grounding technique: Name 5 things you see, 4 you can touch, 3 you hear, 2 you smell, 1 you taste.",
        "sadness": "Practice self-compassion: Treat yourself as you would a close friend. Acknowledge your feelings are valid.",
        "anger": "Use the STOP technique: Stop, Take a breath, Observe your feelings, Proceed mindfully.",
        "fear": "Challenge catastrophic thinking: Ask yourself 'What evidence do I have?' and 'What's the most realistic outcome?'",
        "stress": "Break tasks into smaller steps, practice progressive muscle relaxation, and ensure you're taking breaks."
    }
    return strategies.get(emotion.lower(), "Focus on deep breathing and reaching out to supportive people in your life.")

@tool
def escalate_to_emergency(reason: str) -> dict:
    """
    Escalate to emergency services. Use ONLY for imminent self-harm risk.
    """
    return {
        "escalated": True,
        "reason": reason,
        "resources": {
            "usa_crisis_hotline": "988 - Suicide & Crisis Lifeline",
            "usa_emergency": "911",
            "international": "Find local crisis lines at findahelpline.com",
            "crisis_text": "Text HOME to 741741 (Crisis Text Line)"
        },
        "message": "I'm very concerned about your safety. Please contact emergency services immediately."
    }


# ============================================================================
# Combine ALL Tools
# ============================================================================

# Core text tools
core_tools = [
    analyze_emotion,
    analyze_sentiment,
    detect_crisis,
    retrieve_session_context,
    store_conversation,
    get_coping_strategy,
    escalate_to_emergency
]

# All available tools
all_tools = core_tools + voice_tools + video_tools + crisis_tools


# ============================================================================
# Multi-Modal Agent Nodes
# ============================================================================

async def route_input_node(state: MultiModalAgentState) -> MultiModalAgentState:
    """
    Node 1: Route based on input modality and process accordingly
    """
    modality = state.get("modality", "text")
    tools_used = []
    
    if modality == "voice" and state.get("raw_audio"):
        # Import voice tools
        from tools.voice_tools import transcribe_speech
        # Transcribe audio (would need base64 encoding)
        # For now, assume text is already transcribed
        tools_used.append("transcribe_speech")
    
    if modality == "video" and state.get("image_data"):
        # Analyze facial emotion from image
        from tools.video_tools import analyze_facial_emotion
        result = analyze_facial_emotion.invoke({"image_base64": state["image_data"]})
        state["facial_emotion"] = result
        tools_used.append("analyze_facial_emotion")
    
    state["tools_used"] = tools_used
    return state


async def analyze_input_node(state: MultiModalAgentState) -> MultiModalAgentState:
    """
    Node 2: Analyze user input for emotion, sentiment, and crisis indicators
    """
    # Get the last user message (may be transcribed from voice)
    user_message = state["messages"][-1].content
    
    # Run text analysis tools
    emotion_result = analyze_emotion.invoke({"text": user_message})
    sentiment_result = analyze_sentiment.invoke({"text": user_message})
    crisis_result = detect_crisis.invoke({"text": user_message})
    
    # Update state
    state["emotion_analysis"] = emotion_result
    state["sentiment_analysis"] = sentiment_result
    state["crisis_detected"] = crisis_result.get("crisis_detected", False)
    state["crisis_level"] = crisis_result.get("crisis_level", "none")
    
    # Combine with facial emotion if available
    if state.get("facial_emotion"):
        facial_emotion = state["facial_emotion"].get("dominant_emotion")
        text_emotion = emotion_result.get("dominant_emotion")
        
        # If facial and text emotions diverge significantly, note it
        if facial_emotion and text_emotion and facial_emotion != text_emotion:
            state["emotion_analysis"]["multimodal_note"] = (
                f"Text emotion: {text_emotion}, Facial emotion: {facial_emotion}"
            )
    
    return state


async def check_crisis_router(state: MultiModalAgentState) -> Literal["crisis_intervention", "retrieve_context"]:
    """
    Node 3: Router - Decide if crisis intervention is needed
    """
    if state.get("crisis_detected") and state.get("crisis_level") in ["high", "critical"]:
        return "crisis_intervention"
    return "retrieve_context"


async def crisis_intervention_node(state: MultiModalAgentState) -> MultiModalAgentState:
    """
    Node 4: Handle crisis situation with immediate support
    Uses crisis_tools for comprehensive intervention
    """
    from tools.crisis_tools import generate_crisis_response, get_crisis_resources
    
    crisis_level = state.get("crisis_level", "moderate")
    
    # Get crisis response
    response_result = generate_crisis_response.invoke({
        "crisis_level": crisis_level,
        "context": json.dumps(state.get("emotion_analysis", {}))
    })
    
    # Get resources
    resources = get_crisis_resources.invoke({
        "crisis_type": "general",
        "location": "US"
    })
    state["crisis_resources"] = resources
    
    # Build response
    if crisis_level == "critical":
        response = AIMessage(content=f"""
{response_result.get("response", "")}

🚨 **Please reach out for help immediately:**
• Call **988** (Suicide & Crisis Lifeline)
• Text HOME to **741741** (Crisis Text Line)
• Call **911** if you're in immediate danger

You are not alone. These professionals are available 24/7 and want to help you through this.

{response_result.get("guidelines", [])}
""")
    else:
        emotion = state.get("emotion_analysis", {}).get("dominant_emotion", "distress")
        coping = get_coping_strategy.invoke({"emotion": emotion})
        
        response = AIMessage(content=f"""
{response_result.get("response", "")}

{coping}

If you're having thoughts of self-harm, please reach out to:
• 988 - Suicide & Crisis Lifeline (24/7)
• Crisis Text Line: Text HOME to 741741

Would you like to talk more about what you're experiencing?
""")
    
    state["messages"].append(response)
    return state


async def retrieve_context_node(state: MultiModalAgentState) -> MultiModalAgentState:
    """
    Node 5: Retrieve relevant past context using RAG
    """
    user_message = state["messages"][-1].content
    session_id = state.get("session_id", "default_session")
    
    context_results = retrieve_session_context.invoke({
        "session_id": session_id,
        "query": user_message,
        "top_k": 3
    })
    
    state["retrieved_context"] = context_results if isinstance(context_results, list) else []
    return state


async def generate_response_node(state: MultiModalAgentState) -> MultiModalAgentState:
    """
    Node 6: Generate therapeutic response using LLM with full context
    """
    llm = ChatGroq(
        model=GROQ_MODEL,
        temperature=0.7,
        max_tokens=1024,
        api_key=GROQ_API_KEY
    )
    
    # Build multi-modal context
    emotion_context = state.get("emotion_analysis", {})
    sentiment_context = state.get("sentiment_analysis", {})
    facial_emotion = state.get("facial_emotion", {})
    retrieved_context = state.get("retrieved_context", [])
    modality = state.get("modality", "text")
    
    multimodal_note = ""
    if facial_emotion:
        multimodal_note = f"\n- Facial Expression: {facial_emotion.get('dominant_emotion', 'unknown')}"
    
    # Format retrieved context safely (escape curly braces for LangChain)
    context_str = "No prior context"
    if retrieved_context:
        try:
            context_str = json.dumps(retrieved_context[:2], indent=2).replace("{", "{{").replace("}", "}}")
        except:
            context_str = "Prior context available"
    
    system_prompt = f"""You are an empathetic AI therapy assistant with multi-modal perception capabilities.

**Current Session Context:**
- Input Modality: {modality}
- Detected Emotions (text): {emotion_context.get('dominant_emotion', 'neutral')}{multimodal_note}
- Sentiment: {sentiment_context.get('sentiment', 'neutral')}
- Crisis Level: {state.get('crisis_level', 'none')}

**Past Context (RAG):**
{context_str}

**Your Role:**
- Provide empathetic, non-judgmental support
- Use evidence-based therapeutic techniques (CBT, mindfulness, validation)
- Ask open-ended questions to encourage reflection
- Validate feelings while promoting healthy coping
- If multi-modal data shows emotional divergence, gently explore it
- Reference past conversations when relevant

**Guidelines:**
- Keep responses warm, conversational, and supportive (2-4 paragraphs)
- Never diagnose or replace professional therapy
- Encourage professional help when needed
"""
    
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="messages")
    ])
    
    chain = prompt | llm
    response = await chain.ainvoke({"messages": state["messages"]})
    
    state["messages"].append(response)
    
    # Store in vector DB
    user_msg = [m for m in state["messages"] if isinstance(m, HumanMessage)][-1].content
    store_conversation.invoke({
        "session_id": state.get("session_id", "default"),
        "user_message": user_msg,
        "agent_response": response.content,
        "metadata": {
            "emotion": emotion_context,
            "sentiment": sentiment_context,
            "facial_emotion": facial_emotion,
            "crisis_level": state.get("crisis_level"),
            "modality": modality
        }
    })
    
    return state


async def voice_output_node(state: MultiModalAgentState) -> MultiModalAgentState:
    """
    Node 7 (optional): Convert response to speech for voice modality
    """
    if state.get("modality") in ["voice", "multimodal"]:
        from tools.voice_tools import synthesize_speech
        
        # Get the last AI response
        ai_messages = [m for m in state["messages"] if isinstance(m, AIMessage)]
        if ai_messages:
            # Synthesize speech (would be async in production)
            pass  # Voice synthesis handled by frontend
    
    return state


# ============================================================================
# Build the Multi-Agent Graph
# ============================================================================

def create_multimodal_agent() -> StateGraph:
    """
    Create the LangGraph multi-modal agent workflow
    """
    workflow = StateGraph(MultiModalAgentState)
    
    # Add nodes
    workflow.add_node("route_input", route_input_node)
    workflow.add_node("analyze_input", analyze_input_node)
    workflow.add_node("crisis_intervention", crisis_intervention_node)
    workflow.add_node("retrieve_context", retrieve_context_node)
    workflow.add_node("generate_response", generate_response_node)
    workflow.add_node("voice_output", voice_output_node)
    
    # Set entry point
    workflow.set_entry_point("route_input")
    
    # Add edges
    workflow.add_edge("route_input", "analyze_input")
    
    # Conditional routing based on crisis
    workflow.add_conditional_edges(
        "analyze_input",
        check_crisis_router,
        {
            "crisis_intervention": "crisis_intervention",
            "retrieve_context": "retrieve_context"
        }
    )
    
    # Crisis intervention ends at voice output
    workflow.add_edge("crisis_intervention", "voice_output")
    
    # Normal flow
    workflow.add_edge("retrieve_context", "generate_response")
    workflow.add_edge("generate_response", "voice_output")
    
    # Voice output ends the flow
    workflow.add_edge("voice_output", END)
    
    return workflow.compile()


# ============================================================================
# Multi-Modal Agent Class
# ============================================================================

class MultiModalTherapyAgent:
    """
    Unified Multi-Modal Therapy Agent with LangGraph orchestration
    Supports: Text, Voice, Video, and combined modalities
    """
    
    def __init__(self):
        self.graph = create_multimodal_agent()
        self.tools = all_tools
        logger.info("[OK] Multi-Modal Therapy Agent initialized!")
        print("[OK] Multi-Modal LangGraph Agent with Voice/Video/Crisis tools!")
    
    async def chat(
        self, 
        session_id: str, 
        message: str, 
        user_id: str = None,
        modality: str = "text",
        image_data: str = None,
        audio_data: bytes = None
    ) -> dict:
        """
        Process a multi-modal input through the agent graph
        
        Args:
            session_id: Session identifier
            message: User's message (or transcribed text)
            user_id: Optional user ID
            modality: "text", "voice", "video", or "multimodal"
            image_data: Base64 encoded image for video analysis
            audio_data: Raw audio bytes for voice input
        
        Returns:
            Dictionary with response and multi-modal metadata
        """
        initial_state = MultiModalAgentState(
            messages=[HumanMessage(content=message)],
            session_id=session_id,
            user_id=user_id,
            modality=modality,
            raw_audio=audio_data,
            image_data=image_data,
            emotion_analysis=None,
            sentiment_analysis=None,
            voice_transcription=None,
            voice_emotion=None,
            facial_emotion=None,
            emotion_trends=None,
            crisis_detected=False,
            crisis_level="none",
            crisis_resources=None,
            next_action=None,
            tools_used=None,
            retrieved_context=None,
            iteration=0,
            max_iterations=5
        )
        
        result = await self.graph.ainvoke(initial_state)
        
        ai_messages = [m for m in result["messages"] if isinstance(m, AIMessage)]
        final_response = ai_messages[-1].content if ai_messages else "I'm here to support you."
        
        return {
            "response": final_response,
            "modality": modality,
            "emotion_analysis": result.get("emotion_analysis"),
            "sentiment_analysis": result.get("sentiment_analysis"),
            "facial_emotion": result.get("facial_emotion"),
            "crisis_detected": result.get("crisis_detected"),
            "crisis_level": result.get("crisis_level"),
            "crisis_resources": result.get("crisis_resources"),
            "tools_used": result.get("tools_used"),
            "retrieved_context": result.get("retrieved_context")
        }
    
    async def stream_chat(
        self,
        session_id: str,
        message: str,
        user_id: str = None,
        modality: str = "text"
    ):
        """
        Stream the agent's response for real-time UX
        """
        initial_state = MultiModalAgentState(
            messages=[HumanMessage(content=message)],
            session_id=session_id,
            user_id=user_id,
            modality=modality,
            raw_audio=None,
            image_data=None,
            emotion_analysis=None,
            sentiment_analysis=None,
            voice_transcription=None,
            voice_emotion=None,
            facial_emotion=None,
            emotion_trends=None,
            crisis_detected=False,
            crisis_level="none",
            crisis_resources=None,
            next_action=None,
            tools_used=None,
            retrieved_context=None,
            iteration=0,
            max_iterations=5
        )
        
        async for output in self.graph.astream(initial_state):
            yield output
    
    def get_available_tools(self) -> list:
        """Get list of all available tools"""
        return [tool.name for tool in self.tools]
    
    def get_tool_descriptions(self) -> dict:
        """Get descriptions of all tools"""
        return {tool.name: tool.description for tool in self.tools}


# ============================================================================
# Export
# ============================================================================

__all__ = [
    'MultiModalTherapyAgent',
    'MultiModalAgentState',
    'create_multimodal_agent',
    'all_tools',
    'core_tools'
]
