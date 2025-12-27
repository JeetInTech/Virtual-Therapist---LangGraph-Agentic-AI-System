"""
LangChain Tools for Video/Facial Emotion Analysis
Converts video agent capabilities into autonomous agent tools
"""

import logging
import base64
from typing import Dict, Any, List, Optional
from datetime import datetime
from langchain_core.tools import tool

# Configure logging
logger = logging.getLogger(__name__)

# Lazy load the video agent to avoid circular imports
_video_agent = None

def get_video_agent():
    """Lazy load video agent"""
    global _video_agent
    if _video_agent is None:
        try:
            from agents.video_agent import VideoAgent
            _video_agent = VideoAgent()
            logger.info("Video agent loaded for tools")
        except Exception as e:
            logger.error(f"Failed to load video agent: {e}")
            _video_agent = None
    return _video_agent


@tool
def analyze_facial_emotion(image_base64: str) -> Dict[str, Any]:
    """
    Analyze facial expressions in an image to detect emotional state.
    Use this when you have a photo/frame of the user and want to understand their emotional state.
    
    Args:
        image_base64: Base64 encoded image data (JPEG/PNG)
    
    Returns:
        Dictionary with detected emotions, confidence scores, and therapeutic suggestions
    """
    import numpy as np
    import cv2
    
    try:
        video_agent = get_video_agent()
        if video_agent is None:
            return {
                "success": False,
                "error": "Video agent not available"
            }
        
        # Decode base64 image
        image_bytes = base64.b64decode(image_base64)
        nparr = np.frombuffer(image_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if frame is None:
            return {
                "success": False,
                "error": "Failed to decode image"
            }
        
        # Use FER if available, otherwise basic detection
        if hasattr(video_agent, 'analyze_emotion_fer'):
            result = video_agent.analyze_emotion_fer(frame)
        else:
            result = video_agent.analyze_emotion_basic(frame)
        
        return {
            "success": result.get("success", True),
            "faces_detected": result.get("faces_detected", 0),
            "dominant_emotion": result.get("dominant_emotion", "neutral"),
            "confidence": result.get("confidence", 0.0),
            "emotion_scores": result.get("emotion_scores", {}),
            "therapeutic_suggestion": result.get("therapeutic_suggestion", ""),
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Facial emotion analysis error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@tool
def get_emotion_trends(duration_minutes: int = 5) -> Dict[str, Any]:
    """
    Get emotional trends over a time period from continuous monitoring.
    Use this to understand the user's emotional patterns over time.
    
    Args:
        duration_minutes: How many minutes of history to analyze (default: 5)
    
    Returns:
        Dictionary with emotion trend data and recommendations
    """
    try:
        video_agent = get_video_agent()
        if video_agent is None:
            return {
                "success": False,
                "error": "Video agent not available"
            }
        
        # Get emotion trends from video agent
        if hasattr(video_agent, 'get_emotion_trends'):
            trends = video_agent.get_emotion_trends(duration_minutes)
        else:
            trends = {
                "success": True,
                "emotion_percentages": {},
                "dominant_pattern": "unknown",
                "recommendations": []
            }
        
        return {
            "success": True,
            "duration_minutes": duration_minutes,
            "emotion_percentages": trends.get("emotion_percentages", {}),
            "dominant_pattern": trends.get("dominant_emotion", "neutral"),
            "trend_direction": trends.get("trend_direction", "stable"),
            "recommendations": trends.get("recommendations", []),
            "concern_level": _assess_concern_level(trends.get("emotion_percentages", {}))
        }
    except Exception as e:
        logger.error(f"Emotion trends error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


def _assess_concern_level(emotion_percentages: Dict[str, float]) -> str:
    """Assess the concern level based on emotion patterns"""
    negative_emotions = ['sad', 'angry', 'fear', 'disgust']
    negative_total = sum(emotion_percentages.get(e, 0) for e in negative_emotions)
    
    if negative_total > 70:
        return "high"
    elif negative_total > 40:
        return "moderate"
    else:
        return "low"


@tool
def detect_concerning_emotional_pattern(emotion_history: str) -> Dict[str, Any]:
    """
    Analyze if the user has shown persistent concerning emotional patterns.
    Use this to detect if the user needs additional support or intervention.
    
    Args:
        emotion_history: JSON string of recent emotions [{"emotion": "sad", "timestamp": "...", "duration": 60}]
    
    Returns:
        Dictionary with pattern analysis and recommended actions
    """
    import json
    
    try:
        history = json.loads(emotion_history) if isinstance(emotion_history, str) else emotion_history
        
        # Analyze patterns
        concerning_emotions = ['sad', 'angry', 'fear']
        concerning_duration = 0
        total_duration = 0
        
        for entry in history:
            duration = entry.get("duration", 0)
            total_duration += duration
            if entry.get("emotion") in concerning_emotions:
                concerning_duration += duration
        
        concerning_percentage = (concerning_duration / total_duration * 100) if total_duration > 0 else 0
        
        # Determine intervention level
        if concerning_percentage > 80:
            intervention = "immediate"
            action = "Consider escalating to crisis support. User has shown persistent distress."
        elif concerning_percentage > 60:
            intervention = "high"
            action = "Provide active emotional support and coping strategies."
        elif concerning_percentage > 40:
            intervention = "moderate"
            action = "Check in with the user about their emotional state."
        else:
            intervention = "low"
            action = "Continue normal supportive conversation."
        
        return {
            "success": True,
            "concerning_percentage": concerning_percentage,
            "intervention_level": intervention,
            "recommended_action": action,
            "pattern_detected": concerning_percentage > 40,
            "emotions_analyzed": len(history)
        }
    except Exception as e:
        logger.error(f"Pattern detection error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@tool
def start_video_monitoring() -> Dict[str, Any]:
    """
    Start continuous video monitoring for emotional analysis.
    Use this to begin tracking the user's facial expressions over time.
    
    Returns:
        Dictionary with monitoring status
    """
    try:
        video_agent = get_video_agent()
        if video_agent is None:
            return {
                "success": False,
                "error": "Video agent not available"
            }
        
        # Start camera and monitoring
        result = video_agent.start_camera(auto_start_monitoring=True)
        
        return {
            "success": result.get("success", False),
            "monitoring": True,
            "message": "Video monitoring started",
            "capabilities": {
                "emotion_detection": True,
                "face_tracking": True,
                "autonomous_alerts": True
            }
        }
    except Exception as e:
        logger.error(f"Start monitoring error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@tool
def stop_video_monitoring() -> Dict[str, Any]:
    """
    Stop continuous video monitoring.
    Use this when ending a session or when video analysis is no longer needed.
    
    Returns:
        Dictionary with final summary
    """
    try:
        video_agent = get_video_agent()
        if video_agent is None:
            return {
                "success": False,
                "error": "Video agent not available"
            }
        
        # Stop camera
        result = video_agent.stop_camera()
        
        return {
            "success": result.get("success", False),
            "monitoring": False,
            "message": "Video monitoring stopped",
            "session_summary": result.get("summary", {})
        }
    except Exception as e:
        logger.error(f"Stop monitoring error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@tool
def get_current_facial_emotion() -> Dict[str, Any]:
    """
    Get the current/latest facial emotion analysis without providing an image.
    Use this when video monitoring is active to get real-time emotional state.
    
    Returns:
        Dictionary with current emotional state
    """
    try:
        video_agent = get_video_agent()
        if video_agent is None:
            return {
                "success": False,
                "error": "Video agent not available"
            }
        
        # Get latest analysis
        result = video_agent.get_latest_analysis()
        
        if result and result.get("success"):
            return {
                "success": True,
                "dominant_emotion": result.get("dominant_emotion", "neutral"),
                "confidence": result.get("confidence", 0.0),
                "faces_detected": result.get("faces_detected", 0),
                "therapeutic_suggestion": result.get("therapeutic_suggestion", ""),
                "timestamp": result.get("timestamp", datetime.now().isoformat())
            }
        else:
            return {
                "success": False,
                "message": "No recent analysis available. Start video monitoring first.",
                "monitoring_active": False
            }
    except Exception as e:
        logger.error(f"Get current emotion error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@tool
def get_video_system_status() -> Dict[str, Any]:
    """
    Check the status of the video analysis system.
    Use this to verify if video capabilities are available.
    
    Returns:
        Dictionary with video system status
    """
    try:
        video_agent = get_video_agent()
        if video_agent is None:
            return {
                "available": False,
                "error": "Video agent not initialized"
            }
        
        status = video_agent.get_video_status()
        
        return {
            "available": True,
            "camera_active": status.get("camera_active", False),
            "monitoring_active": status.get("is_analyzing", False),
            "fer_available": status.get("fer_available", False),
            "face_detection_ready": status.get("face_detection_ready", True),
            "autonomous_mode": status.get("autonomous_enabled", True)
        }
    except Exception as e:
        logger.error(f"Video status check error: {e}")
        return {
            "available": False,
            "error": str(e)
        }


# Export all video tools
video_tools = [
    analyze_facial_emotion,
    get_emotion_trends,
    detect_concerning_emotional_pattern,
    start_video_monitoring,
    stop_video_monitoring,
    get_current_facial_emotion,
    get_video_system_status
]

__all__ = ['video_tools', 'analyze_facial_emotion', 'get_emotion_trends',
           'detect_concerning_emotional_pattern', 'start_video_monitoring',
           'stop_video_monitoring', 'get_current_facial_emotion', 'get_video_system_status']
