import { useState, useEffect } from 'react';
import { Search, SlidersHorizontal, Lock, Plus, Star, Heart, X, Trash2 } from 'lucide-react';
import { useAppContext } from '../context/AppContext';
import './Journal.css';

interface JournalEntry {
  id: number;
  user_id: string;
  title: string;
  content: string;
  icon: string;
  is_favorite: boolean;
  mood_feedback: string;
  created_at: string;
}

const Journal = () => {
  const { authUser } = useAppContext();
  const [entries, setEntries] = useState<JournalEntry[]>([]);
  const [selectedEntry, setSelectedEntry] = useState<JournalEntry | null>(null);
  
  // Tabs & Filters
  const [activeTab, setActiveTab] = useState('All Entries');
  const [searchQuery, setSearchQuery] = useState('');
  const [showTip, setShowTip] = useState(true);
  const [isLoading, setIsLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  // Editor State
  const [isEditing, setIsEditing] = useState(false);
  const [editTitle, setEditTitle] = useState('');
  const [editContent, setEditContent] = useState('');
  const [isSaving, setIsSaving] = useState(false);

  // Fetch all journal entries from backend SQLite
  const fetchEntries = async () => {
    setIsLoading(true);
    setErrorMessage(null);
    try {
      const response = await fetch(`/api/journal/entries?user_id=${authUser.userId}`);
      if (!response.ok) {
        throw new Error('Failed to load journal entries');
      }
      const data = await response.json();
      setEntries(data);
      if (data.length > 0 && !selectedEntry) {
        setSelectedEntry(data[0]);
      }
    } catch (error) {
      console.error(error);
      setErrorMessage('Could not load journals from the server.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchEntries();
  }, [authUser.userId]);

  // Formatter helpers
  const formatDate = (isoString: string) => {
    try {
      const d = new Date(isoString);
      return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
    } catch {
      return 'Recent Date';
    }
  };

  const formatTime = (isoString: string) => {
    try {
      const d = new Date(isoString);
      return d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', hour12: true });
    } catch {
      return '';
    }
  };

  // Filter logic
  const filteredEntries = entries.filter((entry) => {
    const matchesTab = 
      activeTab === 'All Entries' ||
      (activeTab === 'Favorites' && entry.is_favorite) ||
      (activeTab === 'Tags' && ['🌿', '🌾', '🍀', '🍂', '🍁', '😊'].includes(entry.icon));
      
    const matchesSearch = 
      entry.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      entry.content.toLowerCase().includes(searchQuery.toLowerCase());
      
    return matchesTab && matchesSearch;
  });

  // Start creating new entry
  const handleNewEntryClick = () => {
    setEditTitle('');
    setEditContent('');
    setIsEditing(true);
  };

  // Cancel writing
  const handleCancelEdit = () => {
    setIsEditing(false);
    setEditTitle('');
    setEditContent('');
  };

  // Save new entry to backend SQLite
  const handleSaveEntry = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editTitle.trim() || !editContent.trim()) return;

    setIsSaving(true);
    try {
      const response = await fetch('/api/journal/entries', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: authUser.userId,
          title: editTitle,
          content: editContent,
        }),
      });

      if (!response.ok) throw new Error('Failed to save entry');
      
      const newEntry = await response.json();
      
      // Update local states
      const updatedEntries = [newEntry, ...entries];
      setEntries(updatedEntries);
      setSelectedEntry(newEntry);
      setIsEditing(false);
      setEditTitle('');
      setEditContent('');
    } catch (err) {
      console.error(err);
      alert('Could not save your reflection. Please try again.');
    } finally {
      setIsSaving(false);
    }
  };

  // Toggle favorite status on backend SQLite
  const handleToggleFavorite = async (entry: JournalEntry, e: React.MouseEvent) => {
    e.stopPropagation(); // Avoid selecting the card
    const targetStatus = entry.is_favorite ? 0 : 1;

    try {
      const response = await fetch(`/api/journal/entries/${entry.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ is_favorite: targetStatus }),
      });

      if (!response.ok) throw new Error('Failed to update favorite status');

      const updated = entries.map((item) => 
        item.id === entry.id ? { ...item, is_favorite: !entry.is_favorite } : item
      );
      setEntries(updated);
      if (selectedEntry && selectedEntry.id === entry.id) {
        setSelectedEntry({ ...selectedEntry, is_favorite: !entry.is_favorite });
      }
    } catch (err) {
      console.error(err);
    }
  };

  // Delete entry from backend SQLite
  const handleDeleteEntry = async (entryId: number) => {
    if (!window.confirm('Are you sure you want to delete this journal reflection?')) return;

    try {
      const response = await fetch(`/api/journal/entries/${entryId}`, {
        method: 'DELETE',
      });

      if (!response.ok) throw new Error('Failed to delete entry');

      const updated = entries.filter((item) => item.id !== entryId);
      setEntries(updated);
      
      if (selectedEntry && selectedEntry.id === entryId) {
        setSelectedEntry(updated.length > 0 ? updated[0] : null);
      }
    } catch (err) {
      console.error(err);
      alert('Could not delete the entry.');
    }
  };

  // Save mood feedback after writing
  const handleMoodFeedback = async (mood: string) => {
    if (!selectedEntry) return;

    try {
      const response = await fetch(`/api/journal/entries/${selectedEntry.id}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ mood_feedback: mood }),
      });

      if (!response.ok) throw new Error('Failed to save feedback');

      const updated = entries.map((item) => 
        item.id === selectedEntry.id ? { ...item, mood_feedback: mood } : item
      );
      setEntries(updated);
      setSelectedEntry({ ...selectedEntry, mood_feedback: mood });
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="journal-container fade-in">
      <header className="journal-header">
        <div>
          <h2>Your Journal <span className="leaf-icon">🌿</span></h2>
          <p>A space just for you. Write, reflect and grow.</p>
        </div>
        <button className="btn-primary" onClick={handleNewEntryClick}>
          <Plus size={18} /> New Entry
        </button>
      </header>

      <div className="journal-content">
        
        {/* Left Column: List */}
        <div className="journal-sidebar">
          
          <div className="journal-tabs">
            {['All Entries', 'Favorites', 'Tags'].map(tab => (
              <button 
                key={tab} 
                className={`tab-btn ${activeTab === tab ? 'active' : ''}`}
                onClick={() => setActiveTab(tab)}
              >
                {tab === 'Favorites' && <Star size={14} className="tab-icon"/>}
                {tab === 'Tags' && <span className="tab-icon">🏷️</span>}
                {tab}
              </button>
            ))}
          </div>

          <div className="search-bar">
            <Search size={18} className="search-icon" />
            <input 
              type="text" 
              placeholder="Search entries..." 
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
            <button className="filter-btn">
              <SlidersHorizontal size={18} />
            </button>
          </div>

          {isLoading ? (
            <div className="journal-empty-state">
              <p>Loading your space...</p>
            </div>
          ) : errorMessage ? (
            <div className="journal-empty-state">
              <p>{errorMessage}</p>
            </div>
          ) : filteredEntries.length === 0 ? (
            <div className="journal-empty-state">
              <span className="journal-empty-icon">🍃</span>
              <p>No journal reflections found.</p>
            </div>
          ) : (
            <div className="entry-list">
              {filteredEntries.map(entry => (
                <div 
                  key={entry.id} 
                  className={`entry-card ${selectedEntry && selectedEntry.id === entry.id ? 'selected' : ''}`}
                  onClick={() => {
                    setSelectedEntry(entry);
                    setIsEditing(false);
                  }}
                >
                  <div className="entry-icon-box">{entry.icon}</div>
                  <div className="entry-info">
                    <div className="entry-meta">
                      <span className="entry-date">{formatDate(entry.created_at)}</span>
                      <span className="entry-time">{formatTime(entry.created_at)}</span>
                    </div>
                    <h4 className="entry-title">{entry.title}</h4>
                  </div>
                  <div className="entry-card-actions">
                    <button className="fav-btn" onClick={(e) => handleToggleFavorite(entry, e)}>
                      {entry.is_favorite ? (
                        <Heart size={16} fill="var(--primary)" color="var(--primary)"/>
                      ) : (
                        <Star size={16} color="var(--text-tertiary)" />
                      )}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Tip placed statically inside left column to avoid overlaps */}
          {showTip && (
            <div className="sidebar-tip">
              <div className="tip-content">
                <span className="sparkle">✨</span>
                <span><strong>Tip:</strong> Writing down your thoughts can help you process emotions.</span>
              </div>
              <button className="close-tip" onClick={() => setShowTip(false)}>
                <X size={14} />
              </button>
            </div>
          )}

        </div>

        {/* Right Column: Detail View or Editor */}
        <div className="journal-detail">
          {isEditing ? (
            <form onSubmit={handleSaveEntry} className="journal-editor-form">
              <input 
                type="text"
                placeholder="Title of your reflection..."
                className="editor-title-input"
                value={editTitle}
                onChange={(e) => setEditTitle(e.target.value)}
                required
                autoFocus
              />
              <textarea 
                placeholder="Start writing here... This moment is for you. Be honest with yourself."
                className="editor-textarea"
                value={editContent}
                onChange={(e) => setEditContent(e.target.value)}
                required
              />
              <div className="editor-actions">
                <button type="button" className="editor-cancel-btn" onClick={handleCancelEdit}>
                  Cancel
                </button>
                <button type="submit" className="editor-save-btn" disabled={isSaving}>
                  {isSaving ? 'Saving...' : 'Save Reflection'}
                </button>
              </div>
            </form>
          ) : selectedEntry ? (
            <>
              <div className="detail-header">
                <span className="detail-date">
                  {formatDate(selectedEntry.created_at)} • {formatTime(selectedEntry.created_at)}
                </span>
                <div className="detail-actions">
                  <div className="private-badge">
                    <Lock size={12} /> Private Entry
                  </div>
                  <button 
                    className="delete-entry-btn" 
                    title="Delete Entry"
                    onClick={() => handleDeleteEntry(selectedEntry.id)}
                  >
                    <Trash2 size={18} />
                  </button>
                </div>
              </div>

              <div className="detail-body">
                <h1 className="detail-title">{selectedEntry.title}</h1>
                <div className="detail-content">
                  {selectedEntry.content.split('\n').map((paragraph, idx) => (
                    <p key={idx}>{paragraph}</p>
                  ))}
                </div>
              </div>

              <div className="detail-footer">
                <p className="footer-label">How are you feeling after writing?</p>
                <div className="mood-feedback">
                  {['😟', '😐', '🙂', '😊'].map((mood) => (
                    <button 
                      key={mood}
                      className={`feedback-btn ${selectedEntry.mood_feedback === mood ? 'active' : ''}`}
                      onClick={() => handleMoodFeedback(mood)}
                    >
                      {mood}
                    </button>
                  ))}
                </div>
              </div>
            </>
          ) : (
            <div className="journal-empty-state">
              <span className="journal-empty-icon">✍️</span>
              <h3>Begin your self-reflection journey</h3>
              <p>Write your thoughts, explore your feelings, and track your emotional growth over time.</p>
              <button className="btn-primary" style={{ marginTop: '12px' }} onClick={handleNewEntryClick}>
                Write Your First Entry
              </button>
            </div>
          )}
        </div>

      </div>
    </div>
  );
};

export default Journal;
