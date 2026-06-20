"""
TRUE ReAct Agent - LLM Autonomously Decides Which Tools to Call

This is the REAL agentic implementation where:
1. LLM receives the user message
2. LLM DECIDES which tool(s) to call (or none)
3. Tools execute and return results
4. LLM observes results and decides next action
5. Loop continues until LLM decides to respond

This is the ReAct (Reason + Act) pattern.
"""

import os
import json
import logging
from typing import Annotated, Sequence, TypedDict, Literal
from datetime import datetime
import operator

from langchain_groq import ChatGroq
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langgraph.graph.message import add_messages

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
# Initialize Shared Resources
# ============================================================================

# Using lazy-loaded singletons from core.shared

# ============================================================================
# State Definition
# ============================================================================

class AgentState(TypedDict):
    """State for the ReAct agent"""
    messages: Annotated[Sequence[BaseMessage], add_messages]
    session_id: str
    user_id: str | None


# ============================================================================
# LangChain Tools - LLM Will CHOOSE Which to Call
# ============================================================================

@tool
def analyze_emotion(text: str) -> dict:
    """
    Analyze the emotional content of text to understand user's emotional state.
    Use this when you want to understand what emotions the user is expressing.
    Returns dominant emotion and confidence scores.
    
    Args:
        text: The text to analyze for emotions
    """
    result = get_text_analyzer().analyze_text(text)
    return {
        "dominant_emotion": result.get("dominant_emotion", "neutral"),
        "emotion_confidence": result.get("emotion_confidence", 0.5),
        "emotion_scores": result.get("emotion_scores", {}),
        "analysis_note": f"User appears to be feeling {result.get('dominant_emotion', 'neutral')}"
    }


@tool
def analyze_sentiment(text: str) -> dict:
    """
    Analyze overall sentiment (positive/negative/neutral) of text.
    Use this to understand the general tone of what the user is saying.
    
    Args:
        text: The text to analyze for sentiment
    """
    result = get_text_analyzer().analyze_text(text)
    return {
        "sentiment": result.get("sentiment", "neutral"),
        "sentiment_score": result.get("sentiment_score", 0.0),
        "sentiment_confidence": result.get("sentiment_confidence", 0.5)
    }


@tool
def detect_crisis(text: str) -> dict:
    """
    IMPORTANT: Detect if text contains crisis indicators like self-harm or suicide ideation.
    Use this tool FIRST when you sense the user might be in distress or danger.
    
    Args:
        text: The message to check for crisis indicators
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
        "crisis_score": float(crisis_score),
        "crisis_indicators": result.get("crisis_indicators", []),
        "immediate_action_needed": classification in ["CRITICAL", "HIGH"],
        "recommendation": "Provide crisis resources immediately" if crisis_detected else "Continue supportive conversation"
    }


@tool
def get_coping_strategy(emotion: str) -> str:
    """
    Get evidence-based coping strategies for a specific emotion.
    Use this when the user needs help managing difficult feelings.
    
    Args:
        emotion: The emotion to address (anxiety, sadness, anger, fear, stress)
    """
    strategies = {
        "anxiety": """For anxiety, try the 5-4-3-2-1 grounding technique:
- Name 5 things you can SEE
- 4 things you can TOUCH
- 3 things you can HEAR  
- 2 things you can SMELL
- 1 thing you can TASTE
This brings you back to the present moment.""",
        
        "sadness": """For sadness, practice self-compassion:
- Treat yourself as you would a close friend
- Acknowledge your feelings are valid
- Consider a small activity you usually enjoy
- Remember: it's okay to feel this way""",
        
        "anger": """For anger, use the STOP technique:
- Stop what you're doing
- Take a deep breath
- Observe your feelings without judgment
- Proceed mindfully
Physical exercise can also help release anger safely.""",
        
        "fear": """For fear, challenge catastrophic thinking:
- Ask: 'What evidence do I have for this fear?'
- Consider: 'What's the most realistic outcome?'
- Practice controlled breathing (4-7-8 technique)
- Remember past times you overcame fear""",
        
        "stress": """For stress management:
- Break tasks into smaller, manageable steps
- Practice progressive muscle relaxation
- Take regular breaks
- Focus on what you CAN control
- Consider what's truly urgent vs. what feels urgent"""
    }
    
    strategy = strategies.get(emotion.lower(), 
        "Focus on deep breathing and reaching out to supportive people in your life. "
        "Remember that difficult emotions are temporary and you have overcome challenges before.")
    
    return strategy


@tool
def store_conversation(session_id: str, summary: str) -> dict:
    """
    Store important conversation insights for future reference.
    Use this to save key insights, breakthroughs, or important user information.
    
    Args:
        session_id: The session ID
        summary: A summary of what to remember (key insights, user preferences, etc.)
    """
    try:
        get_vector_manager().store_interaction(
            session_id=session_id,
            user_message=summary,
            agent_response="[Stored for future reference]",
            metadata={"type": "insight", "timestamp": datetime.now().isoformat()}
        )
        return {"status": "success", "message": "Insight stored for future sessions"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


@tool
def get_crisis_resources(location: str = "US") -> dict:
    """
    Get crisis hotlines and emergency resources.
    Use this when user shows signs of crisis or asks for help resources.
    
    Args:
        location: Country code for localized resources (default: US)
    """
    resources = {
        "US": {
            "suicide_hotline": "988 - Suicide & Crisis Lifeline (24/7)",
            "crisis_text": "Text HOME to 741741 (Crisis Text Line)",
            "emergency": "911",
            "samhsa": "1-800-662-4357 (SAMHSA National Helpline)",
            "message": "You don't have to face this alone. These professionals are available 24/7."
        },
        "UK": {
            "samaritans": "116 123 (Samaritans - 24/7)",
            "crisis_text": "Text SHOUT to 85258",
            "emergency": "999",
            "message": "Help is available. Please reach out."
        }
    }
    
    return resources.get(location.upper(), resources["US"])


@tool
def suggest_grounding_exercise() -> str:
    """
    Provide a grounding exercise for anxiety or overwhelming emotions.
    Use this when the user seems overwhelmed, anxious, or disconnected.
    """
    return """Let's do a quick grounding exercise together:

🌬️ **Breathing First:**
Take a slow, deep breath in for 4 counts... hold for 4... exhale for 6.

👀 **5-4-3-2-1 Grounding:**
- Tell me **5 things** you can see right now
- **4 things** you can physically touch or feel
- **3 things** you can hear
- **2 things** you can smell
- **1 thing** you can taste

Take your time. I'm here with you.

This technique helps bring you back to the present moment when emotions feel overwhelming."""


# ============================================================================
# All Available Tools
# ============================================================================

tools = [
    analyze_emotion,
    analyze_sentiment,
    detect_crisis,
    get_coping_strategy,
    store_conversation,
    get_crisis_resources,
    suggest_grounding_exercise
]


# ============================================================================
# Create the LLM with Tool Binding
# ============================================================================

def create_llm():
    """Create LLM with tools bound"""
    llm = ChatGroq(
        model=GROQ_MODEL,
        temperature=0.7,
        max_tokens=1024,
        api_key=GROQ_API_KEY
    )
    # Bind tools to LLM - THIS IS THE KEY FOR AUTONOMOUS TOOL CALLING
    return llm.bind_tools(tools)


# ============================================================================
# System Prompt - Instructs LLM How to Use Tools
# ============================================================================

SYSTEM_PROMPT = """You are an empathetic AI therapy assistant with access to specialized tools.

**YOUR TOOLS:**
You have tools to help you provide better support. USE THEM when appropriate:
- `detect_crisis`: ALWAYS use first if user seems distressed or mentions self-harm
- `analyze_emotion`: Use to understand what the user is feeling
- `get_coping_strategy`: Use when user needs help with specific emotions
- `get_crisis_resources`: Use when user needs professional help numbers
- `suggest_grounding_exercise`: Use when user is overwhelmed or anxious
- `store_conversation`: Use to save important insights

**HOW TO DECIDE:**
1. Read the user's message carefully
2. Decide if you need more information (use tools) OR can respond directly
3. If using tools, wait for results, then incorporate them into your response
4. You can use multiple tools if needed
5. Always be warm, empathetic, and supportive

**IMPORTANT:**
- For crisis indicators (self-harm, suicide), ALWAYS use detect_crisis first
- Don't over-analyze simple greetings - just respond warmly
- Use tools to enhance your understanding, not as a crutch
- Your final response should feel natural, not like a tool report

**THERAPEUTIC APPROACH:**
- Use active listening and validation
- Ask open-ended questions
- Provide evidence-based techniques when helpful
- Encourage professional help when appropriate
- Never diagnose or replace real therapy"""


# ============================================================================
# ReAct Agent Nodes
# ============================================================================

def agent_node(state: AgentState) -> AgentState:
    """
    The agent node - LLM decides what to do next.
    Either calls tools or generates final response.
    """
    llm = create_llm()
    
    # Get user's recent context dynamically
    context_str = ""
    user_id = state.get("user_id")
    messages = list(state["messages"])
    
    if user_id:
        # Find the last human message for query
        last_human = ""
        for m in reversed(messages):
            if isinstance(m, HumanMessage):
                last_human = m.content
                break
                
        try:
            context = get_vector_manager().get_conversation_context(user_id, last_human)
            if context and context.get("context_summary"):
                context_str = "\n\n**PAST CONTEXT (Information you already know about this user):**\n" + context["context_summary"]
        except Exception as e:
            logger.warning(f"Failed to get context: {e}")
            
    system_prompt_with_context = SYSTEM_PROMPT + context_str
    
    # Prepare messages with system prompt
    # If the first message is a SystemMessage, replace it
    if messages and isinstance(messages[0], SystemMessage):
        messages[0] = SystemMessage(content=system_prompt_with_context)
    else:
        messages = [SystemMessage(content=system_prompt_with_context)] + messages
    
    # LLM decides: call tools OR respond
    response = llm.invoke(messages)
    
    return {"messages": [response]}


def should_continue(state: AgentState) -> Literal["tools", "end"]:
    """
    Router: Check if LLM wants to call tools or is done.
    """
    messages = state["messages"]
    last_message = messages[-1]
    
    # If LLM made tool calls, go to tool node
    if hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"
    
    # Otherwise, we're done
    return "end"


# ============================================================================
# Build the ReAct Graph
# ============================================================================

def create_react_agent():
    """
    Create the TRUE ReAct agent graph.
    
    Flow:
    User Message → Agent (LLM decides) → [Tools if needed] → Agent → ... → Response
    """
    workflow = StateGraph(AgentState)
    
    # Add nodes
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", ToolNode(tools))
    
    # Set entry point
    workflow.set_entry_point("agent")
    
    # Add conditional edge - THIS IS THE REACT LOOP
    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",  # Go to tools if LLM called them
            "end": END         # End if LLM is done
        }
    )
    
    # After tools execute, go back to agent
    workflow.add_edge("tools", "agent")
    
    return workflow.compile()


# ============================================================================
# ReAct Therapy Agent Class
# ============================================================================

class ReActTherapyAgent:
    """
    TRUE ReAct Therapy Agent
    
    The LLM autonomously decides:
    - Which tools to call (if any)
    - When to call them
    - How to use the results
    - When to respond to the user
    """
    
    def __init__(self):
        self.graph = create_react_agent()
        self.tools = tools
        logger.info("[OK] TRUE ReAct Therapy Agent initialized!")
        print("🤖 TRUE ReAct Agent initialized - LLM autonomously chooses tools!")
        print(f"📦 Available tools: {[t.name for t in tools]}")
    
    async def chat(self, session_id: str, message: str, user_id: str = None) -> dict:
        """
        Process a user message through the ReAct agent.
        LLM will autonomously decide which tools to use.
        """
        initial_state = AgentState(
            messages=[HumanMessage(content=message)],
            session_id=session_id,
            user_id=user_id
        )
        
        # Run the agent
        result = await self.graph.ainvoke(initial_state)
        
        # Extract final response
        messages = result["messages"]
        
        # Find the final AI message (not a tool call)
        final_response = ""
        tools_used = []
        
        for msg in reversed(messages):
            if isinstance(msg, AIMessage):
                if hasattr(msg, "tool_calls") and msg.tool_calls:
                    tools_used.extend([tc["name"] for tc in msg.tool_calls])
                elif msg.content:
                    final_response = msg.content
                    break
        
        # Also collect tool results for analysis
        crisis_detected = False
        crisis_level = "none"
        emotion_analysis = None
        
        for msg in messages:
            if isinstance(msg, ToolMessage):
                try:
                    content = json.loads(msg.content) if isinstance(msg.content, str) else msg.content
                    if isinstance(content, dict):
                        if "crisis_detected" in content:
                            crisis_detected = content.get("crisis_detected", False)
                            crisis_level = content.get("crisis_level", "none")
                        if "dominant_emotion" in content:
                            emotion_analysis = content
                except:
                    pass
        
        return {
            "response": final_response,
            "tools_used": list(set(tools_used)),
            "crisis_detected": crisis_detected,
            "crisis_level": crisis_level,
            "emotion_analysis": emotion_analysis,
            "autonomous": True  # Flag that this is truly autonomous
        }
    
    def get_available_tools(self) -> list:
        """Get list of tools the agent can use"""
        return [{"name": t.name, "description": t.description} for t in self.tools]


# ============================================================================
# Export
# ============================================================================

__all__ = ['ReActTherapyAgent', 'tools', 'create_react_agent']
