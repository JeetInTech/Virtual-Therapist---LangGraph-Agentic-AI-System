import { useMemo, useState, useEffect } from 'react';
import { Download, Flame, Clock, Calendar, Smile, Heart, Wind } from 'lucide-react';
import { 
  LineChart, Line, XAxis, Tooltip, ResponsiveContainer, 
  PieChart, Pie, Cell
} from 'recharts';
import { useAppContext } from '../context/AppContext';
import './Insights.css';

type MoodDatum = {
  date: string;
  score: number;
  emoji: string;
};

const fallbackMoodData: MoodDatum[] = [
  { date: 'May 3', score: 30, emoji: '😐' },
  { date: 'May 4', score: 10, emoji: '😟' },
  { date: 'May 5', score: 40, emoji: '🙂' },
  { date: 'May 6', score: 20, emoji: '😟' },
  { date: 'May 7', score: 50, emoji: '🙂' },
  { date: 'May 8', score: 80, emoji: '😊' },
  { date: 'May 9', score: 95, emoji: '😊' },
];

const emotionData = [
  { name: 'Calm', value: 40, color: '#2dd4bf' },
  { name: 'Happy', value: 30, color: '#8b5cf6' },
  { name: 'Neutral', value: 20, color: '#3b82f6' },
  { name: 'Sad', value: 10, color: '#f59e0b' },
];

const themes = [
  { name: 'Self Growth', percent: 45, color: '#8b5cf6' },
  { name: 'Mindful Breathing', percent: 30, color: '#a78bfa' },
  { name: 'Embracing Change', percent: 25, color: '#c4b5fd' },
];

const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

type CustomTooltipProps = {
  active?: boolean;
  payload?: Array<{
    value?: number | string;
    payload?: MoodDatum;
  }>;
};

function CustomTooltip({ active, payload }: CustomTooltipProps) {
  if (!active || !payload || !payload.length) {
    return null;
  }

  const point = payload[0]?.payload as MoodDatum | undefined;
  if (!point) {
    return null;
  }

  return (
    <div className="custom-tooltip">
      <p className="label">{point.date}</p>
      <p className="intro">{`${point.emoji} Score: ${payload[0].value}`}</p>
    </div>
  );
}

const Insights = () => {
  const { authUser } = useAppContext();
  const [entries, setEntries] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  // Fetch real-time journal reflections from the backend SQLite database
  useEffect(() => {
    const fetchEntries = async () => {
      try {
        setIsLoading(true);
        const response = await fetch(`/api/journal/entries?user_id=${authUser.userId}`);
        if (response.ok) {
          const data = await response.json();
          setEntries(data);
        }
      } catch (err) {
        console.error("Error fetching insights data:", err);
      } finally {
        setIsLoading(false);
      }
    };
    fetchEntries();
  }, [authUser.userId]);

  // Compute a dynamic date range based on the actual entries
  const dateRange = useMemo(() => {
    if (entries.length === 0) return 'No reflections logged';
    if (entries.length === 1) {
      return new Date(entries[0].created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
    }
    const newest = new Date(entries[0].created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
    const oldest = new Date(entries[entries.length - 1].created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
    return `${oldest} - ${newest}`;
  }, [entries]);

  // Parse the journal mood logs into structured chart nodes
  const moodData = useMemo(() => {
    if (entries.length === 0) return fallbackMoodData;

    const scoreMap: Record<string, number> = {
      '😟': 25,
      '😐': 50,
      '🙂': 75,
      '😊': 95
    };

    // Take the 7 most recent entries and reverse them for chronological left-to-right rendering
    return [...entries].slice(0, 7).reverse().map(entry => {
      const mood = entry.mood_feedback || '😊';
      return {
        date: new Date(entry.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
        score: scoreMap[mood] || 75,
        emoji: mood
      };
    });
  }, [entries]);

  // Determine dynamic stats
  const overallMood = useMemo(() => {
    if (entries.length === 0) return 'No data';
    const scoreMap: Record<string, number> = {
      '😟': 25,
      '😐': 50,
      '🙂': 75,
      '😊': 95
    };
    const totalScore = entries.reduce((sum, entry) => sum + (scoreMap[entry.mood_feedback] || 75), 0);
    const avg = totalScore / entries.length;
    if (avg >= 85) return 'Very Good';
    if (avg >= 60) return 'Steady';
    if (avg >= 40) return 'Neutral';
    return 'Low';
  }, [entries]);

  const streakDays = useMemo(() => {
    if (entries.length === 0) return 0;
    // Count unique days that have entries logged
    const uniqueDays = new Set(entries.map(entry => entry.created_at.slice(0, 10)));
    return uniqueDays.size;
  }, [entries]);

  const reflectionTimeStr = useMemo(() => {
    if (entries.length === 0) return '0m';
    // Realistic reflection reading time based on total words written
    const totalWords = entries.reduce((sum, entry) => sum + (entry.content || "").split(/\s+/).length, 0);
    const mins = Math.max(1, Math.round(totalWords / 60));
    return `${mins} min${mins !== 1 ? 's' : ''}`;
  }, [entries]);

  // Dynamic pie chart data of emotions mapping entry icons to colors
  const computedEmotionData = useMemo(() => {
    if (entries.length === 0) return emotionData;
    
    const counts = new Map<string, number>();
    entries.forEach(entry => {
      const iconMap: Record<string, string> = {
        '😊': 'Joyful',
        '🌿': 'Calm',
        '🍀': 'Peaceful',
        '🍂': 'Sorrowful',
        '🍁': 'Frustrated',
        '🌾': 'Anxious'
      };
      const emotionName = iconMap[entry.icon] || 'Calm';
      counts.set(emotionName, (counts.get(emotionName) ?? 0) + 1);
    });
    
    const palette = ['#2dd4bf', '#8b5cf6', '#3b82f6', '#f59e0b', '#ef4444', '#a78bfa'];
    const total = entries.length;
    
    return [...counts.entries()].map(([name, value], index) => ({
      name,
      value: Math.round((value / total) * 100),
      color: palette[index % palette.length]
    }));
  }, [entries]);

  // Compute a dynamic activity consistency grid over the past 35 days (5 weeks)
  const consistencyData = useMemo(() => {
    const activityGrid = Array.from({ length: 35 }, () => 0);
    if (entries.length === 0) {
      return Array.from({ length: 35 }, (_, index) => index % 4); // fallbacks
    }

    const today = new Date();
    today.setHours(23, 59, 59, 999); // Normalize boundary

    entries.forEach(entry => {
      const entryDate = new Date(entry.created_at);
      const diffTime = today.getTime() - entryDate.getTime();
      const diffDays = Math.floor(diffTime / (1000 * 60 * 60 * 24));
      
      if (diffDays >= 0 && diffDays < 35) {
        const index = 34 - diffDays;
        if (index >= 0 && index < 35) {
          activityGrid[index] = Math.min(3, activityGrid[index] + 1);
        }
      }
    });

    return activityGrid;
  }, [entries]);

  if (isLoading) {
    return (
      <div className="insights-container" style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%' }}>
        <div style={{ textAlign: 'center' }}>
          <span className="leaf-icon" style={{ fontSize: '48px', display: 'inline-block', animation: 'pulse 1.5s infinite' }}>🌿</span>
          <h3 style={{ marginTop: '16px', color: 'var(--text-secondary)', fontWeight: 500 }}>Gathering your insights...</h3>
        </div>
      </div>
    );
  }

  return (
    <div className="insights-container fade-in">
      
      {/* Header */}
      <header className="insights-header">
        <div className="header-text">
          <h2>Your Wellness Journey <span className="leaf-icon">🌿</span></h2>
          <p>Insights to help you understand yourself better.</p>
        </div>
        <div className="header-actions">
          <button className="btn-outline">
            <Calendar size={16} /> {dateRange}
          </button>
          <button className="btn-outline" onClick={() => window.print()}>
            <Download size={16} /> Export PDF
          </button>
        </div>
      </header>

      <div className="insights-content">
        {entries.length === 0 && (
          <div className="insights-error-banner">
            No custom reflections logged yet. Default demo entries are displayed below. Start writing in the Journal to see your own data!
          </div>
        )}
        
        {/* Top Banner */}
        <div className="motivation-banner">
          <div className="banner-text">
            <h3>Keep going, you're showing up for yourself.</h3>
            <p>Consistency is the key to emotional well-being.</p>
          </div>
          <div className="banner-art">
             <span className="blob-character">🌿</span>
          </div>
        </div>

        {/* Stats Grid */}
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-icon purple"><Smile size={20} /></div>
            <div className="stat-info">
              <span className="stat-label">Overall Mood</span>
              <div className="stat-value">{overallMood}</div>
              <span className="stat-trend positive">Based on your logs</span>
            </div>
          </div>
          
          <div className="stat-card">
            <div className="stat-icon pink"><Calendar size={20} /></div>
            <div className="stat-info">
              <span className="stat-label">Total Reflections</span>
              <div className="stat-value">{entries.length}</div>
              <span className="stat-trend positive">{authUser.mode === 'remembered' ? 'Session Sync' : 'Guest Mode'}</span>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon orange"><Flame size={20} /></div>
            <div className="stat-info">
              <span className="stat-label">Reflection Streak</span>
              <div className="stat-value">{streakDays} day{streakDays !== 1 ? 's' : ''}</div>
              <span className="stat-trend neutral">Building a beautiful habit!</span>
            </div>
          </div>

          <div className="stat-card">
            <div className="stat-icon blue"><Clock size={20} /></div>
            <div className="stat-info">
              <span className="stat-label">Time Spent Reflecting</span>
              <div className="stat-value">{reflectionTimeStr}</div>
              <span className="stat-trend neutral">Total reading time</span>
            </div>
          </div>
        </div>

        {/* Charts Row */}
        <div className="charts-row">
          
          <div className="chart-card line-chart-card">
            <div className="card-header-flex">
              <div>
                <h4>Mood Journey</h4>
                <p>Your mood trend over time</p>
              </div>
              <button className="btn-small">Last 7 Entries</button>
            </div>
            <div className="chart-wrapper">
              <div className="y-axis-labels">
                <span>Very Good</span>
                <span>Good</span>
                <span>Okay</span>
                <span>Low</span>
                <span>Very Low</span>
              </div>
              <div className="recharts-container">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={moodData} margin={{ top: 20, right: 20, left: 10, bottom: 0 }}>
                    <XAxis dataKey="date" axisLine={false} tickLine={false} tick={{fill: '#94a3b8', fontSize: 12}} dy={10} />
                    <Tooltip content={<CustomTooltip />} cursor={{ stroke: '#e2e8f0', strokeWidth: 1, strokeDasharray: '5 5' }}/>
                    <Line 
                      type="monotone" 
                      dataKey="score" 
                      stroke="var(--primary)" 
                      strokeWidth={3} 
                      dot={{ r: 0 }}
                      activeDot={{ r: 6, fill: 'var(--primary)' }} 
                    />
                  </LineChart>
                </ResponsiveContainer>
                {/* Emoji overlays mapping actual entries */}
                <div className="emoji-overlay-container">
                  {moodData.map((d, i) => (
                    <div 
                      key={i} 
                      className="floating-emoji" 
                      style={{ 
                        left: `calc(${10 + (i / (moodData.length - 1 || 1)) * 80}%)`, 
                        bottom: `calc(${d.score}% - 12px)` 
                      }}
                    >
                      {d.emoji}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <div className="chart-card donut-chart-card">
            <div className="card-header-flex">
              <div>
                <h4>Emotion Breakdown</h4>
                <p>How you felt recently</p>
              </div>
            </div>
            <div className="donut-content">
              <div className="donut-wrapper">
                <ResponsiveContainer width={160} height={160}>
                  <PieChart>
                    <Pie
                      data={computedEmotionData}
                      innerRadius={50}
                      outerRadius={80}
                      paddingAngle={2}
                      dataKey="value"
                      stroke="none"
                    >
                      {computedEmotionData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                  </PieChart>
                </ResponsiveContainer>
                <div className="donut-center">
                  <strong>{entries.length || fallbackMoodData.length}</strong>
                  <span>Total Logs</span>
                </div>
              </div>
              <div className="donut-legend">
                {computedEmotionData.map(item => (
                  <div key={item.name} className="legend-item">
                    <div className="legend-color-wrap">
                      <span className="color-dot" style={{ background: item.color }}></span>
                      <span className="legend-name">{item.name}</span>
                    </div>
                    <span className="legend-value">{item.value}%</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

        </div>

        {/* Bottom Row */}
        <div className="bottom-row">
          
          <div className="bottom-card themes-card">
            <div className="card-header-flex">
              <div>
                <h4>Top Reflection Themes</h4>
                <p>What you talked about most</p>
              </div>
            </div>
            <div className="themes-list">
              <div className="plant-illustration">🪴</div>
              <div className="themes-bars">
                {themes.map(theme => (
                  <div key={theme.name} className="theme-bar-row">
                    <span className="theme-name">{theme.name}</span>
                    <div className="bar-track">
                      <div className="bar-fill" style={{ width: `${theme.percent}%`, background: theme.color }}></div>
                    </div>
                    <span className="theme-percent">{theme.percent}%</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="bottom-card consistency-card">
            <div className="card-header-flex">
              <div>
                <h4>Reflection Consistency</h4>
                <p>Your calendar activity over 35 days</p>
              </div>
            </div>
            <div className="calendar-grid-wrapper">
              <div className="calendar-months">
                <span>Past 5 Weeks</span>
              </div>
              <div className="calendar-body">
                <div className="calendar-days">
                  {days.map(d => <span key={d}>{d}</span>)}
                </div>
                <div className="dots-grid">
                  {consistencyData.map((val, i) => (
                    <div 
                      key={i} 
                      className={`grid-dot val-${val}`}
                    ></div>
                  ))}
                </div>
              </div>
              <div className="calendar-legend">
                <span>Less</span>
                <div className="grid-dot val-0"></div>
                <div className="grid-dot val-1"></div>
                <div className="grid-dot val-2"></div>
                <div className="grid-dot val-3"></div>
                <span>More</span>
              </div>
            </div>
          </div>

          <div className="bottom-card reminders-card">
            <div className="card-header-flex">
              <h4><Heart size={16} className="title-icon"/> Self Care Reminders</h4>
            </div>
            <div className="reminders-list">
              <div className="reminder-item">
                <div className="reminder-icon leaf"><Wind size={16}/></div>
                <div className="reminder-text">
                  <strong>Take a deep breath</strong>
                  <span>You deserve this moment.</span>
                </div>
              </div>
              <div className="reminder-item">
                <div className="reminder-icon water">💧</div>
                <div className="reminder-text">
                  <strong>Hydrate yourself</strong>
                  <span>Drink water and stay refreshed.</span>
                </div>
              </div>
              <div className="reminder-item">
                <div className="reminder-icon moon">🌙</div>
                <div className="reminder-text">
                  <strong>Rest well tonight</strong>
                  <span>Good sleep heals.</span>
                </div>
              </div>
            </div>
            <div className="reminders-footer">
              You matter. Take care of yourself. 💜
            </div>
          </div>

        </div>

      </div>
      
      <div className="insights-footer-tip">
        <span className="sparkle">✨</span> Every step you take matters. I'm proud of you. 💜
      </div>

    </div>
  );
};

export default Insights;
