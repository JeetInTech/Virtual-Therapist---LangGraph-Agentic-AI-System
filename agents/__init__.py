"""
Specialized Sub-Agents for Multi-Modal Processing

These are utility classes that wrap around various I/O capabilities:
- TherapyAgent: Legacy LLM wrapper for therapeutic responses
- VoiceAgent: Speech recognition and synthesis
- RealtimeVoiceAgent: Streaming voice processing
- VideoAgent: Facial emotion detection via OpenCV/FER
- CrisisCounselor: Crisis assessment and intervention

Note: These are NOT LangChain agents - they are utility classes.
For true LangChain tools, see tools/voice_tools.py, tools/video_tools.py, tools/crisis_tools.py
"""

from agents.therapy_agent import TherapyAgent as LegacyTherapyAgent
from agents.voice_agent import VoiceAgent
from agents.realtime_voice_agent import RealtimeVoiceAgent
from agents.video_agent import VideoAgent
from agents.crisis_counselor import CrisisCounsellingMode

__all__ = [
    'LegacyTherapyAgent',
    'VoiceAgent',
    'RealtimeVoiceAgent', 
    'VideoAgent',
    'CrisisCounsellingMode'
]
