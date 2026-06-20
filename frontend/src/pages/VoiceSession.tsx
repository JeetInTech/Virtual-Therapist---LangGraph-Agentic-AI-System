import { useEffect, useRef, useState } from 'react';
import { ArrowLeft, X } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { useAppContext } from '../context/AppContext';
import './VoiceSession.css';

type VoicePhase = 'idle' | 'connecting' | 'listening' | 'speaking';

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

const VoiceSession = () => {
  const navigate = useNavigate();
  const { currentSessionId, startNewSession } = useAppContext();
  const [phase, setPhase] = useState<VoicePhase>('idle');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [sessionDuration, setSessionDuration] = useState(0);
  const streamRef = useRef<MediaStream | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const processorRef = useRef<ScriptProcessorNode | null>(null);
  const sourceRef = useRef<MediaStreamAudioSourceNode | null>(null);
  const gainRef = useRef<GainNode | null>(null);
  const liveSocketRef = useRef<WebSocket | null>(null);
  const playbackContextRef = useRef<AudioContext | null>(null);
  const playbackTimeRef = useRef(0);
  const playbackResetTimerRef = useRef<number | null>(null);
  const durationTimerRef = useRef<number | null>(null);
  const sessionStartRef = useRef<number>(0);

  useEffect(() => {
    return () => {
      stopPlayback();
      void stopSession();
    };
  }, []);

  const stopPlayback = () => {
    if (playbackResetTimerRef.current) {
      window.clearTimeout(playbackResetTimerRef.current);
      playbackResetTimerRef.current = null;
    }

    if (playbackContextRef.current) {
      void playbackContextRef.current.close();
      playbackContextRef.current = null;
    }

    playbackTimeRef.current = 0;
  };

  const stopSession = async () => {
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

    if (durationTimerRef.current) {
      window.clearInterval(durationTimerRef.current);
      durationTimerRef.current = null;
    }

    stopPlayback();
    setPhase('idle');
    setSessionDuration(0);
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
      setPhase('listening');
    }, 500);
  };

  const attachLiveSocketHandlers = (socket: WebSocket) => {
    socket.binaryType = 'arraybuffer';

    socket.onopen = () => {
      setPhase('listening');
      sessionStartRef.current = Date.now();
      durationTimerRef.current = window.setInterval(() => {
        setSessionDuration(Math.floor((Date.now() - sessionStartRef.current) / 1000));
      }, 1000);
    };

    socket.onmessage = (event) => {
      if (event.data instanceof ArrayBuffer) {
        setPhase('speaking');
        schedulePlayback(event.data);
      }
    };

    socket.onerror = () => {
      setErrorMessage('Voice connection failed. Please try again.');
      setPhase('idle');
    };

    socket.onclose = () => {
      stopPlayback();
      setPhase('idle');
    };
  };

  const startLiveSession = async () => {
    setErrorMessage(null);
    setPhase('connecting');

    try {
      const sessionId = await ensureSessionId();
      const protocol = window.location.protocol === 'https:' ? 'wss' : 'ws';
      const socketUrl = `${protocol}://${window.location.host}/ws/live/${sessionId}`;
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
      await stopSession();
      setErrorMessage(error instanceof Error ? error.message : 'Could not start voice session.');
    }
  };

  const handleTap = async () => {
    if (phase === 'connecting') return;

    if (phase === 'idle') {
      await startLiveSession();
    } else {
      await stopSession();
    }
  };

  const handleEndSession = async () => {
    await stopSession();
    navigate('/chat');
  };

  const formatDuration = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  const isActive = phase !== 'idle' && phase !== 'connecting';

  return (
    <div className={`voice-container fade-in ${isActive ? 'session-active' : ''}`}>
      <div className="voice-background-overlay"></div>

      <header className="voice-header">
        <div className="header-left">
          <button className="btn-icon-round" onClick={() => navigate(-1)} id="voice-back-btn">
            <ArrowLeft size={20} />
          </button>
          <div>
            <h1 className="voice-title">Voice Session</h1>
            {isActive && (
              <p className="session-timer">{formatDuration(sessionDuration)}</p>
            )}
          </div>
        </div>

        {isActive && (
          <button className="btn-end-session" onClick={() => void handleEndSession()} id="voice-end-btn">
            <X size={16} /> End
          </button>
        )}
      </header>

      <div className="voice-main">
        {/* Central Orb */}
        <div className={`orb-wrapper ${phase}`} onClick={() => void handleTap()} id="voice-orb-btn">
          <div className="orb-glow"></div>
          <div className="orb-ring ring-1"></div>
          <div className="orb-ring ring-2"></div>
          <div className="orb-ring ring-3"></div>
          <div className="orb-core">
            {phase === 'idle' && (
              <svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" x2="12" y1="19" y2="22" />
              </svg>
            )}
            {phase === 'connecting' && (
              <div className="connecting-dots">
                <span></span><span></span><span></span>
              </div>
            )}
            {phase === 'listening' && (
              <div className="listening-waves">
                <div className="wave-bar"></div>
                <div className="wave-bar"></div>
                <div className="wave-bar"></div>
                <div className="wave-bar"></div>
                <div className="wave-bar"></div>
              </div>
            )}
            {phase === 'speaking' && (
              <div className="speaking-pulse">
                <div className="pulse-ring"></div>
                <div className="pulse-ring"></div>
                <svg width="28" height="28" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M3 9v6h4l5 5V4L7 9H3zm13.5 3c0-1.77-1.02-3.29-2.5-4.03v8.05c1.48-.73 2.5-2.25 2.5-4.02zM14 3.23v2.06c2.89.86 5 3.54 5 6.71s-2.11 5.85-5 6.71v2.06c4.01-.91 7-4.49 7-8.77s-2.99-7.86-7-8.77z"/>
                </svg>
              </div>
            )}
          </div>
        </div>

        <h2 className="orb-label">
          {phase === 'idle' && 'Tap to begin'}
          {phase === 'connecting' && 'Connecting...'}
          {phase === 'listening' && 'Listening'}
          {phase === 'speaking' && 'Maya is speaking'}
        </h2>

        <p className="orb-sublabel">
          {phase === 'idle' && 'Start a voice therapy session with Maya'}
          {phase === 'connecting' && 'Setting up your private session'}
          {phase === 'listening' && 'Speak naturally — Maya is here'}
          {phase === 'speaking' && 'Tap the orb to end the session'}
        </p>

        {errorMessage && <div className="voice-error">{errorMessage}</div>}

        {isActive && (
          <button className="end-session-text" onClick={() => void handleEndSession()}>
            Tap here or the orb to end session
          </button>
        )}
      </div>
    </div>
  );
};

export default VoiceSession;
