"""
LangGraph Agentic Core - True ReAct Loop Implementation
This is the brain of the therapy system - autonomous decision-making with tools
"""

import os
import json
import logging
from typing import TypedDict, Annotated, Sequence, Literal
from typing_extensions import TypedDict
from datetime import datetime
import operator
import json

from langgraph.graph import StateGraph, END
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage
from langchain_groq import ChatGroq
from langchain_core.tools import tool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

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

# Set environment variable for LangChain
os.environ["GROQ_API_KEY"] = GROQ_API_KEY or ""

# ============================================================================
# State Definition - What the agent tracks
# ============================================================================

class TherapyAgentState(TypedDict):
    """State that passes through the agent graph"""
    # Conversation
    messages: Annotated[Sequence[BaseMessage], operator.add]
    
    # Session Context
    session_id: str
    user_id: str | None
    
    # Analysis Results
    emotion_analysis: dict | None
    sentiment_analysis: dict | None
    crisis_detected: bool
    crisis_level: str | None
    
    # Agent Decision
    next_action: str | None
    tool_calls: list[dict] | None
    
    # RAG Context
    retrieved_context: list[dict] | None
    
    # Metadata
    iteration: int
    max_iterations: int

# ============================================================================
# LangChain Tools - What the agent can DO
# ============================================================================

@tool
def analyze_emotion(text: str) -> dict:
    """
    Analyze the emotional content of text.
    Use this when you need to understand the user's emotional state.
    
    Args:
        text: The text to analyze for emotions
    
    Returns:
        Dictionary with emotion scores (joy, sadness, anger, fear, etc.)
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
    Use this to gauge overall sentiment polarity.
    
    Args:
        text: The text to analyze
    
    Returns:
        Dictionary with sentiment label and score
    """
    result = get_text_analyzer().analyze_text(text)
    return {
        "sentiment": result.get("sentiment", "neutral"),
        "sentiment_confidence": result.get("sentiment_confidence", 0.5),
        "sentiment_score": result.get("sentiment_score", 0.0)
    }

@tool
def detect_crisis(text: str, context: dict = None) -> dict:
    """
    Detect if text contains crisis indicators (self-harm, suicide ideation).
    ALWAYS use this for concerning messages.
    
    Args:
        text: The message to check for crisis indicators
        context: Optional context like emotion analysis
    
    Returns:
        Dictionary with crisis_detected (bool), level (none/low/medium/high/critical), indicators
    """
    # Use text analyzer's built-in crisis detection
    result = get_text_analyzer().analyze_text(text)
    
    # Map TextAnalyzer's crisis_classification to our format
    classification = result.get("crisis_classification", "LOW")
    crisis_level_map = {
        "CRITICAL": "critical",
        "HIGH": "high",
        "MODERATE": "medium",
        "LOW": "low"
    }
    crisis_level = crisis_level_map.get(classification, "none")
    
    # Check if crisis score indicates actual crisis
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
    Retrieve relevant past conversations using RAG (Retrieval Augmented Generation).
    Use this to recall previous topics, patterns, or user history.
    
    Args:
        session_id: The session to retrieve from
        query: What to search for
        top_k: Number of results to return (default 3)
    
    Returns:
        List of relevant conversation snippets with metadata
    """
    try:
        # Extract user_id from session_id (format: user_xxx_session_yyy)
        user_id = session_id.split('_')[0] if '_' in session_id else session_id
        
        # Use VectorSessionManager's find_similar_conversations method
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
    Use this after generating a response to save the interaction.
    
    Args:
        session_id: Session ID
        user_message: What the user said
        agent_response: Your response
        metadata: Optional metadata (emotions, crisis flags, etc.)
    
    Returns:
        Success confirmation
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
    Use this when user needs help managing difficult emotions.
    
    Args:
        emotion: The emotion to address (e.g., "anxiety", "sadness", "anger")
    
    Returns:
        Coping strategy suggestion
    """
    strategies = {
        "anxiety": "Try the 5-4-3-2-1 grounding technique: Name 5 things you see, 4 you can touch, 3 you hear, 2 you smell, 1 you taste. This brings you to the present moment.",
        "sadness": "Practice self-compassion: Treat yourself as you would a close friend. Acknowledge your feelings are valid, and consider engaging in a small activity you usually enjoy.",
        "anger": "Use the STOP technique: Stop, Take a breath, Observe your feelings, Proceed mindfully. Physical exercise can also help release anger safely.",
        "fear": "Challenge catastrophic thinking: Ask yourself 'What evidence do I have?' and 'What's the most realistic outcome?' Controlled breathing can also reduce fear response.",
        "stress": "Break tasks into smaller steps, practice progressive muscle relaxation, and ensure you're taking breaks. Remember: you can only control what's in your control."
    }
    return strategies.get(emotion.lower(), "Focus on deep breathing and reaching out to supportive people in your life.")

@tool
def escalate_to_emergency(reason: str) -> dict:
    """
    Escalate to emergency services or crisis hotlines.
    Use ONLY when user expresses imminent self-harm or harm to others.
    
    Args:
        reason: Why escalation is needed
    
    Returns:
        Emergency resources and contact information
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
        "message": "I'm very concerned about your safety. Please contact emergency services immediately or call the crisis hotline at 988. You don't have to go through this alone."
    }

# Register all tools
tools = [
    analyze_emotion,
    analyze_sentiment,
    detect_crisis,
    retrieve_session_context,
    store_conversation,
    get_coping_strategy,
    escalate_to_emergency
]

# Tools are now invoked directly via @tool decorator (LangGraph 1.0+)

# ============================================================================
# LangGraph Nodes - Agent Logic
# ============================================================================

async def analyze_input_node(state: TherapyAgentState) -> TherapyAgentState:
    """
    Node 1: Analyze user input for emotion, sentiment, and crisis indicators
    """
    # Get the last user message
    user_message = state["messages"][-1].content
    
    # Run analysis tools (synchronous invocations)
    emotion_result = analyze_emotion.invoke({"text": user_message})
    sentiment_result = analyze_sentiment.invoke({"text": user_message})
    crisis_result = detect_crisis.invoke({"text": user_message})
    
    # Update state
    state["emotion_analysis"] = emotion_result
    state["sentiment_analysis"] = sentiment_result
    state["crisis_detected"] = crisis_result.get("crisis_detected", False)
    state["crisis_level"] = crisis_result.get("crisis_level", "none")  # Fixed: was "level"
    
    return state

async def check_crisis_node(state: TherapyAgentState) -> Literal["crisis_intervention", "normal_therapy"]:
    """
    Node 2: Router - Decide if crisis intervention is needed
    """
    if state["crisis_detected"] and state["crisis_level"] in ["high", "critical"]:
        return "crisis_intervention"
    return "normal_therapy"

async def crisis_intervention_node(state: TherapyAgentState) -> TherapyAgentState:
    """
    Node 3: Handle crisis situation with immediate support
    """
    # Get crisis level
    crisis_level = state["crisis_level"]
    
    # For critical situations, escalate immediately
    if crisis_level == "critical":
        escalation = escalate_to_emergency.invoke({"reason": f"Critical crisis detected: {crisis_level}"})
        
        response = AIMessage(content=f"""
I'm deeply concerned about what you've shared. Your safety is the most important thing right now.

🚨 **Please contact emergency services immediately:**
• Call 988 (Suicide & Crisis Lifeline)
• Text HOME to 741741 (Crisis Text Line)
• Call 911 if you're in immediate danger

You don't have to face this alone. These professionals are available 24/7 and want to help you through this crisis.

I'm here with you, but please reach out to these resources right now. Your life has value, and people care about your wellbeing.
""")
    else:
        # Medium/high crisis - provide support and coping
        emotion = state["emotion_analysis"].get("dominant_emotion", "distress")
        coping = get_coping_strategy.invoke({"emotion": emotion})
        
        response = AIMessage(content=f"""
I hear that you're going through a really difficult time right now. Thank you for sharing this with me - that takes courage.

{coping}

If you're having thoughts of self-harm, please reach out to:
• 988 - Suicide & Crisis Lifeline (24/7)
• Crisis Text Line: Text HOME to 741741

Would you like to talk more about what you're experiencing? I'm here to listen and support you.
""")
    
    state["messages"].append(response)
    return state

async def retrieve_context_node(state: TherapyAgentState) -> TherapyAgentState:
    """
    Node 4: Retrieve relevant past context using RAG
    """
    user_message = state["messages"][-1].content
    session_id = state["session_id"]
    
    # Retrieve relevant past conversations
    context_results = retrieve_session_context.invoke({
        "session_id": session_id,
        "query": user_message,
        "top_k": 3
    })
    
    state["retrieved_context"] = context_results if isinstance(context_results, list) else []
    return state

async def generate_response_node(state: TherapyAgentState) -> TherapyAgentState:
    """
    Node 5: Generate therapeutic response using LLM with full context
    """
    # Initialize Groq LLM with config
    llm = ChatGroq(
        model=GROQ_MODEL,
        temperature=0.7,
        max_tokens=1024,
        api_key=GROQ_API_KEY
    )
    
    # Build system prompt with analysis context
    emotion_context = state.get("emotion_analysis", {})
    sentiment_context = state.get("sentiment_analysis", {})
    retrieved_context = state.get("retrieved_context", [])
    
    # Format retrieved context safely (escape curly braces for LangChain)
    context_str = "No prior context"
    if retrieved_context:
        try:
            context_str = json.dumps(retrieved_context[:2], indent=2).replace("{", "{{").replace("}", "}}")
        except:
            context_str = "Prior context available"
    
    system_prompt = f"""You are an empathetic AI therapy assistant providing evidence-based mental health support.

**Current Session Context:**
- Detected Emotions: {emotion_context.get('dominant_emotion', 'neutral')}
- Sentiment: {sentiment_context.get('label', 'neutral')}
- Crisis Level: {state.get('crisis_level', 'none')}

**Relevant Past Context:**
{context_str}

**Your Role:**
- Provide empathetic, non-judgmental support
- Use evidence-based therapeutic techniques (CBT, mindfulness, validation)
- Ask open-ended questions to encourage reflection
- Validate feelings while promoting healthy coping
- Reference past conversations when relevant
- If crisis indicators, prioritize safety

**Guidelines:**
- Keep responses warm, conversational, and supportive (2-4 paragraphs)
- Never diagnose or replace professional therapy
- Encourage professional help when needed
- Use "I" statements and reflective listening
"""
    
    # Create prompt with full message history
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        MessagesPlaceholder(variable_name="messages")
    ])
    
    # Generate response
    chain = prompt | llm
    response = await chain.ainvoke({"messages": state["messages"]})
    
    # Add to conversation
    state["messages"].append(response)
    
    # Store this exchange in vector DB
    user_msg = [m for m in state["messages"] if isinstance(m, HumanMessage)][-1].content
    store_conversation.invoke({
        "session_id": state["session_id"],
        "user_message": user_msg,
        "agent_response": response.content,
        "metadata": {
            "emotion": emotion_context,
            "sentiment": sentiment_context,
            "crisis_level": state.get("crisis_level")
        }
    })
    
    return state

# ============================================================================
# Build the Agent Graph
# ============================================================================

def create_therapy_agent() -> StateGraph:
    """
    Create the LangGraph agent workflow
    """
    workflow = StateGraph(TherapyAgentState)
    
    # Add nodes
    workflow.add_node("analyze_input", analyze_input_node)
    workflow.add_node("crisis_intervention", crisis_intervention_node)
    workflow.add_node("retrieve_context", retrieve_context_node)
    workflow.add_node("generate_response", generate_response_node)
    
    # Set entry point
    workflow.set_entry_point("analyze_input")
    
    # Add conditional edge from analysis
    workflow.add_conditional_edges(
        "analyze_input",
        check_crisis_node,
        {
            "crisis_intervention": "crisis_intervention",
            "normal_therapy": "retrieve_context"
        }
    )
    
    # Crisis intervention ends
    workflow.add_edge("crisis_intervention", END)
    
    # Normal flow: retrieve context -> generate response -> end
    workflow.add_edge("retrieve_context", "generate_response")
    workflow.add_edge("generate_response", END)
    
    return workflow.compile()

# ============================================================================
# Agent Class
# ============================================================================

class TherapyAgent:
    """
    Main Therapy Agent with LangGraph orchestration
    """
    
    def __init__(self):
        self.graph = create_therapy_agent()
        print("[OK] LangGraph Therapy Agent initialized with ReAct loop!")
    
    async def chat(self, session_id: str, message: str, user_id: str = None) -> dict:
        """
        Process a user message through the agent graph
        
        Args:
            session_id: Session identifier
            message: User's message
            user_id: Optional user ID
        
        Returns:
            Dictionary with response and metadata
        """
        # Initialize state
        initial_state = TherapyAgentState(
            messages=[HumanMessage(content=message)],
            session_id=session_id,
            user_id=user_id,
            emotion_analysis=None,
            sentiment_analysis=None,
            crisis_detected=False,
            crisis_level="none",
            next_action=None,
            tool_calls=None,
            retrieved_context=None,
            iteration=0,
            max_iterations=5
        )
        
        # Run through the graph
        result = await self.graph.ainvoke(initial_state)
        
        # Extract the final AI message
        ai_messages = [m for m in result["messages"] if isinstance(m, AIMessage)]
        final_response = ai_messages[-1].content if ai_messages else "I'm here to support you."
        
        return {
            "response": final_response,
            "emotion_analysis": result.get("emotion_analysis"),
            "sentiment_analysis": result.get("sentiment_analysis"),
            "crisis_detected": result.get("crisis_detected"),
            "crisis_level": result.get("crisis_level"),
            "retrieved_context": result.get("retrieved_context")
        }
    
    async def stream_chat(self, session_id: str, message: str, user_id: str = None):
        """
        Stream the agent's response token by token (for real-time UX)
        
        Yields:
            Response chunks as they're generated
        """
        # Initialize state
        initial_state = TherapyAgentState(
            messages=[HumanMessage(content=message)],
            session_id=session_id,
            user_id=user_id,
            emotion_analysis=None,
            sentiment_analysis=None,
            crisis_detected=False,
            crisis_level="none",
            next_action=None,
            tool_calls=None,
            retrieved_context=None,
            iteration=0,
            max_iterations=5
        )
        
        # Stream through the graph
        async for output in self.graph.astream(initial_state):
            # Yield each node's output as it processes
            yield output

# ============================================================================
# Export
# ============================================================================

__all__ = ['TherapyAgent', 'TherapyAgentState', 'tools', 'create_therapy_agent']
