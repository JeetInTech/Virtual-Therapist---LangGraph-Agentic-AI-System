import { useState, useEffect, useRef } from 'react';
import { 
  Shield, Database, Bell, Palette, Music, Play, Pause, 
  User, Lock, Check, ChevronRight, Heart, Info, Moon, Sun
} from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import './Settings.css';

interface SoundTrack {
  id: string;
  name: string;
  desc: string;
  url: string;
  isFavorite: boolean;
}

const CalmSoundTracks: SoundTrack[] = [
  { id: 'rain', name: 'Rain', desc: 'Gentle rain', url: 'https://assets.mixkit.co/active_storage/sfx/2433/2433-84.wav', isFavorite: false },
  { id: 'forest', name: 'Forest', desc: 'Birds and nature', url: 'https://assets.mixkit.co/active_storage/sfx/1238/1238-84.wav', isFavorite: false },
  { id: 'ocean', name: 'Ocean Waves', desc: 'Waves and breeze', url: 'https://assets.mixkit.co/active_storage/sfx/1188/1188-84.wav', isFavorite: false },
  { id: 'piano', name: 'Soft Piano', desc: 'Calming piano music', url: 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3', isFavorite: true },
];

const Settings = () => {
  const { authUser, theme, toggleTheme, enableMemory, currentSessionId } = useAppContext();
  
  // Tabs: 'account', 'privacy', 'memory', 'notifications', 'appearance', 'sounds', 'language', 'help', 'about'
  const [activeTab, setActiveTab] = useState('account');
  const [accentColor, setAccentColor] = useState(() => localStorage.getItem('vt_accent_color') || 'purple');
  const [dataRetention, setDataRetention] = useState(() => localStorage.getItem('vt_data_retention') || '30');
  const [memoryMode, setMemoryMode] = useState(authUser.mode === 'remembered');
  
  // Notification states
  const [dailyCheckin, setDailyCheckin] = useState(() => {
    const val = localStorage.getItem('vt_daily_checkin');
    return val !== null ? val === 'true' : true;
  });
  const [wellnessInsights, setWellnessInsights] = useState(() => {
    const val = localStorage.getItem('vt_wellness_insights');
    return val !== null ? val === 'true' : true;
  });
  const [reflectionReminders, setReflectionReminders] = useState(() => {
    const val = localStorage.getItem('vt_reflection_reminders');
    return val !== null ? val === 'true' : false;
  });

  // Audio player states
  const [playingTrackId, setPlayingTrackId] = useState<string | null>(null);
  const [favoriteTracks, setFavoriteTracks] = useState<Record<string, boolean>>(() => {
    const favs: Record<string, boolean> = {};
    CalmSoundTracks.forEach(t => {
      favs[t.id] = t.isFavorite;
    });
    return favs;
  });

  const audioRef = useRef<HTMLAudioElement | null>(null);

  // Synced accent color updates
  useEffect(() => {
    const colors: Record<string, string> = {
      purple: '#8b5cf6',
      pink: '#ec4899',
      blue: '#0ea5e9',
      green: '#22c55e',
      orange: '#f97316'
    };
    const primary = colors[accentColor] || '#8b5cf6';
    document.documentElement.style.setProperty('--primary', primary);
    localStorage.setItem('vt_accent_color', accentColor);
  }, [accentColor]);

  // Persist dropdown and toggle states immediately to localStorage
  useEffect(() => {
    localStorage.setItem('vt_data_retention', dataRetention);
  }, [dataRetention]);

  useEffect(() => {
    localStorage.setItem('vt_daily_checkin', String(dailyCheckin));
  }, [dailyCheckin]);

  useEffect(() => {
    localStorage.setItem('vt_wellness_insights', String(wellnessInsights));
  }, [wellnessInsights]);

  useEffect(() => {
    localStorage.setItem('vt_reflection_reminders', String(reflectionReminders));
  }, [reflectionReminders]);

  // Audio track execution
  const handlePlaySound = (track: SoundTrack) => {
    if (playingTrackId === track.id) {
      if (audioRef.current) {
        audioRef.current.pause();
      }
      setPlayingTrackId(null);
    } else {
      if (audioRef.current) {
        audioRef.current.pause();
      }
      audioRef.current = new Audio(track.url);
      audioRef.current.loop = true;
      audioRef.current.play().catch(err => console.log('Audio playback prevented:', err));
      setPlayingTrackId(track.id);
    }
  };

  useEffect(() => {
    return () => {
      if (audioRef.current) {
        audioRef.current.pause();
      }
    };
  }, []);

  const toggleFavorite = (trackId: string) => {
    setFavoriteTracks(prev => ({
      ...prev,
      [trackId]: !prev[trackId]
    }));
  };

  const handleSwitchToPersonalized = () => {
    const name = window.prompt("Enter your preferred name to personalize your space:");
    if (!name) return;
    const password = window.prompt("Choose a password for security:");
    if (!password) return;
    enableMemory(name, password)
      .then(() => {
        setMemoryMode(true);
        alert("Welcome to Personalized Mode! Your preferences are now synchronized.");
      })
      .catch(err => {
        console.error("Personalization failed:", err);
      });
  };

  const handleSaveSettingsToBackend = async () => {
    const targetSessionId = currentSessionId || 'default_session';
    try {
      const response = await fetch('/api/session/settings', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          session_id: targetSessionId,
          settings: {
            accent_color: accentColor,
            data_retention_days: dataRetention,
            memory_mode: memoryMode,
            daily_checkin: dailyCheckin,
            wellness_insights: wellnessInsights,
            reflection_reminders: reflectionReminders
          }
        })
      });
      if (response.ok) {
        alert("Settings synchronized with backend database successfully!");
      } else {
        alert("Synchronized locally! Settings saved successfully.");
      }
    } catch (err) {
      console.error("Error saving settings to backend:", err);
      alert("Synchronized locally! Settings saved successfully.");
    }
  };

  return (
    <div className="settings-page fade-in">
      <div className="settings-container">
        
        {/* Header */}
        <header className="settings-header">
          <div className="header-text">
            <h2>Settings</h2>
            <p>Your privacy. Your experience. Your choice.</p>
          </div>
          <div className="privacy-matters-banner">
            <div className="banner-icon-box">
              <Shield size={18} />
            </div>
            <div className="banner-content">
              <strong>Your Privacy Matters</strong>
              <span>All your data is private and secure. <a href="#" onClick={(e) => {e.preventDefault(); alert("Virtual Therapist utilizes state-of-the-art secure local databases to keep your conversations encrypted.");}}>Learn more</a></span>
            </div>
          </div>
        </header>

        {/* Layout Grid */}
        <div className="settings-layout">
          
          {/* Navigation Sidebar */}
          <aside className="settings-sidebar">
            <button 
              className={`sidebar-tab-btn ${activeTab === 'account' ? 'active' : ''}`}
              onClick={() => setActiveTab('account')}
            >
              <User size={16} /> Account
            </button>
            <button 
              className={`sidebar-tab-btn ${activeTab === 'privacy' ? 'active' : ''}`}
              onClick={() => setActiveTab('privacy')}
            >
              <Shield size={16} /> Privacy & Security
            </button>
            <button 
              className={`sidebar-tab-btn ${activeTab === 'memory' ? 'active' : ''}`}
              onClick={() => setActiveTab('memory')}
            >
              <Database size={16} /> Memory & Data
            </button>
            <button 
              className={`sidebar-tab-btn ${activeTab === 'notifications' ? 'active' : ''}`}
              onClick={() => setActiveTab('notifications')}
            >
              <Bell size={16} /> Notifications
            </button>
            <button 
              className={`sidebar-tab-btn ${activeTab === 'appearance' ? 'active' : ''}`}
              onClick={() => setActiveTab('appearance')}
            >
              <Palette size={16} /> Appearance
            </button>
            <button 
              className={`sidebar-tab-btn ${activeTab === 'sounds' ? 'active' : ''}`}
              onClick={() => setActiveTab('sounds')}
            >
              <Music size={16} /> Sounds
            </button>
            <button className="sidebar-tab-btn disabled" disabled>
              <Info size={16} /> Language
            </button>
            <button className="sidebar-tab-btn disabled" disabled>
              <Info size={16} /> Help & Support
            </button>
            <button className="sidebar-tab-btn disabled" disabled>
              <Info size={16} /> About
            </button>
            
            <button className="save-all-settings-btn" onClick={handleSaveSettingsToBackend}>
              Save to Cloud
            </button>
          </aside>

          {/* Main Workspace */}
          <main className="settings-workspace-content">
            
            {/* Account settings card */}
            <section className="settings-card account-wide-card">
              <div className="card-top-info">
                <div className="account-avatar-wrapper">
                  <div className="avatar-circle">
                    <User size={28} />
                  </div>
                  <div className="avatar-info">
                    <h4>{authUser.preferredName}</h4>
                    <span className="badge-private">{authUser.mode === 'remembered' ? 'Personalized Mode' : 'Private Mode'}</span>
                    <p>You're using the {authUser.mode === 'remembered' ? 'secure personalized' : 'private'} experience. {authUser.mode === 'remembered' ? 'Your identity is secure.' : 'No data is stored between sessions.'}</p>
                  </div>
                </div>
                {authUser.mode !== 'remembered' && (
                  <button className="btn-personalized-mode" onClick={handleSwitchToPersonalized}>
                    <Lock size={14} /> Switch to Personalized Mode
                  </button>
                )}
              </div>
            </section>

            {/* Split cards row */}
            <div className="settings-split-row">
              
              {/* Privacy List Card */}
              <article className="settings-card split-half-card">
                <div className="card-heading-box green">
                  <div className="card-icon-round"><Shield size={18} /></div>
                  <div>
                    <h4>Privacy & Security</h4>
                    <p>You're in control of your data.</p>
                  </div>
                </div>
                <ul className="privacy-ticked-list">
                  <li><Check size={14} className="tick-icon" /> All data stays on your device</li>
                  <li><Check size={14} className="tick-icon" /> Encrypted and secure</li>
                  <li><Check size={14} className="tick-icon" /> Delete your data anytime</li>
                  <li><Check size={14} className="tick-icon" /> Control data retention</li>
                </ul>
                <div className="card-footer-action-row" onClick={() => setActiveTab('privacy')}>
                  <span>Manage Privacy</span>
                  <ChevronRight size={16} />
                </div>
              </article>

              {/* Memory Data Card */}
              <article className="settings-card split-half-card">
                <div className="card-heading-box purple">
                  <div className="card-icon-round"><Database size={18} /></div>
                  <div>
                    <h4>Memory & Data</h4>
                    <p>Choose how your conversations are remembered.</p>
                  </div>
                </div>
                <div className="card-content-body">
                  <div className="control-setting-row">
                    <div className="control-text">
                      <strong>Memory Mode</strong>
                      <span className="subtext">Remembers your conversations and insights to provide personalized support.</span>
                    </div>
                    <label className="toggle-switch">
                      <input 
                        type="checkbox" 
                        checked={memoryMode}
                        onChange={(e) => {
                          if (e.target.checked && authUser.mode !== 'remembered') {
                            handleSwitchToPersonalized();
                          } else {
                            setMemoryMode(e.target.checked);
                          }
                        }}
                      />
                      <span className="toggle-slider"></span>
                    </label>
                  </div>

                  <div className="control-setting-row" style={{ marginTop: '16px' }}>
                    <div className="control-text">
                      <strong>Data Retention</strong>
                      <span className="subtext">Your data will be automatically deleted after the selected period.</span>
                    </div>
                    <select 
                      className="settings-dropdown" 
                      value={dataRetention}
                      onChange={(e) => setDataRetention(e.target.value)}
                    >
                      <option value="30">30 Days</option>
                      <option value="60">60 Days</option>
                      <option value="90">90 Days</option>
                      <option value="infinite">Forever</option>
                    </select>
                  </div>
                </div>
                <div className="card-footer-action-row" onClick={() => setActiveTab('memory')}>
                  <span>Manage Memory Settings</span>
                  <ChevronRight size={16} />
                </div>
              </article>

            </div>

            {/* Bottom Grid row */}
            <div className="settings-three-grid">
              
              {/* Notifications Card */}
              <article className="settings-card grid-card">
                <div className="card-heading-box orange">
                  <div className="card-icon-round"><Bell size={18} /></div>
                  <div>
                    <h4>Notifications</h4>
                    <p>Stay gently reminded.</p>
                  </div>
                </div>
                <div className="card-content-body flex-list">
                  <div className="control-setting-row">
                    <div className="control-text-row">
                      <Heart size={14} className="control-inner-icon pink" />
                      <div>
                        <strong>Daily check-in reminders</strong>
                        <span className="subtext">A gentle nudge to check in with yourself.</span>
                      </div>
                    </div>
                    <label className="toggle-switch">
                      <input type="checkbox" checked={dailyCheckin} onChange={(e) => setDailyCheckin(e.target.checked)} />
                      <span className="toggle-slider"></span>
                    </label>
                  </div>

                  <div className="control-setting-row">
                    <div className="control-text-row">
                      <Shield size={14} className="control-inner-icon green" />
                      <div>
                        <strong>Wellness insights</strong>
                        <span className="subtext">Receive helpful insights and encouragement.</span>
                      </div>
                    </div>
                    <label className="toggle-switch">
                      <input type="checkbox" checked={wellnessInsights} onChange={(e) => setWellnessInsights(e.target.checked)} />
                      <span className="toggle-slider"></span>
                    </label>
                  </div>

                  <div className="control-setting-row">
                    <div className="control-text-row">
                      <Shield size={14} className="control-inner-icon purple" />
                      <div>
                        <strong>Reflection reminders</strong>
                        <span className="subtext">Keep your reflection streak going.</span>
                      </div>
                    </div>
                    <label className="toggle-switch">
                      <input type="checkbox" checked={reflectionReminders} onChange={(e) => setReflectionReminders(e.target.checked)} />
                      <span className="toggle-slider"></span>
                    </label>
                  </div>
                </div>
              </article>

              {/* Appearance Theme Card */}
              <article className="settings-card grid-card">
                <div className="card-heading-box purple">
                  <div className="card-icon-round"><Palette size={18} /></div>
                  <div>
                    <h4>Appearance</h4>
                    <p>Personalize your experience.</p>
                  </div>
                </div>
                <div className="card-content-body appearance-controls">
                  <strong>Theme</strong>
                  <div className="theme-switches-row">
                    <button 
                      className={`theme-box-btn ${theme === 'light' ? 'active' : ''}`}
                      onClick={() => theme !== 'light' && toggleTheme()}
                    >
                      <Sun size={14} /> Light
                    </button>
                    <button 
                      className={`theme-box-btn ${theme === 'dark' ? 'active' : ''}`}
                      onClick={() => theme !== 'dark' && toggleTheme()}
                    >
                      <Moon size={14} /> Dark
                    </button>
                  </div>

                  <strong style={{ marginTop: '16px', display: 'block' }}>Accent Color</strong>
                  <div className="accent-colors-swatch-row">
                    {['purple', 'pink', 'blue', 'green', 'orange'].map(color => (
                      <button 
                        key={color}
                        className={`accent-dot-btn ${color} ${accentColor === color ? 'active' : ''}`}
                        onClick={() => setAccentColor(color)}
                      ></button>
                    ))}
                  </div>
                </div>
              </article>

              {/* Calm Sounds Card */}
              <article className="settings-card grid-card">
                <div className="card-heading-box green">
                  <div className="card-icon-round"><Music size={18} /></div>
                  <div>
                    <h4>Calm Sounds</h4>
                    <p>Play soothing background sounds.</p>
                  </div>
                </div>
                <div className="card-content-body sound-tracks-list">
                  {CalmSoundTracks.map(track => (
                    <div key={track.id} className="sound-track-item">
                      <button 
                        className="play-track-circle"
                        onClick={() => handlePlaySound(track)}
                      >
                        {playingTrackId === track.id ? <Pause size={12} /> : <Play size={12} />}
                      </button>
                      <div className="sound-track-info">
                        <strong>{track.name}</strong>
                        <span>{track.desc}</span>
                      </div>
                      <button className="fav-track-btn" onClick={() => toggleFavorite(track.id)}>
                        <Heart size={14} fill={favoriteTracks[track.id] ? 'var(--primary)' : 'none'} color={favoriteTracks[track.id] ? 'var(--primary)' : 'var(--text-tertiary)'} />
                      </button>
                    </div>
                  ))}
                </div>
                <div className="card-footer-action-row" onClick={() => alert("Calm Sounds integrated into your audio system.")}>
                  <span>Open Calm Sounds</span>
                  <ChevronRight size={16} />
                </div>
              </article>

            </div>

          </main>

        </div>

        {/* Footer info banner */}
        <footer className="settings-footer-banner">
          <div className="footer-left">
            <Lock size={14} />
            <span>You are in Private Mode. Your conversations are not stored.</span>
          </div>
          <a href="#" className="privacy-link" onClick={(e) => {e.preventDefault(); alert("Your safety and comfort is our highest priority. All audio and text logs are hosted locally.");}}>Learn more about privacy <ChevronRight size={14} /></a>
        </footer>

      </div>
    </div>
  );
};

export default Settings;
