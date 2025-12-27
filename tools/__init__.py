"""
LangChain Tools for Therapy Agent

This module exports all LangChain tools for the multi-agent therapy system:
- text_analyzer: Core text analysis tools (emotion, sentiment, crisis detection)
- voice_tools: Voice input/output processing tools
- video_tools: Facial emotion recognition and video analysis tools  
- crisis_tools: Crisis assessment and intervention tools
"""

# Import text analyzer
from tools.text_analyzer import TextAnalyzer

# Import voice tools
from tools.voice_tools import (
    voice_tools,
    transcribe_speech,
    synthesize_speech,
    get_voice_system_status,
    start_voice_listening,
    stop_voice_listening
)

# Import video tools
from tools.video_tools import (
    video_tools,
    analyze_facial_emotion,
    get_emotion_trends,
    detect_concerning_emotional_pattern,
    start_video_monitoring,
    stop_video_monitoring,
    get_current_facial_emotion,
    get_video_system_status
)

# Import crisis tools
from tools.crisis_tools import (
    crisis_tools,
    assess_crisis_level,
    get_crisis_resources,
    generate_crisis_response,
    apply_deescalation_technique,
    create_safety_plan
)

# Combined list of all multimodal tools for the agent
all_multimodal_tools = voice_tools + video_tools + crisis_tools

__all__ = [
    # Text analyzer class
    'TextAnalyzer',
    
    # Voice tools
    'voice_tools',
    'transcribe_speech',
    'synthesize_speech', 
    'get_voice_system_status',
    'start_voice_listening',
    'stop_voice_listening',
    
    # Video tools
    'video_tools',
    'analyze_facial_emotion',
    'get_emotion_trends',
    'detect_concerning_emotional_pattern',
    'start_video_monitoring',
    'stop_video_monitoring',
    'get_current_facial_emotion',
    'get_video_system_status',
    
    # Crisis tools
    'crisis_tools',
    'assess_crisis_level',
    'get_crisis_resources',
    'generate_crisis_response',
    'apply_deescalation_technique',
    'create_safety_plan',
    
    # Combined tools
    'all_multimodal_tools'
]
