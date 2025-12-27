"""
Crisis Counseling API Router for FastAPI
Handles crisis detection, intervention, and emergency resources
"""

from typing import Optional, List, Dict, Any
from datetime import datetime

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel

from agents.crisis_counselor import CrisisCounsellingMode
from core.shared import get_text_analyzer

# Initialize router
router = APIRouter()

# Initialize components
crisis_counselor = CrisisCounsellingMode()

# ============================================================================
# Pydantic Models
# ============================================================================

class CrisisDetectionRequest(BaseModel):
    session_id: str
    message: str
    context: Optional[Dict[str, Any]] = None

class CrisisInterventionRequest(BaseModel):
    session_id: str
    crisis_level: str
    user_location: Optional[str] = None

class EmergencyContactRequest(BaseModel):
    session_id: str
    contact_type: str  # "hotline", "emergency", "therapist"
    location: Optional[str] = None

class CrisisEscalationRequest(BaseModel):
    session_id: str
    escalation_reason: str
    severity: str

class SafetyPlanRequest(BaseModel):
    session_id: str
    plan_type: str  # "create", "update", "retrieve"
    plan_data: Optional[Dict[str, Any]] = None

# ============================================================================
# Crisis Detection Routes
# ============================================================================

@router.post("/detect")
async def detect_crisis(detection_data: CrisisDetectionRequest):
    """
    Analyze message for crisis indicators
    Returns crisis level and recommended actions
    """
    try:
        # Analyze text for emotional distress
        text_analysis = get_text_analyzer().analyze_text(detection_data.message)
        
        # Check for crisis indicators
        crisis_result = await crisis_counselor.detect_crisis(
            session_id=detection_data.session_id,
            message=detection_data.message,
            text_analysis=text_analysis,
            context=detection_data.context
        )
        
        return {
            "status": "success",
            "crisis_detected": crisis_result.get("crisis_detected", False),
            "crisis_level": crisis_result.get("level", "none"),
            "indicators": crisis_result.get("indicators", []),
            "recommended_actions": crisis_result.get("actions", []),
            "analysis": text_analysis
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/assess")
async def assess_crisis_severity(detection_data: CrisisDetectionRequest):
    """
    Detailed crisis severity assessment
    Provides comprehensive risk evaluation
    """
    try:
        assessment = await crisis_counselor.assess_severity(
            session_id=detection_data.session_id,
            message=detection_data.message,
            context=detection_data.context
        )
        
        return {
            "status": "success",
            "assessment": assessment,
            "risk_level": assessment.get("risk_level"),
            "immediate_intervention_needed": assessment.get("immediate_intervention", False),
            "safety_concerns": assessment.get("safety_concerns", [])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Crisis Intervention Routes
# ============================================================================

@router.post("/intervene")
async def crisis_intervention(
    intervention_data: CrisisInterventionRequest,
    background_tasks: BackgroundTasks
):
    """
    Initiate crisis intervention protocol
    Provides immediate support and resources
    """
    try:
        # Execute intervention
        intervention_result = await crisis_counselor.intervene(
            session_id=intervention_data.session_id,
            crisis_level=intervention_data.crisis_level,
            user_location=intervention_data.user_location
        )
        
        # Log intervention asynchronously
        background_tasks.add_task(
            log_crisis_intervention,
            intervention_data.session_id,
            intervention_result
        )
        
        return {
            "status": "success",
            "intervention": intervention_result,
            "message": intervention_result.get("message"),
            "resources": intervention_result.get("resources", []),
            "follow_up_required": intervention_result.get("follow_up", False)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/de-escalate")
async def de_escalate_crisis(intervention_data: CrisisInterventionRequest):
    """
    Apply de-escalation techniques
    Uses therapeutic strategies to reduce crisis intensity
    """
    try:
        de_escalation = await crisis_counselor.de_escalate(
            session_id=intervention_data.session_id,
            crisis_level=intervention_data.crisis_level
        )
        
        return {
            "status": "success",
            "de_escalation": de_escalation,
            "techniques_applied": de_escalation.get("techniques", []),
            "effectiveness": de_escalation.get("effectiveness"),
            "next_steps": de_escalation.get("next_steps", [])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Emergency Resources Routes
# ============================================================================

@router.post("/resources/emergency")
async def get_emergency_resources(contact_req: EmergencyContactRequest):
    """
    Get emergency contacts and resources
    Location-aware crisis hotlines and services
    """
    try:
        resources = await crisis_counselor.get_emergency_resources(
            contact_type=contact_req.contact_type,
            location=contact_req.location
        )
        
        return {
            "status": "success",
            "resources": resources,
            "contact_type": contact_req.contact_type,
            "location": contact_req.location
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/resources/hotlines")
async def get_crisis_hotlines(location: Optional[str] = None):
    """
    Get crisis hotline numbers
    Filtered by location if provided
    """
    try:
        hotlines = crisis_counselor.get_crisis_hotlines(location=location)
        
        return {
            "status": "success",
            "hotlines": hotlines,
            "location": location or "global"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/resources/therapists")
async def find_therapists(
    location: Optional[str] = None,
    specialty: Optional[str] = None,
    insurance: Optional[str] = None
):
    """
    Find nearby therapists
    Filtered by location, specialty, and insurance
    """
    try:
        therapists = await crisis_counselor.find_therapists(
            location=location,
            specialty=specialty,
            insurance=insurance
        )
        
        return {
            "status": "success",
            "therapists": therapists,
            "filters": {
                "location": location,
                "specialty": specialty,
                "insurance": insurance
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/coping-strategies")
async def get_coping_strategies(crisis_type: Optional[str] = "general_distress"):
    """
    Get coping strategies for specific crisis types
    """
    strategies = {
        "general_distress": [
            {"name": "Deep Breathing", "description": "Take slow, deep breaths. Inhale for 4 seconds, hold for 4, exhale for 4.", "category": "grounding"},
            {"name": "5-4-3-2-1 Grounding", "description": "Name 5 things you see, 4 you hear, 3 you feel, 2 you smell, 1 you taste.", "category": "grounding"},
            {"name": "Progressive Muscle Relaxation", "description": "Tense and release each muscle group, starting from your toes.", "category": "relaxation"},
            {"name": "Safe Place Visualization", "description": "Close your eyes and imagine a place where you feel completely safe and calm.", "category": "visualization"},
            {"name": "Mindful Walking", "description": "Take a slow walk, focusing on each step and your surroundings.", "category": "movement"}
        ],
        "anxiety": [
            {"name": "Box Breathing", "description": "Breathe in 4 counts, hold 4, out 4, hold 4. Repeat.", "category": "breathing"},
            {"name": "Thought Challenging", "description": "Ask yourself: Is this thought based on facts? What evidence do I have?", "category": "cognitive"},
            {"name": "Cold Water Technique", "description": "Splash cold water on your face or hold ice cubes.", "category": "physical"}
        ],
        "depression": [
            {"name": "Behavioral Activation", "description": "Do one small activity, even if you don't feel like it.", "category": "behavioral"},
            {"name": "Gratitude Journaling", "description": "Write down 3 things you're grateful for, no matter how small.", "category": "cognitive"},
            {"name": "Reach Out", "description": "Contact a friend, family member, or support line.", "category": "social"}
        ]
    }
    
    return {
        "status": "success",
        "crisis_type": crisis_type,
        "strategies": strategies.get(crisis_type, strategies["general_distress"])
    }

# ============================================================================
# Safety Planning Routes
# ============================================================================

@router.post("/safety-plan")
async def safety_plan(plan_req: SafetyPlanRequest):
    """
    Manage safety plans for users in crisis
    Create, update, or retrieve personalized safety plans
    """
    try:
        if plan_req.plan_type == "create":
            result = await crisis_counselor.create_safety_plan(
                session_id=plan_req.session_id,
                plan_data=plan_req.plan_data
            )
        elif plan_req.plan_type == "update":
            result = await crisis_counselor.update_safety_plan(
                session_id=plan_req.session_id,
                plan_data=plan_req.plan_data
            )
        elif plan_req.plan_type == "retrieve":
            result = await crisis_counselor.get_safety_plan(
                session_id=plan_req.session_id
            )
        else:
            raise HTTPException(status_code=400, detail="Invalid plan_type")
        
        return {
            "status": "success",
            "plan_type": plan_req.plan_type,
            "result": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/safety-plan/{session_id}")
async def get_safety_plan(session_id: str):
    """Retrieve safety plan for session"""
    try:
        plan = await crisis_counselor.get_safety_plan(session_id)
        return {
            "status": "success",
            "session_id": session_id,
            "safety_plan": plan
        }
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

# ============================================================================
# Crisis Escalation Routes
# ============================================================================

@router.post("/escalate")
async def escalate_crisis(
    escalation_data: CrisisEscalationRequest,
    background_tasks: BackgroundTasks
):
    """
    Escalate crisis to higher level of care
    Triggers emergency protocols and notifications
    """
    try:
        escalation_result = await crisis_counselor.escalate_crisis(
            session_id=escalation_data.session_id,
            reason=escalation_data.escalation_reason,
            severity=escalation_data.severity
        )
        
        # Notify emergency contacts asynchronously
        background_tasks.add_task(
            notify_emergency_contacts,
            escalation_data.session_id,
            escalation_result
        )
        
        return {
            "status": "success",
            "escalation": escalation_result,
            "escalation_level": escalation_result.get("level"),
            "actions_taken": escalation_result.get("actions", []),
            "notifications_sent": True
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/escalation/history/{session_id}")
async def get_escalation_history(session_id: str):
    """Get crisis escalation history for session"""
    try:
        history = crisis_counselor.get_escalation_history(session_id)
        return {
            "status": "success",
            "session_id": session_id,
            "history": history
        }
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

# ============================================================================
# Crisis Monitoring Routes
# ============================================================================

@router.get("/monitor/{session_id}")
async def monitor_crisis_status(session_id: str):
    """
    Get current crisis monitoring status
    Returns ongoing crisis indicators and intervention status
    """
    try:
        status = await crisis_counselor.get_crisis_status(session_id)
        return {
            "status": "success",
            "session_id": session_id,
            "crisis_status": status,
            "active_interventions": status.get("interventions", []),
            "last_assessment": status.get("last_assessment")
        }
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.get("/alerts/{session_id}")
async def get_crisis_alerts(session_id: str):
    """Get all crisis alerts for session"""
    try:
        alerts = crisis_counselor.get_crisis_alerts(session_id)
        return {
            "status": "success",
            "session_id": session_id,
            "alerts": alerts,
            "alert_count": len(alerts)
        }
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))

# ============================================================================
# Helper Functions
# ============================================================================

async def log_crisis_intervention(session_id: str, intervention_result: Dict):
    """Background task to log crisis intervention"""
    try:
        await crisis_counselor.log_intervention(
            session_id=session_id,
            intervention=intervention_result,
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        print(f"Error logging intervention: {str(e)}")

async def notify_emergency_contacts(session_id: str, escalation_result: Dict):
    """Background task to notify emergency contacts"""
    try:
        await crisis_counselor.notify_contacts(
            session_id=session_id,
            escalation=escalation_result
        )
    except Exception as e:
        print(f"Error notifying contacts: {str(e)}")
