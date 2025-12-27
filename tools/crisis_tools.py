"""
LangChain Tools for Crisis Assessment and Intervention
Converts crisis counselor capabilities into autonomous agent tools
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
from langchain_core.tools import tool

# Configure logging
logger = logging.getLogger(__name__)

# Lazy load crisis counselor
_crisis_counselor = None

def get_crisis_counselor():
    """Lazy load crisis counselor"""
    global _crisis_counselor
    if _crisis_counselor is None:
        try:
            from agents.crisis_counselor import CrisisCounselor
            _crisis_counselor = CrisisCounselor()
            logger.info("Crisis counselor loaded for tools")
        except Exception as e:
            logger.error(f"Failed to load crisis counselor: {e}")
            _crisis_counselor = None
    return _crisis_counselor


# Crisis levels and corresponding actions
CRISIS_LEVELS = {
    "none": {
        "level": 0,
        "description": "No crisis indicators detected",
        "action": "Continue normal supportive conversation"
    },
    "low": {
        "level": 1, 
        "description": "Mild distress signals present",
        "action": "Provide emotional validation and coping strategies"
    },
    "moderate": {
        "level": 2,
        "description": "Moderate crisis indicators detected",
        "action": "Engage crisis de-escalation protocols and monitor closely"
    },
    "high": {
        "level": 3,
        "description": "Significant crisis indicators present",
        "action": "Implement immediate crisis intervention and suggest professional help"
    },
    "critical": {
        "level": 4,
        "description": "Immediate danger indicators detected (self-harm/suicide risk)",
        "action": "EMERGENCY: Provide crisis hotline and safety resources immediately"
    }
}


@tool
def assess_crisis_level(user_message: str, emotional_context: str = "") -> Dict[str, Any]:
    """
    Assess the crisis level from a user's message and emotional context.
    Use this to determine if the user needs crisis intervention.
    
    Args:
        user_message: The user's text message to analyze
        emotional_context: Optional additional context about the user's emotional state (e.g., "user has been sad for 30 minutes")
    
    Returns:
        Dictionary with crisis level assessment and recommended actions
    """
    try:
        counselor = get_crisis_counselor()
        
        if counselor:
            # Use the counselor's assessment
            result = counselor.assess_crisis_level(user_message)
            crisis_level = result.get("level", "none")
        else:
            # Fallback keyword-based detection
            crisis_level = _detect_crisis_keywords(user_message)
        
        level_info = CRISIS_LEVELS.get(crisis_level, CRISIS_LEVELS["none"])
        
        # Enhance assessment with emotional context
        if emotional_context and "distress" in emotional_context.lower():
            if level_info["level"] < 2:
                crisis_level = "moderate"
                level_info = CRISIS_LEVELS["moderate"]
        
        return {
            "success": True,
            "crisis_level": crisis_level,
            "severity": level_info["level"],
            "description": level_info["description"],
            "recommended_action": level_info["action"],
            "requires_intervention": level_info["level"] >= 2,
            "requires_emergency": level_info["level"] >= 4,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Crisis assessment error: {e}")
        return {
            "success": False,
            "error": str(e),
            "fallback_level": "moderate",
            "fallback_action": "Treat with care and monitor closely"
        }


def _detect_crisis_keywords(text: str) -> str:
    """Fallback keyword-based crisis detection"""
    text_lower = text.lower()
    
    critical_keywords = [
        "suicide", "kill myself", "end my life", "want to die", 
        "don't want to live", "planning to hurt myself", "no reason to live"
    ]
    high_keywords = [
        "self-harm", "hurt myself", "cutting", "overdose",
        "can't go on", "hopeless", "nobody cares"
    ]
    moderate_keywords = [
        "depressed", "anxious", "panic attack", "can't cope",
        "overwhelmed", "crisis", "breaking down"
    ]
    low_keywords = [
        "stressed", "worried", "upset", "sad", "lonely"
    ]
    
    for keyword in critical_keywords:
        if keyword in text_lower:
            return "critical"
    for keyword in high_keywords:
        if keyword in text_lower:
            return "high"
    for keyword in moderate_keywords:
        if keyword in text_lower:
            return "moderate"
    for keyword in low_keywords:
        if keyword in text_lower:
            return "low"
    
    return "none"


@tool
def get_crisis_resources(crisis_type: str = "general", location: str = "US") -> Dict[str, Any]:
    """
    Get crisis resources and hotlines based on the type of crisis and location.
    Use this to provide the user with professional help resources.
    
    Args:
        crisis_type: Type of crisis - "suicide", "self-harm", "abuse", "general", "anxiety"
        location: Country or region code (default: "US")
    
    Returns:
        Dictionary with crisis resources, hotlines, and websites
    """
    try:
        counselor = get_crisis_counselor()
        
        if counselor and hasattr(counselor, 'get_resources'):
            resources = counselor.get_resources(crisis_type)
        else:
            # Fallback resources
            resources = _get_default_resources(crisis_type, location)
        
        return {
            "success": True,
            "crisis_type": crisis_type,
            "location": location,
            "resources": resources,
            "urgent_message": "If you are in immediate danger, please call emergency services (911 in US)",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Get resources error: {e}")
        return {
            "success": False,
            "error": str(e),
            "fallback_hotline": "988 Suicide and Crisis Lifeline (US)"
        }


def _get_default_resources(crisis_type: str, location: str) -> Dict[str, Any]:
    """Get default crisis resources"""
    resources = {
        "hotlines": [],
        "websites": [],
        "text_lines": []
    }
    
    if location.upper() == "US":
        resources["hotlines"] = [
            {"name": "988 Suicide and Crisis Lifeline", "number": "988", "hours": "24/7"},
            {"name": "Crisis Text Line", "number": "Text HOME to 741741", "hours": "24/7"},
            {"name": "SAMHSA National Helpline", "number": "1-800-662-4357", "hours": "24/7"}
        ]
        resources["websites"] = [
            "https://988lifeline.org/",
            "https://www.crisistextline.org/",
            "https://www.samhsa.gov/"
        ]
        
        if crisis_type == "suicide":
            resources["hotlines"].insert(0, 
                {"name": "988 Suicide Prevention", "number": "988", "hours": "24/7", "priority": True}
            )
        elif crisis_type == "abuse":
            resources["hotlines"].append(
                {"name": "National Domestic Violence Hotline", "number": "1-800-799-7233", "hours": "24/7"}
            )
    
    return resources


@tool
def generate_crisis_response(crisis_level: str, context: str = "") -> Dict[str, Any]:
    """
    Generate an appropriate therapeutic response for a crisis situation.
    Use this to get the right words to say to someone in crisis.
    
    Args:
        crisis_level: The assessed crisis level ("low", "moderate", "high", "critical")
        context: Additional context about the situation
    
    Returns:
        Dictionary with response text and conversation guidelines
    """
    try:
        counselor = get_crisis_counselor()
        
        if counselor:
            response = counselor.generate_response(crisis_level, context)
            response_text = response.get("response", "")
        else:
            response_text = _get_default_response(crisis_level)
        
        return {
            "success": True,
            "response": response_text,
            "crisis_level": crisis_level,
            "guidelines": _get_response_guidelines(crisis_level),
            "do_not_say": _get_things_to_avoid(),
            "follow_up_questions": _get_follow_up_questions(crisis_level)
        }
    except Exception as e:
        logger.error(f"Generate response error: {e}")
        return {
            "success": False,
            "error": str(e),
            "fallback_response": "I hear you, and I'm here to listen. Your feelings matter."
        }


def _get_default_response(crisis_level: str) -> str:
    """Get default response based on crisis level"""
    responses = {
        "low": "I hear that you're going through a difficult time. Your feelings are valid, and it's okay to feel this way. Would you like to talk about what's been on your mind?",
        "moderate": "I can sense you're really struggling right now. I want you to know that you're not alone in this. What you're feeling is real and important. Can you tell me more about what's happening?",
        "high": "I'm deeply concerned about what you're sharing with me. Your safety matters. I want to help you through this moment. Are you safe right now? Is there someone you can reach out to?",
        "critical": "I hear you, and I'm very worried about your safety. You matter, and I want to make sure you're safe. Please consider reaching out to a crisis line right now - you can call or text 988. Are you able to do that?"
    }
    return responses.get(crisis_level, responses["moderate"])


def _get_response_guidelines(crisis_level: str) -> List[str]:
    """Get guidelines for responding at each crisis level"""
    guidelines = {
        "low": [
            "Validate feelings",
            "Listen actively",
            "Offer coping strategies",
            "Express empathy"
        ],
        "moderate": [
            "Maintain calm presence",
            "Ask open-ended questions",
            "Validate emotions strongly",
            "Gently explore situation"
        ],
        "high": [
            "Express genuine concern",
            "Assess immediate safety",
            "Offer concrete support",
            "Suggest professional help"
        ],
        "critical": [
            "Stay calm and present",
            "Prioritize safety",
            "Provide crisis resources immediately",
            "Keep them talking",
            "Never promise confidentiality about safety"
        ]
    }
    return guidelines.get(crisis_level, guidelines["moderate"])


def _get_things_to_avoid() -> List[str]:
    """Get list of things to avoid saying in crisis situations"""
    return [
        "Don't say 'I know how you feel'",
        "Avoid minimizing: 'It's not that bad'",
        "Don't give ultimatums",
        "Avoid judgment or criticism",
        "Don't promise to keep secrets about safety",
        "Avoid empty platitudes"
    ]


def _get_follow_up_questions(crisis_level: str) -> List[str]:
    """Get appropriate follow-up questions"""
    questions = {
        "low": [
            "What would help you feel better right now?",
            "Would you like to explore some coping strategies together?"
        ],
        "moderate": [
            "Can you tell me more about what you're experiencing?",
            "Have you been able to talk to anyone about this?"
        ],
        "high": [
            "Are you safe right now?",
            "Is there someone you trust who can be with you?",
            "Would you be willing to speak with a professional?"
        ],
        "critical": [
            "Can you tell me where you are right now?",
            "Are you able to call 988 together with me?",
            "Is there anything in your environment that could hurt you?"
        ]
    }
    return questions.get(crisis_level, questions["moderate"])


@tool
def apply_deescalation_technique(technique_type: str = "grounding") -> Dict[str, Any]:
    """
    Apply a crisis de-escalation technique to help calm the user.
    Use this to guide the user through a calming exercise.
    
    Args:
        technique_type: Type of technique - "grounding", "breathing", "mindfulness", "distraction"
    
    Returns:
        Dictionary with step-by-step instructions for the technique
    """
    try:
        techniques = {
            "grounding": {
                "name": "5-4-3-2-1 Grounding Technique",
                "description": "This technique helps bring you back to the present moment",
                "steps": [
                    "Take a deep breath. Let's ground ourselves together.",
                    "Name 5 things you can SEE around you right now.",
                    "Name 4 things you can TOUCH or feel.",
                    "Name 3 things you can HEAR.",
                    "Name 2 things you can SMELL.",
                    "Name 1 thing you can TASTE.",
                    "Take another deep breath. How do you feel now?"
                ]
            },
            "breathing": {
                "name": "4-7-8 Breathing Exercise",
                "description": "This breathing pattern helps activate your relaxation response",
                "steps": [
                    "Let's do a calming breathing exercise together.",
                    "Breathe in quietly through your nose for 4 seconds.",
                    "Hold your breath for 7 seconds.",
                    "Exhale completely through your mouth for 8 seconds.",
                    "This is one breath cycle. Let's do this 3 more times.",
                    "Notice how your body feels more relaxed."
                ]
            },
            "mindfulness": {
                "name": "Body Scan Mindfulness",
                "description": "This helps you connect with your body and release tension",
                "steps": [
                    "Close your eyes if that feels comfortable.",
                    "Notice your feet. How do they feel?",
                    "Move your attention up to your legs, then your stomach.",
                    "Notice your chest. Take a slow breath.",
                    "Relax your shoulders. Let them drop.",
                    "Soften your face. Unclench your jaw.",
                    "You are safe in this moment."
                ]
            },
            "distraction": {
                "name": "Positive Distraction Technique",
                "description": "Sometimes redirecting attention can help in acute moments",
                "steps": [
                    "Let's take a small mental break together.",
                    "Think of a place where you feel safe and happy.",
                    "What does it look like? Describe it to me.",
                    "What sounds would you hear there?",
                    "Imagine yourself in that place right now.",
                    "Take a moment to just be there."
                ]
            }
        }
        
        technique = techniques.get(technique_type, techniques["grounding"])
        
        return {
            "success": True,
            "technique_type": technique_type,
            "name": technique["name"],
            "description": technique["description"],
            "steps": technique["steps"],
            "estimated_time": "3-5 minutes",
            "guidance": "Guide the user through each step slowly, waiting for their responses"
        }
    except Exception as e:
        logger.error(f"De-escalation technique error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@tool
def create_safety_plan(concerns: str = "") -> Dict[str, Any]:
    """
    Create a personalized safety plan for crisis situations.
    Use this to help the user prepare for future difficult moments.
    
    Args:
        concerns: Description of the user's specific concerns or triggers
    
    Returns:
        Dictionary with safety plan template and prompts
    """
    try:
        return {
            "success": True,
            "title": "Personal Safety Plan",
            "sections": [
                {
                    "section": "Warning Signs",
                    "prompt": "What thoughts, feelings, or situations tell you a crisis might be developing?",
                    "examples": ["Racing thoughts", "Withdrawing from others", "Not sleeping"]
                },
                {
                    "section": "Internal Coping Strategies",
                    "prompt": "What can you do by yourself to feel better?",
                    "examples": ["Taking a walk", "Listening to music", "Deep breathing"]
                },
                {
                    "section": "People Who Can Distract Me",
                    "prompt": "Who are people you can contact for distraction (not to discuss crisis)?",
                    "examples": ["Friend's name", "Family member", "Coworker"]
                },
                {
                    "section": "People I Can Ask for Help",
                    "prompt": "Who can you talk to when you're struggling?",
                    "examples": ["Therapist", "Trusted friend", "Family member"]
                },
                {
                    "section": "Professional Resources",
                    "prompt": "What professional resources can you contact?",
                    "examples": ["988 Suicide Lifeline", "Local crisis center", "Therapist's emergency line"]
                },
                {
                    "section": "Making Environment Safe",
                    "prompt": "How can you make your environment safer during a crisis?",
                    "examples": ["Remove harmful items", "Go to a safe place", "Have someone stay with you"]
                },
                {
                    "section": "Reasons for Living",
                    "prompt": "What are your reasons for living?",
                    "examples": ["Family", "Pets", "Future goals", "Things to experience"]
                }
            ],
            "concerns_noted": concerns if concerns else "None specified",
            "reminder": "This safety plan is yours. Review it regularly and share it with someone you trust."
        }
    except Exception as e:
        logger.error(f"Safety plan error: {e}")
        return {
            "success": False,
            "error": str(e)
        }


# Export all crisis tools
crisis_tools = [
    assess_crisis_level,
    get_crisis_resources,
    generate_crisis_response,
    apply_deescalation_technique,
    create_safety_plan
]

__all__ = ['crisis_tools', 'assess_crisis_level', 'get_crisis_resources',
           'generate_crisis_response', 'apply_deescalation_technique', 'create_safety_plan']
