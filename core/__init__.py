"""
Core Agentic System - LangGraph Agent Orchestration

This module provides:
- TherapyAgent: DAG workflow agent (fixed tool order)
- MultiModalTherapyAgent: Extended agent with voice/video/crisis tools
- ReActTherapyAgent: TRUE ReAct agent (LLM autonomously chooses tools)
- AgenticTherapySystem: Legacy system wrapper
"""

from .agent import TherapyAgent, TherapyAgentState, create_therapy_agent, tools
from .multimodal_agent import (
    MultiModalTherapyAgent, 
    MultiModalAgentState,
    create_multimodal_agent,
    all_tools,
    core_tools
)
from .react_agent import ReActTherapyAgent, create_react_agent
from .legacy_system import AgenticTherapySystem

__all__ = [
    # Primary agents
    'TherapyAgent',
    'MultiModalTherapyAgent',
    'ReActTherapyAgent',  # TRUE ReAct agent!
    
    # State types
    'TherapyAgentState',
    'MultiModalAgentState',
    
    # Factory functions
    'create_therapy_agent',
    'create_multimodal_agent',
    'create_react_agent',  # TRUE ReAct factory
    
    # Tools
    'tools',
    'all_tools',
    'core_tools',
    
    # Legacy
    'AgenticTherapySystem'
]
