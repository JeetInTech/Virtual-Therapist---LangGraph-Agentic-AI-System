import { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { 
  MessageCircle, 
  BookOpen, 
  Smile, 
  Wind, 
  Mic, 
  Settings, 
  Plus,
  MoreVertical,
  User
} from 'lucide-react';
import ConfirmModal from './ConfirmModal';
import { useAppContext } from '../context/AppContext';
import './Sidebar.css';

interface NavItem {
  name: string;
  path: string;
  icon: React.ComponentType<any>;
  badge?: string;
  disabled?: boolean;
  activeIcon?: boolean;
}

const Sidebar = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const { authUser, startNewSession, enableMemory, signOut } = useAppContext();
  const [isMenuOpen, setIsMenuOpen] = useState(false);
  const [showSignOutModal, setShowSignOutModal] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const navItems: NavItem[] = [
    { name: 'Chat', path: '/chat', icon: MessageCircle },
    { name: 'Journal', path: '/journal', icon: BookOpen },
    { name: 'Mood History', path: '/insights', icon: Smile },
    { name: 'Breathing Exercise', path: '/breathing', icon: Wind },
    { name: 'Voice Session', path: '/voice', icon: Mic, activeIcon: true },
    { name: 'Settings', path: '/settings', icon: Settings },
  ];

  const handleNewSession = async () => {
    setActionError(null);
    try {
      const result = await startNewSession();
      if (!result.success) {
        throw new Error(result.message || 'Unable to start a new session.');
      }
      navigate('/chat');
    } catch (error) {
      setActionError(error instanceof Error ? error.message : 'Unable to start a new session.');
    }
  };

  const handleEnableMemory = async () => {
    const preferredName = window.prompt('Name for your saved account:', authUser.preferredName === 'Guest User' ? '' : authUser.preferredName)?.trim();
    if (!preferredName) {
      return;
    }

    const password = window.prompt('Choose a password for memory mode:')?.trim();
    if (!password) {
      return;
    }

    setActionError(null);
    try {
      const result = await enableMemory(preferredName, password);
      if (!result.success) {
        throw new Error(result.result?.message || 'Unable to enable memory mode.');
      }
      setIsMenuOpen(false);
    } catch (error) {
      setActionError(error instanceof Error ? error.message : 'Unable to enable memory mode.');
    }
  };

  const handleReturnToWelcome = async () => {
    setActionError(null);
    setIsMenuOpen(false);
    navigate('/');
  };

  const handleSignOut = async () => {
    setActionError(null);
    await signOut();
    setIsMenuOpen(false);
    setShowSignOutModal(false);
    navigate('/chat');
  };

  const handleCancelSignOut = () => {
    setShowSignOutModal(false);
    setIsMenuOpen(false);
    navigate('/');
  };

  return (
    <aside className="sidebar">
      {/* Header / Logo */}
      <div className="sidebar-header">
        <div className="logo-icon">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="var(--primary)">
            <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8z" opacity="0.2"/>
            <path d="M12 6c-3.31 0-6 2.69-6 6s2.69 6 6 6 6-2.69 6-6-2.69-6-6-6zm0 10c-2.21 0-4-1.79-4-4s1.79-4 4-4 4 1.79 4 4-1.79 4-4 4z"/>
          </svg>
        </div>
        <div className="logo-text">
          <h2>Agentic Therapy AI</h2>
          <p>Your safe space to heal</p>
        </div>
      </div>

      {/* New Session Button */}
      <button className="btn-new-session" onClick={handleNewSession}>
        <Plus size={18} />
        New Session
      </button>

      {actionError && <div className="sidebar-action-error">{actionError}</div>}

      {/* Navigation */}
      <nav className="sidebar-nav">
        {navItems.map((item) => {
          const isActive = location.pathname === item.path;
          if (item.disabled) {
            return (
              <div
                key={item.name}
                className="nav-item disabled"
                aria-disabled="true"
                title="Coming soon"
              >
                <div className="nav-item-left">
                  <item.icon size={20} className="nav-icon" />
                  <span>{item.name}</span>
                </div>
                {item.badge && <span className="nav-badge">{item.badge}</span>}
              </div>
            );
          }

          return (
            <Link 
              key={item.name} 
              to={item.path} 
              className={`nav-item ${isActive ? 'active' : ''}`}
            >
              <div className="nav-item-left">
                <item.icon size={20} className="nav-icon" />
                <span>{item.name}</span>
              </div>
              
              {item.badge && <span className="nav-badge">{item.badge}</span>}
              {isActive && item.activeIcon && item.name === 'Voice Session' && (
                <div className="voice-wave-icon">
                   <div className="bar"></div>
                   <div className="bar"></div>
                   <div className="bar"></div>
                   <div className="bar"></div>
                </div>
              )}
            </Link>
          );
        })}
      </nav>

      <div className="sidebar-bottom">
        {/* Supportive Card */}
        <div className="support-card">
          <div className="support-card-content">
            <h4>You're not alone.</h4>
            <p>We're here, whenever you're ready.</p>
            <div className="support-heart">♥</div>
          </div>
        </div>

        {/* User Profile */}
        <div className="user-profile">
          <div className="avatar">
            <User size={20} color="var(--primary)" />
          </div>
          <div className="user-info">
            <h4>{authUser.preferredName}</h4>
            <p>{authUser.mode === 'remembered' ? `Memory mode • ${authUser.userId}` : 'Private session'}</p>
          </div>
          <button className="btn-icon" onClick={() => setIsMenuOpen((current) => !current)}>
            <MoreVertical size={18} color="var(--text-secondary)" />
          </button>
        </div>

        {isMenuOpen && (
          <div className="user-menu">
            <button type="button" onClick={handleNewSession}>New Private Session</button>
            {authUser.mode === 'guest' ? (
              <>
                <button type="button" onClick={handleEnableMemory}>Enable Memory</button>
                <button type="button" onClick={handleReturnToWelcome}>Log Out</button>
              </>
            ) : (
              <button type="button" onClick={() => setShowSignOutModal(true)}>Log Out</button>
            )}
          </div>
        )}
      </div>

      {showSignOutModal && (
        <ConfirmModal
          title="Leave remembered mode?"
          message="Choose OK to continue in guest mode. Choose Cancel to go back to the first welcome page."
          confirmLabel="OK"
          cancelLabel="Cancel"
          onConfirm={handleSignOut}
          onCancel={handleCancelSignOut}
        />
      )}
    </aside>
  );
};

export default Sidebar;
