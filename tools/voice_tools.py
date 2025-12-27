"""
LangChain Tools for Voice Processing
Converts voice agent capabilities into autonomous agent tools
"""

import logging
from typing import Dict, Any, Optional
from langchain_core.tools import tool

# Configure logging
logger = logging.getLogger(__name__)

# Lazy load the voice agent to avoid circular imports
_voice_agent = None

def get_voice_agent():
    """Lazy load voice agent"""
    global _voice_agent
    if _voice_agent is None:
        try:
            from agents.voice_agent import VoiceAgent
            _voice_agent = VoiceAgent()
            logger.info("Voice agent loaded for tools")
        except Exception as e:
            logger.error(f"Failed to load voice agent: {e}")
            _voice_agent = None
    return _voice_agent


@tool
def transcribe_speech(audio_base64: str) -> Dict[str, Any]:
    """
    Transcribe speech audio to text using speech recognition.
    Use this when you receive audio input from the user and need to understand what they said.
    
    Args:
        audio_base64: Base64 encoded audio data
    
    Returns:
        Dictionary with transcribed text and confidence
    """
    import base64
    
    try:
        voice_agent = get_voice_agent()
        if voice_agent is None:
            return {
                "success": False,
                "text": "",
                "error": "Voice agent not available"
            }
        
        # Decode base64 audio
        audio_bytes = base64.b64decode(audio_base64)
        
        # Use voice agent to transcribe
        result = voice_agent.recognize_speech_from_audio(audio_bytes)
        
        return {
            "success": result.get("success", False),
            "text": result.get("text", ""),
            "confidence": result.get("confidence", 0.0),
            "language": result.get("language", "en-US")
        }
    except Exception as e:
        logger.error(f"Speech transcription error: {e}")
        return {
            "success": False,
            "text": "",
            "error": str(e)
        }


@tool
def synthesize_speech(text: str, voice_gender: str = "female") -> Dict[str, Any]:
    """
    Convert text to speech audio for responding to the user verbally.
    Use this when you need to speak a response to the user.
    
    Args:
        text: The text to convert to speech
        voice_gender: Preferred voice gender ("male" or "female")
    
    Returns:
        Dictionary with synthesis status and audio info
    """
    try:
        voice_agent = get_voice_agent()
        if voice_agent is None:
            return {
                "success": False,
                "error": "Voice agent not available"
            }
        
        # Use voice agent to synthesize speech
        result = voice_agent.speak_text(text, async_mode=False)
        
        return {
            "success": result.get("success", True),
            "text_spoken": text,
            "duration_estimate": len(text) * 0.06,  # Rough estimate
            "voice_gender": voice_gender
        }
    except Exception as e:
        logger.error(f"Speech synthesis error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@tool
def get_voice_system_status() -> Dict[str, Any]:
    """
    Check the status of voice input/output systems.
    Use this to verify if voice capabilities are available before using them.
    
    Returns:
        Dictionary with voice system status information
    """
    try:
        voice_agent = get_voice_agent()
        if voice_agent is None:
            return {
                "available": False,
                "speech_recognition": False,
                "text_to_speech": False,
                "error": "Voice agent not initialized"
            }
        
        status = voice_agent.get_voice_status()
        
        return {
            "available": True,
            "speech_recognition": status.get("recognition_available", False),
            "text_to_speech": status.get("tts_available", False),
            "is_listening": status.get("is_listening", False),
            "is_speaking": status.get("is_speaking", False),
            "microphone_ready": status.get("microphone_ready", False)
        }
    except Exception as e:
        logger.error(f"Voice status check error: {e}")
        return {
            "available": False,
            "error": str(e)
        }


@tool
def start_voice_listening() -> Dict[str, Any]:
    """
    Start listening for voice input from the user's microphone.
    Use this to begin capturing audio for transcription.
    
    Returns:
        Dictionary with listening status
    """
    try:
        voice_agent = get_voice_agent()
        if voice_agent is None:
            return {
                "success": False,
                "error": "Voice agent not available"
            }
        
        result = voice_agent.start_listening()
        
        return {
            "success": result.get("success", False),
            "listening": True,
            "message": "Voice input capture started"
        }
    except Exception as e:
        logger.error(f"Start listening error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@tool
def stop_voice_listening() -> Dict[str, Any]:
    """
    Stop listening for voice input.
    Use this when done capturing audio.
    
    Returns:
        Dictionary with captured audio information
    """
    try:
        voice_agent = get_voice_agent()
        if voice_agent is None:
            return {
                "success": False,
                "error": "Voice agent not available"
            }
        
        result = voice_agent.stop_listening()
        
        return {
            "success": result.get("success", False),
            "listening": False,
            "message": "Voice input capture stopped"
        }
    except Exception as e:
        logger.error(f"Stop listening error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


# Export all voice tools
voice_tools = [
    transcribe_speech,
    synthesize_speech,
    get_voice_system_status,
    start_voice_listening,
    stop_voice_listening
]

__all__ = ['voice_tools', 'transcribe_speech', 'synthesize_speech', 
           'get_voice_system_status', 'start_voice_listening', 'stop_voice_listening']
