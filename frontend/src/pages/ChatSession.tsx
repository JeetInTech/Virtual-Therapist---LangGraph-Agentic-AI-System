import { useState, useRef, useEffect } from 'react';
import { Smile, Send, ChevronDown, Sun, Moon, Lock } from 'lucide-react';
import { sendMessage } from '../api/apiClient';
import { useAppContext } from '../context/AppContext';
import { appendSessionMessages, getSessionMessages, type StoredMessage } from '../lib/sessionStore';
import './ChatSession.css';

interface Message {
  id: string;
  role: 'user' | 'ai';
  text: string;
  timestamp: string;
}

const ChatSession = () => {
  const { calmMode, setCalmMode, theme, toggleTheme, currentSessionId, authUser, startNewSession } = useAppContext();
  const [inputText, setInputText] = useState('');
  const [messages, setMessages] = useState<Message[]>([]);
  const [isTyping, setIsTyping] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [showModeMenu, setShowModeMenu] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!currentSessionId) {
      return;
    }

    const storedMessages = getSessionMessages(currentSessionId).map((message) => ({
      id: message.id,
      role: message.role,
      text: message.text,
      timestamp: new Date(message.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    }));

    if (storedMessages.length > 0) {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setMessages(storedMessages);
      return;
    }

    setMessages([
      {
        id: 'welcome',
        role: 'ai',
        text: `Hello${authUser.mode === 'remembered' ? ` ${authUser.preferredName}` : ''}! I'm really glad you're here. How are you feeling right now?\n\nYou can share anything — I'm here to listen. 💜`,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      },
    ]);
  }, [currentSessionId, authUser]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isTyping]);

  const handleSend = async () => {
    if (!inputText.trim()) return;
    
    const userMsg: Message = {
      id: Date.now().toString(),
      role: 'user',
      text: inputText,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };
    
    setMessages(prev => [...prev, userMsg]);
    setInputText('');
    setIsTyping(true);
    setErrorMessage(null);

    let sessionId = currentSessionId;
    if (!sessionId) {
      try {
        const sessionResult = await startNewSession();
        sessionId = sessionResult.session_id ?? null;
      } catch {
        sessionId = null;
      }
      if (!sessionId) {
        setErrorMessage('Start a new session first.');
        setIsTyping(false);
        return;
      }
    }
    
    try {
      const response = await sendMessage(
        sessionId,
        userMsg.text,
        false,
        authUser.mode === 'remembered' ? authUser.userId : undefined,
      );
      if (response.success && response.assistant_response) {
        const aiMsg: Message = {
          id: (Date.now() + 1).toString(),
          role: 'ai',
          text: response.assistant_response.content,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        };
        setMessages(prev => [...prev, aiMsg]);
        const storedMessages: StoredMessage[] = [
          {
            id: userMsg.id,
            role: 'user',
            text: userMsg.text,
            timestamp: new Date().toISOString(),
            analysis: response.analysis,
          },
          {
            id: aiMsg.id,
            role: 'ai',
            text: aiMsg.text,
            timestamp: response.assistant_response.timestamp,
          },
        ];
        appendSessionMessages(sessionId, storedMessages);
      }
    } catch (error) {
      console.error('Failed to send message:', error);
      setErrorMessage(error instanceof Error ? error.message : 'Connection issue.');
      const errorMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: 'ai',
        text: "I'm sorry, I'm having trouble connecting right now. Please try again.",
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };
      setMessages(prev => [...prev, errorMsg]);
    } finally {
      setIsTyping(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      handleSend();
    }
  };

  return (
    <div className="chat-container fade-in">
      {/* Header */}
      <header className="chat-header">
        <div className="header-left">
          <h2>Hi there 👋</h2>
          <p>I'm here to listen and support you.</p>
        </div>
        <div className="header-right">
          <div className="mode-dropdown">
            <button className="btn-mode" onClick={() => setShowModeMenu((current) => !current)}>
              <span className="leaf-icon">🌿</span>
              {calmMode === 'calm' ? 'Calm Mode' : calmMode === 'grounded' ? 'Grounded Mode' : 'Reflect Mode'}
              <ChevronDown size={16} />
            </button>
            {showModeMenu && (
              <div className="mode-menu">
                <button type="button" onClick={() => { setCalmMode('calm'); setShowModeMenu(false); }}>Calm Mode</button>
                <button type="button" onClick={() => { setCalmMode('grounded'); setShowModeMenu(false); }}>Grounded Mode</button>
                <button type="button" onClick={() => { setCalmMode('reflect'); setShowModeMenu(false); }}>Reflect Mode</button>
              </div>
            )}
          </div>
          <button className="btn-theme" onClick={toggleTheme} aria-label="Toggle theme">
            {theme === 'dark' ? <Moon size={20} /> : <Sun size={20} />}
          </button>
        </div>
      </header>

      {/* Chat Messages Area */}
      <div className="chat-messages">
        
        <div className="date-separator">
          <div className="date-pill">
            <span className="calendar-icon">📅</span> <strong>Today, {new Date().toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}</strong><br/>
            <span>Take a deep breath. You're in a safe space. 💜</span>
          </div>
        </div>

        {errorMessage && <div className="chat-error-banner">{errorMessage}</div>}

        {messages.map((msg) => (
          <div key={msg.id} className={`message-wrapper ${msg.role}`}>
            {msg.role === 'ai' && (
              <div className="message-avatar">
                 <svg width="24" height="24" viewBox="0 0 24 24" fill="var(--primary)">
                  <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8z" opacity="0.2"/>
                  <path d="M12 6c-3.31 0-6 2.69-6 6s2.69 6 6 6 6-2.69 6-6-2.69-6-6-6zm0 10c-2.21 0-4-1.79-4-4s1.79-4 4-4 4 1.79 4 4-1.79 4-4 4z"/>
                </svg>
              </div>
            )}
            <div className="message-content">
              {msg.text.split('\n').map((line, i) => (
                <p key={i}>{line}</p>
              ))}
              <div className="message-meta">
                <span className="message-time">{msg.timestamp}</span>
                {msg.role === 'user' && <span className="read-receipt">✓✓</span>}
              </div>
            </div>
          </div>
        ))}

        {/* Typing Indicator */}
        {isTyping && (
          <div className="message-wrapper ai">
            <div className="message-avatar">
               <svg width="24" height="24" viewBox="0 0 24 24" fill="var(--primary)">
                <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8z" opacity="0.2"/>
                <path d="M12 6c-3.31 0-6 2.69-6 6s2.69 6 6 6 6-2.69 6-6-2.69-6-6-6zm0 10c-2.21 0-4-1.79-4-4s1.79-4 4-4 4 1.79 4 4-1.79 4-4 4z"/>
              </svg>
            </div>
            <div className="typing-indicator">
              <div className="dot"></div>
              <div className="dot"></div>
              <div className="dot"></div>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="chat-input-container">
        <div className="chat-input-wrapper">
          <div className="input-icon left">
            <span className="sparkle-icon">✨</span>
          </div>
          <input 
            type="text" 
            placeholder="Share what's on your mind..." 
            value={inputText}
            onChange={(e) => setInputText(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={isTyping}
          />
          <button className="input-icon right smile-btn">
            <Smile size={20} />
          </button>
          <button className="btn-send" onClick={handleSend} disabled={!inputText.trim() || isTyping}>
            <Send size={18} />
          </button>
        </div>
        
        <div className="chat-footer">
          <Lock size={12} /> {authUser.mode === 'remembered' ? `Remembering context for ${authUser.preferredName}.` : 'Private & secure in your local app environment.'}
          <span style={{ display: 'block', marginTop: '4px', opacity: 0.6, fontSize: '0.7rem' }}>⚕️ AI wellness companion — not a substitute for professional therapy.</span>
        </div>
      </div>
    </div>
  );
};

export default ChatSession;
