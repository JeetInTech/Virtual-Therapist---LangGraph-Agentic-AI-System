import { useMemo, useState } from 'react';
import { Apple, Eye, EyeOff, Lock, Mail, UserRound, X } from 'lucide-react';
import heroImage from '../assets/hero.png';
import { findLocalAccountByEmail, saveLocalAccount } from '../lib/localAuth';
import './AuthModal.css';

export type AuthModalMode = 'signup' | 'login';

type AuthModalProps = {
  mode: AuthModalMode;
  onClose: () => void;
  onSwitchMode: (mode: AuthModalMode) => void;
  onGuestContinue: () => Promise<void> | void;
  onSignUp: (fullName: string, email: string, password: string) => Promise<{ userId: string; preferredName: string }>;
  onSignIn: (email: string, password: string) => Promise<void>;
};

function GoogleGlyph() {
  return (
    <span className="auth-social-glyph google" aria-hidden="true">
      G
    </span>
  );
}

function AppleGlyph() {
  return <Apple size={18} aria-hidden="true" />;
}

export default function AuthModal({
  mode,
  onClose,
  onSwitchMode,
  onGuestContinue,
  onSignUp,
  onSignIn,
}: AuthModalProps) {
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const copy = useMemo(() => {
    if (mode === 'signup') {
      return {
        badge: "Welcome! Let's get started",
        subtitle: 'Create your account to begin your journey.',
        title: 'Create your\nsafe space.',
        body: 'Join thousands who are reflecting, healing, and growing with AI-powered support.',
        submitLabel: 'Sign Up',
        switchPrompt: 'Already have an account?',
        switchAction: 'Sign in',
      };
    }

    return {
      badge: 'Welcome back',
      subtitle: 'Log in to access your personal space.',
      title: "Welcome back!\nWe're here for\nyou.",
      body: 'Log in to continue your journey of reflection, healing and growth.',
      submitLabel: 'Log In',
      switchPrompt: "Don't have an account?",
      switchAction: 'Sign up',
    };
  }, [mode]);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setErrorMessage(null);
    setIsSubmitting(true);

    try {
      if (mode === 'signup') {
        const normalizedEmail = email.trim().toLowerCase();
        if (findLocalAccountByEmail(normalizedEmail)) {
          throw new Error('An account with this email already exists. Please sign in instead.');
        }

        const result = await onSignUp(fullName.trim(), normalizedEmail, password);
        saveLocalAccount({
          email: normalizedEmail,
          userId: result.userId,
          preferredName: result.preferredName,
        });
        onClose();
      } else {
        await onSignIn(email.trim().toLowerCase(), password);
        onClose();
      }
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Something went wrong.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="auth-modal-overlay" role="dialog" aria-modal="true" aria-labelledby="auth-modal-title">
      <div className="auth-modal-shell">
        <button className="auth-close" type="button" onClick={onClose} aria-label="Close dialog">
          <X size={28} />
        </button>

        <div className="auth-modal-left">
          <div className="auth-brand">
            <span className="auth-brand-mark" aria-hidden="true">
              <span></span>
            </span>
            <span>Agentic <strong>Therapy AI</strong></span>
          </div>

          <div className="auth-copy-block">
            <h2 id="auth-modal-title">
              {copy.title.split('\n').map((line) => (
                <span key={line}>{line}</span>
              ))}
            </h2>
            <p>{copy.body}</p>
          </div>

          <div className="auth-illustration-card">
            <img src={heroImage} alt="Soft doorway illustration" />
          </div>

          <div className="auth-privacy-note">
            <div className="auth-privacy-icon">
              <Lock size={18} />
            </div>
            <div>
              <strong>Your privacy matters.</strong>
              <span>Your data is encrypted and secure.</span>
            </div>
          </div>
        </div>

        <div className="auth-modal-right">
          <div className="auth-form-head">
            <h3>👋 {copy.badge}</h3>
            <p>{copy.subtitle}</p>
          </div>

          <form className="auth-form" onSubmit={handleSubmit}>
            {mode === 'signup' && (
              <label className="auth-field">
                <span>Full Name</span>
                <div className="auth-input-wrap">
                  <UserRound size={20} />
                  <input
                    type="text"
                    placeholder="Enter your full name"
                    value={fullName}
                    onChange={(event) => setFullName(event.target.value)}
                    required
                  />
                </div>
              </label>
            )}

            <label className="auth-field">
              <span>{mode === 'signup' ? 'Email Address' : 'Email Address'}</span>
              <div className="auth-input-wrap">
                <Mail size={20} />
                <input
                  type="email"
                  placeholder="Enter your email address"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                />
              </div>
            </label>

            <label className="auth-field">
              <span>Password</span>
              <div className="auth-input-wrap">
                <Lock size={20} />
                <input
                  type={showPassword ? 'text' : 'password'}
                  placeholder={mode === 'signup' ? 'Create a password' : 'Enter your password'}
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  minLength={8}
                  required
                />
                <button type="button" className="auth-visibility" onClick={() => setShowPassword((current) => !current)} aria-label="Toggle password visibility">
                  {showPassword ? <EyeOff size={20} /> : <Eye size={20} />}
                </button>
              </div>
              {mode === 'signup' ? (
                <small>At least 8 characters</small>
              ) : (
                <button type="button" className="auth-link-inline">
                  Forgot password?
                </button>
              )}
            </label>

            {errorMessage && <p className="auth-error">{errorMessage}</p>}

            <button className="auth-submit" type="submit" disabled={isSubmitting}>
              {isSubmitting ? 'Please wait...' : copy.submitLabel}
            </button>

            <div className="auth-divider">
              <span></span>
              <p>or continue with</p>
              <span></span>
            </div>

            <div className="auth-social-row" aria-hidden="true">
              <button type="button" className="auth-social-btn" tabIndex={-1}>
                <GoogleGlyph />
                <span>Google</span>
              </button>
              <button type="button" className="auth-social-btn" tabIndex={-1}>
                <AppleGlyph />
                <span>Apple</span>
              </button>
            </div>

            <p className="auth-switch-copy">
              {copy.switchPrompt}{' '}
              <button type="button" className="auth-switch-btn" onClick={() => onSwitchMode(mode === 'signup' ? 'login' : 'signup')}>
                {copy.switchAction}
              </button>
            </p>

            <button type="button" className="auth-guest-btn" onClick={onGuestContinue}>
              Continue as guest
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
