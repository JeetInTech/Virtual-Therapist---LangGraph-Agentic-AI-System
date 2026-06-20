import { useState, useEffect, useRef } from 'react';
import { 
  Wind, Play, Pause, Square, Mic, MicOff,
  CheckCircle2, ChevronRight, Volume2, VolumeX, ArrowLeft, Settings, Sparkles
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAppContext } from '../context/AppContext';
import './Breathing.css';

type SessionState = 'welcome' | 'active' | 'complete';
type BreathPhase = 'inhale' | 'hold' | 'exhale' | 'hold_out';
type LivePhase = 'idle' | 'connecting' | 'listening' | 'speaking';

interface BreathingTechnique {
  id: string;
  name: string;
  description: string;
  duration: string;
  inhale: number;
  hold1: number;
  exhale: number;
  hold2: number;
  benefits: string[];
}

const TECHNIQUES: BreathingTechnique[] = [
  {
    id: '4-7-8',
    name: '4-7-8 Breathing',
    description: 'Breathe in peace, breathe out anxiety.',
    duration: '4 min',
    inhale: 4,
    hold1: 7,
    exhale: 8,
    hold2: 0,
    benefits: ['Reduces stress', 'Improves sleep', 'Calms nervous system']
  },
  {
    id: 'box',
    name: 'Box Breathing',
    description: 'Restore perfect focus and mental clarity.',
    duration: '4 min',
    inhale: 4,
    hold1: 4,
    exhale: 4,
    hold2: 4,
    benefits: ['Enhances focus', 'Balances energy', 'Relieves tension']
  },
  {
    id: 'deep',
    name: 'Deep Breathing',
    description: 'Slow down and reconnect with the present.',
    duration: '3 min',
    inhale: 5,
    hold1: 0,
    exhale: 5,
    hold2: 0,
    benefits: ['Slows heart rate', 'Lowers blood pressure', 'Deep relaxation']
  },
  {
    id: 'belly',
    name: 'Belly Breathing',
    description: 'Root your breathing deep within for maximum comfort.',
    duration: '5 min',
    inhale: 4,
    hold1: 2,
    exhale: 4,
    hold2: 0,
    benefits: ['Releases diaphragm', 'Relieves core tension', 'Promotes digestive flow']
  }
];

const INPUT_SAMPLE_RATE = 16000;
const OUTPUT_SAMPLE_RATE = 24000;

const resampleToTargetRate = (input: Float32Array, sourceRate: number, targetRate: number) => {
  if (sourceRate === targetRate) {
    return input;
  }

  const ratio = sourceRate / targetRate;
  const newLength = Math.max(1, Math.round(input.length / ratio));
  const output = new Float32Array(newLength);

  for (let index = 0; index < newLength; index += 1) {
    const position = index * ratio;
    const leftIndex = Math.floor(position);
    const rightIndex = Math.min(leftIndex + 1, input.length - 1);
    const weight = position - leftIndex;
    const leftSample = input[leftIndex] ?? 0;
    const rightSample = input[rightIndex] ?? 0;
    output[index] = leftSample + (rightSample - leftSample) * weight;
  }

  return output;
};

const float32ToInt16PCM = (input: Float32Array) => {
  const output = new Int16Array(input.length);
  for (let index = 0; index < input.length; index += 1) {
    const sample = Math.max(-1, Math.min(1, input[index] ?? 0));
    output[index] = sample < 0 ? sample * 0x8000 : sample * 0x7fff;
  }
  return output;
};

const Breathing = () => {
  const navigate = useNavigate();
  const { currentSessionId, startNewSession } = useAppContext();
  const [state, setState] = useState<SessionState>('welcome');
  const [selectedTechnique, setSelectedTechnique] = useState<BreathingTechnique>(TECHNIQUES[0]);
  const [useMic, setUseMic] = useState<boolean>(true); // Mode 2 by default
  const [soundEnabled, setSoundEnabled] = useState<boolean>(false);
  
  // Active breathing state
  const [isActive, setIsActive] = useState<boolean>(false);
  const [phase, setPhase] = useState<BreathPhase>('inhale');
  const [secondsRemaining, setSecondsRemaining] = useState<number>(selectedTechnique.inhale);
  const [completedCycles, setCompletedCycles] = useState<number>(0);
  const [totalTime, setTotalTime] = useState<number>(0);

  // Gemini Live Live States
  const [livePhase, setLivePhase] = useState<LivePhase>('idle');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Audio Context & Websocket References
  const streamRef = useRef<MediaStream | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const processorRef = useRef<ScriptProcessorNode | null>(null);
  const sourceRef = useRef<MediaStreamAudioSourceNode | null>(null);
  const gainRef = useRef<GainNode | null>(null);
  const liveSocketRef = useRef<WebSocket | null>(null);
  const playbackContextRef = useRef<AudioContext | null>(null);
  const playbackTimeRef = useRef(0);
  const playbackResetTimerRef = useRef<number | null>(null);

  // Ambient sound synthesizer references
  const audioCtxRef = useRef<AudioContext | null>(null);
  const synthNodesRef = useRef<any[]>([]);
  const lfoRef = useRef<any>(null);

  // Persistent Interval Timer Ref
  const timerRef = useRef<number | null>(null);

  // Clean up on unmount
  useEffect(() => {
    return () => {
      stopAmbientSynth();
      void stopLiveSession();
      if (timerRef.current) {
        window.clearInterval(timerRef.current);
      }
    };
  }, []);

  // Ensure sound state is synchronized
  useEffect(() => {
    if (state === 'active' && isActive) {
      if (soundEnabled) {
        startAmbientSynth();
      } else {
        stopAmbientSynth();
      }
    } else {
      stopAmbientSynth();
    }
  }, [soundEnabled, isActive, state]);

  // Ambient sound synthesizer
  const startAmbientSynth = () => {
    if (!soundEnabled) return;
    try {
      if (!audioCtxRef.current) {
        audioCtxRef.current = new (window.AudioContext || (window as any).webkitAudioContext)();
      }
      const ctx = audioCtxRef.current;
      if (ctx.state === 'suspended') {
        ctx.resume();
      }

      // Create rich deep relaxing soundscape (synth drone)
      const osc1 = ctx.createOscillator();
      const osc2 = ctx.createOscillator();
      const oscLow = ctx.createOscillator();
      
      const filter = ctx.createBiquadFilter();
      const gainNode = ctx.createGain();

      osc1.frequency.setValueAtTime(110, ctx.currentTime); // A2
      osc1.type = 'sine';
      
      osc2.frequency.setValueAtTime(165, ctx.currentTime); // E3 (fifth harmony)
      osc2.type = 'sine';
      
      oscLow.frequency.setValueAtTime(55, ctx.currentTime); // A1 bass rumble
      oscLow.type = 'sine';

      filter.type = 'lowpass';
      filter.Q.setValueAtTime(2.0, ctx.currentTime);
      filter.frequency.setValueAtTime(220, ctx.currentTime);

      gainNode.gain.setValueAtTime(0.03, ctx.currentTime); // Soft volume

      osc1.connect(filter);
      osc2.connect(filter);
      oscLow.connect(filter);
      filter.connect(gainNode);
      gainNode.connect(ctx.destination);

      osc1.start();
      osc2.start();
      oscLow.start();

      // Apply slow wave LFO to filter frequency for breathing rhythm
      const lfo = ctx.createOscillator();
      const lfoGain = ctx.createGain();
      
      lfo.frequency.setValueAtTime(0.08, ctx.currentTime); // Gentle sweeping cycles
      lfoGain.gain.setValueAtTime(100, ctx.currentTime);

      lfo.connect(lfoGain);
      lfoGain.connect(filter.frequency);
      lfo.start();

      synthNodesRef.current = [osc1, osc2, oscLow, filter, gainNode, lfoGain];
      lfoRef.current = lfo;
    } catch (e) {
      console.warn('Web Audio synthesis failed:', e);
    }
  };

  const stopAmbientSynth = () => {
    synthNodesRef.current.forEach(node => {
      try {
        node.disconnect();
        if (typeof node.stop === 'function') node.stop();
      } catch {}
    });
    synthNodesRef.current = [];
    if (lfoRef.current) {
      try { lfoRef.current.stop(); } catch {}
      lfoRef.current = null;
    }
  };

  // Local Voice Fallback (SpeechSynthesis)
  const speakTextFallback = (text: string) => {
    if (!soundEnabled || useMic) return; // Don't speak fallback if Gemini Live is active
    try {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 0.75; // Slow, soothing pace
      utterance.pitch = 0.95;
      
      const voices = window.speechSynthesis.getVoices();
      const calmVoice = voices.find(v => 
        v.name.includes('Google') && v.lang.startsWith('en') || 
        v.name.includes('Zira') || 
        v.name.includes('Natural')
      );
      if (calmVoice) {
        utterance.voice = calmVoice;
      }
      window.speechSynthesis.speak(utterance);
    } catch (e) {
      console.warn('Speech synthesis fallback skipped:', e);
    }
  };

  // Gemini Live websocket handlers and connection logic
  const stopPlayback = () => {
    if (playbackResetTimerRef.current) {
      window.clearTimeout(playbackResetTimerRef.current);
      playbackResetTimerRef.current = null;
    }

    if (playbackContextRef.current) {
      void playbackContextRef.current.close().catch(() => undefined);
      playbackContextRef.current = null;
    }

    playbackTimeRef.current = 0;
  };

  const stopLiveSession = async () => {
    processorRef.current?.disconnect();
    sourceRef.current?.disconnect();
    gainRef.current?.disconnect();

    if (audioContextRef.current) {
      await audioContextRef.current.close().catch(() => undefined);
    }

    streamRef.current?.getTracks().forEach((track) => track.stop());

    processorRef.current = null;
    sourceRef.current = null;
    gainRef.current = null;
    audioContextRef.current = null;
    streamRef.current = null;

    if (liveSocketRef.current) {
      liveSocketRef.current.close();
      liveSocketRef.current = null;
    }

    stopPlayback();
    setLivePhase('idle');
  };

  const ensureSessionId = async () => {
    if (currentSessionId) {
      return currentSessionId;
    }

    const sessionResult = await startNewSession();
    if (!sessionResult.session_id) {
      throw new Error('Could not start a session.');
    }

    return sessionResult.session_id;
  };

  const schedulePlayback = (pcmBuffer: ArrayBuffer) => {
    if (!playbackContextRef.current) {
      playbackContextRef.current = new AudioContext({ sampleRate: OUTPUT_SAMPLE_RATE });
      playbackTimeRef.current = playbackContextRef.current.currentTime;
    }

    const context = playbackContextRef.current;
    const pcmData = new Int16Array(pcmBuffer);
    const floatData = new Float32Array(pcmData.length);
    for (let index = 0; index < pcmData.length; index += 1) {
      floatData[index] = pcmData[index] / 0x8000;
    }

    const audioBuffer = context.createBuffer(1, floatData.length, OUTPUT_SAMPLE_RATE);
    audioBuffer.copyToChannel(floatData, 0, 0);
    const source = context.createBufferSource();
    source.buffer = audioBuffer;
    source.connect(context.destination);

    const startTime = Math.max(context.currentTime, playbackTimeRef.current);
    source.start(startTime);
    playbackTimeRef.current = startTime + audioBuffer.duration;

    if (playbackResetTimerRef.current) {
      window.clearTimeout(playbackResetTimerRef.current);
    }
    playbackResetTimerRef.current = window.setTimeout(() => {
      setLivePhase('listening');
    }, 500);
  };

  const attachLiveSocketHandlers = (socket: WebSocket) => {
    socket.binaryType = 'arraybuffer';

    socket.onopen = () => {
      setLivePhase('listening');
      setErrorMessage(null);
    };

    socket.onmessage = (event) => {
      if (event.data instanceof ArrayBuffer) {
        setLivePhase('speaking');
        schedulePlayback(event.data);
      }
    };

    socket.onerror = () => {
      setErrorMessage('Voice companion connection failed. Proceeding visually.');
      setLivePhase('idle');
    };

    socket.onclose = () => {
      stopPlayback();
      setLivePhase('idle');
    };
  };

  const startLiveSession = async () => {
    setErrorMessage(null);
    setLivePhase('connecting');

    try {
      const sessionId = await ensureSessionId();
      // Establish WebSocket url using the word 'breathing' to trigger the specific calming therapist prompt
      const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
      const breathingSessionId = `breathing_session_${sessionId}_${Date.now()}`;
      const socketUrl = `${protocol}://${window.location.host}/ws/live/${breathingSessionId}`;
      const socket = new WebSocket(socketUrl);
      liveSocketRef.current = socket;
      attachLiveSocketHandlers(socket);

      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });
      const audioContext = new AudioContext();
      const source = audioContext.createMediaStreamSource(stream);
      const processor = audioContext.createScriptProcessor(4096, 1, 1);
      const gain = audioContext.createGain();
      gain.gain.setValueAtTime(0, audioContext.currentTime);

      processor.onaudioprocess = (event) => {
        if (!liveSocketRef.current || liveSocketRef.current.readyState !== WebSocket.OPEN) {
          return;
        }

        const channelData = event.inputBuffer.getChannelData(0);
        const resampled = resampleToTargetRate(channelData, audioContext.sampleRate, INPUT_SAMPLE_RATE);
        const pcm16 = float32ToInt16PCM(resampled);
        liveSocketRef.current.send(pcm16.buffer);
      };

      source.connect(processor);
      processor.connect(gain);
      // gain.connect(audioContext.destination); // Commented out to completely eliminate hardware feedback loops / background mic leakage

      streamRef.current = stream;
      audioContextRef.current = audioContext;
      sourceRef.current = source;
      processorRef.current = processor;
      gainRef.current = gain;
    } catch (error) {
      await stopLiveSession();
      setErrorMessage(error instanceof Error ? error.message : 'Could not start voice session.');
    }
  };

  // State Transition to Active Breathing
  const handleBegin = async () => {
    setState('active');
    setIsActive(true);
    setCompletedCycles(0);
    setTotalTime(0);
    setPhase('inhale');
    setSecondsRemaining(selectedTechnique.inhale);

    speakTextFallback(`Now, let us begin the ${selectedTechnique.name}. Breathe in slowly.`);

    if (useMic) {
      await startLiveSession();
    }
    if (soundEnabled) {
      startAmbientSynth();
    }
  };

  // Reset / Stop active session
  const handleStop = () => {
    setIsActive(false);
    stopAmbientSynth();
    void stopLiveSession();
    window.speechSynthesis.cancel();
    setState('welcome');
  };

  // Complete session successfully
  const handleComplete = () => {
    setIsActive(false);
    stopAmbientSynth();
    void stopLiveSession();
    window.speechSynthesis.cancel();
    setState('complete');

    // Speak comforting final words
    speakTextFallback("Well done. You did something truly wonderful for your well-being today.");

    // Update local storage so that Insights matches!
    try {
      const storedKey = 'vt_sessions';
      const stored = localStorage.getItem(storedKey);
      const parsed = stored ? JSON.parse(stored) : {};
      
      const sessId = currentSessionId || 'general_session';
      if (parsed[sessId]) {
        parsed[sessId].messages.push({
          id: `breath_${Date.now()}`,
          role: 'ai',
          text: `Completed a beautiful, deeply soothing ${selectedTechnique.name} session of ${Math.round(totalTime / 60) || 1} minutes.`,
          timestamp: new Date().toISOString(),
          analysis: {
            emotion: { dominant_emotion: 'calm' },
            sentiment: { score: 1.0 },
            crisis_detected: false
          }
        });
        localStorage.setItem(storedKey, JSON.stringify(parsed));
      }
    } catch (e) {
      console.warn('Failed to append progress message to Insights store:', e);
    }
  };

  // Robust Glitch-Free Timer Loop
  useEffect(() => {
    if (state !== 'active' || !isActive) {
      if (timerRef.current) {
        window.clearInterval(timerRef.current);
        timerRef.current = null;
      }
      return;
    }

    let currentSecs = selectedTechnique.inhale;
    let currentPhase: BreathPhase = 'inhale';

    setPhase(currentPhase);
    setSecondsRemaining(currentSecs);

    timerRef.current = window.setInterval(() => {
      setTotalTime(t => t + 1);
      
      currentSecs -= 1;
      
      if (currentSecs <= 0) {
        // Transition to the next phase smoothly
        if (currentPhase === 'inhale') {
          if (selectedTechnique.hold1 > 0) {
            currentPhase = 'hold';
            currentSecs = selectedTechnique.hold1;
            speakTextFallback("Now... hold your breath softly.");
          } else {
            currentPhase = 'exhale';
            currentSecs = selectedTechnique.exhale;
            speakTextFallback("Gently breathe out... releasing all stress.");
          }
        } else if (currentPhase === 'hold') {
          currentPhase = 'exhale';
          currentSecs = selectedTechnique.exhale;
          speakTextFallback("Gently breathe out... releasing all stress.");
        } else if (currentPhase === 'exhale') {
          if (selectedTechnique.hold2 > 0) {
            currentPhase = 'hold_out';
            currentSecs = selectedTechnique.hold2;
            speakTextFallback("Wait before breathing in.");
          } else {
            currentPhase = 'inhale';
            currentSecs = selectedTechnique.inhale;
            speakTextFallback("Breathe in slowly... drawing in calmness.");
            setCompletedCycles(c => c + 1);
          }
        } else if (currentPhase === 'hold_out') {
          currentPhase = 'inhale';
          currentSecs = selectedTechnique.inhale;
          speakTextFallback("Breathe in slowly... drawing in calmness.");
          setCompletedCycles(c => c + 1);
        }
        
        setPhase(currentPhase);
      }
      
      setSecondsRemaining(currentSecs);
    }, 1000);

    return () => {
      if (timerRef.current) {
        window.clearInterval(timerRef.current);
        timerRef.current = null;
      }
    };
  }, [state, isActive, selectedTechnique]);

  // Session limits (Auto-complete box breathing after 4 minutes)
  useEffect(() => {
    if (state === 'active' && totalTime >= 240) {
      handleComplete();
    }
  }, [totalTime, state]);

  // Dynamic Orb Label / Custom Encouragements
  const getPhaseInstruction = () => {
    switch (phase) {
      case 'inhale': return 'Inhale slowly...';
      case 'hold': return 'Hold softly...';
      case 'exhale': return 'Exhale gently...';
      case 'hold_out': return 'Pause & reflect...';
    }
  };

  const getEncouragementText = () => {
    if (phase === 'inhale') return 'Draw in pure peace 🌿';
    if (phase === 'hold') return 'Let the calm settle inside ✨';
    if (phase === 'exhale') return 'Release all anxiety and weight 💜';
    return 'Take things one breath at a time';
  };

  const handleTechniqueChange = (tech: BreathingTechnique) => {
    setSelectedTechnique(tech);
    setSecondsRemaining(tech.inhale);
    setPhase('inhale');
  };

  return (
    <div className={`breathing-space-container ${state}`}>
      {/* BACKGROUND ATMOSPHERIC GLOW */}
      <div className="breath-fog-bg"></div>

      {/* 1. WELCOMING PRE-SCREEN — Clean, centered, one-viewport layout */}
      {state === 'welcome' && (
        <div className="welcome-pane fade-in">
          {/* Back button — top-left, unobtrusive */}
          <button className="welcome-back-btn" onClick={() => navigate(-1)} title="Go Back">
            <ArrowLeft size={18} />
          </button>

          {/* Centered content — no scrolling needed */}
          <div className="welcome-centered">
            {/* Glowing orb preview — visual anchor */}
            <div className="welcome-orb-area" onClick={() => void handleBegin()} title="Click to begin">
              <div className="welcome-orb">
                <div className="welcome-orb-glow"></div>
                <Wind size={32} />
              </div>
            </div>

            <h1 className="welcome-title">Mindful Breathing</h1>
            <p className="welcome-subtitle">Close your eyes. Drop your shoulders. Let go.</p>

            {/* Technique pills — compact horizontal row */}
            <div className="technique-pills">
              {TECHNIQUES.map((tech) => (
                <button
                  key={tech.id}
                  className={`technique-pill ${selectedTechnique.id === tech.id ? 'active' : ''}`}
                  onClick={() => handleTechniqueChange(tech)}
                >
                  <span className="pill-name">{tech.name}</span>
                  <span className="pill-duration">{tech.duration}</span>
                </button>
              ))}
            </div>

            {/* Selected technique description — minimal */}
            <p className="technique-detail">{selectedTechnique.description}</p>

            {/* Compact toggle row */}
            <div className="toggle-row">
              <label className="toggle-item" title="Let Maya guide you with her voice">
                <span className="toggle-label">
                  {useMic ? <Mic size={16} className="mic-active" /> : <MicOff size={16} />}
                  Voice Guide
                </span>
                <span className="toggle-switch-mini">
                  <input type="checkbox" checked={useMic} onChange={(e) => setUseMic(e.target.checked)} />
                  <span className="slider-mini"></span>
                </span>
              </label>
              <label className="toggle-item" title="Play calming ambient synth">
                <span className="toggle-label">
                  {soundEnabled ? <Volume2 size={16} /> : <VolumeX size={16} />}
                  Ambient Sound
                </span>
                <span className="toggle-switch-mini">
                  <input type="checkbox" checked={soundEnabled} onChange={(e) => setSoundEnabled(e.target.checked)} />
                  <span className="slider-mini"></span>
                </span>
              </label>
            </div>

            {/* CTA */}
            <button className="btn-begin" onClick={() => void handleBegin()}>
              Begin Session <ChevronRight size={18} />
            </button>

            {/* Minimal footer quote */}
            <p className="welcome-quote">"Conscious breathing is my anchor." — Thich Nhat Hanh</p>
          </div>
        </div>
      )}

      {/* 2. ACTIVE BREATHING RUNTIME (Gorgeous split layout based on media__1779212848464.png) */}
      {state === 'active' && (
        <div className="active-breathing-workspace fade-in">
          
          <button className="btn-stop-icon" onClick={handleStop} title="Exit session">
            <ArrowLeft size={20} /> Exit Session
          </button>

          <div className="active-split-layout">
            
            {/* Left Column: Starry Night Lake visualizer card */}
            <div className="visualizer-card glassmorphic-panel">
              <div className="starry-backdrop">
                <div className="night-stars"></div>
                <div className="silhouette-mountains"></div>
                <div className="lake-reflection"></div>
              </div>

              {/* Soothing voice status overlay / error overlay */}
              {errorMessage ? (
                <div className="live-status-pill voice-error-pill" style={{ borderColor: 'rgba(239, 68, 68, 0.2)', color: '#ef4444' }}>
                  <span>{errorMessage}</span>
                </div>
              ) : useMic ? (
                <div className="live-status-pill">
                  <Sparkles size={14} className="sparkle-icon" />
                  <span>
                    {livePhase === 'idle' && 'Voice companion offline'}
                    {livePhase === 'connecting' && 'Connecting to Maya...'}
                    {livePhase === 'listening' && 'Maya is listening...'}
                    {livePhase === 'speaking' && 'Maya is speaking...'}
                  </span>
                </div>
              ) : (
                <div className="live-status-pill">
                  <span>Visual Guide Mode</span>
                </div>
              )}

              {/* Cycles completed indicator pill */}
              <div className="cycles-completed-badge" style={{
                position: 'absolute',
                top: '1.5rem',
                right: '1.5rem',
                background: 'rgba(255, 255, 255, 0.07)',
                backdropFilter: 'blur(12px)',
                border: '1px solid rgba(255, 255, 255, 0.1)',
                padding: '0.5rem 1rem',
                borderRadius: '30px',
                color: 'white',
                fontSize: '0.85rem',
                fontWeight: 500,
                zIndex: 10
              }}>
                <span>Cycles: <strong style={{ color: 'var(--primary)' }}>{completedCycles}</strong></span>
              </div>

              {/* Exact Orb UI from VoiceSession.tsx but integrated with breathing values */}
              <div className="visualizer-orb-container">
                <div 
                  className={`orb-wrapper ${livePhase} ${phase}`} 
                  style={{
                    transform: phase === 'inhale' ? 'scale(1.15)' : phase === 'exhale' ? 'scale(0.95)' : 'scale(1.08)',
                    transition: `transform ${phase === 'inhale' ? selectedTechnique.inhale : selectedTechnique.exhale}s cubic-bezier(0.3, 0.8, 0.4, 1)`
                  }}
                >
                  <div className="orb-glow"></div>
                  <div className="orb-ring ring-1"></div>
                  <div className="orb-ring ring-2"></div>
                  <div className="orb-ring ring-3"></div>
                  
                  {/* Central Breathing Count & Label */}
                  <div className="orb-core" onClick={() => setIsActive(!isActive)} title={isActive ? "Click to Pause" : "Click to Resume"}>
                    <div className="orb-inner-content">
                      <span className="seconds-count">{secondsRemaining}</span>
                      <span className="phase-label">{phase.toUpperCase().replace('_', ' ')}</span>
                    </div>

                    {/* Speech / Audio rippling overlay */}
                    {livePhase === 'listening' && (
                      <div className="orb-waves-overlay listening-waves">
                        <div className="wave-bar"></div>
                        <div className="wave-bar"></div>
                        <div className="wave-bar"></div>
                        <div className="wave-bar"></div>
                        <div className="wave-bar"></div>
                      </div>
                    )}
                    {livePhase === 'speaking' && (
                      <div className="orb-waves-overlay speaking-pulse">
                        <div className="pulse-ring"></div>
                        <div className="pulse-ring"></div>
                      </div>
                    )}
                  </div>
                </div>
              </div>

              {/* Dynamic soothing breathing directions */}
              <div className="instruction-box">
                <h2>{getPhaseInstruction()}</h2>
                <p>{getEncouragementText()}</p>
              </div>

              {/* Glassmorphic controls dock sitting at the bottom of the left card */}
              <div className="controls-dock-wrapper">
                <div className="glass-controls-dock">
                  <button 
                    className={`dock-btn ${!soundEnabled ? 'muted' : ''}`}
                    onClick={() => setSoundEnabled(!soundEnabled)}
                    title={soundEnabled ? 'Mute soundscapes' : 'Unmute soundscapes'}
                  >
                    {soundEnabled ? <Volume2 size={20} /> : <VolumeX size={20} />}
                  </button>

                  <button 
                    className="dock-btn play-pause-btn"
                    onClick={() => setIsActive(!isActive)}
                    title={isActive ? 'Pause exercise' : 'Resume exercise'}
                  >
                    {isActive ? <Pause size={24} /> : <Play size={24} />}
                  </button>

                  <button 
                    className="dock-btn settings-btn"
                    onClick={() => {
                      // Dynamically toggle voice companion mid-session
                      if (useMic) {
                        void stopLiveSession();
                        setUseMic(false);
                      } else {
                        setUseMic(true);
                        void startLiveSession();
                      }
                    }}
                    title={useMic ? 'Disable Voice Assistant' : 'Enable Voice Assistant'}
                  >
                    <Settings size={20} className={useMic ? 'active-settings' : ''} />
                  </button>

                  <button 
                    className="dock-btn complete-btn"
                    onClick={handleComplete}
                    title="Complete session"
                  >
                    <Square size={16} fill="currentColor" />
                  </button>
                </div>
              </div>
            </div>

            {/* Right Column containing Popular Techniques and Benefits */}
            <div className="right-panels-column">
              
              {/* Popular Techniques Panel */}
              <div className="popular-techniques-panel glassmorphic-panel">
                <h3>Popular Techniques</h3>
                <p className="panel-subtitle">Select a technique to switch flow</p>
                
                <div className="techniques-vertical-list">
                  {TECHNIQUES.map((tech) => (
                    <button
                      key={tech.id}
                      className={`tech-list-row ${selectedTechnique.id === tech.id ? 'active' : ''}`}
                      onClick={() => handleTechniqueChange(tech)}
                    >
                      <div className="tech-row-left">
                        <span className="tech-row-name">{tech.name}</span>
                        <p className="tech-row-desc">{tech.description}</p>
                      </div>
                      <div className="tech-row-right">
                        <span className="tech-row-duration">{tech.duration}</span>
                      </div>
                    </button>
                  ))}
                </div>
              </div>

              {/* Benefits of Breathing 2x2 Grid */}
              <div className="benefits-grid-panel glassmorphic-panel">
                <h3>Benefits of Deep Breathing</h3>
                <div className="benefits-2x2-grid">
                  <div className="benefit-grid-card">
                    <span className="benefit-icon">🌿</span>
                    <h4>Calms Mind</h4>
                    <p>Actively reduces cortisol levels and stops rapid mind racing.</p>
                  </div>
                  <div className="benefit-grid-card">
                    <span className="benefit-icon">⚡</span>
                    <h4>Restores Energy</h4>
                    <p>Re-oxygenates tissues, bringing physical clarity and alertness.</p>
                  </div>
                  <div className="benefit-grid-card">
                    <span className="benefit-icon">💪</span>
                    <h4>Relieves Tension</h4>
                    <p>Triggers immediate relaxation of core, shoulders, and jaw.</p>
                  </div>
                  <div className="benefit-grid-card">
                    <span className="benefit-icon">🌙</span>
                    <h4>Improves Sleep</h4>
                    <p>Calms the autonomic nervous system, preparing for rest.</p>
                  </div>
                </div>
              </div>

            </div>
          </div>

          {/* Full-width encouraging bar at the bottom */}
          <div className="bottom-encouraging-bar glassmorphic-panel">
            <p>
              Remember: It's okay to pause. Your well-being matters. Take things one breath at a time. 💜
            </p>
          </div>
        </div>
      )}

      {/* 3. COMPLETION SCREEN */}
      {state === 'complete' && (
        <div className="completion-pane fade-in">
          <div className="complete-crown">✨</div>
          
          <h2>You showed up for yourself today.</h2>
          <p className="comforting-note">
            Small moments like this matter. Taking a brief moment to breathe deeply releases accumulated tension and restores your inner rhythm.
          </p>

          <div className="complete-card">
            <CheckCircle2 size={36} color="var(--primary)" className="success-icon" />
            <div className="card-info">
              <h4>Wellness Progress Logged</h4>
              <p>Today's guided breathing practice ({selectedTechnique.name}) has been safely saved to your local session history.</p>
            </div>
          </div>

          <button className="btn-return" onClick={handleStop}>
            Return to Welcoming Space
          </button>
        </div>
      )}
    </div>
  );
};

export default Breathing;
