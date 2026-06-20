import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { MessageCircle, BookOpen, Mic, LayoutTemplate, Lock, Heart, Shield } from 'lucide-react';
import { createSession } from '../api/apiClient';
import AuthModal, { type AuthModalMode } from '../components/AuthModal';
import { useAppContext } from '../context/AppContext';
import { findLocalAccountByEmail } from '../lib/localAuth';
import './Welcome.css';

const Welcome = () => {
  const navigate = useNavigate();
  const { signIn, enableMemory } = useAppContext();
  const [selectedMood, setSelectedMood] = useState<string | null>(null);
  const [selectedAction, setSelectedAction] = useState<string | null>('Quick Conversation');
  const [isLoading, setIsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [authModalMode, setAuthModalMode] = useState<AuthModalMode | null>(null);

  const moods = [
    { id: 'calm', emoji: '😌', label: 'Calm' },
    { id: 'overwhelmed', emoji: '😞', label: 'Overwhelmed' },
    { id: 'anxious', emoji: '😟', label: 'Anxious' },
    { id: 'exhausted', emoji: '😴', label: 'Exhausted' },
    { id: 'talk', emoji: '💭', label: 'Just need to talk' }
  ];

  const actions = [
    { id: 'Quick Conversation', icon: MessageCircle, desc: "Talk freely about what's on your mind." },
    { id: 'Guided Reflection', icon: BookOpen, desc: "Answer thoughtful prompts to reflect deeply." },
    { id: 'Voice Support', icon: Mic, desc: "Speak your heart out. I'm listening." },
    { id: 'Mood Journal', icon: LayoutTemplate, desc: "Write your thoughts and track your emotions." }
  ];

  const handleStart = async () => {
    setIsLoading(true);
    setErrorMessage(null);

    try {
      const result = await createSession('therapy');
      if (!result.success || !result.session_id) {
        throw new Error(result.message || 'Failed to create a session.');
      }

      localStorage.setItem('sessionId', result.session_id);
      setIsLoading(false);

      if (selectedAction === 'Voice Support') {
        navigate('/voice');
      } else if (selectedAction === 'Mood Journal') {
        navigate('/journal');
      } else {
        navigate('/chat');
      }
    } catch (error) {
      setIsLoading(false);
      setErrorMessage(error instanceof Error ? error.message : 'Failed to create session.');
    }
  };

  const handleModalSignUp = async (fullName: string, _email: string, password: string) => {
    const result = await enableMemory(fullName, password);
    if (!result.success || !result.consent_result?.user_id) {
      throw new Error(result.result?.message || 'Unable to create your account.');
    }

    navigate('/chat');
    return {
      userId: result.consent_result.user_id,
      preferredName: result.consent_result.preferred_name || fullName,
    };
  };

  const handleModalSignIn = async (email: string, password: string) => {
    const account = findLocalAccountByEmail(email);
    if (!account) {
      throw new Error('No local account found for this email. Please sign up first.');
    }

    const result = await signIn(account.userId, password, account.preferredName);
    if (!result.success) {
      throw new Error(result.auth_result?.message || 'Unable to sign in.');
    }
    navigate('/chat');
  };

  return (
    <div className="welcome-container fade-in">
      {/* Top Nav */}
      <nav className="welcome-nav">
        <div className="nav-right">
          <span className="returning-user">Returning user?</span>
          <button className="btn-sign-in" onClick={() => setAuthModalMode('login')}>Sign in</button>
        </div>
      </nav>

      <div className="welcome-content">
        {/* Left Column */}
        <div className="welcome-left slide-up">
          <div className="logo-group">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="var(--primary)">
              <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8z" opacity="0.2"/>
              <path d="M12 6c-3.31 0-6 2.69-6 6s2.69 6 6 6 6-2.69 6-6-2.69-6-6-6zm0 10c-2.21 0-4-1.79-4-4s1.79-4 4-4 4 1.79 4 4-1.79 4-4 4z"/>
            </svg>
            <h2>Agentic <span className="text-primary-color">Therapy AI</span></h2>
          </div>

          <h1 className="hero-title">
            A safe space to<br/>
            <span className="text-primary-color">reflect, heal and grow.</span>
          </h1>

          <p className="hero-subtitle">
            Your private AI companion for mental wellness and emotional support.
          </p>

          <div className="features-list">
            <div className="feature-item">
              <div className="feature-icon"><Lock size={18} /></div>
              <div>
                <h4>Private & Secure</h4>
                <p>Your conversations stay with you.</p>
              </div>
            </div>
            <div className="feature-item">
              <div className="feature-icon heart"><Heart size={18} /></div>
              <div>
                <h4>Always Here</h4>
                <p>24/7 support when you need it.</p>
              </div>
            </div>
            <div className="feature-item">
              <div className="feature-icon leaf"><Shield size={18} /></div>
              <div>
                <h4>Judgment Free</h4>
                <p>Share anything, anytime.</p>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column */}
        <div className="welcome-right slide-up" style={{ animationDelay: '0.1s' }}>
          
          <div className="onboarding-card">
            <div className="card-header">
              <span className="sparkle">✨</span>
              <h3>How are you feeling today?</h3>
            </div>
            <p className="card-subtitle">Your feelings matter. Let's start here.</p>
            
            <div className="mood-grid">
              {moods.map((mood) => (
                <button 
                  key={mood.id} 
                  className={`mood-btn ${selectedMood === mood.id ? 'selected' : ''}`}
                  onClick={() => setSelectedMood(mood.id)}
                >
                  <span className="mood-emoji">{mood.emoji}</span>
                  <span className="mood-label">{mood.label}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="onboarding-card">
            <div className="card-header-small">
              <span className="leaf-icon">🌿</span>
              <h4>Choose how you'd like to begin</h4>
            </div>

            <div className="actions-grid">
              {actions.map((action) => {
                const isSelected = selectedAction === action.id;
                return (
                  <button 
                    key={action.id} 
                    className={`action-btn ${isSelected ? 'selected' : ''}`}
                    onClick={() => setSelectedAction(action.id)}
                  >
                    <div className={`action-icon-wrapper ${isSelected ? 'active' : ''}`}>
                      <action.icon size={20} />
                    </div>
                    <h5>{action.id}</h5>
                    <p>{action.desc}</p>
                  </button>
                )
              })}
            </div>

            <button className="btn-start-session" onClick={() => setAuthModalMode('signup')} disabled={isLoading}>
              Create Account <span className="arrow">→</span>
            </button>

            <button className="btn-login-session" onClick={() => setAuthModalMode('login')} disabled={isLoading}>
              Log In <span className="arrow">→</span>
            </button>

            <button className="btn-continue-guest" onClick={handleStart} disabled={isLoading}>
              {isLoading ? 'Starting...' : <>Continue as Guest <span className="arrow">→</span></>}
            </button>

            {errorMessage && <p className="start-error">{errorMessage}</p>}
            
            <div className="privacy-note">
              <Shield size={14} /> Private by design. Your session data stays in your local app environment.
            </div>
            <div className="privacy-note" style={{ marginTop: '8px', opacity: 0.7, fontSize: '0.72rem' }}>
              ⚕️ This is an AI wellness companion and is <strong>not a substitute</strong> for professional mental health care. If you are in crisis, please contact a licensed professional or call emergency services.
            </div>
          </div>

        </div>
      </div>
      
      {/* Background illustration */}
      <div className="bg-illustration"></div>

      {authModalMode && (
        <AuthModal
          mode={authModalMode}
          onClose={() => setAuthModalMode(null)}
          onSwitchMode={setAuthModalMode}
          onGuestContinue={async () => {
            setAuthModalMode(null);
            await handleStart();
          }}
          onSignUp={handleModalSignUp}
          onSignIn={handleModalSignIn}
        />
      )}
    </div>
  );
};

export default Welcome;
