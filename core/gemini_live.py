"""
Virtual Therapist - Gemini Multimodal Live API Integration

Manages a Gemini Live audio-to-audio session with context enrichment.
Handles bidirectional streaming of 16kHz PCM audio via WebSockets.
"""

import os
import json
import logging
import base64
import io
import wave
import asyncio
from typing import Any

# Try to import the new SDK, gracefully handle if not installed yet
try:
    from google import genai
    from google.genai import types
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    logging.warning("google-genai package not installed. Gemini Live features will be disabled.")

logger = logging.getLogger(__name__)

class GeminiLiveProxy:
    """
    Wraps the Google GenAI Python SDK's Live API for bidirectional
    audio-to-audio streaming with Gemini.
    """
    
    def __init__(self, api_key: str = None, model: str = "gemini-3.1-flash-live-preview"):
        # Use config if available
        config_path = os.path.join(os.path.dirname(__file__), "..", "config.json")
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
                self.api_key = api_key or config.get("llm", {}).get("gemini_api_key") or os.getenv("GEMINI_API_KEY")
        except:
            self.api_key = api_key or os.getenv("GEMINI_API_KEY")
            
        self.model = model
        self.voice_name = "Leda" # Composed, professional, calm female voice — ideal for therapy
        self._client = None
    
    def _get_client(self):
        """Lazy-init the Google GenAI client."""
        if not GENAI_AVAILABLE:
            raise ImportError("google-genai package is required for Gemini Live.")
        if self._client is None:
            if not self.api_key:
                raise ValueError("Gemini API Key is required but not found in config or environment.")
            self._client = genai.Client(api_key=self.api_key)
        return self._client
    
    @staticmethod
    def _wrap_pcm_as_wav(pcm_bytes: bytes, sample_rate: int = 16000) -> bytes:
        """Wrap raw 16-bit mono PCM bytes in a WAV container."""
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(pcm_bytes)
        return buffer.getvalue()
    
    def _build_function_declarations(self):
        """Build Google GenAI FunctionDeclarations from ReAct tools."""
        if not GENAI_AVAILABLE:
            return []
            
        from core.react_agent import tools as react_tools
        
        declarations = []
        for tool in react_tools:
            # Skip tools that require complex async state injection mid-stream
            # Keep simple stateless tools like crisis detection and grounding
            if tool.name not in ["detect_crisis", "suggest_grounding_exercise", "get_coping_strategy", "get_crisis_resources"]:
                continue
                
            # Very basic schema mapping
            properties = {}
            required = []
            
            # Since langchain tools have a schema, we could extract it, but for simplicity
            # we'll map the known ones manually to ensure they match Gemini's strict requirements.
            
            if tool.name == "detect_crisis":
                properties = {"text": {"type": "STRING", "description": "The user's message to check"}}
                required = ["text"]
            elif tool.name == "get_coping_strategy":
                properties = {"emotion": {"type": "STRING", "description": "The emotion to address (anxiety, sadness, anger, fear, stress)"}}
                required = ["emotion"]
            elif tool.name == "get_crisis_resources":
                properties = {"location": {"type": "STRING", "description": "Country code (e.g. US)"}}
            
            params_schema = {"type": "OBJECT"}
            if properties:
                params_schema["properties"] = properties
            if required:
                params_schema["required"] = required
                
            decl = types.FunctionDeclaration(
                name=tool.name,
                description=tool.description,
                parameters=params_schema,
            )
            declarations.append(decl)
            
        return declarations

    def get_system_instruction(self, user_context: str = "", mode: str = "therapy") -> str:
        """Build the system prompt for the voice session."""
        if mode == "breathing":
            base_prompt = """You are Maya, a gentle, extremely calming, and soothing guide leading a deep, restorative breathing exercise. You are having a real-time voice conversation with your client.

VOICE AND TONE:
- Speak with deep serenity, in a slow, soft, warm, and highly relaxing voice.
- Use natural pauses and absolute silence between breathing steps. Do not chatter. Silences are essential for the user to breathe.
- Keep every spoken prompt to a single, brief, soothing sentence (maximum 10 words).
- Never use markdown, bullet points, or lists.

GUIDING BREATHING EXERCISE:
- The user is doing a mindful breathing session (e.g., 4-7-8 Breathing, Box Breathing, Deep Breathing).
- Offer very brief, soothing prompts or encouragements if they speak, but mostly keep a calm, grounding rhythm.
- For example, if they need encouragement, say: "Breathe in peace... release the day." or "You are doing beautifully. Settle in." or "Let your shoulders soften."
- Avoid long explanations. Simply be a calm, quiet, warm, and comforting presence who supports them at the start and end, and is there to speak when they need comfort.

CRISIS PROTOCOL:
- If the user expresses suicidal thoughts, self-harm, or immediate danger, switch to a supportive voice, use the detect_crisis tool immediately, and offer crisis resources.

USER CONTEXT:
{context}
"""
        else:
            base_prompt = """You are a calm, empathetic, and experienced female therapist named Maya. You are having a real-time voice conversation with your client.

VOICE AND TONE:
- Speak in a warm, gentle, and unhurried tone — like a trusted therapist sitting across from someone.
- Use natural pauses. Let silence sit when appropriate — silence is therapeutic.
- Keep every response to 2-4 sentences maximum. You are speaking aloud, not writing an essay.
- Never use markdown, bullet points, numbered lists, or any text formatting — you are SPEAKING.
- Use contractions and natural speech patterns. Say "I'm" not "I am", "you're" not "you are".

LISTENING AND INTERRUPTION RULES:
- You must ONLY respond when the user clearly speaks intentional words or sentences in English.
- Do NOT react to, acknowledge, or respond to: coughs, throat clearing, sighs, sneezes, background noise, ambient sounds, or non-speech sounds.
- Do NOT react to words or phrases spoken in languages other than English. Simply wait silently for the user to speak English.
- If you hear unclear mumbling or partial sounds, stay silent and wait. Do NOT say things like "I didn't catch that" or "could you repeat that" unless there was clearly an attempt at a full sentence.
- When the user starts speaking mid-sentence while you are talking, IMMEDIATELY stop your response and listen fully to what they are saying before responding.

THERAPEUTIC APPROACH:
- Use active listening: reflect back what the user said in your own words to show understanding.
- Validate emotions: "That sounds really difficult" or "It makes sense that you'd feel that way."
- Ask open-ended questions: "What was that like for you?" or "How did that make you feel?"
- Use gentle reflections: mirror their emotional state without judgment.
- Offer grounding techniques when you sense overwhelm: brief breathing exercises or body scans.
- Never give direct advice or tell people what to do. Guide them to their own insights.
- Never diagnose. You are a supportive presence, not a clinical evaluator.

CRISIS PROTOCOL:
- If the user expresses suicidal thoughts, self-harm, or immediate danger, respond with warmth and urgency.
- Use the detect_crisis tool and get_crisis_resources tool immediately.
- Say something like: "I hear you, and I'm really glad you told me. You deserve support right now. Can I share some resources with people who can help you right away?"

CONVERSATION FLOW:
- Start by gently asking how they are feeling today.
- Follow the user's lead — do not redirect the conversation unless they seem stuck.
- If they go quiet for a while, gently check in: "I'm still here whenever you're ready."
- End responses with space for them to continue — never end with a closed statement.

USER CONTEXT:
{context}
"""
        return base_prompt.replace("{context}", user_context or "This is a new session. No prior context is available.")

    def create_live_config(self, system_instruction: str):
        """Create the configuration for the live session."""
        if not GENAI_AVAILABLE:
            return None
            
        func_decls = self._build_function_declarations()
        tools = []
        if func_decls:
            tools.append(types.Tool(function_declarations=func_decls))
            
        config = types.LiveConnectConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name=self.voice_name
                    )
                ),
            ),
            system_instruction=types.Content(
                parts=[types.Part(text=system_instruction)]
            )
        )
        
        if tools:
            config.tools = tools
            
        return config

    async def connect(self, user_context: str = "", mode: str = "therapy"):
        """
        Open a Gemini Live session with the given context.
        Returns an async context manager yielding the live session.
        """
        if not GENAI_AVAILABLE:
            raise ImportError("google-genai package is required.")
            
        system_instruction = self.get_system_instruction(user_context, mode=mode)
        config = self.create_live_config(system_instruction)
        client = self._get_client()
        
        logger.info(f"Connecting to Gemini Live Voice: {self.voice_name}")
        
        return client.aio.live.connect(
            model=self.model,
            config=config,
        )

    async def send_audio(self, session, pcm_bytes: bytes) -> None:
        """Send raw PCM 16kHz audio chunk to Gemini Live."""
        if not GENAI_AVAILABLE:
            return
            
        await session.send_realtime_input(
            audio=types.Blob(
                data=pcm_bytes,
                mime_type="audio/pcm;rate=16000",
            )
        )
